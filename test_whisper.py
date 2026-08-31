from services.whisper_service import WhisperService


AUDIO_FILE = "test_meeting.wav"


print("Initializing Whisper...")

whisper_service = WhisperService(
    model_name="base",
    device="cpu"
)

print("\nTranscribing audio...\n")

transcript = whisper_service.transcribe(AUDIO_FILE)

print("=" * 70)
print("TRANSCRIPT")
print("=" * 70)

print(transcript)