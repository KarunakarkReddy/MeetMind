import json
import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Meeting
from app.schemas import MeetingCreate, AskRequest
from app.utils.urls import detect_provider
from app.services.pipeline import process_meeting
from app.ai.retrieval import search_meeting
from app.ai.llm import answer_from_context

router = APIRouter(prefix="/api", tags=["Meetings"])


def _payload(meeting: Meeting) -> dict:
    return {
        "id": meeting.id,
        "provider": meeting.provider,
        "title": meeting.title,
        "recording_url": meeting.recording_url,
        "status": meeting.status,
        "summary": meeting.summary,
        "decisions": json.loads(meeting.decisions_json or "[]"),
        "action_items": json.loads(meeting.action_items_json or "[]"),
        "key_topics": json.loads(meeting.key_topics_json or "[]"),
        "duration_seconds": meeting.duration_seconds,
        "error": meeting.error,
        "created_at": meeting.created_at.isoformat() if meeting.created_at else None,
    }


@router.post("/meetings", status_code=202)
def create_meeting(payload: MeetingCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    try:
        provider = detect_provider(str(payload.recording_url))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    meeting_id = str(uuid.uuid4())
    meeting = Meeting(
        id=meeting_id, provider=provider, recording_url=str(payload.recording_url),
        title=payload.title.strip() or "Untitled meeting", status="queued",
    )
    db.add(meeting)
    db.commit()
    background_tasks.add_task(process_meeting, meeting_id)
    return {"message": "Meeting queued for analysis.", "meeting": _payload(meeting)}


@router.get("/meetings")
def list_meetings(db: Session = Depends(get_db)):
    return [_payload(item) for item in db.query(Meeting).order_by(Meeting.created_at.desc()).limit(100).all()]


@router.get("/meetings/{meeting_id}")
def get_meeting(meeting_id: str, db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    return _payload(meeting)


@router.get("/meetings/{meeting_id}/transcript")
def get_transcript(meeting_id: str, db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    return {"meeting_id": meeting_id, "transcript": meeting.transcript_text or "",
            "segments": json.loads(meeting.segments_json or "[]")}


@router.post("/meetings/{meeting_id}/ask")
def ask_meeting(meeting_id: str, payload: AskRequest, db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    if meeting.status != "completed":
        raise HTTPException(status_code=409, detail=f"Meeting is not ready. Current status: {meeting.status}")
    try:
        chunks = search_meeting(meeting_id, payload.question, top_k=6)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Meeting search failed: {exc}")
    context = "\n\n".join(
        f"[{int(item['start']) // 60:02d}:{int(item['start']) % 60:02d}–"
        f"{int(item['end']) // 60:02d}:{int(item['end']) % 60:02d}] {item['text']}"
        for item in chunks
    )
    answer = answer_from_context(payload.question, context)
    sources = [{"start": item["start"], "end": item["end"], "text": item["text"][:500]} for item in chunks]
    return {"meeting_id": meeting_id, "question": payload.question, "answer": answer, "sources": sources}
