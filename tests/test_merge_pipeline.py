import unittest

from backend.src.pipeline.asr import ASRSegment
from backend.src.pipeline.diarization import DiarizationSegment
from backend.src.pipeline.emotion import EmotionPrediction
from backend.src.pipeline.merge import merge_results


class MergePipelineTests(unittest.TestCase):
    def test_merge_results_attaches_speaker_and_emotion_in_order(self) -> None:
        asr_segments = [
            ASRSegment(start=0.0, end=1.5, text="hello", language="en", confidence=0.91),
            ASRSegment(start=2.0, end=4.0, text="world", language="en", confidence=0.88),
        ]
        diarization_segments = [
            DiarizationSegment(start=0.0, end=1.6, speaker_id="SPEAKER_01"),
            DiarizationSegment(start=1.8, end=4.5, speaker_id="SPEAKER_02"),
        ]
        emotions = [
            EmotionPrediction(emotion="neutral", confidence=0.7),
            EmotionPrediction(emotion="positive", confidence=0.8),
        ]

        merged = merge_results(asr_segments, diarization_segments, emotions)

        self.assertEqual(merged[0]["speaker_id"], "SPEAKER_01")
        self.assertEqual(merged[0]["emotion"], "neutral")
        self.assertEqual(merged[1]["speaker_id"], "SPEAKER_02")
        self.assertEqual(merged[1]["emotion"], "positive")
        self.assertEqual([item["segment_id"] for item in merged], ["seg-0001", "seg-0002"])

    def test_merge_results_sorts_by_start_time(self) -> None:
        asr_segments = [
            ASRSegment(start=5.0, end=6.0, text="later", language="en", confidence=0.8),
            ASRSegment(start=1.0, end=2.0, text="earlier", language="en", confidence=0.9),
        ]

        merged = merge_results(asr_segments, [], [])

        self.assertEqual([item["text"] for item in merged], ["earlier", "later"])

    def test_merge_results_prefers_speaker_with_largest_overlap(self) -> None:
        asr_segments = [
            ASRSegment(start=1.0, end=4.0, text="overlap speech", language="zh", confidence=0.87),
        ]
        diarization_segments = [
            DiarizationSegment(start=0.0, end=2.0, speaker_id="SPEAKER_01"),
            DiarizationSegment(start=2.0, end=4.5, speaker_id="SPEAKER_02"),
        ]

        merged = merge_results(asr_segments, diarization_segments, [])

        self.assertEqual(merged[0]["speaker_id"], "SPEAKER_02")


if __name__ == "__main__":
    unittest.main()
