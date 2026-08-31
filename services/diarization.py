import os
import torch
import torchaudio
from pyannote.audio import Pipeline

try:
    import soundfile as sf
except ImportError:  # Keep existing installations usable until dependencies are refreshed.
    sf = None


class SpeakerDiarizationService:

    def __init__(self):
        token = os.getenv("HF_TOKEN")

        if not token:
            raise ValueError("HF_TOKEN environment variable is not set.")

        # pyannote.audio 4.x uses `token=` parameter
        # Try speaker-diarization-3.1 first, fall back to community-1
        try:
            self.pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                token=token
            )
            self._model_name = "pyannote/speaker-diarization-3.1"
        except Exception as e1:
            print(f"[Diarization] Could not load 3.1 ({e1}). Trying community-1...")
            try:
                self.pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-community-1",
                    token=token
                )
                self._model_name = "pyannote/speaker-diarization-community-1"
            except Exception as e2:
                raise RuntimeError(
                    f"Failed to load any diarization model. "
                    f"3.1 error: {e1} | community-1 error: {e2}. "
                    f"Ensure HF_TOKEN is valid and you have accepted the model license."
                )

        # CPU only (no CUDA on this machine)
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.pipeline.to(self._device)
        print(f"[Diarization] Loaded '{self._model_name}' on {self._device}.")

    def _load_waveform(self, audio_path: str):
        """
        Load audio as a torch tensor without relying on Torchaudio's removed
        global backend API. ``soundfile`` handles the MP3 and WAV recordings
        accepted by the app on Windows; Torchaudio remains a fallback for
        formats supported by the installed build.

        PyAnnote accepts: {"waveform": Tensor[C, T], "sample_rate": int}
        """
        soundfile_error = None
        if sf is not None:
            try:
                samples, sample_rate = sf.read(audio_path, dtype="float32", always_2d=True)
                # soundfile uses [time, channels]; PyAnnote expects [channels, time].
                waveform = torch.from_numpy(samples.T)
            except Exception as error:
                soundfile_error = error

        if sf is None or soundfile_error is not None:
            try:
                waveform, sample_rate = torchaudio.load(audio_path)
            except Exception as torchaudio_error:
                raise RuntimeError(
                    f"Could not decode '{audio_path}' for speaker diarization. "
                    f"soundfile error: {soundfile_error or 'soundfile is not installed'}; "
                    f"torchaudio error: {torchaudio_error}"
                ) from torchaudio_error

        # Ensure mono (average channels if stereo)
        if waveform.shape[0] > 1:
            waveform = waveform.mean(dim=0, keepdim=True)

        # Move to device
        waveform = waveform.to(self._device)

        print(f"[Diarization] Loaded audio: {waveform.shape}, sample_rate={sample_rate}Hz")
        return waveform, sample_rate

    def diarize(self, audio_path: str):
        """
        Run speaker diarization on the given audio file.

        Passes audio as a pre-loaded waveform dict to bypass torchcodec/FFmpeg
        issues on Windows. PyAnnote accepts {"waveform": tensor, "sample_rate": int}.

        Returns:
            List of {"start": float, "end": float, "speaker": str}
        """
        print(f"[Diarization] Processing: {audio_path}")

        waveform, sample_rate = self._load_waveform(audio_path)

        # Pass pre-loaded waveform — skips torchcodec entirely
        audio_input = {
            "waveform": waveform,
            "sample_rate": sample_rate
        }

        # pyannote.audio 3.x returns an Annotation directly, while 4.x returns
        # a DiarizeOutput containing the Annotation in ``speaker_diarization``.
        # Treating the latter as an Annotation raises AttributeError, which used
        # to trigger the pipeline's one-speaker fallback for every recording.
        diarization_result = self.pipeline(audio_input)
        diarization = getattr(diarization_result, "speaker_diarization", diarization_result)

        if not hasattr(diarization, "itertracks"):
            raise TypeError(
                "PyAnnote returned an unsupported diarization result "
                f"({type(diarization_result).__name__})."
            )

        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({
                "start": round(turn.start, 3),
                "end": round(turn.end, 3),
                "speaker": speaker  # e.g. "SPEAKER_00", "SPEAKER_01", ...
            })

        distinct = sorted(set(s["speaker"] for s in segments))
        print(f"[Diarization] Detected {len(distinct)} distinct speaker(s): {distinct}")
        print(f"[Diarization] Total segments: {len(segments)}")

        return segments
