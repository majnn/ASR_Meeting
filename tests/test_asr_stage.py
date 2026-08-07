import unittest

from backend.src.pipeline.asr import ASRSegment, FunASRTranscriptionStage
from backend.src.pipeline.asr import FunASRModelRunner
from backend.src.pipeline.segmenter import VADSegment


class FunASRTranscriptionStageTests(unittest.TestCase):
    def test_stage_initialization_keeps_cpu_thread_configuration(self) -> None:
        stage = FunASRTranscriptionStage(model_name="funasr-nano", ncpu=4)

        self.assertEqual(stage.model_name, "funasr-nano")
        self.assertEqual(stage.ncpu, 4)

    def test_transcribe_batch_maps_segments_with_timestamps(self) -> None:
        responses = [
            {"text": "hello", "language": "en", "confidence": 0.95},
            {"text": "world", "language": "en", "confidence": 0.9},
        ]

        def fake_runner(batch, *, model_name, ncpu):
            self.assertEqual(model_name, "funasr-nano")
            self.assertEqual(ncpu, 2)
            self.assertEqual(batch, [
                VADSegment(start=0.0, end=1.5),
                VADSegment(start=2.0, end=4.0),
            ])
            return responses

        stage = FunASRTranscriptionStage(model_name="funasr-nano", ncpu=2, runner=fake_runner)

        result = stage.transcribe_batch([
            VADSegment(start=0.0, end=1.5),
            VADSegment(start=2.0, end=4.0),
        ])

        self.assertEqual(
            result,
            [
                ASRSegment(start=0.0, end=1.5, text="hello", language="en", confidence=0.95),
                ASRSegment(start=2.0, end=4.0, text="world", language="en", confidence=0.9),
            ],
        )

    def test_transcribe_batch_returns_empty_for_empty_input(self) -> None:
        stage = FunASRTranscriptionStage(model_name="funasr-nano", ncpu=2)

        self.assertEqual(stage.transcribe_batch([]), [])


class FunASRModelRunnerTests(unittest.TestCase):
    def test_runner_passes_configured_device_to_factory(self) -> None:
        captured = {}

        class FakeModel:
            def generate(self, **kwargs):
                return [{"text": "hello", "language": "en", "confidence": 0.9}]

        def fake_factory(**kwargs):
            captured.update(kwargs)
            return FakeModel()

        runner = FunASRModelRunner(
            model_name="funasr-nano",
            ncpu=2,
            device="cuda:0",
            model_factory=fake_factory,
        )

        result = runner.run_many(["segment.wav"])

        self.assertEqual(captured["device"], "cuda:0")
        self.assertEqual(result, [{"text": "hello", "language": "en", "confidence": 0.9}])


if __name__ == "__main__":
    unittest.main()
