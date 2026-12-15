# MeetMind — AI Meeting Intelligence

MeetMind is a local-first application for analyzing **completed meeting recordings**. Paste an authorized Google Drive, Zoom cloud-recording, or Microsoft Teams/OneDrive/SharePoint recording link. MeetMind retrieves the media through the provider API, transcribes it locally, creates a meeting summary, extracts decisions and action items, and lets you ask questions about the meeting.

## Use a recording link, not the live meeting invitation

- Google Meet recordings are usually stored in Google Drive. Paste the Drive file link.
- Zoom: paste the cloud recording share link.
- Microsoft Teams: paste the OneDrive/SharePoint recording link.

A link does not grant access by itself. The account configured in MeetMind must already be allowed to access the recording. MeetMind does not bypass passwords, organization policies, or platform permissions.

## Included

- FastAPI backend and Streamlit interface.
- Google Drive retrieval using Google OAuth.
- Zoom cloud recording retrieval using Zoom OAuth credentials or an access token.
- Teams/OneDrive/SharePoint retrieval using Microsoft Graph.
- Local transcription using Faster-Whisper.
- Local summarization and question answering using Ollama.
- Local embeddings using Sentence Transformers and persistent ChromaDB.
- SQLite storage for meeting metadata, transcripts and analysis.
- Optional CrossEncoder reranking.

## Cost

The app is designed to run locally without paid AI inference APIs. Model downloads and local compute are free to use, but consume disk space, RAM/CPU/GPU and electricity. Provider recording availability and API permissions depend on the user's account, plan and organization. A free meeting account may not provide cloud recording.

## Requirements

- Windows 10/11
- Python 3.11 (64-bit) recommended
- 8 GB RAM minimum for small models; 16 GB+ recommended
- 10–20 GB free disk space for models and recordings
- Ollama installed locally

## 1. Setup (PowerShell)

Open PowerShell in this project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If activation is blocked in the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Or run `.\setup.ps1`.

## 2. Install Ollama

Install from https://ollama.com/download, then run:

```powershell
ollama pull qwen2.5:3b
ollama serve
```

If your computer has limited memory, try `ollama pull qwen2.5:1.5b` and set `OLLAMA_MODEL=qwen2.5:1.5b` in `.env`.

Keep Ollama running while using MeetMind.

## 3. Google Drive setup (recommended first provider)

Google Meet recordings are generally stored in the meeting organizer's Google Drive. Paste a Drive recording file URL, not the original `meet.google.com/...` invitation.

1. Open https://console.cloud.google.com/
2. Create/select a project and enable **Google Drive API**.
3. Configure the OAuth consent screen for testing.
4. Create an OAuth Client ID of type **Desktop app**.
5. Download the OAuth client JSON.
6. Save it as `secrets/google_client_secret.json`.
7. Add your Google account as a test user if the consent screen is in testing mode.
8. Run:

```powershell
python scripts/google_auth.py
```

A browser opens. Sign in with the account that can access the recording and grant read-only Drive access. The script saves `secrets/google_token.json`.

Never commit these secret files. Google OAuth verification and scope rules may change; use least-privilege scopes and current Google Cloud instructions.

## 4. Zoom setup (optional)

Zoom cloud recording retrieval requires an account and API permissions that can access the recording.

1. Create a Zoom Server-to-Server OAuth app (or another suitable OAuth app).
2. Grant the current cloud-recording read scopes required by Zoom.
3. Set these values in `.env`:

```env
ZOOM_ACCOUNT_ID=your_zoom_account_id
ZOOM_CLIENT_ID=your_zoom_client_id
ZOOM_CLIENT_SECRET=your_zoom_client_secret
ZOOM_USER_ID=me
```

Alternatively, set `ZOOM_ACCESS_TOKEN`, but it may expire. MeetMind searches the authenticated user's recent cloud recordings for a matching share URL. The authenticated account must own or have access to the recording.

Zoom plan and recording settings determine whether a cloud recording exists. Local Zoom recordings are not automatically available through the cloud recording API.

## 5. Microsoft Teams setup (optional)

Teams recordings are commonly stored in OneDrive or SharePoint.

