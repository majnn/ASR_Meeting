from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Callable

from backend.src.domain.models import TaskStatus
from backend.src.storage.task_store import FileSystemTaskStore


class PipelineOrchestrator:
    def __init__(
        self,
        *,
        store: FileSystemTaskStore,
        stage_runner: Callable[[str], list[dict[str, object]]],
    ) -> None:
        self.store = store
        self.stage_runner = stage_runner

    def run_task(self, task_id: str) -> list[dict[str, object]]:
        started_at = datetime.now()
        self.store.update_status(task_id, TaskStatus.TRANSCRIBING, started_at=started_at)
        try:
            result = self.stage_runner(task_id)
            self._write_result(task_id, result)
            self.store.update_status(task_id, TaskStatus.COMPLETED, finished_at=datetime.now())
            return result
        except Exception as exc:
            self.store.update_status(task_id, TaskStatus.FAILED, error_message=str(exc), finished_at=datetime.now())
            raise

    def _write_result(self, task_id: str, result: list[dict[str, object]]) -> None:
        record = self.store.load_task(task_id)
        task_dir = self.store.task_dir_for(task_id, record.project_name)
        result_path = task_dir / "result.json"
        with result_path.open("w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=True, indent=2)
