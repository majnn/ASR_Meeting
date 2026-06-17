import shutil
import unittest
import wave
from array import array
from pathlib import Path
from uuid import uuid4

from backend.src.pipeline.asr import ASRSegment, FunASRModelRunner, FunASRTranscriptionStage
from backend.src.pipeline.segmenter import VADSegment


class FunASRModelRunnerTests(unittest.TestCase):
    def test_runner_uses_factory_and_maps_generate_output(self) -> None:
        captured = {}

        class FakeModel:
            def generate(self, **kwargs):
                captured.update(kwargs)
                return [{"text": "hello world", "lang": "en", "confidence": 0.93}]

        def fake_factory(**kwargs):
            captured["factory_kwargs"] = kwargs
            return FakeModel()

        runner = FunASRModelRunner(model_name="funasr-real", ncpu=4, model_factory=fake_factory)

        result = runner.run("D:/audio/normalized.wav")

        self.assertEqual(captured["factory_kwargs"]["model"], "funasr-real")
        self.assertEqual(captured["factory_kwargs"]["device"], "cpu")
        self.assertEqual(captured["factory_kwargs"]["ncpu"], 4)
        self.assertEqual(captured["factory_kwargs"]["disable_update"], True)
        self.assertEqual(captured["input"], ["D:/audio/normalized.wav"])
        self.assertEqual(captured["batch_size"], 1)
        self.assertEqual(result, [{"text": "hello world", "language": "en", "confidence": 0.93}])

    def test_runner_passes_remote_code_settings(self) -> None:
        captured = {}

        class FakeModel:
            def generate(self, **kwargs):
                return [{"text": "nano", "language": "zh", "confidence": 0.88}]

        def fake_factory(**kwargs):
            captured.update(kwargs)
            return FakeModel()

        runner = FunASRModelRunner(
            model_name="FunAudioLLM/Fun-ASR-Nano-2512",
            ncpu=4,
            model_factory=fake_factory,
            trust_remote_code=True,
            remote_code_path="D:/088 Coding/ASR_Meeting/.tmp/fun-asr-upstream/model.py",
        )

        result = runner.run("D:/audio/normalized.wav")

        self.assertTrue(captured["trust_remote_code"])
        self.assertEqual(captured["remote_code"], "D:/088 Coding/ASR_Meeting/.tmp/fun-asr-upstream/model.py")
        self.assertEqual(result, [{"text": "nano", "language": "zh", "confidence": 0.88}])

    def test_run_many_falls_back_to_sequential_when_batch_decode_is_not_implemented(self) -> None:
        captured = {"calls": []}

        class FakeModel:
            def generate(self, **kwargs):
                captured["calls"].append(kwargs["input"])
                if isinstance(kwargs["input"], list) and len(kwargs["input"]) > 1:
                    raise NotImplementedError("batch decoding is not implemented")
                source = kwargs["input"][0] if isinstance(kwargs["input"], list) else kwargs["input"]
                return [{"text": f"text:{Path(source).stem}", "language": "zh", "confidence": 0.77}]

        def fake_factory(**kwargs):
            return FakeModel()

        runner = FunASRModelRunner(model_name="funasr-real", ncpu=4, model_factory=fake_factory)

        result = runner.run_many(["a.wav", "b.wav"])

        self.assertEqual(
            captured["calls"],
            [["a.wav", "b.wav"], ["a.wav"], ["b.wav"]],
        )
        self.assertEqual(
            result,
            [
                {"text": "text:a", "language": "zh", "confidence": 0.77},
                {"text": "text:b", "language": "zh", "confidence": 0.77},
            ],
        )

    def test_runner_raises_clear_error_when_funasr_missing(self) -> None:
        runner = FunASRModelRunner(model_name="funasr-real", ncpu=2, model_factory=None)

        original_loader = runner._load_default_factory
        runner._load_default_factory = lambda: (_ for _ in ()).throw(ModuleNotFoundError("funasr"))

        with self.assertRaisesRegex(RuntimeError, "FunASR is not installed"):
            runner.run("D:/audio/normalized.wav")

        runner._load_default_factory = original_loader

    def test_run_many_uses_single_generate_call_for_multiple_files(self) -> None:
        captured = {}

        class FakeModel:
            def generate(self, **kwargs):
                captured.update(kwargs)
                return [
                    {"text": "first", "lang": "zh", "confidence": 0.91},
                    {"text": "second", "lang": "zh", "confidence": 0.89},
                ]

        def fake_factory(**kwargs):
            captured["factory_kwargs"] = kwargs
            return FakeModel()

        runner = FunASRModelRunner(model_name="funasr-real", ncpu=4, model_factory=fake_factory)

        result = runner.run_many(["a.wav", "b.wav"])

        self.assertEqual(captured["input"], ["a.wav", "b.wav"])
        self.assertEqual(captured["batch_size"], 2)
        self.assertEqual(
            result,
            [
                {"text": "first", "language": "zh", "confidence": 0.91},
                {"text": "second", "language": "zh", "confidence": 0.89},
            ],
        )


class FunASRTranscriptionStageIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-asr-stage") / str(uuid4())
        self.root.mkdir(parents=True, exist_ok=False)

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def _write_test_wav(self, path: Path, duration_seconds: float = 6.0, sample_rate: int = 16000) -> None:
        frame_count = int(duration_seconds * sample_rate)
        pcm = array("h", [0] * frame_count)
        with wave.open(str(path), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(sample_rate)
            handle.writeframes(pcm.tobytes())

    def test_placeholder_model_name_keeps_real_runner_disabled(self) -> None:
        stage = FunASRTranscriptionStage(model_name="funasr-placeholder", ncpu=1)

        self.assertIsNone(stage._real_runner)

    def test_transcribe_file_uses_real_runner_when_available(self) -> None:
        runner_calls = []

        class FakeRunner:
            def run(self, audio_path):
                runner_calls.append(audio_path)
                return [{"text": "integrated text", "language": "zh", "confidence": 0.88}]

        stage = FunASRTranscriptionStage(model_name="funasr-real", ncpu=2, real_runner=FakeRunner())

        result = stage.transcribe_file("D:/audio/normalized.wav", [VADSegment(start=0.0, end=3.0)])

        self.assertEqual(runner_calls, ["D:/audio/normalized.wav"])
        self.assertEqual(result, [ASRSegment(start=0.0, end=3.0, text="integrated text", language="zh", confidence=0.88)])

    def test_transcribe_file_runs_real_runner_for_each_segment(self) -> None:
        audio_path = self.root / "normalized.wav"
        self._write_test_wav(audio_path, duration_seconds=6.0)
        runner_calls = []

        class FakeRunner:
            def run(self, path):
                runner_calls.append(Path(path).name)
                return [{"text": f"text-{len(runner_calls)}", "language": "zh", "confidence": 0.8 + len(runner_calls) * 0.01}]

        stage = FunASRTranscriptionStage(model_name="funasr-real", ncpu=2, real_runner=FakeRunner())

        result = stage.transcribe_file(
            str(audio_path),
            [VADSegment(start=0.0, end=2.0), VADSegment(start=2.0, end=5.0)],
        )

        self.assertEqual(runner_calls, ["asr-segment-0001.wav", "asr-segment-0002.wav"])
        self.assertEqual(
            result,
            [
                ASRSegment(start=0.0, end=2.0, text="text-1", language="zh", confidence=0.81),
                ASRSegment(start=2.0, end=5.0, text="text-2", language="zh", confidence=0.8200000000000001),
            ],
        )

    def test_transcribe_file_batches_segment_runner_calls(self) -> None:
        audio_path = self.root / "normalized.wav"
        self._write_test_wav(audio_path, duration_seconds=10.0)
        runner_calls = []

        class FakeRunner:
            def run_many(self, paths):
                runner_calls.append([Path(path).name for path in paths])
                return [
                    {"text": "text-1", "language": "zh", "confidence": 0.81},
                    {"text": "text-2", "language": "zh", "confidence": 0.82},
                    {"text": "text-3", "language": "zh", "confidence": 0.83},
                ]

        stage = FunASRTranscriptionStage(
            model_name="funasr-real",
            ncpu=2,
            real_runner=FakeRunner(),
            max_batch_seconds=4.0,
        )

        result = stage.transcribe_file(
            str(audio_path),
            [
                VADSegment(start=0.0, end=2.0),
                VADSegment(start=2.0, end=4.0),
                VADSegment(start=4.0, end=7.0),
            ],
        )

        self.assertEqual(
            runner_calls,
            [
                ["asr-segment-0001.wav", "asr-segment-0002.wav"],
                ["asr-segment-0003.wav"],
            ],
        )
        self.assertEqual(len(result), 3)

    def test_transcribe_file_raises_when_real_runner_fails(self) -> None:
        class FailingRunner:
            def run(self, audio_path):
                raise RuntimeError("model init failed")

        stage = FunASRTranscriptionStage(
            model_name="funasr-real",
            ncpu=2,
            real_runner=FailingRunner(),
            runner=lambda batch, *, model_name, ncpu: [{"text": "fallback", "language": "en", "confidence": 0.5}],
        )

        with self.assertRaisesRegex(RuntimeError, "model init failed"):
            stage.transcribe_file("D:/audio/normalized.wav", [VADSegment(start=0.0, end=3.0)])


if __name__ == "__main__":
    unittest.main()
