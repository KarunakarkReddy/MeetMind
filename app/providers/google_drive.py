from pathlib import Path
import io
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from app.config import settings
from app.utils.urls import google_drive_file_id

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def _drive_service():
    token_file = settings.google_token_file
    if not token_file.exists():
        raise RuntimeError(
            "Google Drive is not connected. Add secrets/google_client_secret.json "
            "and run: python scripts/google_auth.py"
        )
    creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_file.write_text(creds.to_json(), encoding="utf-8")
    if not creds.valid:
        raise RuntimeError("Google token is invalid. Run python scripts/google_auth.py again.")
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def download_google_drive(url: str, destination_dir: Path) -> Path:
    file_id = google_drive_file_id(url)
    service = _drive_service()
    meta = service.files().get(
        fileId=file_id, fields="id,name,mimeType,size", supportsAllDrives=True
    ).execute()
    size = int(meta.get("size") or 0)
    if size and size > settings.max_recording_mb * 1024 * 1024:
        raise RuntimeError(f"Recording is larger than MAX_RECORDING_MB={settings.max_recording_mb}.")
    name = Path(meta["name"]).name
    mime = meta.get("mimeType", "")
    if mime == "application/vnd.google-apps.document":
        destination = destination_dir / f"{file_id}.txt"
        content = service.files().export_media(fileId=file_id, mimeType="text/plain").execute()
        destination.write_bytes(content)
        return destination
    suffix = Path(name).suffix or ".mp4"
    destination = destination_dir / f"{file_id}{suffix}"
    request = service.files().get_media(fileId=file_id, supportsAllDrives=True)
    with io.FileIO(destination, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request, chunksize=8 * 1024 * 1024)
        done = False
        while not done:
            _, done = downloader.next_chunk()
    return destination
