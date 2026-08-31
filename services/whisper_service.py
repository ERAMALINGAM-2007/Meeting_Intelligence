import whisper


class WhisperService:

    def __init__(
        self,
        model_name: str = "base",
        device: str = "cpu"
    ):
        print(f"Loading Whisper model: {model_name}")

        self.model = whisper.load_model(
            model_name,
            device=device
        )

        print("Whisper model loaded.")

    def transcribe(self, audio_path: str):

        result = self.model.transcribe(
            audio_path,
            verbose=False
        )

        return result["text"].strip()

    def transcribe_with_segments(self, audio_path: str):

        result = self.model.transcribe(
            audio_path,
            verbose=False
        )

        segments = []

        for segment in result.get("segments", []):

            segments.append({
                "start": float(segment["start"]),
                "end": float(segment["end"]),
                "text": segment["text"].strip()
            })

        return segments