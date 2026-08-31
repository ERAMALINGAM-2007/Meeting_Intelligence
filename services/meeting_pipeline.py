import os
import traceback
from typing import Optional, Dict, Any, List, Callable

from services.whisper_service import WhisperService
from services.extraction import MeetingExtractionService
from services.diarization import SpeakerDiarizationService
from services.speaker_attribution import SpeakerAttributionService
from config import WHISPER_MODEL, WHISPER_DEVICE, OLLAMA_MODEL


class MeetingPipeline:

    def __init__(
        self,
        whisper_model: str = WHISPER_MODEL,
        whisper_device: str = WHISPER_DEVICE,
        ollama_model: str = OLLAMA_MODEL
    ):
        print(f"Initializing Meeting Intelligence Pipeline (Whisper: {whisper_model}, Device: {whisper_device})...")

        self.whisper = WhisperService(
            model_name=whisper_model,
            device=whisper_device
        )

        self.diarization = SpeakerDiarizationService()
        self.extractor = MeetingExtractionService(model_name=ollama_model)
        self.speaker_attribution = SpeakerAttributionService()

        print("Pipeline initialized successfully.")

    def process_audio(
        self,
        audio_path: str,
        progress_callback: Optional[Callable[[str, int, int], None]] = None
    ) -> Dict[str, Any]:
        """
        End-to-end audio processing pipeline:
        Audio -> Whisper Transcription -> PyAnnote Diarization -> Speaker Attribution -> Structured LLM Extraction
        """
        # ==============================================================
        # STEP 1: TRANSCRIPTION
        # ==============================================================
        if progress_callback:
            progress_callback("Transcribing audio with Whisper...", 1, 4)

        print("\n" + "=" * 70)
        print("STEP 1: TRANSCRIPTION")
        print("=" * 70)

        transcript_segments = self.whisper.transcribe_with_segments(audio_path)
        transcript = " ".join(segment["text"] for segment in transcript_segments)

        # Calculate approximate duration from last segment
        duration = transcript_segments[-1]["end"] if transcript_segments else 0.0

        # ==============================================================
        # STEP 2: SPEAKER DIARIZATION
        # ==============================================================
        if progress_callback:
            progress_callback("Diarizing speakers with PyAnnote...", 2, 4)

        print("\n" + "=" * 70)
        print("STEP 2: SPEAKER DIARIZATION")
        print("=" * 70)

        try:
            speaker_segments = self.diarization.diarize(audio_path)
            if not speaker_segments:
                raise ValueError("Diarization returned 0 segments.")
        except Exception as diarize_err:
            print(f"[Pipeline] ERROR: Diarization failed - {diarize_err}")
            traceback.print_exc()
            # A fabricated one-speaker track produces misleading minutes and
            # cannot meet the application's speaker-identification guarantee.
            raise RuntimeError(
                "Speaker diarization could not run, so this meeting was not "
                "processed with incorrect SPEAKER_00 labels. Fix the audio "
                "decoder or PyAnnote configuration and upload it again."
            ) from diarize_err

        # ==============================================================
        # STEP 3: SPEAKER-ATTRIBUTED TRANSCRIPT
        # ==============================================================
        if progress_callback:
            progress_callback("Aligning timestamps & attributing speakers...", 3, 4)

        print("\n" + "=" * 70)
        print("STEP 3: SPEAKER-ATTRIBUTED TRANSCRIPT")
        print("=" * 70)

        speaker_transcript = self.speaker_attribution.attribute(
            transcript_segments,
            speaker_segments
        )

        speaker_transcript = self.speaker_attribution.resolve_explicit_identities(
            speaker_transcript
        )

        for item in speaker_transcript:
            print(
                f"[{item['start']:.2f}s - {item['end']:.2f}s] "
                f"{item['speaker']}: {item['text']}"
            )

        # ==============================================================
        # STEP 4: MEETING ANALYSIS (SPEAKER-AWARE)
        # ==============================================================
        if progress_callback:
            progress_callback("Extracting structured intelligence with Local LLM...", 4, 4)

        print("\n" + "=" * 70)
        print("STEP 4: MEETING ANALYSIS")
        print("=" * 70)

        speaker_text = "\n".join(
            f"{item['speaker']}: {item['text']}"
            for item in speaker_transcript
        )

        print(f"[Pipeline] Sending {len(speaker_transcript)} turns to LLM for analysis...")
        analysis = self.extractor.analyze(speaker_text)

        # Log distinct speakers found
        distinct = list(set(s["speaker"] for s in speaker_transcript))
        print(f"[Pipeline] Distinct speakers in final transcript: {distinct}")

        return {
            "transcript": transcript,
            "transcript_segments": transcript_segments,
            "speaker_segments": speaker_segments,
            "speaker_transcript": speaker_transcript,
            "analysis": analysis,
            "duration": duration,
            "audio_path": audio_path
        }

    def process_transcript(
        self,
        transcript_text: str,
        progress_callback: Optional[Callable[[str, int, int], None]] = None
    ) -> Dict[str, Any]:
        """
        Direct text transcript processing pipeline (Dual-Input Mode).
        Bypasses audio transcription when raw text is already available.
        """
        if progress_callback:
            progress_callback("Extracting structured intelligence from transcript...", 1, 1)

        analysis = self.extractor.analyze(transcript_text)

        # Build basic synthetic speaker segments if lines start with 'Name:' or 'SPEAKER_XX:'
        lines = [line.strip() for line in transcript_text.splitlines() if line.strip()]
        speaker_transcript = []

        for idx, line in enumerate(lines):
            if ":" in line:
                parts = line.split(":", 1)
                raw_label = parts[0].strip()
                spk = self._explicit_label_or_speaker_id(raw_label)
                txt = parts[1].strip()
            else:
                spk = "SPEAKER_00"
                txt = line

            speaker_transcript.append({
                "start": float(idx * 5),
                "end": float((idx + 1) * 5),
                "speaker": spk,
                "speaker_id": spk,
                "text": txt,
                "speaker_confidence": 1.0
            })

        return {
            "transcript": transcript_text,
            "transcript_segments": [],
            "speaker_segments": [],
            "speaker_transcript": speaker_transcript,
            "analysis": analysis,
            "duration": float(len(lines) * 5),
            "audio_path": None
        }

    @staticmethod
    def _explicit_label_or_speaker_id(label: str) -> str:
        """Use text-transcript labels only when they are explicit identities."""
        from services.speaker_attribution import explicit_identity_from_label

        return explicit_identity_from_label(label) or label or "SPEAKER_00"
