# 🎯 Meeting Intelligence & Project Action Tracker

> An intelligent, 100% locally hosted meeting intelligence system that converts audio recordings or raw transcripts into structured meeting minutes, key points, decisions, and action items with owners, deadlines, and real-time follow-up tracking.

---

## 🌟 Key Features

1. **Dual-Input Meeting Studio**:
   - **Audio Upload**: Supports `.wav`, `.mp3`, `.m4a`, `.mp4` audio recordings with embedded audio player.
   - **Direct Transcript Input**: Instantly paste pre-existing transcripts for fast AI intelligence extraction without waiting for audio transcription.
2. **Local Speech-to-Text & Speaker Diarization**:
   - **OpenAI Whisper (Local)**: High-accuracy timestamped speech transcription.
   - **PyAnnote Audio (Local)**: Neural speaker diarization identifying distinct speaker segments.
   - **Speaker Attribution**: Time-overlap mapping aligning transcript segments with individual speakers (`SPEAKER_00`, `SPEAKER_01`).
3. **Strict Anti-Hallucination Extraction**:
   - Powered by local LLM (`gemma3:4b` via Ollama).
   - Extracts: Meeting Title, Date, Executive Summary, Human Participants, Key Points, Formal Decisions (with context), and Action Items (with Owner, Deadline, Priority, Status, Confidence score, and exact Supporting Evidence quote).
4. **Interactive Speaker Identification & Renaming**:
   - Rename speaker IDs (e.g. `SPEAKER_00` $\to$ `Mayor Patrick Terrien`) directly from the UI to update the transcript and action owners in real time.
5. **Project Action Tracker & Management Board**:
   - Filter action items by **Status** (Pending, In Progress, Completed), **Owner**, **Priority**, or **Meeting**.
   - In-place status switcher with instant SQLite database persistence.
   - Smart Overdue detection and deadline status indicators.
   - Manual Action Item creation and CSV export.
6. **Meeting Archive & History**:
   - Searchable repository of all processed meetings stored in local SQLite database (`meeting_intelligence.db`).
   - Detailed expander views with full transcripts, key points, and decisions.
7. **Interactive Visual Analytics**:
   - Plotly-powered charts for action item status distribution, owner workload, priority matrices, and deadline health.
8. **Local AI Meeting Q&A Assistant (RAG)**:
   - Conversational assistant to query information across recorded meetings or the active meeting using local Ollama.
9. **Multi-Format Minutes Export**:
   - 📄 **Executive PDF Report** (Styled with ReportLab)
   - 📝 **Markdown Minutes** (for Notion, Jira, Slack, GitHub)
   - 💾 **Structured JSON Payload**
   - 📊 **Action Items CSV**
10. **Zero Paid APIs**:
    - Runs 100% on local CPU/GPU with no recurring inference costs.

---

## 🏗️ Architecture

```
                    ┌────────────────────────┐
                    │  Audio File / Text     │
                    │ (.wav, .mp3, raw text) │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │     Whisper STT        │
                    │ Speech → Timestamped   │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │    PyAnnote Audio      │
                    │  Speaker Diarization   │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │  Speaker Attribution   │
                    │ SPEAKER_00 / 01 ...    │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │   Local LLM (Ollama)   │
                    │      gemma3:4b         │
                    │                        │
                    │ • Executive Summary    │
                    │ • Participants         │
                    │ • Key Discussion       │
                    │ • Formal Decisions     │
                    │ • Action Items & Owner │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │  Pydantic & SQLite     │
                    │ meeting_intelligence.db│
                    └───────────┬────────────┘
                                │
                                ▼
       ┌──────────────────────────────────────────────────┐
       │             Streamlit Web Dashboard              │
       │                                                  │
       │ • Studio (Audio / Transcript Processing)         │
       │ • Action Tracker (Kanban / Filter Board)         │
       │ • Archive (Historical Meetings)                  │
       │ • Analytics (Plotly Charts)                      │
       │ • AI Meeting Q&A Assistant                       │
       │ • PDF / Markdown / JSON / CSV Exports            │
       └──────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.12+
- [Ollama](https://ollama.com/) installed and running locally
- Hugging Face Token (for PyAnnote speaker diarization)

### 2. Pull Local LLM Model
```bash
ollama pull gemma3:4b
```

### 3. Setup Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate  # On Windows
source .venv/bin/activate  # On Linux/macOS
pip install -r requirements.txt
```

### 4. Configure Environment
Create or edit `.env` in the root directory:
```env
HF_TOKEN=your_huggingface_token_here
WHISPER_MODEL=base
WHISPER_DEVICE=cpu
OLLAMA_MODEL=gemma3:4b
```

### 5. Run the Streamlit Application
```bash
streamlit run app.py
```

---

## 🧪 Testing

Run test scripts to verify individual components:
- **Test Ollama connectivity:**
  ```bash
  python test_ollama.py
  ```
- **Test Structured Extraction:**
  ```bash
  python test_extraction.py
  ```
- **Test End-to-End Pipeline on Sample Audio:**
  ```bash
  python test_pipeline.py
  ```