1. Register an app in Microsoft Entra ID.
2. Enable public client/device-code flow if using the included helper.
3. Add delegated Microsoft Graph permissions appropriate to your tenant, typically `Files.Read.All` and/or `Sites.Read.All`, plus `User.Read`. Admin consent may be required.
4. Set in `.env`:

```env
MS_CLIENT_ID=your_entra_application_client_id
MS_TENANT_ID=common
```

5. Run:

```powershell
python scripts/teams_auth.py
```

6. Complete device sign-in. The helper saves `secrets/teams_token.json`.

Tenant policies may block device-code login or require admin approval. The signed-in user must be able to open the file.

## 6. Run MeetMind

Terminal 1:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

Terminal 2:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run frontend/streamlit_app.py
```

Frontend: http://localhost:8501

## 7. First test

1. Start Ollama.
2. Configure Google Drive OAuth.
3. Use a completed Google Meet recording saved in Drive.
4. Copy its Google Drive file URL.
5. Paste it into MeetMind and click **Analyze meeting**.
6. Refresh the status until it becomes `completed`.
7. Review the summary, decisions, action items and transcript.
8. Ask questions in **Ask this meeting**.

The first run downloads Whisper and embedding model weights and can take time.

## API

- `GET /health`
- `POST /api/meetings` — submit a recording URL; processing starts in the background.
- `GET /api/meetings` — list meetings.
- `GET /api/meetings/{meeting_id}` — status and analysis.
- `GET /api/meetings/{meeting_id}/transcript` — transcript segments.
- `POST /api/meetings/{meeting_id}/ask` — ask a question grounded in transcript chunks.

Example request:

```json
{
  "recording_url": "https://drive.google.com/file/d/YOUR_FILE_ID/view",
  "title": "Project planning meeting"
}
```

## Current MVP limitations

- This is a local development MVP, not a production multi-tenant SaaS service.
- Google Drive supports Drive media files and Google Docs exported as text.
- Zoom searches the authenticated user's recent cloud recordings for a matching share URL. It does not bypass passwords or permissions.
- Teams resolves an authorized OneDrive/SharePoint sharing link and downloads the file.
- Speaker diarization is not enabled yet. Faster-Whisper provides timestamps; speaker labels are `Unknown`. Add a diarization model later; some models require gated access and a Hugging Face token.
- Processing is local and can take several minutes for long recordings.
- Data is stored locally under `storage/`. Delete sensitive data when no longer needed.
- Do not expose this development server publicly. Add authentication, encryption, retention controls, consent flows, rate limiting and secret management before production.
- Check participant consent, company policy, platform terms and applicable privacy laws before analyzing recordings.

## Troubleshooting

**Ollama connection refused:** Run `ollama serve`, then check `ollama list`.

**Google credentials missing:** Add `secrets/google_client_secret.json` and run `python scripts/google_auth.py`.

**Zoom recording not found:** Check the cloud recording share URL, account ownership, API scopes and lookup date range.

**Teams access denied:** Check Graph delegated permissions, admin consent, and whether the signed-in account can open the recording.

**Whisper is slow:** Set `WHISPER_MODEL=tiny` for faster CPU testing; `base` is a useful quality/speed compromise.

## License

MIT for this starter project. Third-party model and provider terms remain applicable.

## 🤝 Contributions Welcome

MeetMind is an ongoing open-source development initiative, and contributions from the developer community are welcome!

The project is still under development, and there are several features, improvements and integrations yet to be completed.

**Everyone is welcome to participate!**

You can contribute by:

- Implementing pending features and enhancements.
- Identifying and fixing bugs or errors.
- Improving existing code and application architecture.
- Suggesting new AI-powered features.
- Improving documentation and setup instructions.
- Adding integrations with Google Meet, Zoom and Microsoft Teams.
- Improving speaker diarization, transcription and RAG capabilities.

### How to Contribute

1. Fork this repository.
2. Create a new branch for your changes.
3. Implement your feature or bug fix.
4. Test your changes.
5. Submit a Pull Request with a clear description.

Suggestions, bug reports, improvements and constructive feedback are always welcome!

Let's build MeetMind together and make meeting intelligence more accessible using open-source AI technologies. 🚀

**This project is a work in progress. Contributions that help move the project towards its goals are appreciated.**
