from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Callable


def normalized_audio_path(task_dir: Path, source_name: str) -> Path:
    _ = source_name
    return task_dir / "normalized.wav"


def build_normalize_command(*, source_path: Path, target_path: Path) -> list[str]:
    return [
        "ffmpeg",
        "-y",
        "-i",
        source_path.as_posix(),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        target_path.as_posix(),
    ]


def subprocess_creationflags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform.startswith("win") else 0


def hidden_subprocess_startupinfo() -> subprocess.STARTUPINFO | None:
    if not sys.platform.startswith("win") or not hasattr(subprocess, "STARTUPINFO"):
        return None
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
    startupinfo.wShowWindow = 0
    return startupinfo


def run_normalize_command(command: list[str]) -> Path:
    subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess_creationflags(),
        startupinfo=hidden_subprocess_startupinfo(),
    )
    return Path(command[-1])


def normalize_media(
    *,
    source_path: Path,
    task_dir: Path,
    runner: Callable[[list[str]], Path] | None = None,
) -> Path:
    target_path = normalized_audio_path(task_dir, source_path.name)
    command = build_normalize_command(source_path=source_path, target_path=target_path)
    active_runner = runner or run_normalize_command
    return active_runner(command)
