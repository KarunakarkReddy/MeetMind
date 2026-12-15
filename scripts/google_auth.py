from app.config import settings
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def main():
    client_file = settings.google_client_secret_file
    if not client_file.exists():
        raise SystemExit(
            f"Missing {client_file}. Download an OAuth Desktop client JSON from Google Cloud Console."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(client_file), SCOPES)
    credentials = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    settings.google_token_file.parent.mkdir(parents=True, exist_ok=True)
    settings.google_token_file.write_text(credentials.to_json(), encoding="utf-8")
    print(f"Google Drive connected. Token saved to {settings.google_token_file}")


if __name__ == "__main__":
    main()
