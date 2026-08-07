import json
import shutil
import unittest
import wave
from array import array
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from backend.src.domain.models import ArtifactManifest, TaskRecord, TaskStatus
from backend.src.pipeline.asr import ASRSegment
from backend.src.pipeline.runtime import LocalRuntimePipeline
from backend.src.pipeline.diarization import DiarizationSegment
from backend.src.pipeline.emotion import EmotionPrediction
from backend.src.pipeline.runtime import LocalRuntimePipeline
from backend.src.pipeline.segmenter import VADSegment
from backend.src.storage.task_store import FileSystemTaskStore


class LocalRuntimePipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-runtime-pipeline") / str(uuid4())
        self.root.mkdir(parents=True, exist_ok=False)
        self.store = FileSystemTaskStore(self.root / "tasks")
        record = TaskRecord(
            task_id="task-001",
            project_name="meeting",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=0.0,
            status=TaskStatus.UPLOADED,
            created_at=datetime(2026, 4, 22, 22, 0, 0),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(source_path=str(self.root / "input" / "meeting" / "meeting.mp4")),
        )
        task_dir = self.store.create_task(record)
        source_dir = self.root / "input" / "meeting"
        source_dir.mkdir(parents=True, exist_ok=True)
        (source_dir / "meeting.mp4").write_bytes(b"video-bytes")

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_update_inference_device_resets_loaded_runner_models(self) -> None:
        class FakeRunner:
            def __init__(self) -> None:
                self.device = "cpu"
                self._model = object()

        class FakeStage:
            def __init__(self) -> None:
                self.device = "cpu"
                self._model = object()
                self._real_runner = FakeRunner()

        asr_stage = FakeStage()
        diarization_stage = type("FakeDiarizationStage", (), {"_real_runner": FakeRunner()})()
        emotion_stage = type("FakeEmotionStage", (), {"_real_runner": FakeRunner()})()
        segmenter = FakeRunner()
        pipeline = LocalRuntimePipeline(
            self.store,
            segment_fn=segmenter.run if hasattr(segmenter, "run") else segmenter,
            asr_stage=asr_stage,
            diarization_stage=diarization_stage,
            emotion_stage=emotion_stage,
        )

        pipeline.update_inference_device("cuda:0")

        self.assertEqual(segmenter.device, "cuda:0")
        self.assertIsNone(segmenter._model)
        self.assertEqual(asr_stage.device, "cuda:0")
        self.assertIsNone(asr_stage._model)
        self.assertEqual(asr_stage._real_runner.device, "cuda:0")
        self.assertIsNone(asr_stage._real_runner._model)
        self.assertEqual(diarization_stage._real_runner.device, "cuda:0")
        self.assertIsNone(diarization_stage._real_runner._model)
        self.assertEqual(emotion_stage._real_runner.device, "cuda:0")
        self.assertIsNone(emotion_stage._real_runner._model)

    def _write_test_wav(self, path: Path, duration_seconds: float = 8.0, sample_rate: int = 16000) -> None:
        frame_count = int(duration_seconds * sample_rate)
        pcm = array("h", [0] * frame_count)
        with wave.open(str(path), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(sample_rate)
            handle.writeframes(pcm.tobytes())

    def test_run_task_executes_probe_and_normalize_then_persists_exports(self) -> None:
        events = []

        def fake_probe(source_path):
            events.append(("probe", source_path.name))
            return {
                "source_path": str(source_path),
                "source_type": "video",
                "duration_seconds": 42.0,
                "container": "mp4",
                "audio_codec": "aac",
                "sample_rate": 48000,
                "channels": 2,
            }

        def fake_normalize(source_path, target_path):
            events.append(("normalize", source_path.name, target_path.name))
            target_path.write_bytes(b"normalized-audio")
            return target_path

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
        )

        completed = pipeline.run_task("task-001")
        stored = self.store.load_task("task-001")
        task_dir = self.root / "tasks" / "meeting" / "task-001"
        result = json.loads((task_dir / "result.json").read_text(encoding="utf-8"))

        self.assertEqual(events, [("probe", "meeting.mp4"), ("normalize", "meeting.mp4", "normalized.wav")])
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(stored.duration_seconds, 42.0)
        self.assertEqual(stored.artifacts.normalized_audio_path, str(task_dir / "normalized.wav"))
        self.assertTrue((task_dir / "transcript.txt").exists())
        self.assertTrue((task_dir / "transcript.json").exists())
        self.assertTrue((task_dir / "transcript.srt").exists())
        self.assertEqual(result[0]["text"], "Local task executed for meeting.mp4")
        self.assertGreaterEqual(len(stored.execution_log), 4)
        self.assertEqual(stored.execution_log[0]["stage"], "uploaded")
        self.assertIn("Completed task", stored.execution_log[-1]["message"])

    def test_run_task_uses_stage_pipeline_when_stages_are_provided(self) -> None:
        calls = []

        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 8.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            target_path.write_bytes(b"normalized-audio")
            return target_path

        class FakeAsrStage:
            def transcribe_batch(self, batch):
                calls.append(("asr", len(batch), batch[0].start, batch[0].end))
                return [ASRSegment(start=0.0, end=8.0, text="real pipeline text", language="en", confidence=0.92)]

        class FakeDiarizationStage:
            def diarize(self, audio_path):
                calls.append(("diarize", Path(audio_path).name))
                return [DiarizationSegment(start=0.0, end=8.0, speaker_id="SPEAKER_02")]

        class FakeEmotionStage:
            def classify(self, segment_audio_paths):
                calls.append(("emotion", len(segment_audio_paths)))
                return [EmotionPrediction(emotion="positive", confidence=0.77)]

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FakeAsrStage(),
            diarization_stage=FakeDiarizationStage(),
            emotion_stage=FakeEmotionStage(),
        )

        pipeline.run_task("task-001")
        task_dir = self.root / "tasks" / "meeting" / "task-001"
        result = json.loads((task_dir / "result.json").read_text(encoding="utf-8"))

        self.assertEqual(calls, [("asr", 1, 0.0, 8.0), ("diarize", "normalized.wav"), ("emotion", 1)])
        self.assertEqual(result[0]["text"], "real pipeline text")
        self.assertEqual(result[0]["speaker_id"], "SPEAKER_02")
        self.assertEqual(result[0]["emotion"], "positive")

    def test_run_task_builds_segment_audio_files_for_emotion_stage(self) -> None:
        captured_paths = []

        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 6.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=6.0)
            return target_path

        class FakeAsrStage:
            def transcribe_file(self, audio_path, batch):
                return [
                    ASRSegment(start=0.0, end=2.0, text="segment one", language="zh", confidence=0.91),
                    ASRSegment(start=2.0, end=5.0, text="segment two", language="zh", confidence=0.89),
                ]

        class FakeDiarizationStage:
            def diarize(self, audio_path):
                return [
                    DiarizationSegment(start=0.0, end=2.0, speaker_id="SPEAKER_01"),
                    DiarizationSegment(start=2.0, end=5.0, speaker_id="SPEAKER_02"),
                ]

        class FakeEmotionStage:
            def classify(self, segment_audio_paths):
                captured_paths.extend(segment_audio_paths)
                return [
                    EmotionPrediction(emotion="neutral", confidence=0.61),
                    EmotionPrediction(emotion="negative", confidence=0.83),
                ]

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FakeAsrStage(),
            diarization_stage=FakeDiarizationStage(),
            emotion_stage=FakeEmotionStage(),
        )

        pipeline.run_task("task-001")

        self.assertEqual(len(captured_paths), 2)
        self.assertTrue(captured_paths[0].endswith("segment-0001.wav"))
        self.assertTrue(captured_paths[1].endswith("segment-0002.wav"))
        self.assertTrue(Path(captured_paths[0]).exists())
        self.assertTrue(Path(captured_paths[1]).exists())

    def test_run_task_uses_segment_function_for_multisegment_asr(self) -> None:
        calls = []

        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 6.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=6.0)
            return target_path

        def fake_segmenter(audio_path, duration_seconds):
            calls.append(("segment", Path(audio_path).name, duration_seconds))
            return [VADSegment(start=0.0, end=2.0), VADSegment(start=2.0, end=5.0)]

        class FakeAsrStage:
            def transcribe_file(self, audio_path, batch):
                calls.append(("asr", len(batch), batch[0].start, batch[-1].end))
                return [
                    ASRSegment(start=0.0, end=2.0, text="first", language="zh", confidence=0.9),
                    ASRSegment(start=2.0, end=5.0, text="second", language="zh", confidence=0.88),
                ]

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FakeAsrStage(),
            segment_fn=fake_segmenter,
        )

        pipeline.run_task("task-001")

        self.assertEqual(
            calls,
            [
                ("segment", "normalized.wav", 6.0),
                ("asr", 2, 0.0, 5.0),
            ],
        )

    def test_run_task_persists_vad_detail_summary(self) -> None:
        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 8.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=8.0)
            return target_path

        def fake_segmenter(audio_path, duration_seconds):
            return [VADSegment(start=0.0, end=1.5), VADSegment(start=4.0, end=7.25)]

        class FakeAsrStage:
            def transcribe_file(self, audio_path, batch):
                return [
                    ASRSegment(start=0.0, end=1.5, text="first", language="zh", confidence=0.9),
                    ASRSegment(start=4.0, end=7.25, text="second", language="zh", confidence=0.88),
                ]

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FakeAsrStage(),
            segment_fn=fake_segmenter,
        )

        pipeline.run_task("task-001")
        stored = self.store.load_task("task-001")

        self.assertEqual(stored.runtime_summary.vad_total_speech_seconds, 4.75)
        self.assertEqual(
            stored.runtime_summary.vad_segment_ranges,
            [
                {"start": 0.0, "end": 1.5, "duration": 1.5},
                {"start": 4.0, "end": 7.25, "duration": 3.25},
            ],
        )

    def test_run_task_applies_text_postprocessor_before_exports(self) -> None:
        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 3.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=3.0)
            return target_path

        class FakeAsrStage:
            def transcribe_file(self, audio_path, batch):
                return [ASRSegment(start=0.0, end=3.0, text="需要跟进 CAPA", language="zh", confidence=0.93)]

        class SuffixPostprocessor:
            name = "suffix-test"

            def process(self, segments):
                updated = []
                for item in segments:
                    copy = dict(item)
                    copy["text"] = f"{copy['text']}。"
                    updated.append(copy)
                return updated

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FakeAsrStage(),
            postprocess_stage=SuffixPostprocessor(),
        )

        pipeline.run_task("task-001")
        task_dir = self.root / "tasks" / "meeting" / "task-001"
        result = json.loads((task_dir / "result.json").read_text(encoding="utf-8"))
        stored = self.store.load_task("task-001")

        self.assertEqual(result[0]["text"], "需要跟进 CAPA。")
        self.assertEqual(stored.runtime_summary.postprocess, {"enabled": True, "stage": "suffix-test"})

    def test_run_task_skips_emotion_stage_when_disabled(self) -> None:
        calls = []

        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 3.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=3.0)
            return target_path

        class FakeAsrStage:
            def transcribe_file(self, audio_path, batch):
                return [ASRSegment(start=0.0, end=3.0, text="skip emotion", language="en", confidence=0.93)]

        class FakeEmotionStage:
            def classify(self, segment_audio_paths):
                calls.append(("emotion", len(segment_audio_paths)))
                return [EmotionPrediction(emotion="positive", confidence=0.99)]

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FakeAsrStage(),
            emotion_stage=FakeEmotionStage(),
            emotion_enabled=False,
        )

        pipeline.run_task("task-001")
        task_dir = self.root / "tasks" / "meeting" / "task-001"
        result = json.loads((task_dir / "result.json").read_text(encoding="utf-8"))
        stored = self.store.load_task("task-001")

        self.assertEqual(calls, [])
        self.assertEqual(result[0]["emotion"], "neutral")
        self.assertEqual(result[0]["confidence_emotion"], 0.0)
        self.assertEqual(stored.runtime_summary.emotion_segments, 0)
        self.assertFalse(stored.runtime_summary.emotion_enabled)

    def test_run_task_supports_single_argument_segment_runner(self) -> None:
        calls = []

        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 6.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=6.0)
            return target_path

        def unary_segmenter(audio_path):
            calls.append(("segment", Path(audio_path).name))
            return [VADSegment(start=0.0, end=2.0), VADSegment(start=2.0, end=4.0)]

        class FakeAsrStage:
            def transcribe_file(self, audio_path, batch):
                calls.append(("asr", len(batch)))
                return [
                    ASRSegment(start=0.0, end=2.0, text="first", language="zh", confidence=0.9),
                    ASRSegment(start=2.0, end=4.0, text="second", language="zh", confidence=0.88),
                ]

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FakeAsrStage(),
            segment_fn=unary_segmenter,
        )

        pipeline.run_task("task-001")

        self.assertEqual(calls, [("segment", "normalized.wav"), ("asr", 2)])

    def test_run_task_marks_failed_when_media_has_no_audio_stream(self) -> None:
        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "video",
                "duration_seconds": 42.0,
                "container": "mp4",
                "audio_codec": None,
                "sample_rate": None,
                "channels": None,
            }

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
        )

        with self.assertRaises(RuntimeError) as context:
            pipeline.run_task("task-001")

        stored = self.store.load_task("task-001")
        self.assertEqual(stored.status, TaskStatus.FAILED)
        self.assertIn("No audio stream detected", str(context.exception))
        self.assertIn("No audio stream detected", stored.error_message or "")

    def test_run_task_marks_failed_when_normalize_fails(self) -> None:
        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "video",
                "duration_seconds": 42.0,
                "container": "mp4",
                "audio_codec": "aac",
                "sample_rate": 48000,
                "channels": 2,
            }

        def fake_normalize(source_path, target_path):
            raise RuntimeError("ffmpeg normalize failed")

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
        )

        with self.assertRaises(RuntimeError) as context:
            pipeline.run_task("task-001")

        stored = self.store.load_task("task-001")
        self.assertEqual(stored.status, TaskStatus.FAILED)
        self.assertIn("Media normalization failed", str(context.exception))
        self.assertIn("ffmpeg normalize failed", stored.error_message or "")

    def test_run_task_records_optional_stage_diagnostics_when_degraded(self) -> None:
        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 4.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=4.0)
            return target_path

        def failing_segmenter(audio_path, duration_seconds):
            raise RuntimeError("vad model unavailable")

        class FakeAsrStage:
            def transcribe_file(self, audio_path, batch):
                return [ASRSegment(start=0.0, end=4.0, text="diagnostics", language="en", confidence=0.9)]

        class FailingDiarizationStage:
            def diarize(self, audio_path):
                raise RuntimeError("diarization missing")

        class FailingEmotionStage:
            def classify(self, segment_audio_paths):
                raise RuntimeError("emotion missing")

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            segment_fn=failing_segmenter,
            asr_stage=FakeAsrStage(),
            diarization_stage=FailingDiarizationStage(),
            emotion_stage=FailingEmotionStage(),
        )

        pipeline.run_task("task-001")
        stored = self.store.load_task("task-001")
        diagnostics = stored.runtime_summary.stage_diagnostics

        self.assertEqual(diagnostics["segmenting"]["status"], "degraded")
        self.assertIn("vad model unavailable", diagnostics["segmenting"]["message"])
        self.assertEqual(diagnostics["diarizing"]["status"], "degraded")
        self.assertIn("diarization missing", diagnostics["diarizing"]["message"])
        self.assertEqual(diagnostics["emotion_analyzing"]["status"], "degraded")
        self.assertIn("emotion missing", diagnostics["emotion_analyzing"]["message"])

    def test_run_task_marks_failed_when_asr_stage_fails(self) -> None:
        def fake_probe(source_path):
            return {
                "source_path": str(source_path),
                "source_type": "audio",
                "duration_seconds": 4.0,
                "container": "wav",
                "audio_codec": "pcm_s16le",
                "sample_rate": 16000,
                "channels": 1,
            }

        def fake_normalize(source_path, target_path):
            self._write_test_wav(target_path, duration_seconds=4.0)
            return target_path

        class FailingAsrStage:
            def transcribe_file(self, audio_path, batch):
                raise RuntimeError("asr model unavailable")

        pipeline = LocalRuntimePipeline(
            store=self.store,
            probe_fn=fake_probe,
            normalize_fn=fake_normalize,
            asr_stage=FailingAsrStage(),
        )

        with self.assertRaisesRegex(RuntimeError, "asr model unavailable"):
            pipeline.run_task("task-001")

        stored = self.store.load_task("task-001")
        self.assertEqual(stored.status, TaskStatus.FAILED)
        self.assertIn("asr model unavailable", stored.error_message or "")

    def test_run_task_rejects_concurrent_run_for_same_task(self) -> None:
        lock = self.store.acquire_task_run_lock("task-001")
        self.assertTrue(lock.acquire(blocking=False))
        try:
            pipeline = LocalRuntimePipeline(store=self.store)
            with self.assertRaisesRegex(RuntimeError, "already running"):
                pipeline.run_task("task-001")
        finally:
            lock.release()


if __name__ == "__main__":
    unittest.main()
