import json
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from backend.src.exporters.json_exporter import write_json_export
from backend.src.exporters.srt_exporter import write_srt_export
from backend.src.exporters.txt_exporter import write_txt_export


class ExporterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-exporters") / str(uuid4())
        self.root.mkdir(parents=True, exist_ok=False)
        self.segments = [
            {
                "segment_id": "seg-0001",
                "start": 0.0,
                "end": 1.5,
                "speaker_id": "SPEAKER_01",
                "text": "hello",
                "emotion": "neutral",
            },
            {
                "segment_id": "seg-0002",
                "start": 2.0,
                "end": 3.0,
                "speaker_id": "SPEAKER_02",
                "text": "world",
                "emotion": "positive",
            },
        ]

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_write_txt_export_renders_transcript_lines(self) -> None:
        output_path = write_txt_export(self.root, self.segments)
        content = output_path.read_text(encoding="utf-8")

        self.assertEqual(output_path.name, "transcript.txt")
        self.assertIn("[0.0-1.5] [SPEAKER_01] hello", content)
        self.assertIn("[2.0-3.0] [SPEAKER_02] world", content)

    def test_write_json_export_serializes_segments(self) -> None:
        output_path = write_json_export(self.root, self.segments)
        payload = json.loads(output_path.read_text(encoding="utf-8"))

        self.assertEqual(output_path.name, "transcript.json")
        self.assertEqual(payload[0]["segment_id"], "seg-0001")
        self.assertEqual(payload[1]["emotion"], "positive")

    def test_write_srt_export_renders_subtitle_blocks(self) -> None:
        output_path = write_srt_export(self.root, self.segments)
        content = output_path.read_text(encoding="utf-8")

        self.assertEqual(output_path.name, "transcript.srt")
        self.assertIn("1\n00:00:00,000 --> 00:00:01,500\n[SPEAKER_01] hello", content)
        self.assertIn("2\n00:00:02,000 --> 00:00:03,000\n[SPEAKER_02] world", content)


if __name__ == "__main__":
    unittest.main()
