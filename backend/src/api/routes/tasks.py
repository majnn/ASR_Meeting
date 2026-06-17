from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path, PureWindowsPath

from backend.src.domain.models import ArtifactManifest, RuntimeSummary, TaskRecord, TaskStatus
from backend.src.storage.task_store import FileSystemTaskStore


class TaskRoutes:
    def __init__(self, store: FileSystemTaskStore, input_root: Path | None = None) -> None:
        self.store = store
        self.input_root = Path(input_root) if input_root else self.store.base_path.parent / "input"
        self.input_root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def build_project_name(source_filename: str) -> str:
        stem = Path(source_filename).stem.strip().lower()
        slug = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")
        return slug or "untitled-project"

    @staticmethod
    def sanitize_source_filename(source_filename: str) -> str:
        normalized = source_filename.strip()
        if not normalized:
            raise ValueError("Invalid source filename")
        if "/" in normalized or "\\" in normalized:
            raise ValueError("Invalid source filename")
        if Path(normalized).is_absolute() or PureWindowsPath(normalized).is_absolute() or PureWindowsPath(normalized).drive:
            raise ValueError("Invalid source filename")
        if normalized in {".", ".."} or Path(normalized).name != normalized:
            raise ValueError("Invalid source filename")
        return normalized

    def create_task(
        self,
        *,
        task_id: str,
        source_filename: str,
        source_type: str,
        duration_seconds: float,
        source_path: str,
    ) -> dict[str, object]:
        source_filename = self.sanitize_source_filename(source_filename)
        project_name = self.build_project_name(source_filename)
        record = TaskRecord(
            task_id=task_id,
            project_name=project_name,
            source_filename=source_filename,
            source_type=source_type,
            duration_seconds=duration_seconds,
            status=TaskStatus.UPLOADED,
            created_at=datetime.now(),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(source_path=source_path),
            runtime_summary=RuntimeSummary(
                current_stage=TaskStatus.UPLOADED.value,
                vad_segments=0,
                asr_batches=0,
                asr_segments=0,
                diarization_segments=0,
                emotion_segments=0,
                fallback_used=False,
                models={},
            ),
        )
        self.store.create_task(record)
        return record.to_dict()

    def create_task_from_upload(
        self,
        *,
        task_id: str,
        source_filename: str,
        source_type: str,
        duration_seconds: float,
        content: bytes,
    ) -> dict[str, object]:
        source_filename = self.sanitize_source_filename(source_filename)
        project_name = self.build_project_name(source_filename)
        task_dir = self.store.task_dir_for(task_id, project_name)
        task_dir.mkdir(parents=True, exist_ok=True)
        project_input_dir = self.input_root / project_name
        project_input_dir.mkdir(parents=True, exist_ok=True)
        source_path = project_input_dir / source_filename
        try:
            source_path.resolve().relative_to(project_input_dir.resolve())
        except ValueError as exc:
            raise ValueError("Invalid source filename") from exc
        source_path.write_bytes(content)
        record = TaskRecord(
            task_id=task_id,
            project_name=project_name,
            source_filename=source_filename,
            source_type=source_type,
            duration_seconds=duration_seconds,
            status=TaskStatus.UPLOADED,
            created_at=datetime.now(),
            started_at=None,
            finished_at=None,
            error_message=None,
            artifacts=ArtifactManifest(source_path=str(source_path)),
            runtime_summary=RuntimeSummary(
                current_stage=TaskStatus.UPLOADED.value,
                vad_segments=0,
                asr_batches=0,
                asr_segments=0,
                diarization_segments=0,
                emotion_segments=0,
                fallback_used=False,
                models={},
            ),
        )
        self.store.create_task(record)
        return record.to_dict()

    def list_tasks(self) -> list[dict[str, object]]:
        return [task.to_dict() for task in self.store.list_tasks()]

    def get_task(self, task_id: str) -> dict[str, object]:
        return self.store.load_task(task_id).to_dict()

    def get_result(self, task_id: str) -> list[dict[str, object]]:
        result_path = self.store.task_dir_for(task_id) / "result.json"
        with result_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def download_export(self, task_id: str, export_kind: str) -> str:
        task = self.store.load_task(task_id)
        task_dir = self.store.task_dir_for(task_id, task.project_name)
        if export_kind == "txt":
            txt_path = task_dir / "transcript.txt"
            if txt_path.exists():
                return str(txt_path)
        if export_kind == "json" and task.artifacts.transcript_json_path:
            return task.artifacts.transcript_json_path
        raise FileNotFoundError(f"No export registered for kind: {export_kind}")

    def output_folder(self, task_id: str) -> Path:
        task = self.store.load_task(task_id)
        return self.store.task_dir_for(task_id, task.project_name)
