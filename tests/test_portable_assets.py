from pathlib import Path
import unittest


class PortableAssetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting")

    def test_build_script_packages_portable_runtime_assets(self) -> None:
        script = (self.root / "scripts" / "build_portable.ps1").read_text(encoding="utf-8")

        self.assertIn("backend.src.portable", script)
        self.assertIn("PyInstaller", script)
        self.assertIn("ASR Meeting", script)
        self.assertIn("frontend", script)
        self.assertIn("models", script)
        self.assertIn("input", script)
        self.assertIn("result", script)
        self.assertIn("ffmpeg", script)
        self.assertIn("Get-Command", script)
        self.assertIn("ffprobe.exe", script)

    def test_portable_readme_documents_double_click_flow(self) -> None:
        readme = (self.root / "docs" / "portable-build.md").read_text(encoding="utf-8")

        self.assertIn("ASR Meeting.exe", readme)
        self.assertIn("double-click", readme)
        self.assertIn("result", readme)
        self.assertIn("models", readme)


if __name__ == "__main__":
    unittest.main()
