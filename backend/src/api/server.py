from __future__ import annotations

import json
import mimetypes
import os
import subprocess
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlparse

from backend.src.api.routes.tasks import TaskRoutes
from backend.src.config import get_gpu_info, resolve_inference_device
from backend.src.pipeline.runtime import LocalRuntimePipeline
from backend.src.storage.task_store import FileSystemTaskStore


class LocalAppServer:
    def __init__(
        self,
        *,
        host: str,
        port: int,
        task_store: FileSystemTaskStore,
        frontend_root: Path,
        input_root: Path | None = None,
        runtime_pipeline: LocalRuntimePipeline | None = None,
        app_config: dict[str, object] | None = None,
        folder_opener: Callable[[Path], None] | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.task_routes = TaskRoutes(task_store, input_root=input_root)
        self.runtime_pipeline = runtime_pipeline or LocalRuntimePipeline(task_store)
        self.frontend_root = Path(frontend_root)
        default_input_root = Path(input_root) if input_root else task_store.base_path.parent / "input"
        self.app_config = app_config or {
            "mode": "offline-cpu",
            "pipeline": "Probe -> Normalize -> VAD -> ASR -> Spk -> Emotion",
            "model_name": "funasr-placeholder",
            "cpu_threads": 1,
            "inference_device": "cpu",
            "resolved_inference_device": "cpu",
            "gpu_available": False,
            "gpu_name": None,
            "input_dir": default_input_root.as_posix(),
            "result_dir": task_store.base_path.as_posix(),
            "modelscope_cache": "",
            "real_asr_enabled": False,
            "emotion_enabled": True,
        }
        self.folder_opener = folder_opener or self._open_folder_with_system
        self.gpu_info_provider = get_gpu_info
        self._httpd: ThreadingHTTPServer | None = None
        self.base_url = f"http://{host}:{port}"

    def start(self) -> None:
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                try:
                    server._handle_get(self)
                except Exception as exc:  # pragma: no cover - safety net for local server threads
                    server._send_text(self, HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal server error: {exc}")

            def do_POST(self) -> None:  # noqa: N802
                try:
                    server._handle_post(self)
                except Exception as exc:  # pragma: no cover - safety net for local server threads
                    server._send_text(self, HTTPStatus.INTERNAL_SERVER_ERROR, f"Internal server error: {exc}")

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
                return

        self._httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        self.base_url = f"http://{self.host}:{self._httpd.server_port}"
        self._httpd.serve_forever()

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None

    def _handle_get(self, handler: BaseHTTPRequestHandler) -> None:
        parsed = urlparse(handler.path)
        path = parsed.path

        if path == "/api/tasks":
            self._send_json(handler, self.task_routes.list_tasks())
            return

        if path == "/api/app-config":
            self._send_json(handler, self.app_config)
            return

        if path.startswith("/api/tasks/"):
            parts = [part for part in path.split("/") if part]
            if len(parts) == 3:
                task_id = parts[2]
                try:
                    self._send_json(handler, self.task_routes.get_task(task_id))
                except FileNotFoundError:
                    self._send_text(handler, HTTPStatus.NOT_FOUND, "Task not found")
                return
            if len(parts) == 4 and parts[3] == "result":
                task_id = parts[2]
                try:
                    self._send_json(handler, self.task_routes.get_result(task_id))
                except FileNotFoundError:
                    self._send_text(handler, HTTPStatus.NOT_FOUND, "Result not found")
                return
            if len(parts) == 5 and parts[3] == "exports":
                task_id = parts[2]
                export_kind = parts[4]
                try:
                    export_path = Path(self.task_routes.download_export(task_id, export_kind))
                except FileNotFoundError:
                    self._send_text(handler, HTTPStatus.NOT_FOUND, "Export not found")
                    return
                content_type = "application/json; charset=utf-8" if export_kind == "json" else "text/plain; charset=utf-8"
                self._send_file(handler, export_path, content_type=content_type, as_attachment=True)
                return
            if len(parts) == 6 and parts[3] == "segments" and parts[5] == "audio":
                task_id = parts[2]
                segment_id = parts[4]
                segment_path = self._segment_audio_path(task_id, segment_id)
                if not segment_path.exists() or not segment_path.is_file():
                    self._send_text(handler, HTTPStatus.NOT_FOUND, "Segment audio not found")
                    return
                self._send_file(handler, segment_path, content_type="audio/wav")
                return

        self._serve_frontend_file(handler, path)

    def _handle_post(self, handler: BaseHTTPRequestHandler) -> None:
        parsed = urlparse(handler.path)
        length = int(handler.headers.get("Content-Length", "0"))
        body = handler.rfile.read(length) if length else b"{}"

        if parsed.path == "/api/tasks":
            payload = json.loads(body.decode("utf-8"))
            result = self.task_routes.create_task(
                task_id=str(payload["task_id"]),
                source_filename=str(payload["source_filename"]),
                source_type=str(payload["source_type"]),
                duration_seconds=float(payload["duration_seconds"]),
                source_path=str(payload["source_path"]),
            )
            self._send_json(handler, result, status=HTTPStatus.CREATED)
            return

        if parsed.path == "/api/tasks/upload":
            encoded_file_name = handler.headers.get("X-File-Name-Encoded")
            source_filename = unquote(encoded_file_name) if encoded_file_name else handler.headers["X-File-Name"]
            result = self.task_routes.create_task_from_upload(
                task_id=handler.headers["X-Task-Id"],
                source_filename=source_filename,
                source_type=handler.headers.get("X-Source-Type", "audio"),
                duration_seconds=float(handler.headers.get("X-Duration-Seconds", "0")),
                content=body,
            )
            self._send_json(handler, result, status=HTTPStatus.CREATED)
            return

        if parsed.path == "/api/app-config/cpu-threads":
            payload = json.loads(body.decode("utf-8"))
            cpu_threads = max(1, int(payload.get("cpu_threads", 1)))
            self.runtime_pipeline.update_cpu_threads(cpu_threads)
            self.app_config["cpu_threads"] = cpu_threads
            self._send_json(handler, self.app_config)
            return

        if parsed.path == "/api/app-config/inference-device":
            payload = json.loads(body.decode("utf-8"))
            requested_device = str(payload.get("inference_device", "cpu")).strip().lower() or "cpu"
            if requested_device not in {"cpu", "cuda", "auto"}:
                self._send_text(handler, HTTPStatus.BAD_REQUEST, "Invalid inference device")
                return
            gpu_info = self.gpu_info_provider()
            try:
                resolved_device = resolve_inference_device(requested_device, gpu_info)
            except RuntimeError as exc:
                self._send_text(handler, HTTPStatus.BAD_REQUEST, str(exc))
                return
            self.runtime_pipeline.update_inference_device(resolved_device)
            self.app_config["inference_device"] = requested_device
            self.app_config["resolved_inference_device"] = resolved_device
            self.app_config["gpu_available"] = bool(gpu_info.get("available"))
            self.app_config["gpu_name"] = gpu_info.get("name")
            self.app_config["mode"] = "offline-gpu" if resolved_device.startswith("cuda") else "offline-cpu"
            self._send_json(handler, self.app_config)
            return

        if parsed.path == "/api/app-config/emotion":
            payload = json.loads(body.decode("utf-8"))
            emotion_enabled = bool(payload.get("emotion_enabled", True))
            self.runtime_pipeline.update_emotion_enabled(emotion_enabled)
            self.app_config["emotion_enabled"] = emotion_enabled
            self.app_config["pipeline"] = (
                "Probe -> Normalize -> VAD -> ASR -> Spk -> Emotion -> Merge"
                if emotion_enabled
                else "Probe -> Normalize -> VAD -> ASR -> Spk -> Merge"
            )
            self._send_json(handler, self.app_config)
            return

        if parsed.path.startswith("/api/tasks/") and parsed.path.endswith("/run"):
            parts = [part for part in parsed.path.split("/") if part]
            if len(parts) == 4:
                task_id = parts[2]
                try:
                    result = self.runtime_pipeline.run_task(task_id)
                except FileNotFoundError:
                    self._send_text(handler, HTTPStatus.NOT_FOUND, "Task not found")
                    return
                self._send_json(handler, result)
                return

        if parsed.path.startswith("/api/tasks/") and parsed.path.endswith("/open-output-folder"):
            parts = [part for part in parsed.path.split("/") if part]
            if len(parts) == 4:
                task_id = parts[2]
                try:
                    output_folder = self.task_routes.output_folder(task_id)
                except FileNotFoundError:
                    self._send_text(handler, HTTPStatus.NOT_FOUND, "Task not found")
                    return
                self.folder_opener(output_folder)
                self._send_json(handler, {"path": str(output_folder)})
                return

        self._send_text(handler, HTTPStatus.NOT_FOUND, "Not found")

    def _serve_frontend_file(self, handler: BaseHTTPRequestHandler, path: str) -> None:
        target = self.frontend_root / ("index.html" if path in {"", "/"} else path.lstrip("/"))
        if not target.exists() or not target.is_file():
            self._send_text(handler, HTTPStatus.NOT_FOUND, "Not found")
            return

        content_type, _ = mimetypes.guess_type(target.name)
        self._send_file(handler, target, content_type=content_type or "text/plain; charset=utf-8")

    def _segment_audio_path(self, task_id: str, segment_id: str) -> Path:
        normalized_segment_id = segment_id.replace("seg-", "segment-", 1)
        task = self.task_routes.store.load_task(task_id)
        return self.task_routes.store.task_dir_for(task_id, task.project_name) / "segments" / f"{normalized_segment_id}.wav"

    @staticmethod
    def _open_folder_with_system(target: Path) -> None:
        resolved = target.resolve()
        if sys.platform == "win32":
            os.startfile(resolved)  # type: ignore[attr-defined]
            return
        command = ["open", str(resolved)] if sys.platform == "darwin" else ["xdg-open", str(resolved)]
        subprocess.Popen(command)  # noqa: S603

    def _send_file(
        self,
        handler: BaseHTTPRequestHandler,
        target: Path,
        *,
        content_type: str,
        as_attachment: bool = False,
        status: HTTPStatus = HTTPStatus.OK,
    ) -> None:
        body = target.read_bytes()
        handler.send_response(status)
        handler.send_header("Content-Type", content_type)
        if as_attachment:
            handler.send_header("Content-Disposition", f'attachment; filename="{target.name}"')
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    def _send_json(self, handler: BaseHTTPRequestHandler, payload: Any, *, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    def _send_text(self, handler: BaseHTTPRequestHandler, status: HTTPStatus, message: str) -> None:
        body = message.encode("utf-8")
        handler.send_response(status)
        handler.send_header("Content-Type", "text/plain; charset=utf-8")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)
