import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
EXPORTS_DIR = DATA_DIR / "exports"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"

# Ensure directories exist
for directory in [DATA_DIR, UPLOADS_DIR, EXPORTS_DIR, TRANSCRIPTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Database
DB_PATH = str(BASE_DIR / "meeting_intelligence.db")

# Whisper settings
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")

# LLM settings (Local Ollama)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")

# Hugging Face token for PyAnnote diarization
HF_TOKEN = os.getenv("HF_TOKEN", "")
