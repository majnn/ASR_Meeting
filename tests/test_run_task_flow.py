import json
import shutil
import threading
import time
import unittest
import wave
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from backend.src.api.server import LocalAppServer
from backend.src.storage.task_store import FileSystemTaskStore


class RunTaskFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-run-flow") / str(uuid4())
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

    def _build_wav_bytes(self, *, duration_seconds: float = 1.0, sample_rate: int = 16000) -> bytes:
        buffer = BytesIO()
        frame_count = int(duration_seconds * sample_rate)
        with wave.open(buffer, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(sample_rate)
            handle.writeframes(b"\x00\x00" * frame_count)
        return buffer.getvalue()

    def test_run_endpoint_completes_task_and_persists_exports(self) -> None:
        upload = Request(
            f"{self.base_url}/api/tasks/upload",
            data=self._build_wav_bytes(duration_seconds=1.0),
            headers={
                "Content-Type": "application/octet-stream",
                "X-Task-Id": "task-run-001",
                "X-File-Name": "meeting.wav",
                "X-Source-Type": "audio",
                "X-Duration-Seconds": "42",
            },
            method="POST",
        )
        with urlopen(upload):
            pass

        run_request = Request(f"{self.base_url}/api/tasks/task-run-001/run", data=b"", method="POST")
        with urlopen(run_request) as response:
            completed = json.loads(response.read().decode("utf-8"))

        with urlopen(f"{self.base_url}/api/tasks/task-run-001/result") as response:
            result = json.loads(response.read().decode("utf-8"))

        task_dir = self.root / "result" / "meeting" / "task-run-001"
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["project_name"], "meeting")
        self.assertTrue((task_dir / "result.json").exists())
        self.assertTrue((task_dir / "transcript.txt").exists())
        self.assertTrue((task_dir / "transcript.json").exists())
        self.assertIn("runtime_summary", completed)
        self.assertEqual(completed["runtime_summary"]["current_stage"], "completed")
        self.assertEqual(result[0]["text"], "Local task executed for meeting.wav")


if __name__ == "__main__":
    unittest.main()
