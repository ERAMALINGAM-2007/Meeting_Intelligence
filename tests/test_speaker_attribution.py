import unittest

from services.speaker_attribution import (
    SpeakerAttributionService,
    explicit_identity_from_label,
)


class SpeakerAttributionTests(unittest.TestCase):
    def setUp(self):
        self.service = SpeakerAttributionService()

    def test_attributes_distinct_diarization_ids_by_timestamp_overlap(self):
        result = self.service.attribute(
            [
                {"start": 0.0, "end": 2.0, "text": "Good morning."},
                {"start": 2.0, "end": 4.0, "text": "Thank you."},
            ],
            [
                {"start": 0.0, "end": 2.0, "speaker": "SPEAKER_00"},
                {"start": 2.0, "end": 4.0, "speaker": "SPEAKER_01"},
            ],
        )

        self.assertEqual([segment["speaker"] for segment in result], ["SPEAKER_00", "SPEAKER_01"])
        self.assertEqual([segment["speaker_id"] for segment in result], ["SPEAKER_00", "SPEAKER_01"])

    def test_uses_only_explicit_self_declared_name_or_role(self):
        result = self.service.resolve_explicit_identities(
            [
                {"speaker": "SPEAKER_00", "text": "This is Priya Shah speaking."},
                {"speaker": "SPEAKER_01", "text": "I am the chair for today's meeting."},
                {"speaker": "SPEAKER_02", "text": "I am happy with the proposal."},
            ]
        )

        self.assertEqual(result[0]["speaker"], "Priya Shah")
        self.assertEqual(result[1]["speaker"], "Chair")
        self.assertEqual(result[2]["speaker"], "SPEAKER_02")
        self.assertEqual(result[2]["speaker_id"], "SPEAKER_02")

    def test_preserves_explicit_written_name_and_rejects_generic_id(self):
        self.assertEqual(
            explicit_identity_from_label("Mayor Patrick Terrien"),
            "Mayor Patrick Terrien",
        )
        self.assertIsNone(explicit_identity_from_label("SPEAKER_01"))


if __name__ == "__main__":
    unittest.main()
