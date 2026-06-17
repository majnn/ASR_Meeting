from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path

from backend.src.domain.models import TaskRecord, TaskStatus


class FileSystemTaskStore:
    def __init__(self, base_path: Path) -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self._task_run_locks: dict[str, threading.Lock] = {}
        self._task_run_locks_guard = threading.Lock()

    def task_dir_for(self, task_id: str, project_name: str | None = None) -> Path:
        if project_name:
            return self.base_path / project_name / task_id
        task_file = self._task_file_for(task_id)
        return task_file.parent

    def create_task(self, record: TaskRecord) -> Path:
        task_dir = self.task_dir_for(record.task_id, record.project_name)
        task_dir.mkdir(parents=True, exist_ok=True)
        self._write_task(task_dir, record)
        return task_dir

    def save_task(self, record: TaskRecord) -> Path:
        return self.create_task(record)

    def update_status(
        self,
        task_id: str,
        status: TaskStatus,
        *,
        started_at: datetime | None = None,
        finished_at: datetime | None = None,
        error_message: str | None = None,
    ) -> TaskRecord:
        record = self.load_task(task_id)
        updated = TaskRecord(
            task_id=record.task_id,
            project_name=record.project_name,
            source_filename=record.source_filename,
            source_type=record.source_type,
            duration_seconds=record.duration_seconds,
            status=status,
            created_at=record.created_at,
            started_at=started_at if started_at is not None else record.started_at,
            finished_at=finished_at if finished_at is not None else record.finished_at,
            error_message=error_message if error_message is not None else record.error_message,
            artifacts=record.artifacts,
            execution_log=record.execution_log,
            runtime_summary=record.runtime_summary,
        )
        self._write_task(self.task_dir_for(task_id), updated)
        return updated

    def append_log(
        self,
        task_id: str,
        *,
        timestamp: str,
        level: str,
        stage: str,
        message: str,
    ) -> TaskRecord:
        record = self.load_task(task_id)
        updated = TaskRecord(
            task_id=record.task_id,
            project_name=record.project_name,
            source_filename=record.source_filename,
            source_type=record.source_type,
            duration_seconds=record.duration_seconds,
            status=record.status,
            created_at=record.created_at,
            started_at=record.started_at,
            finished_at=record.finished_at,
            error_message=record.error_message,
            artifacts=record.artifacts,
            execution_log=[
                *record.execution_log,
                {
                    "timestamp": timestamp,
                    "level": level,
                    "stage": stage,
                    "message": message,
                },
            ],
            runtime_summary=record.runtime_summary,
        )
        self._write_task(self.task_dir_for(task_id), updated)
        return updated

    def load_task(self, task_id: str) -> TaskRecord:
        task_file = self._task_file_for(task_id)
        with task_file.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return TaskRecord.from_dict(payload)

    def list_tasks(self) -> list[TaskRecord]:
        tasks = [
            TaskRecord.from_dict(json.loads(task_file.read_text(encoding="utf-8")))
            for task_file in self.base_path.glob("*/*/task.json")
        ]
        return sorted(tasks, key=lambda task: task.task_id)

    def acquire_task_run_lock(self, task_id: str) -> threading.Lock:
        with self._task_run_locks_guard:
            if task_id not in self._task_run_locks:
                self._task_run_locks[task_id] = threading.Lock()
            return self._task_run_locks[task_id]

    def _task_file_for(self, task_id: str) -> Path:
        matches = list(self.base_path.glob(f"*/{task_id}/task.json"))
        if not matches:
            raise FileNotFoundError(f"Task not found: {task_id}")
        return matches[0]

    def _write_task(self, task_dir: Path, record: TaskRecord) -> None:
        task_file = task_dir / "task.json"
        tmp_file = task_dir / f"task.json.{uuid.uuid4().hex}.tmp"
        try:
            with tmp_file.open("w", encoding="utf-8") as handle:
                json.dump(record.to_dict(), handle, ensure_ascii=True, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_file, task_file)
        finally:
            if tmp_file.exists():
                tmp_file.unlink()
