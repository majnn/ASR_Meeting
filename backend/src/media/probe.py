from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(slots=True)
class MediaProbeResult:
    source_path: str
    source_type: str
    duration_seconds: float
    container: str
    audio_codec: str | None
    sample_rate: int | None
    channels: int | None


def parse_ffprobe_json(payload: dict[str, object]) -> MediaProbeResult:
    format_payload = payload.get("format", {})
    streams = payload.get("streams", [])
    audio_stream = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
    has_video = any(stream.get("codec_type") == "video" for stream in streams)
    format_name = str(format_payload.get("format_name", "unknown"))
    container = format_name.split(",")[0]
    return MediaProbeResult(
        source_path=str(format_payload.get("filename", "")),
        source_type="video" if has_video else "audio",
        duration_seconds=float(format_payload.get("duration", 0.0)),
        container=container,
        audio_codec=str(audio_stream.get("codec_name")) if audio_stream and audio_stream.get("codec_name") else None,
        sample_rate=int(audio_stream["sample_rate"]) if audio_stream and audio_stream.get("sample_rate") else None,
        channels=int(audio_stream["channels"]) if audio_stream and audio_stream.get("channels") is not None else None,
    )


def subprocess_creationflags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform.startswith("win") else 0


def hidden_subprocess_startupinfo() -> subprocess.STARTUPINFO | None:
    if not sys.platform.startswith("win") or not hasattr(subprocess, "STARTUPINFO"):
        return None
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
    startupinfo.wShowWindow = 0
    return startupinfo


def run_probe_command(command: list[str]) -> str:
    completed = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess_creationflags(),
        startupinfo=hidden_subprocess_startupinfo(),
    )
    return completed.stdout


def probe_media(source_path: Path, runner: Callable[[list[str]], str] | None = None) -> MediaProbeResult:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(source_path),
    ]
    active_runner = runner or run_probe_command
    output = active_runner(command)
    return parse_ffprobe_json(json.loads(output))
