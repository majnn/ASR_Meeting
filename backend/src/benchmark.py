from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence


MEDIA_EXTENSIONS = {
    ".aac",
    ".flac",
    ".m4a",
    ".mp3",
    ".mp4",
    ".wav",
}

VIDEO_EXTENSIONS = {".mp4"}


def write_benchmark_manifest(input_dir: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "benchmark-manifest.jsonl"
    rows = [
        _build_manifest_row(input_dir, path)
        for path in sorted(input_dir.rglob("*"))
        if path.is_file() and path.suffix.lower() in MEDIA_EXTENSIONS
    ]
    manifest_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=True) for row in rows),
        encoding="utf-8",
    )
    return manifest_path


def _build_manifest_row(input_dir: Path, path: Path) -> dict[str, object]:
    relative_path = path.relative_to(input_dir).as_posix()
    source_type = "video" if path.suffix.lower() in VIDEO_EXTENSIONS else "audio"
    return {
        "relative_path": relative_path,
        "source_path": str(path),
        "source_type": source_type,
        "status": "pending",
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a benchmark media manifest.")
    parser.add_argument("input_dir")
    parser.add_argument("output_dir")
    args = parser.parse_args(argv)
    manifest_path = write_benchmark_manifest(Path(args.input_dir), Path(args.output_dir))
    print(manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
