from __future__ import annotations

from pathlib import Path


def write_txt_export(output_dir: Path, segments: list[dict[str, object]]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "transcript.txt"
    lines = [
        f"[{segment['start']}-{segment['end']}] [{segment['speaker_id']}] {segment['text']}"
        for segment in segments
    ]
    target.write_text("\n".join(lines), encoding="utf-8")
    return target
