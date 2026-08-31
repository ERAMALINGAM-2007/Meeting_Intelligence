import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional


_SPEAKER_ID_RE = re.compile(r"^SPEAKER_\d+$", re.IGNORECASE)
_ROLE_RE = re.compile(
    r"^(?:the\s+)?(?:mayor|deputy mayor|chair(?:person)?|vice[- ]chair|"
    r"councillor|councilor|commissioner|moderator|facilitator|secretary|"
    r"manager|director|president|vice president)\b",
    re.IGNORECASE,
)
_SELF_INTRO_RE = re.compile(
    r"\b(?:i\s*(?:am|'m)|this\s+is|my\s+name\s+is|"
    r"you(?:'re|\s+are) speaking with)\s+(?P<identity>[^,.!?:;]{2,80})",
    re.IGNORECASE,
)


def _clean_identity(value: str) -> Optional[str]:
    """Return an explicit name or role, rejecting generic transcript labels."""
    candidate = re.sub(r"\s+", " ", value.strip(" \t-—,:;.!"))
    candidate = re.sub(r"\s+(?:speaking|here)$", "", candidate, flags=re.IGNORECASE)
    if not candidate or _SPEAKER_ID_RE.fullmatch(candidate):
        return None

    # A role is an explicit identity even when no personal name was stated.
    role_match = _ROLE_RE.match(candidate)
    if role_match:
        role = re.sub(r"^the\s+", "", role_match.group(0), flags=re.IGNORECASE).title()
        remainder = candidate[role_match.end():].strip()
        name_words = remainder.split()
        if 1 <= len(name_words) <= 3 and all(
            re.fullmatch(r"[A-Z][A-Za-z'’-]*", word) for word in name_words
        ):
            return f"{role} {remainder}"
        return role

    # Names must be capitalized words. This avoids turning statements such as
    # "I am happy" into a fabricated speaker named "Happy".
    name_words = candidate.split()
    if 1 <= len(name_words) <= 4 and all(
        re.fullmatch(r"[A-Z][A-Za-z'’-]*", word) for word in name_words
    ):
        return candidate
    return None


def explicit_identity_from_text(text: str) -> Optional[str]:
    """Extract only a self-declared name or role from a spoken segment."""
    match = _SELF_INTRO_RE.search(text or "")
    return _clean_identity(match.group("identity")) if match else None


def explicit_identity_from_label(label: str) -> Optional[str]:
    """Accept a written transcript prefix such as ``Mayor Jane Doe:``."""
    return _clean_identity(label)


class SpeakerAttributionService:

    def attribute(
        self,
        transcript_segments,
        speaker_segments
    ):
        results = []

        for transcript_segment in transcript_segments:

            start = transcript_segment["start"]
            end = transcript_segment["end"]

            best_speaker = "UNKNOWN"
            best_overlap = 0.0

            for speaker_segment in speaker_segments:

                speaker_start = speaker_segment["start"]
                speaker_end = speaker_segment["end"]

                overlap_start = max(
                    start,
                    speaker_start
                )

                overlap_end = min(
                    end,
                    speaker_end
                )

                overlap = max(
                    0.0,
                    overlap_end - overlap_start
                )

                if overlap > best_overlap:
                    best_overlap = overlap
                    best_speaker = speaker_segment["speaker"]

            results.append({
                "start": start,
                "end": end,
                "speaker": best_speaker,
                "speaker_id": best_speaker,
                "text": transcript_segment["text"].strip(),
                "speaker_confidence": round(
                    best_overlap / max(end - start, 0.001),
                    2
                )
            })

        return results

    @staticmethod
    def resolve_explicit_identities(
        speaker_transcript: Iterable[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Replace diarization IDs only with names or roles explicitly stated.

        The diarizer's ``SPEAKER_XX`` value remains the trustworthy fallback:
        it is stable for the recording and does not pretend an unknown voice is
        a particular participant. LLM participant extraction is deliberately
        not used here because it can infer or hallucinate an identity.
        """
        segments = [dict(segment) for segment in speaker_transcript]
        candidates: Dict[str, List[str]] = {}

        for segment in segments:
            speaker_id = str(segment.get("speaker_id") or segment.get("speaker") or "UNKNOWN")
            segment["speaker_id"] = speaker_id
            identity = explicit_identity_from_text(str(segment.get("text", "")))
            if identity:
                candidates.setdefault(speaker_id, []).append(identity)

        resolved_names: Dict[str, str] = {}
        for speaker_id, identities in candidates.items():
            # Use the most frequently self-declared identity; ties keep the
            # earliest declaration, which makes the result deterministic.
            counts = Counter(identities)
            resolved_names[speaker_id] = max(
                counts,
                key=lambda identity: (counts[identity], -identities.index(identity)),
            )

        for segment in segments:
            speaker_id = segment["speaker_id"]
            segment["speaker"] = resolved_names.get(speaker_id, speaker_id)

        return segments
