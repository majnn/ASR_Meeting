import shutil
import unittest
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from backend.src.domain.models import ArtifactManifest, TaskRecord, TaskStatus
from backend.src.pipeline.orchestrator import PipelineOrchestrator
from backend.src.storage.task_store import FileSystemTaskStore


class PipelineOrchestratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-orchestrator") / str(uuid4())
        self.root.mkdir(parents=True, exist_ok=False)
        self.store = FileSystemTaskStore(self.root)
        record = TaskRecord(
            task_id="task-001",
            project_name="meeting",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=120.0,
            status=TaskStatus.UPLOADED,
            created_at=datetime(2026, 4, 22, 21, 0, 0),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(source_path="tasks/task-001/source.mp4"),
        )
        self.store.create_task(record)

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_run_task_updates_statuses_and_persists_result(self) -> None:
        orchestrator = PipelineOrchestrator(
            store=self.store,
            stage_runner=lambda task_id: [{"segment_id": "seg-0001", "text": "done"}],
        )

        result = orchestrator.run_task("task-001")
        stored = self.store.load_task("task-001")

        self.assertEqual(result, [{"segment_id": "seg-0001", "text": "done"}])
        self.assertEqual(stored.status, TaskStatus.COMPLETED)
        self.assertIsNotNone(stored.started_at)
        self.assertIsNotNone(stored.finished_at)
        self.assertTrue((self.root / "meeting" / "task-001" / "result.json").exists())

    def test_run_task_marks_failure_and_error_message(self) -> None:
        orchestrator = PipelineOrchestrator(
            store=self.store,
            stage_runner=lambda task_id: (_ for _ in ()).throw(RuntimeError("boom")),
        )

        with self.assertRaises(RuntimeError):
            orchestrator.run_task("task-001")

        stored = self.store.load_task("task-001")
        self.assertEqual(stored.status, TaskStatus.FAILED)
        self.assertEqual(stored.error_message, "boom")


if __name__ == "__main__":
    unittest.main()
