import unittest
from datetime import datetime

from backend.src.domain.models import ArtifactManifest, RuntimeSummary, SegmentResult, TaskRecord, TaskStatus


class TaskStatusTests(unittest.TestCase):
    def test_task_status_contains_expected_values(self) -> None:
        self.assertEqual(TaskStatus.UPLOADED.value, "uploaded")
        self.assertEqual(TaskStatus.COMPLETED.value, "completed")
        self.assertEqual(TaskStatus.FAILED.value, "failed")


class TaskRecordTests(unittest.TestCase):
    def test_task_record_serializes_datetime_and_status(self) -> None:
        record = TaskRecord(
            task_id="task-001",
            project_name="meeting",
            source_filename="meeting.mp3",
            source_type="audio",
            duration_seconds=125.5,
            status=TaskStatus.UPLOADED,
            created_at=datetime(2026, 4, 22, 20, 30, 0),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(),
            runtime_summary=RuntimeSummary(
                current_stage="uploaded",
                vad_segments=0,
                asr_batches=0,
                asr_segments=0,
                diarization_segments=0,
                emotion_segments=0,
                fallback_used=False,
                models={"asr": "funasr-placeholder"},
            ),
        )

        payload = record.to_dict()

        self.assertEqual(payload["task_id"], "task-001")
        self.assertEqual(payload["project_name"], "meeting")
        self.assertEqual(payload["status"], "uploaded")
        self.assertEqual(payload["created_at"], "2026-04-22T20:30:00")
        self.assertEqual(payload["artifacts"], {})
        self.assertEqual(payload["runtime_summary"]["models"]["asr"], "funasr-placeholder")

    def test_task_record_serializes_execution_log(self) -> None:
        record = TaskRecord(
            task_id="task-002",
            project_name="meeting",
            source_filename="meeting.wav",
            source_type="audio",
            duration_seconds=30.0,
            status=TaskStatus.TRANSCRIBING,
            created_at=datetime(2026, 4, 23, 10, 0, 0),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(),
            execution_log=[
                {
                    "timestamp": "2026-04-23T10:00:01",
                    "level": "info",
                    "stage": "probing",
                    "message": "Probe started",
                }
            ],
        )

        payload = record.to_dict()

        self.assertEqual(payload["execution_log"][0]["message"], "Probe started")


class SegmentResultTests(unittest.TestCase):
    def test_segment_result_serializes_expected_fields(self) -> None:
        segment = SegmentResult(
            segment_id="seg-001",
            start=1.25,
            end=3.5,
            speaker_id="SPEAKER_01",
            text="hello world",
            emotion="neutral",
            confidence_asr=0.97,
            confidence_emotion=0.81,
            language="en",
        )

        payload = segment.to_dict()

        self.assertEqual(payload["segment_id"], "seg-001")
        self.assertEqual(payload["speaker_id"], "SPEAKER_01")
        self.assertEqual(payload["emotion"], "neutral")
        self.assertEqual(payload["confidence_asr"], 0.97)


class ArtifactManifestTests(unittest.TestCase):
    def test_artifact_manifest_keeps_only_present_paths(self) -> None:
        manifest = ArtifactManifest(
            source_path="tasks/task-001/source.mp3",
            normalized_audio_path="tasks/task-001/normalized.wav",
            transcript_json_path=None,
        )

        payload = manifest.to_dict()

        self.assertEqual(
            payload,
            {
                "source_path": "tasks/task-001/source.mp3",
                "normalized_audio_path": "tasks/task-001/normalized.wav",
            },
        )


class RuntimeSummaryTests(unittest.TestCase):
    def test_runtime_summary_keeps_models_and_counts(self) -> None:
        summary = RuntimeSummary(
            current_stage="completed",
            vad_segments=4,
            asr_batches=2,
            asr_segments=4,
            diarization_segments=3,
            emotion_segments=4,
            fallback_used=True,
            models={"asr": "nano", "emotion": "emotion2vec"},
        )

        payload = summary.to_dict()

        self.assertEqual(payload["current_stage"], "completed")
        self.assertEqual(payload["asr_batches"], 2)
        self.assertTrue(payload["fallback_used"])
        self.assertEqual(payload["models"]["emotion"], "emotion2vec")

    def test_runtime_summary_keeps_vad_details_and_model_diagnostics(self) -> None:
        summary = RuntimeSummary(
            current_stage="completed",
            vad_segments=2,
            asr_batches=1,
            asr_segments=2,
            diarization_segments=0,
            emotion_segments=2,
            fallback_used=False,
            models={"asr": "nano"},
            vad_total_speech_seconds=4.5,
            vad_segment_ranges=[
                {"start": 0.0, "end": 2.0, "duration": 2.0},
                {"start": 3.0, "end": 5.5, "duration": 2.5},
            ],
            model_diagnostics={
                "cache_dir": "D:/models/modelscope-cache",
                "missing_models": ["fsmn-vad"],
                "configured_models": {"asr": "nano"},
            },
            postprocess={"enabled": True, "stage": "basic-text"},
        )

        payload = summary.to_dict()
        restored = RuntimeSummary.from_dict(payload)

        self.assertEqual(payload["vad_total_speech_seconds"], 4.5)
        self.assertEqual(payload["vad_segment_ranges"][1]["duration"], 2.5)
        self.assertEqual(payload["model_diagnostics"]["missing_models"], ["fsmn-vad"])
        self.assertTrue(payload["postprocess"]["enabled"])
        self.assertEqual(restored.vad_segment_ranges[0]["end"], 2.0)
        self.assertEqual(restored.model_diagnostics["cache_dir"], "D:/models/modelscope-cache")


if __name__ == "__main__":
    unittest.main()
