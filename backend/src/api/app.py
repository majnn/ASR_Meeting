from __future__ import annotations

from backend.src.api.routes.tasks import TaskRoutes
from backend.src.storage.task_store import FileSystemTaskStore


class ApiApp:
    def __init__(self, task_routes: TaskRoutes) -> None:
        self.task_routes = task_routes


def create_app(store: FileSystemTaskStore) -> ApiApp:
    return ApiApp(TaskRoutes(store))
