import json
import shutil
import unittest
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from backend.src.api.routes.tasks import TaskRoutes
from backend.src.domain.models import ArtifactManifest, TaskRecord, TaskStatus
from backend.src.storage.task_store import FileSystemTaskStore


class TaskRoutesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-api") / str(uuid4())
        self.root.mkdir(parents=True, exist_ok=False)
        self.store = FileSystemTaskStore(self.root)
        self.routes = TaskRoutes(self.store)

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_create_task_builds_uploaded_task_record(self) -> None:
        result = self.routes.create_task(
            task_id="task-001",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=120.0,
            source_path="tasks/task-001/source.mp4",
        )

        self.assertEqual(result["task_id"], "task-001")
        self.assertEqual(result["project_name"], "meeting")
        self.assertEqual(result["status"], "uploaded")
        self.assertTrue((self.root / "meeting" / "task-001" / "task.json").exists())

    def test_list_tasks_returns_serialized_records(self) -> None:
        self.routes.create_task(
            task_id="task-002",
            source_filename="b.mp3",
            source_type="audio",
            duration_seconds=20.0,
            source_path="tasks/task-002/source.mp3",
        )
        self.routes.create_task(
            task_id="task-001",
            source_filename="a.mp3",
            source_type="audio",
            duration_seconds=10.0,
            source_path="tasks/task-001/source.mp3",
        )

        result = self.routes.list_tasks()

        self.assertEqual([item["task_id"] for item in result], ["task-001", "task-002"])

    def test_get_task_returns_task_payload(self) -> None:
        self.routes.create_task(
            task_id="task-001",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=120.0,
            source_path="tasks/task-001/source.mp4",
        )

        result = self.routes.get_task("task-001")

        self.assertEqual(result["source_filename"], "meeting.mp4")
        self.assertEqual(result["project_name"], "meeting")
        self.assertEqual(result["artifacts"]["source_path"], "tasks/task-001/source.mp4")

    def test_get_result_reads_persisted_result_json(self) -> None:
        self.routes.create_task(
            task_id="task-001",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=120.0,
            source_path="tasks/task-001/source.mp4",
        )
        result_path = self.root / "meeting" / "task-001" / "result.json"
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text(json.dumps([{"segment_id": "seg-0001"}]), encoding="utf-8")

        result = self.routes.get_result("task-001")

        self.assertEqual(result, [{"segment_id": "seg-0001"}])

    def test_download_export_returns_registered_export_path(self) -> None:
        record = TaskRecord(
            task_id="task-001",
            project_name="meeting",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=120.0,
            status=TaskStatus.COMPLETED,
            created_at=datetime(2026, 4, 22, 21, 30, 0),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(
                source_path="tasks/task-001/source.mp4",
                transcript_json_path=str(self.root / "meeting" / "task-001" / "result.json"),
            ),
        )
        self.store.create_task(record)

        result = self.routes.download_export("task-001", "json")

        self.assertEqual(result, str(self.root / "meeting" / "task-001" / "result.json"))

    def test_download_export_returns_txt_path_when_present(self) -> None:
        record = TaskRecord(
            task_id="task-001",
            project_name="meeting",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=120.0,
            status=TaskStatus.COMPLETED,
            created_at=datetime(2026, 4, 22, 21, 30, 0),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(
                source_path="tasks/task-001/source.mp4",
                transcript_json_path=str(self.root / "meeting" / "task-001" / "result.json"),
            ),
        )
        self.store.create_task(record)
        txt_path = self.root / "meeting" / "task-001" / "transcript.txt"
        txt_path.parent.mkdir(parents=True, exist_ok=True)
        txt_path.write_text("demo transcript", encoding="utf-8")

        result = self.routes.download_export("task-001", "txt")

        self.assertEqual(result, str(txt_path))

    def test_output_folder_returns_task_directory(self) -> None:
        self.routes.create_task(
            task_id="task-001",
            source_filename="meeting.mp4",
            source_type="video",
            duration_seconds=120.0,
            source_path="tasks/task-001/source.mp4",
        )

        result = self.routes.output_folder("task-001")

        self.assertEqual(result, self.root / "meeting" / "task-001")

    def test_upload_rejects_filename_with_path_components(self) -> None:
        escaped_name = f"outside-{uuid4().hex}.wav"
        with self.assertRaisesRegex(ValueError, "Invalid source filename"):
            self.routes.create_task_from_upload(
                task_id="task-escape",
                source_filename=f"..\\..\\{escaped_name}",
                source_type="audio",
                duration_seconds=1.0,
                content=b"audio",
            )

        self.assertFalse((self.root.parent / escaped_name).exists())


if __name__ == "__main__":
    unittest.main()
