import base64
import json
from pathlib import Path
import requests
from app.config import settings


def _access_token() -> str:
    if settings.ms_graph_access_token:
        return settings.ms_graph_access_token
    token_file = settings.ms_graph_token_file
    if token_file.exists():
        data = json.loads(token_file.read_text(encoding="utf-8"))
        if data.get("access_token"):
            return data["access_token"]
    raise RuntimeError(
        "Microsoft Teams/OneDrive is not configured. Set MS_CLIENT_ID and MS_TENANT_ID, "
        "then run python scripts/teams_auth.py."
    )


def _share_id(url: str) -> str:
    encoded = base64.urlsafe_b64encode(url.encode("utf-8")).decode("ascii").rstrip("=")
    return "u!" + encoded


def download_teams_recording(url: str, destination_dir: Path) -> Path:
    token = _access_token()
    headers = {"Authorization": f"Bearer {token}"}
    share_id = _share_id(url)
    response = requests.get(
        f"https://graph.microsoft.com/v1.0/shares/{share_id}/driveItem",
        headers=headers,
        params={"$select": "id,name,size,file,webUrl"},
        timeout=45,
    )
    response.raise_for_status()
    item = response.json()
    name = Path(item.get("name", "teams_recording.mp4")).name
    size = int(item.get("size") or 0)
    if size and size > settings.max_recording_mb * 1024 * 1024:
        raise RuntimeError(f"Recording is larger than MAX_RECORDING_MB={settings.max_recording_mb}.")
    suffix = Path(name).suffix or ".mp4"
    destination = destination_dir / f"teams_{item.get('id', 'recording')}{suffix}"
    with requests.get(
        f"https://graph.microsoft.com/v1.0/shares/{share_id}/driveItem/content",
        headers=headers, stream=True, timeout=(30, 180),
    ) as download:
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
