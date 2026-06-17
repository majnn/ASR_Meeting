import os
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.src.portable import configure_portable_environment, portable_app_root, should_open_browser


class PortableRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.keys = [
            "ASR_MEETING_HOST",
            "ASR_MEETING_PORT",
            "ASR_MEETING_INPUT_DIR",
            "ASR_MEETING_RESULT_DIR",
            "ASR_MEETING_FRONTEND_DIR",
            "FUNASR_MODEL_NAME",
            "FUNASR_CPU_THREADS",
            "ASR_BATCH_MAX_SECONDS",
            "ASR_MEETING_ENABLE_EMOTION",
            "MODELSCOPE_CACHE",
            "PATH",
            "ASR_MEETING_OPEN_BROWSER",
        ]
        self.previous = {key: os.environ.get(key) for key in self.keys}

    def tearDown(self) -> None:
        for key, value in self.previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_configure_portable_environment_sets_folder_defaults(self) -> None:
        app_root = Path("D:/portable/ASR Meeting")

        configure_portable_environment(app_root, cpu_count=12)

        self.assertEqual(os.environ["ASR_MEETING_HOST"], "127.0.0.1")
        self.assertEqual(os.environ["ASR_MEETING_PORT"], "8000")
        self.assertEqual(os.environ["ASR_MEETING_INPUT_DIR"], str(app_root / "input"))
        self.assertEqual(os.environ["ASR_MEETING_RESULT_DIR"], str(app_root / "result"))
        self.assertEqual(os.environ["ASR_MEETING_FRONTEND_DIR"], str(app_root / "frontend" / "src"))
        self.assertEqual(os.environ["MODELSCOPE_CACHE"], str(app_root / "models" / "modelscope-cache"))
        self.assertEqual(os.environ["FUNASR_MODEL_NAME"], "FunAudioLLM/Fun-ASR-Nano-2512")
        self.assertEqual(os.environ["FUNASR_CPU_THREADS"], "12")
        self.assertEqual(os.environ["ASR_BATCH_MAX_SECONDS"], "45")
        self.assertEqual(os.environ["ASR_MEETING_ENABLE_EMOTION"], "true")

    def test_configure_portable_environment_preserves_user_overrides(self) -> None:
        app_root = Path("D:/portable/ASR Meeting")
        os.environ["ASR_MEETING_PORT"] = "8811"
        os.environ["FUNASR_CPU_THREADS"] = "4"

        configure_portable_environment(app_root, cpu_count=12)

        self.assertEqual(os.environ["ASR_MEETING_PORT"], "8811")
        self.assertEqual(os.environ["FUNASR_CPU_THREADS"], "4")

    def test_configure_portable_environment_adds_ffmpeg_to_path_when_present(self) -> None:
        app_root = Path("D:/portable/ASR Meeting")
        os.environ["PATH"] = "C:/Windows/System32"

        with patch.object(Path, "exists", return_value=True):
            configure_portable_environment(app_root, cpu_count=2)

        self.assertTrue(os.environ["PATH"].startswith(str(app_root / "ffmpeg")))

    def test_portable_app_root_uses_executable_folder_when_frozen(self) -> None:
        executable = Path("D:/portable/ASR Meeting/ASR Meeting.exe")

        with patch("sys.frozen", True, create=True), patch("sys.executable", str(executable)):
            self.assertEqual(portable_app_root(), executable.parent)

    def test_should_open_browser_defaults_to_true_and_accepts_false_override(self) -> None:
        os.environ.pop("ASR_MEETING_OPEN_BROWSER", None)
        self.assertTrue(should_open_browser())

        os.environ["ASR_MEETING_OPEN_BROWSER"] = "false"
        self.assertFalse(should_open_browser())


if __name__ == "__main__":
    unittest.main()
