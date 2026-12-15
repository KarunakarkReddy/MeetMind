import json
import re
from functools import lru_cache
from app.config import settings


@lru_cache(maxsize=1)
def _ollama_client():
    from ollama import Client
    return Client(host=settings.ollama_base_url, timeout=settings.ollama_timeout_seconds)


def _chat(system: str, user: str) -> str:
    response = _ollama_client().chat(
        model=settings.ollama_model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        options={"temperature": 0.2},
    )
    return response["message"]["content"].strip()


def _extract_json(raw: str):
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
    return None


def _fallback_analysis(transcript: str) -> dict:
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", transcript) if part.strip()]
    summary = "\n".join(f"- {sentence[:350]}" for sentence in sentences[:8])
    return {
        "summary": summary or "Transcript created, but local summarization is unavailable.",
        "key_topics": [],
        "decisions": [],
        "action_items": [],
        "follow_ups": [],
        "note": "Fallback extractive summary. Start Ollama and pull the configured model for AI-generated analysis.",
    }


def analyze_meeting(transcript: str) -> dict:
    system = (
        "You are MeetMind, a careful meeting analyst. Use only facts explicitly present in the transcript. "
        "Do not invent owners, dates, decisions, or commitments. If unclear, say Not specified. Return valid JSON only."
    )
    user = (
        "Analyze this meeting transcript. Return a JSON object with exactly these keys: "
        "summary (concise Markdown string), key_topics (array of strings), decisions (array of explicit decisions), "
        "action_items (array of objects with task, owner, deadline, status), follow_ups (array of strings). "
        "Use Not specified when an owner or deadline is unknown.\n\nTRANSCRIPT:\n" + transcript[:24000]
    )
    try:
        raw = _chat(system, user)
        parsed = _extract_json(raw)
        if isinstance(parsed, dict):
            for key, default in [
                ("summary", ""), ("key_topics", []), ("decisions", []),
                ("action_items", []), ("follow_ups", []),
            ]:
                parsed.setdefault(key, default)
            return parsed
        return {"summary": raw, "key_topics": [], "decisions": [], "action_items": [], "follow_ups": []}
    except Exception:
        return _fallback_analysis(transcript)


def answer_from_context(question: str, context: str) -> str:
    try:
        return _chat(
            "Answer using only the supplied meeting transcript excerpts. If the answer is absent, say you cannot find it. "
            "Cite timestamps where possible.",
            f"QUESTION:\n{question}\n\nTRANSCRIPT EXCERPTS:\n{context}",
        )
    except Exception:
        if not context.strip():
            return "I couldn't find relevant transcript excerpts for that question."
        return "Local LLM is unavailable. Closest transcript excerpts:\n\n" + context[:5000]
