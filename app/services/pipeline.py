import json
from pathlib import Path
from app.config import settings
from app.database import SessionLocal
from app.models import Meeting
from app.providers.factory import download_recording
from app.ai.transcription import transcribe_or_read, segments_to_text
from app.ai.llm import analyze_meeting
from app.ai.retrieval import index_meeting


def process_meeting(meeting_id: str) -> None:
    db = SessionLocal()
    try:
        meeting = db.get(Meeting, meeting_id)
        if not meeting:
            return
        meeting.status = "processing"
        meeting.error = None
        db.commit()

        recording_path = download_recording(meeting.provider, meeting.recording_url, settings.recordings_dir)
        meeting.recording_path = str(recording_path)
        db.commit()

        segments, duration = transcribe_or_read(Path(recording_path))
        if not segments:
            raise RuntimeError("No speech or transcript text was found in the recording.")
        transcript = segments_to_text(segments)
        analysis = analyze_meeting(transcript)
        index_meeting(meeting_id, segments)

        meeting.transcript_text = transcript
        meeting.segments_json = json.dumps(segments, ensure_ascii=False)
        meeting.summary = str(analysis.get("summary", ""))
        meeting.decisions_json = json.dumps(analysis.get("decisions", []), ensure_ascii=False)
        meeting.action_items_json = json.dumps(analysis.get("action_items", []), ensure_ascii=False)
        meeting.key_topics_json = json.dumps(analysis.get("key_topics", []), ensure_ascii=False)
        meeting.duration_seconds = duration
        meeting.status = "completed"
        meeting.error = None
        db.commit()
    except Exception as exc:
        db.rollback()
        meeting = db.get(Meeting, meeting_id)
        if meeting:
            meeting.status = "failed"
            meeting.error = str(exc)
            db.commit()
    finally:
        db.close()
