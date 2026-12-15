from datetime import date, timedelta
from pathlib import Path
import requests
from app.config import settings
from app.utils.urls import normalize_share_url


def _access_token() -> str:
    if settings.zoom_access_token:
        return settings.zoom_access_token
    if not all([settings.zoom_account_id, settings.zoom_client_id, settings.zoom_client_secret]):
        raise RuntimeError(
            "Zoom is not configured. Set ZOOM_ACCOUNT_ID, ZOOM_CLIENT_ID and "
            "ZOOM_CLIENT_SECRET in .env, or provide ZOOM_ACCESS_TOKEN."
        )
    response = requests.post(
        "https://zoom.us/oauth/token",
        params={"grant_type": "account_credentials", "account_id": settings.zoom_account_id},
        auth=(settings.zoom_client_id, settings.zoom_client_secret),
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def download_zoom_recording(url: str, destination_dir: Path) -> Path:
    token = _access_token()
    headers = {"Authorization": f"Bearer {token}"}
    end_date = date.today()
    start_date = end_date - timedelta(days=min(max(settings.zoom_lookback_days, 1), 30))
    response = requests.get(
        f"https://api.zoom.us/v2/users/{settings.zoom_user_id}/recordings",
        headers=headers,
        params={"from": start_date.isoformat(), "to": end_date.isoformat(), "page_size": 300},
        timeout=45,
    )
    response.raise_for_status()
    wanted = normalize_share_url(url)
    matches = []
    for meeting in response.json().get("meetings", []):
        share_url = normalize_share_url(meeting.get("share_url", ""))
        if share_url == wanted or (share_url and wanted in share_url) or (wanted and share_url in wanted):
            matches.append(meeting)
    if not matches:
        raise RuntimeError(
            "No matching Zoom cloud recording was found in the authenticated account's recent recordings. "
            "Check the share URL, Zoom account, permissions and lookup date range."
        )
    meeting = matches[0]
    recording_files = meeting.get("recording_files", [])
    chosen = next(
        (item for item in recording_files
         if str(item.get("file_extension", "")).lower() in {"vtt", "txt", "srt"}
         or str(item.get("file_type", "")).upper() in {"TRANSCRIPT", "VTT"}),
        None,
    )
    if chosen is None:
        chosen = next(
            (item for item in recording_files
             if str(item.get("file_type", "")).upper() in {"MP4", "M4A", "AUDIO"}
             or str(item.get("file_extension", "")).lower() in {"mp4", "m4a", "mp3"}),
            None,
        )
    if not chosen or not chosen.get("download_url"):
        raise RuntimeError("The Zoom recording has no downloadable transcript, audio or video file.")
    suffix = "." + str(chosen.get("file_extension") or "mp4").lower()
    destination = destination_dir / f"zoom_{meeting.get('id', 'recording')}{suffix}"
    with requests.get(chosen["download_url"], headers=headers, stream=True, timeout=(30, 180)) as download:
        download.raise_for_status()
        total = 0
        limit = settings.max_recording_mb * 1024 * 1024
        with destination.open("wb") as fh:
            for chunk in download.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > limit:
                    destination.unlink(missing_ok=True)
                    raise RuntimeError(f"Recording exceeded MAX_RECORDING_MB={settings.max_recording_mb}.")
                fh.write(chunk)
    return destination
