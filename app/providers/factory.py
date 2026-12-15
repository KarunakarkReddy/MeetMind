from pathlib import Path
from app.providers.google_drive import download_google_drive
from app.providers.zoom import download_zoom_recording
from app.providers.teams import download_teams_recording


def download_recording(provider: str, url: str, destination_dir: Path) -> Path:
    if provider == "google":
        return download_google_drive(url, destination_dir)
    if provider == "zoom":
        return download_zoom_recording(url, destination_dir)
    if provider == "teams":
        return download_teams_recording(url, destination_dir)
    raise ValueError(f"Unsupported provider: {provider}")
