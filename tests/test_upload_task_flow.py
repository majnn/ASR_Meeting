import json
import shutil
import threading
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from backend.src.api.server import LocalAppServer
from backend.src.storage.task_store import FileSystemTaskStore


class UploadTaskFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-upload-flow") / str(uuid4())
        self.root.mkdir(parents=True, exist_ok=False)
        self.store = FileSystemTaskStore(self.root / "result")
        self.server = LocalAppServer(
            host="127.0.0.1",
            port=0,
            task_store=self.store,
            frontend_root=Path("D:/088 Coding/ASR_Meeting/frontend/src"),
            input_root=self.root / "input",
        )
        self.thread = threading.Thread(target=self.server.start, daemon=True)
        self.thread.start()
        time.sleep(0.2)
        self.base_url = self.server.base_url

    def tearDown(self) -> None:
        self.server.stop()
        self.thread.join(timeout=2)
        shutil.rmtree(self.root, ignore_errors=True)

    def test_upload_endpoint_persists_file_and_creates_task(self) -> None:
        payload = b"fake-audio-bytes"
        request = Request(
            f"{self.base_url}/api/tasks/upload",
            data=payload,
            headers={
                "Content-Type": "application/octet-stream",
                "X-Task-Id": "task-upload-001",
                "X-File-Name": "meeting.wav",
                "X-Source-Type": "audio",
                "X-Duration-Seconds": "42",
            },
            method="POST",
        )

        with urlopen(request) as response:
            created = json.loads(response.read().decode("utf-8"))

        task_dir = self.root / "result" / "meeting" / "task-upload-001"
        source_file = self.root / "input" / "meeting" / "meeting.wav"
        self.assertEqual(created["task_id"], "task-upload-001")
        self.assertEqual(created["project_name"], "meeting")
        self.assertEqual(created["artifacts"]["source_path"], str(source_file))
        self.assertTrue((task_dir / "task.json").exists())
        self.assertTrue(source_file.exists())
        self.assertEqual(source_file.read_bytes(), payload)

    def test_upload_endpoint_decodes_encoded_unicode_filename(self) -> None:
        payload = b"fake-audio-bytes"
        request = Request(
            f"{self.base_url}/api/tasks/upload",
            data=payload,
            headers={
                "Content-Type": "application/octet-stream",
                "X-Task-Id": "task-upload-002",
                "X-File-Name-Encoded": "%E5%BD%95%E9%9F%B3%20%284%29.m4a",
                "X-Source-Type": "audio",
                "X-Duration-Seconds": "12.5",
            },
            method="POST",
        )

        with urlopen(request) as response:
            created = json.loads(response.read().decode("utf-8"))

        self.assertEqual(created["source_filename"], "录音 (4).m4a")
        source_file = Path(created["artifacts"]["source_path"])
        self.assertTrue(source_file.exists())


if __name__ == "__main__":
    unittest.main()
