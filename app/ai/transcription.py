from pathlib import Path
import re
from functools import lru_cache
from app.config import settings


@lru_cache(maxsize=1)
def _whisper_model():
    from faster_whisper import WhisperModel
    return WhisperModel(
        settings.whisper_model,
        device=settings.whisper_device,
        compute_type=settings.whisper_compute_type,
    )


def _parse_subtitle(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = [line.strip() for line in text.splitlines()]
    pattern = re.compile(
        r"(?:(\d{2}:)?(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(?:(\d{2}:)?(\d{2}):(\d{2})[,.](\d{3}))"
    )

    def seconds(h, m, s, ms):
        return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    segments = []
    i = 0
    while i < len(lines):
        match = pattern.search(lines[i])
        if not match:
            i += 1
            continue
        start = seconds(*match.group(1, 2, 3, 4))
        end = seconds(*match.group(5, 6, 7, 8))
        i += 1
        content = []
        while i < len(lines) and lines[i] and not pattern.search(lines[i]):
            if lines[i].upper() != "WEBVTT" and not lines[i].isdigit():
                content.append(lines[i])
            i += 1
        joined = " ".join(content).strip()
        if joined:
            segments.append({"start": start, "end": end, "text": joined, "speaker": "Unknown"})

    if segments:
        return segments
    plain = re.sub(r"<[^>]+>", " ", text)
    plain = re.sub(r"\s+", " ", plain).strip()
    return [{"start": 0.0, "end": 0.0, "text": plain, "speaker": "Unknown"}] if plain else []


def transcribe_or_read(path: Path) -> tuple[list[dict], int]:
    if path.suffix.lower() in {".txt", ".vtt", ".srt"}:
        segments = _parse_subtitle(path)
        duration = int(max((item["end"] for item in segments), default=0))
        return segments, duration
    model = _whisper_model()
    whisper_segments, info = model.transcribe(str(path), beam_size=5, vad_filter=True)
    results = []
    for segment in whisper_segments:
        text = segment.text.strip()
        if text:
            results.append({
                "start": round(float(segment.start), 2),
                "end": round(float(segment.end), 2),
                "text": text,
                "speaker": "Unknown",
            })
    return results, int(getattr(info, "duration", 0) or 0)


def segments_to_text(segments: list[dict]) -> str:
    lines = []
    for item in segments:
        start = int(item.get("start", 0))
        timestamp = f"[{start // 60:02d}:{start % 60:02d}]"
        lines.append(f"{timestamp} {item.get('speaker', 'Unknown')}: {item.get('text', '')}")
    return "\n".join(lines)
