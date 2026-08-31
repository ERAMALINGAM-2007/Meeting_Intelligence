import time
from typing import Optional, Dict, Any
import ollama


# Maximum characters of transcript sent to the LLM.
# ~6000 chars ≈ 1500 tokens — keeps gemma3:4b fast on CPU (< 3 min).
# Longer transcripts are truncated intelligently (head + tail preserved).
_MAX_TRANSCRIPT_CHARS = 6000


class LLMService:

    def __init__(self, model_name: str = "gemma3:4b"):
        self.model_name = model_name

    def generate(
        self,
        prompt: str,
        json_mode: bool = True,
        temperature: float = 0.1
    ) -> str:
        options = {
            "temperature": temperature,
            # Limit output tokens to prevent infinite generation on CPU
            "num_predict": 1024,
        }

        kwargs: Dict[str, Any] = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "options": options,
        }

        if json_mode:
            kwargs["format"] = "json"

        print(f"[LLM] Sending {len(prompt):,} char prompt to {self.model_name} (json_mode={json_mode})...")
        t0 = time.time()

        response = ollama.chat(**kwargs)

        elapsed = time.time() - t0
        content = response["message"]["content"]
        print(f"[LLM] Response received in {elapsed:.1f}s ({len(content):,} chars)")
        return content

    @staticmethod
    def truncate_transcript(transcript: str, max_chars: int = _MAX_TRANSCRIPT_CHARS) -> str:
        """
        Intelligently truncate long transcripts so the LLM stays fast on CPU.
        Preserves the beginning (context/participants/agenda) and end (action items/decisions).
        Middle is replaced with a separator note.
        """
        if len(transcript) <= max_chars:
            return transcript

        # Keep first 60% from head, last 40% from tail
        head_chars = int(max_chars * 0.6)
        tail_chars = max_chars - head_chars

        head = transcript[:head_chars]
        tail = transcript[-tail_chars:]

        # Trim to last/first complete line boundary
        head = head.rsplit("\n", 1)[0] if "\n" in head else head
        tail = tail.split("\n", 1)[-1] if "\n" in tail else tail

        separator = (
            f"\n\n... [TRANSCRIPT TRUNCATED - {len(transcript):,} chars total, "
            f"showing first {head_chars} + last {tail_chars} chars] ...\n\n"
        )

        truncated = head + separator + tail
        print(f"[LLM] Transcript truncated: {len(transcript):,} -> {len(truncated):,} chars")
        return truncated