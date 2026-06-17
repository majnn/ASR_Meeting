import shutil
import unittest
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from backend.src.domain.models import ArtifactManifest, RuntimeSummary, TaskRecord, TaskStatus
from backend.src.storage.task_store import FileSystemTaskStore


class FileSystemTaskStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.scratch_root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-task-store")
        self.scratch_root.mkdir(parents=True, exist_ok=True)
        self.base_path = self.scratch_root / str(uuid4())
        self.base_path.mkdir(parents=True, exist_ok=False)
        self.store = FileSystemTaskStore(self.base_path)

    def tearDown(self) -> None:
        shutil.rmtree(self.base_path, ignore_errors=True)

    def make_record(self, task_id: str = "task-001") -> TaskRecord:
        return TaskRecord(
            task_id=task_id,
            project_name="meeting",
            source_filename="meeting.mp3",
            source_type="audio",
            duration_seconds=125.5,
            status=TaskStatus.UPLOADED,
            created_at=datetime(2026, 4, 22, 20, 45, 0),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(source_path=f"tasks/{task_id}/source.mp3"),
            runtime_summary=RuntimeSummary(
                current_stage="uploaded",
                vad_segments=0,
                asr_batches=0,
                asr_segments=0,
                diarization_segments=0,
                emotion_segments=0,
                fallback_used=False,
                models={},
            ),
        )

    def test_create_task_directory_and_save_metadata(self) -> None:
        record = self.make_record()

        task_dir = self.store.create_task(record)

        self.assertEqual(task_dir, self.base_path / record.project_name / record.task_id)
        self.assertTrue(task_dir.exists())
        self.assertTrue((task_dir / "task.json").exists())

    def test_update_status_persists_changes(self) -> None:
        record = self.make_record()
        self.store.create_task(record)

        self.store.update_status(
            record.task_id,
            TaskStatus.TRANSCRIBING,
            started_at=datetime(2026, 4, 22, 20, 46, 0),
        )

        updated = self.store.load_task(record.task_id)

        self.assertEqual(updated.status, TaskStatus.TRANSCRIBING)
        self.assertEqual(updated.started_at, datetime(2026, 4, 22, 20, 46, 0))
        self.assertEqual(updated.runtime_summary.current_stage, "uploaded")

    def test_load_persisted_task_returns_original_metadata(self) -> None:
        record = self.make_record()
        self.store.create_task(record)

        loaded = self.store.load_task(record.task_id)

        self.assertEqual(loaded.task_id, record.task_id)
        self.assertEqual(loaded.source_filename, "meeting.mp3")
        self.assertEqual(loaded.artifacts.source_path, "tasks/task-001/source.mp3")

    def test_list_tasks_returns_sorted_task_records(self) -> None:
        self.store.create_task(self.make_record("task-002"))
        self.store.create_task(self.make_record("task-001"))

        tasks = self.store.list_tasks()

        self.assertEqual([task.task_id for task in tasks], ["task-001", "task-002"])

    def test_append_log_persists_execution_entries(self) -> None:
        record = self.make_record("task-004")
        self.store.create_task(record)

        updated = self.store.append_log(
            "task-004",
            timestamp="2026-04-23T10:30:00",
            level="info",
            stage="segmenting",
            message="VAD returned 24 segments",
        )

        reloaded = self.store.load_task("task-004")

        self.assertEqual(updated.execution_log[0]["stage"], "segmenting")
        self.assertEqual(reloaded.execution_log[0]["message"], "VAD returned 24 segments")

    def test_write_task_uses_atomic_replace(self) -> None:
        record = self.make_record("task-atomic")

        self.store.create_task(record)

        task_dir = self.base_path / "meeting" / "task-atomic"
        self.assertTrue((task_dir / "task.json").exists())
        self.assertEqual(list(task_dir.glob("task.json.*.tmp")), [])

    def test_acquire_task_run_lock_returns_same_lock_for_task(self) -> None:
        first = self.store.acquire_task_run_lock("task-locked")
        second = self.store.acquire_task_run_lock("task-locked")

        self.assertIs(first, second)
        self.assertTrue(first.acquire(blocking=False))
        try:
            self.assertFalse(second.acquire(blocking=False))
        finally:
            first.release()


if __name__ == "__main__":
    unittest.main()
