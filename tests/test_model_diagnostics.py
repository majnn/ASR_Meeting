import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.src.config import AppConfig
from backend.src.model_diagnostics import build_model_diagnostics


class ModelDiagnosticsTests(unittest.TestCase):
    def test_build_model_diagnostics_reports_cache_and_missing_models(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = root / "modelscope-cache"
            nano_path = cache / "models" / "FunAudioLLM" / "Fun-ASR-Nano-2512"
            nano_path.mkdir(parents=True)
            config = AppConfig(
                host="127.0.0.1",
                port=8000,
                input_dir=root / "input",
                result_dir=root / "result",
                runtime_tasks_dir=root / "result",
                frontend_dir=root / "frontend" / "src",
                modelscope_cache=cache,
                funasr_model_name="FunAudioLLM/Fun-ASR-Nano-2512",
                funasr_cpu_threads=4,
                asr_vad_model_name="fsmn-vad",
                asr_batch_max_seconds=20.0,
                diarization_model_name="cam++",
                diarization_vad_model_name="fsmn-vad",
                emotion_model_name="emotion2vec_plus_base",
                emotion_enabled=True,
            )

            diagnostics = build_model_diagnostics(config)

            self.assertEqual(diagnostics["cache_dir"], str(cache))
            self.assertEqual(diagnostics["configured_models"]["asr"], "FunAudioLLM/Fun-ASR-Nano-2512")
            self.assertIn("asr_vad", diagnostics["missing_models"])
            self.assertIn("diarization", diagnostics["missing_models"])
            self.assertNotIn("asr", diagnostics["missing_models"])
            self.assertFalse(diagnostics["ready"])


if __name__ == "__main__":
    unittest.main()
