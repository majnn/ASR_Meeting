import json
import shutil
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from backend.src.api.server import LocalAppServer
from backend.src.storage.task_store import FileSystemTaskStore


class LocalAppServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-server") / str(uuid4())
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

    def test_serves_frontend_index(self) -> None:
        body = self._read_text_with_retry(f"{self.base_url}/")

        self.assertIn("ASR Meeting", body)
        self.assertIn("Create Local Task", body)
        self.assertIn("Runtime Profile", body)

    def test_returns_app_config_for_frontend_status(self) -> None:
        with urlopen(f"{self.base_url}/api/app-config") as response:
            payload = json.loads(response.read().decode("utf-8"))

        self.assertEqual(payload["mode"], "offline-cpu")
        self.assertEqual(payload["pipeline"], "Probe -> Normalize -> VAD -> ASR -> Spk -> Emotion")
        self.assertIn("model_name", payload)
        self.assertIn("input_dir", payload)
        self.assertIn("result_dir", payload)
        self.assertIn("modelscope_cache", payload)

    def test_updates_cpu_threads_via_app_config_endpoint(self) -> None:
        payload = json.dumps({"cpu_threads": 2}).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/app-config/cpu-threads",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request) as response:
            updated = json.loads(response.read().decode("utf-8"))

        self.assertEqual(updated["cpu_threads"], 2)

    def test_updates_inference_device_via_app_config_endpoint(self) -> None:
        payload = json.dumps({"inference_device": "cpu"}).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/app-config/inference-device",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request) as response:
            updated = json.loads(response.read().decode("utf-8"))

        self.assertEqual(updated["inference_device"], "cpu")
        self.assertEqual(updated["resolved_inference_device"], "cpu")

    def test_rejects_cuda_inference_device_when_unavailable(self) -> None:
        self.server.gpu_info_provider = lambda: {"available": False, "name": None}
        payload = json.dumps({"inference_device": "cuda"}).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/app-config/inference-device",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with self.assertRaises(HTTPError) as context:
            urlopen(request)

        self.assertEqual(context.exception.code, 400)
        self.assertIn("CUDA GPU is not available", context.exception.read().decode("utf-8"))

    def test_updates_emotion_enabled_via_app_config_endpoint(self) -> None:
        payload = json.dumps({"emotion_enabled": False}).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/app-config/emotion",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request) as response:
            updated = json.loads(response.read().decode("utf-8"))

        self.assertFalse(updated["emotion_enabled"])
        self.assertFalse(self.server.runtime_pipeline.emotion_enabled)

    def test_serves_segment_audio_file_when_present(self) -> None:
        task_dir = self.store.base_path / "meeting" / "task-audio"
        task_dir.mkdir(parents=True, exist_ok=True)
        task_payload = {
            "task_id": "task-audio",
            "project_name": "meeting",
            "source_filename": "meeting.wav",
            "source_type": "audio",
            "duration_seconds": 3.0,
            "status": "completed",
            "created_at": "2026-04-23T12:00:00",
            "started_at": None,
            "finished_at": None,
            "error_message": None,
            "artifacts": {
                "source_path": str(self.root / "input" / "meeting" / "meeting.wav"),
                "transcript_json_path": str(task_dir / "transcript.json"),
            },
            "runtime_summary": {
                "current_stage": "completed",
                "vad_segments": 0,
                "asr_batches": 0,
                "asr_segments": 0,
                "diarization_segments": 0,
                "emotion_segments": 0,
                "fallback_used": False,
                "models": {},
            },
            "execution_log": [],
        }
        (task_dir / "task.json").write_text(json.dumps(task_payload), encoding="utf-8")
        segments_dir = task_dir / "segments"
        segments_dir.mkdir(parents=True, exist_ok=True)
        segment_path = segments_dir / "segment-0001.wav"
        segment_bytes = b"RIFFdemo-wave"
        segment_path.write_bytes(segment_bytes)

        with urlopen(f"{self.base_url}/api/tasks/task-audio/segments/seg-0001/audio") as response:
            payload = response.read()
            content_type = response.headers.get("Content-Type", "")

        self.assertEqual(payload, segment_bytes)
        self.assertIn("audio", content_type)

    def test_serves_export_file_when_present(self) -> None:
        task_dir = self.store.base_path / "meeting" / "task-export"
        task_dir.mkdir(parents=True, exist_ok=True)
        task_payload = {
            "task_id": "task-export",
            "project_name": "meeting",
            "source_filename": "meeting.wav",
            "source_type": "audio",
            "duration_seconds": 3.0,
            "status": "completed",
            "created_at": "2026-04-23T12:00:00",
            "started_at": None,
            "finished_at": None,
            "error_message": None,
            "artifacts": {
                "source_path": str(self.root / "input" / "meeting" / "meeting.wav"),
                "transcript_json_path": str(task_dir / "transcript.json"),
            },
            "runtime_summary": {
                "current_stage": "completed",
                "vad_segments": 0,
                "asr_batches": 0,
                "asr_segments": 0,
                "diarization_segments": 0,
                "emotion_segments": 0,
                "fallback_used": False,
                "models": {},
            },
            "execution_log": [],
        }
        (task_dir / "task.json").write_text(json.dumps(task_payload), encoding="utf-8")
        export_bytes = b"demo transcript"
        (task_dir / "transcript.txt").write_bytes(export_bytes)

        with urlopen(f"{self.base_url}/api/tasks/task-export/exports/txt") as response:
            payload = response.read()
            content_type = response.headers.get("Content-Type", "")

        self.assertEqual(payload, export_bytes)
        self.assertIn("text/plain", content_type)

    def test_open_output_folder_uses_task_directory(self) -> None:
        opened_paths = []
        task_dir = self.store.base_path / "meeting" / "task-open"
        task_dir.mkdir(parents=True, exist_ok=True)
        task_payload = {
            "task_id": "task-open",
            "project_name": "meeting",
            "source_filename": "meeting.wav",
            "source_type": "audio",
            "duration_seconds": 3.0,
            "status": "completed",
            "created_at": "2026-04-23T12:00:00",
            "started_at": None,
            "finished_at": None,
            "error_message": None,
            "artifacts": {
                "source_path": str(self.root / "input" / "meeting" / "meeting.wav"),
                "transcript_json_path": str(task_dir / "transcript.json"),
            },
            "runtime_summary": {
                "current_stage": "completed",
                "vad_segments": 0,
                "asr_batches": 0,
                "asr_segments": 0,
                "diarization_segments": 0,
                "emotion_segments": 0,
                "fallback_used": False,
                "models": {},
            },
            "execution_log": [],
        }
        (task_dir / "task.json").write_text(json.dumps(task_payload), encoding="utf-8")
        self.server.folder_opener = opened_paths.append
        request = Request(
            f"{self.base_url}/api/tasks/task-open/open-output-folder",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request) as response:
            payload = json.loads(response.read().decode("utf-8"))

        self.assertEqual(opened_paths, [task_dir])
        self.assertEqual(payload["path"], str(task_dir))

    def test_create_and_fetch_task_via_json_api(self) -> None:
        payload = json.dumps(
            {
                "task_id": "task-001",
                "source_filename": "meeting.mp4",
                "source_type": "video",
                "duration_seconds": 120.0,
                "source_path": "tasks/task-001/source.mp4",
            }
        ).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/tasks",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            created = json.loads(response.read().decode("utf-8"))

        self.assertEqual(created["task_id"], "task-001")
        self.assertEqual(created["status"], "uploaded")

        with urlopen(f"{self.base_url}/api/tasks") as response:
            listed = json.loads(response.read().decode("utf-8"))
        self.assertEqual(len(listed), 1)

        with urlopen(f"{self.base_url}/api/tasks/task-001") as response:
            task = json.loads(response.read().decode("utf-8"))
        self.assertEqual(task["source_filename"], "meeting.mp4")

    def test_result_endpoint_returns_404_when_missing(self) -> None:
        try:
            urlopen(f"{self.base_url}/api/tasks/missing/result")
        except HTTPError as exc:
            self.assertEqual(exc.code, 404)
        else:
            self.fail("Expected HTTP 404")


if __name__ == "__main__":
    unittest.main()
