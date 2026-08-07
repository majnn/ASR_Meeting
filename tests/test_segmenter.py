import unittest

from backend.src.pipeline.segmenter import FunASRVadRunner, VADSegment, build_batches, normalize_vad_segments


class SegmenterTests(unittest.TestCase):
    def test_normalize_vad_segments_returns_empty_for_no_speech(self) -> None:
        self.assertEqual(normalize_vad_segments([]), [])

    def test_normalize_vad_segments_sorts_and_converts_to_seconds(self) -> None:
        raw_segments = [
            {"start": 3000, "end": 4500},
            {"start": 1000, "end": 2500},
        ]

        segments = normalize_vad_segments(raw_segments)

        self.assertEqual(
            segments,
            [
                VADSegment(start=1.0, end=2.5),
                VADSegment(start=3.0, end=4.5),
            ],
        )

    def test_build_batches_groups_segments_under_duration_limit(self) -> None:
        segments = [
            VADSegment(start=0.0, end=10.0),
            VADSegment(start=12.0, end=20.0),
            VADSegment(start=25.0, end=40.0),
        ]

        batches = build_batches(segments, max_batch_seconds=20.0)

        self.assertEqual(len(batches), 2)
        self.assertEqual(batches[0], segments[:2])
        self.assertEqual(batches[1], [segments[2]])

    def test_build_batches_keeps_stable_timestamp_order(self) -> None:
        segments = [
            VADSegment(start=5.0, end=6.0),
            VADSegment(start=1.0, end=2.0),
            VADSegment(start=3.0, end=4.0),
        ]

        batches = build_batches(segments, max_batch_seconds=10.0)

        self.assertEqual(batches, [[
            VADSegment(start=1.0, end=2.0),
            VADSegment(start=3.0, end=4.0),
            VADSegment(start=5.0, end=6.0),
        ]])


class FunASRVadRunnerTests(unittest.TestCase):
    def test_runner_uses_factory_and_normalizes_vad_output(self) -> None:
        captured = {}

        class FakeModel:
            def generate(self, **kwargs):
                captured.update(kwargs)
                return [{"value": [[2000, 3500], [500, 1500]]}]

        def fake_factory(**kwargs):
            captured["factory_kwargs"] = kwargs
            return FakeModel()

        runner = FunASRVadRunner(model_name="fsmn-vad", ncpu=2, device="cuda:0", model_factory=fake_factory)

        result = runner.run("D:/audio/normalized.wav")

        self.assertEqual(captured["factory_kwargs"]["model"], "fsmn-vad")
        self.assertEqual(captured["factory_kwargs"]["device"], "cuda:0")
        self.assertEqual(captured["input"], "D:/audio/normalized.wav")
        self.assertEqual(
            result,
            [
                VADSegment(start=0.5, end=1.5),
                VADSegment(start=2.0, end=3.5),
            ],
        )


if __name__ == "__main__":
    unittest.main()
