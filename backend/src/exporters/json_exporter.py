from __future__ import annotations

import json
from pathlib import Path


def write_json_export(output_dir: Path, segments: list[dict[str, object]]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "transcript.json"
    target.write_text(json.dumps(segments, ensure_ascii=True, indent=2), encoding="utf-8")
    return target
