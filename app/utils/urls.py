from urllib.parse import urlparse, parse_qs


def detect_provider(raw_url: str) -> str:
    parsed = urlparse(raw_url.strip())
    if parsed.scheme != "https":
        raise ValueError("Only HTTPS recording links are accepted.")
    host = (parsed.hostname or "").lower()

    if host == "meet.google.com":
        raise ValueError(
            "This is a Google Meet invitation link, not a completed recording. "
            "Paste the Google Drive recording file link from the organizer's Drive."
        )
    if host in {"drive.google.com", "docs.google.com"}:
        return "google"
    if host == "zoom.us" or host.endswith(".zoom.us"):
        if "/rec/" not in parsed.path and "/recording/" not in parsed.path:
            raise ValueError("Paste a Zoom cloud recording share link, not a Zoom meeting invitation.")
        return "zoom"
    if host.endswith("sharepoint.com") or host in {"onedrive.live.com", "1drv.ms"}:
        return "teams"
    if host.endswith("teams.microsoft.com"):
        raise ValueError(
            "Paste the completed Teams recording's OneDrive or SharePoint sharing link, "
            "not the Teams meeting invitation."
        )
    raise ValueError(
        "Unsupported link. Use a Google Drive recording link, Zoom cloud recording share link, "
        "or Teams OneDrive/SharePoint recording link."
    )


def google_drive_file_id(url: str) -> str:
    parsed = urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    if "d" in parts:
        idx = parts.index("d")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    file_id = parse_qs(parsed.query).get("id", [None])[0]
    if file_id:
        return file_id
    raise ValueError("Could not find a Google Drive file ID in this URL.")


def normalize_share_url(url: str) -> str:
    return url.strip().rstrip("/")
