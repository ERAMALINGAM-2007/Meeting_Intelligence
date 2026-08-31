from dotenv import load_dotenv

load_dotenv()

from services.meeting_pipeline import MeetingPipeline


AUDIO_FILE = "meeting-2_2_30_min.wav"


print("Starting Meeting Intelligence...")

pipeline = MeetingPipeline(
    whisper_model="base",
    whisper_device="cpu"
)

result = pipeline.process_audio(AUDIO_FILE)


print("\n\n")
print("=" * 70)
print("FINAL MEETING INTELLIGENCE RESULT")
print("=" * 70)

print("\nTRANSCRIPT")
print("-" * 70)

print(result["transcript"])


print("\n\nANALYSIS")
print("-" * 70)

print(result["analysis"].model_dump_json(indent=2))