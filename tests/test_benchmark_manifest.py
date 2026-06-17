import json
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from backend.src.benchmark import main, write_benchmark_manifest


class BenchmarkManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-benchmark") / str(uuid4())
        self.input_dir = self.root / "input"
        self.output_dir = self.root / "output"
        self.input_dir.mkdir(parents=True, exist_ok=False)
        (self.input_dir / "meeting.wav").write_bytes(b"wav")
        (self.input_dir / "notes.txt").write_text("not audio", encoding="utf-8")
        nested = self.input_dir / "nested"
        nested.mkdir()
        (nested / "review.mp4").write_bytes(b"mp4")

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_write_benchmark_manifest_lists_supported_media_files(self) -> None:
        manifest_path = write_benchmark_manifest(self.input_dir, self.output_dir)
        rows = [
            json.loads(line)
            for line in manifest_path.read_text(encoding="utf-8").splitlines()
        ]

        self.assertEqual(manifest_path.name, "benchmark-manifest.jsonl")
        self.assertEqual([row["relative_path"] for row in rows], ["meeting.wav", "nested/review.mp4"])
        self.assertEqual(rows[0]["status"], "pending")
        self.assertEqual(rows[1]["source_type"], "video")

    def test_main_writes_manifest_from_cli_arguments(self) -> None:
        exit_code = main([str(self.input_dir), str(self.output_dir)])

        self.assertEqual(exit_code, 0)
        self.assertTrue((self.output_dir / "benchmark-manifest.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
