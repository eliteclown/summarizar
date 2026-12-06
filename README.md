# Summarizar

AI video/meeting assistant. Give it a YouTube URL and it transcribes the audio,
then produces a title, summary, action items, key decisions, and open
questions. You can also chat with the transcript.

## Run locally

```bash
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Requires `ffmpeg` installed on the machine and a `.env` file with
`MISTRAL_API_KEY` (and `SARVAM_API_KEY` for Hinglish).
