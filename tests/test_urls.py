import pytest
from app.utils.urls import detect_provider, google_drive_file_id


def test_google_drive_file_link():
    url = "https://drive.google.com/file/d/abc123/view"
    assert detect_provider(url) == "google"
    assert google_drive_file_id(url) == "abc123"


def test_zoom_recording_link():
    assert detect_provider("https://zoom.us/rec/share/example-token") == "zoom"


def test_teams_sharepoint_link():
    assert detect_provider("https://tenant.sharepoint.com/:v:/s/Team/example") == "teams"


def test_live_meet_link_is_rejected():
    with pytest.raises(ValueError, match="not a completed recording"):
        detect_provider("https://meet.google.com/abc-defg-hij")


def test_http_link_is_rejected():
    with pytest.raises(ValueError, match="HTTPS"):
        detect_provider("http://drive.google.com/file/d/abc/view")
