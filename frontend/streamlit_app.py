import os
from datetime import timedelta
import requests
import streamlit as st

API_BASE = os.getenv("MEETMIND_API_URL", "http://127.0.0.1:8000")


def api_get(path):
    response = requests.get(f"{API_BASE}{path}", timeout=30)
    response.raise_for_status()
    return response.json()


def fmt_duration(seconds):
    return str(timedelta(seconds=int(seconds))) if seconds else "Not available"


st.set_page_config(page_title="MeetMind", page_icon="🧠", layout="wide")
st.title("🧠 MeetMind")
st.caption("AI meeting intelligence · Analyze completed Google Meet, Zoom and Teams recordings")

with st.sidebar:
    st.header("Add a meeting")
    st.write("Paste a completed recording link. The connected account must have permission to access it.")
    with st.form("meeting_form", clear_on_submit=True):
        title = st.text_input("Meeting title", placeholder="Weekly project sync")
        recording_url = st.text_input("Recording link", placeholder="https://drive.google.com/file/d/...")
        submitted = st.form_submit_button("Analyze meeting", use_container_width=True)
    if submitted:
        if not recording_url.strip():
            st.error("Paste a recording link first.")
        else:
            try:
                response = requests.post(
                    f"{API_BASE}/api/meetings",
                    json={"recording_url": recording_url.strip(), "title": title or "Untitled meeting"},
                    timeout=30,
                )
                if response.ok:
                    item = response.json()["meeting"]
                    st.session_state["selected_meeting"] = item["id"]
                    st.success("Meeting submitted. Processing has started.")
                    st.rerun()
                else:
                    st.error(response.json().get("detail", response.text))
            except requests.RequestException as exc:
                st.error(f"Cannot reach MeetMind API: {exc}")
    st.divider()
    st.caption("Local-first processing. Recordings and transcripts remain in your local storage folder.")

try:
    meetings = api_get("/api/meetings")
except Exception as exc:
    st.error(f"Cannot connect to backend at {API_BASE}. Start FastAPI first. Details: {exc}")
    st.stop()

if not meetings:
    st.info("No meetings yet. Paste a completed recording link in the left panel.")
    st.markdown(
        "**Supported links**\n"
        "- Google Drive recording file link (Google Meet recordings are saved to Drive)\n"
        "- Zoom cloud recording share link\n"
        "- Microsoft Teams OneDrive or SharePoint recording link\n\n"
        "A live meeting invitation URL is not a recording URL."
    )
    st.stop()

options = {
    f"{item['title']} · {item['provider']} · {item['status']} · {item['id'][:8]}": item["id"]
    for item in meetings
}
labels = list(options.keys())
selected = st.session_state.get("selected_meeting")
index = next((i for i, label in enumerate(labels) if options[label] == selected), 0)
selected_label = st.selectbox("Select a meeting", labels, index=index)
meeting_id = options[selected_label]
st.session_state["selected_meeting"] = meeting_id

refresh_col, status_col = st.columns([1, 4])
with refresh_col:
    if st.button("↻ Refresh status"):
        st.rerun()
meeting = api_get(f"/api/meetings/{meeting_id}")
with status_col:
    st.write(f"**Status:** `{meeting['status']}` · **Provider:** `{meeting['provider']}`")
    if meeting.get("duration_seconds"):
        st.write(f"**Duration:** {fmt_duration(meeting['duration_seconds'])}")

if meeting["status"] in {"queued", "processing"}:
    st.info("MeetMind is retrieving and analyzing the recording. Click Refresh status after a little while.")
    st.stop()
if meeting["status"] == "failed":
    st.error(f"Processing failed: {meeting.get('error') or 'Unknown error'}")
    st.info("Check provider credentials, recording permissions, Ollama and the backend terminal.")
    st.stop()

overview, ask_tab, transcript_tab = st.tabs(["Overview", "Ask this meeting", "Transcript"])
with overview:
    st.markdown("### Meeting summary")
    st.markdown(meeting.get("summary") or "No summary was generated.")
    left, right = st.columns(2)
    with left:
        st.markdown("### Key topics")
        for topic in meeting.get("key_topics") or []:
            st.markdown(f"- {topic}")
        st.markdown("### Decisions")
        decisions = meeting.get("decisions") or []
        if decisions:
            for decision in decisions:
                st.markdown(f"- {decision}")
        else:
            st.caption("No explicit decisions extracted.")
    with right:
        st.markdown("### Action items")
        actions = meeting.get("action_items") or []
        if actions:
            for i, item in enumerate(actions, 1):
                if isinstance(item, dict):
                    st.markdown(
                        f"**{i}. {item.get('task', 'Task')}**  \n"
                        f"Owner: {item.get('owner', 'Not specified')} · "
                        f"Deadline: {item.get('deadline', 'Not specified')} · "
                        f"Status: {item.get('status', 'Not specified')}"
                    )
                else:
                    st.markdown(f"- {item}")
        else:
            st.caption("No action items extracted.")

with ask_tab:
    st.markdown("### Ask questions about this meeting")
    question = st.text_input("Your question", placeholder="What did the team decide about the launch date?")
    if st.button("Ask MeetMind", type="primary"):
        if not question.strip():
            st.warning("Enter a question.")
        else:
            with st.spinner("Searching transcript and preparing an answer..."):
                try:
                    response = requests.post(
                        f"{API_BASE}/api/meetings/{meeting_id}/ask",
                        json={"question": question}, timeout=240,
                    )
                    response.raise_for_status()
                    result = response.json()
                    st.markdown("#### Answer")
                    st.write(result["answer"])
                    st.markdown("#### Transcript sources")
                    for source in result.get("sources", []):
                        start, end = int(source["start"]), int(source["end"])
                        with st.expander(f"{start//60:02d}:{start%60:02d} – {end//60:02d}:{end%60:02d}"):
                            st.write(source["text"])
                except Exception as exc:
                    st.error(f"Question failed: {exc}")

with transcript_tab:
    st.markdown("### Full transcript")
    try:
        data = api_get(f"/api/meetings/{meeting_id}/transcript")
        st.text_area("Transcript", data.get("transcript", ""), height=500)
        st.download_button(
            "Download transcript", data=data.get("transcript", ""),
            file_name=f"meetmind_{meeting_id[:8]}_transcript.txt", mime="text/plain",
        )
    except Exception as exc:
        st.error(f"Could not load transcript: {exc}")
