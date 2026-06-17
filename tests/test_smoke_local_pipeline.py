import json
import shutil
import threading
import time
import unittest
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from backend.src.api.server import LocalAppServer
from backend.src.storage.task_store import FileSystemTaskStore


class LocalPipelineSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-smoke") / str(uuid4())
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

    def _read_text_with_retry(self, url: str, attempts: int = 3) -> str:
        last_error = None
        for _ in range(attempts):
            try:
                with urlopen(url) as response:
                    return response.read().decode("utf-8")
            except (ConnectionResetError, URLError) as exc:
                last_error = exc
                time.sleep(0.1)
        raise last_error

    def test_upload_then_read_task_list_and_frontend(self) -> None:
        payload = b"wave-bytes"
        request = Request(
            f"{self.base_url}/api/tasks/upload",
            data=payload,
            headers={
                "Content-Type": "application/octet-stream",
                "X-Task-Id": "task-smoke",
                "X-File-Name": "meeting.wav",
                "X-Source-Type": "audio",
                "X-Duration-Seconds": "42",
            },
            method="POST",
        )
        with urlopen(request) as response:
            created = json.loads(response.read().decode("utf-8"))

        with urlopen(f"{self.base_url}/api/tasks") as response:
            tasks = json.loads(response.read().decode("utf-8"))

        homepage = self._read_text_with_retry(f"{self.base_url}/")

        source_file = self.root / "input" / "meeting" / "meeting.wav"
        self.assertEqual(created["task_id"], "task-smoke")
        self.assertEqual(created["project_name"], "meeting")
        self.assertEqual(tasks[0]["task_id"], "task-smoke")
        self.assertTrue(source_file.exists())
        self.assertEqual(source_file.read_bytes(), payload)
        self.assertIn("ASR Meeting", homepage)


if __name__ == "__main__":
    unittest.main()
