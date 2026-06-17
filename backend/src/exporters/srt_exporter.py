from __future__ import annotations

from pathlib import Path


def write_srt_export(output_dir: Path, segments: list[dict[str, object]]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "transcript.srt"
    blocks = [
        _render_block(index, segment)
        for index, segment in enumerate(segments, start=1)
    ]
    target.write_text("\n\n".join(blocks), encoding="utf-8")
    return target


def _render_block(index: int, segment: dict[str, object]) -> str:
    start = _format_srt_time(float(segment.get("start", 0.0)))
    end = _format_srt_time(float(segment.get("end", 0.0)))
    speaker = str(segment.get("speaker_id", "SPEAKER_01"))
    text = str(segment.get("text", ""))
    return f"{index}\n{start} --> {end}\n[{speaker}] {text}"


def _format_srt_time(seconds: float) -> str:
    total_ms = max(int(round(seconds * 1000)), 0)
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
