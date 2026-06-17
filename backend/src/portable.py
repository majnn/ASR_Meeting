from __future__ import annotations

import os
import sys
from pathlib import Path

from backend.src.main import main as run_server


def portable_app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def configure_portable_environment(app_root: Path, *, cpu_count: int | None = None) -> None:
    cpu_threads = cpu_count or os.cpu_count() or 1
    os.environ.setdefault("ASR_MEETING_HOST", "127.0.0.1")
    os.environ.setdefault("ASR_MEETING_PORT", "8000")
    os.environ.setdefault("ASR_MEETING_INPUT_DIR", str(app_root / "input"))
    os.environ.setdefault("ASR_MEETING_RESULT_DIR", str(app_root / "result"))
    os.environ.setdefault("ASR_MEETING_FRONTEND_DIR", str(app_root / "frontend" / "src"))
    os.environ.setdefault("MODELSCOPE_CACHE", str(app_root / "models" / "modelscope-cache"))
    os.environ.setdefault("FUNASR_MODEL_NAME", "FunAudioLLM/Fun-ASR-Nano-2512")
    os.environ.setdefault("FUNASR_CPU_THREADS", str(cpu_threads))
    os.environ.setdefault("ASR_BATCH_MAX_SECONDS", "45")
    os.environ.setdefault("ASR_MEETING_ENABLE_EMOTION", "true")

    ffmpeg_dir = app_root / "ffmpeg"
    if ffmpeg_dir.exists():
        os.environ["PATH"] = f"{ffmpeg_dir}{os.pathsep}{os.environ.get('PATH', '')}"


def should_open_browser() -> bool:
    return os.environ.get("ASR_MEETING_OPEN_BROWSER", "true").strip().lower() not in {"0", "false", "no", "off"}


def main() -> None:
    app_root = portable_app_root()
    configure_portable_environment(app_root)
    run_server(project_root=app_root, open_browser=should_open_browser())


if __name__ == "__main__":
    main()
