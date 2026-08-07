import os
import shutil
import unittest
from pathlib import Path

from backend.src.config import AppConfig
from backend.src.main import _build_real_runner, _resolve_cached_model_reference


class AppConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_env = os.environ.copy()

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self.original_env)

    def test_from_env_uses_safe_defaults(self) -> None:
        project_root = Path("D:/088 Coding/ASR_Meeting")

        config = AppConfig.from_env(project_root)

        self.assertEqual(config.host, "127.0.0.1")
        self.assertEqual(config.port, 8000)
        self.assertEqual(config.input_dir, project_root / "input")
        self.assertEqual(config.result_dir, project_root / "result")
        self.assertEqual(config.runtime_tasks_dir, project_root / "result")
        self.assertEqual(config.modelscope_cache, project_root / "models" / "modelscope-cache")
        self.assertIsNone(config.funasr_model_name)
        self.assertEqual(config.funasr_cpu_threads, 1)
        self.assertEqual(config.inference_device, "cpu")
        self.assertEqual(config.asr_vad_model_name, "fsmn-vad")
        self.assertEqual(config.asr_batch_max_seconds, 20.0)
        self.assertEqual(config.diarization_model_name, "cam++")
        self.assertEqual(config.diarization_vad_model_name, "fsmn-vad")
        self.assertEqual(config.emotion_model_name, "emotion2vec_plus_base")
        self.assertTrue(config.emotion_enabled)

    def test_from_env_reads_real_runner_settings(self) -> None:
        os.environ["ASR_MEETING_HOST"] = "0.0.0.0"
        os.environ["ASR_MEETING_PORT"] = "9000"
        os.environ["ASR_MEETING_INPUT_DIR"] = "D:/088 Coding/ASR_Meeting/custom-input"
        os.environ["ASR_MEETING_RESULT_DIR"] = "D:/088 Coding/ASR_Meeting/custom-result"
        os.environ["MODELSCOPE_CACHE"] = "D:/088 Coding/ASR_Meeting/custom-models/custom-cache"
        os.environ["FUNASR_MODEL_NAME"] = "paraformer-zh"
        os.environ["FUNASR_CPU_THREADS"] = "4"
        os.environ["ASR_INFERENCE_DEVICE"] = "cuda"
        os.environ["ASR_VAD_MODEL_NAME"] = "custom-asr-vad"
        os.environ["ASR_BATCH_MAX_SECONDS"] = "12.5"
        os.environ["DIARIZATION_MODEL_NAME"] = "custom-cam"
        os.environ["DIARIZATION_VAD_MODEL_NAME"] = "custom-vad"
        os.environ["EMOTION_MODEL_NAME"] = "emotion2vec_plus_large"
        os.environ["ASR_MEETING_ENABLE_EMOTION"] = "false"

        config = AppConfig.from_env(Path("D:/088 Coding/ASR_Meeting"))

        self.assertEqual(config.host, "0.0.0.0")
        self.assertEqual(config.port, 9000)
        self.assertEqual(config.input_dir, Path("D:/088 Coding/ASR_Meeting/custom-input"))
        self.assertEqual(config.result_dir, Path("D:/088 Coding/ASR_Meeting/custom-result"))
        self.assertEqual(config.runtime_tasks_dir, Path("D:/088 Coding/ASR_Meeting/custom-result"))
        self.assertEqual(config.modelscope_cache, Path("D:/088 Coding/ASR_Meeting/custom-models/custom-cache"))
        self.assertEqual(config.funasr_model_name, "paraformer-zh")
        self.assertEqual(config.funasr_cpu_threads, 4)
        self.assertEqual(config.inference_device, "cuda")
        self.assertEqual(config.asr_vad_model_name, "custom-asr-vad")
        self.assertEqual(config.asr_batch_max_seconds, 12.5)
        self.assertEqual(config.diarization_model_name, "custom-cam")
        self.assertEqual(config.diarization_vad_model_name, "custom-vad")
        self.assertEqual(config.emotion_model_name, "emotion2vec_plus_large")
        self.assertFalse(config.emotion_enabled)

    def test_from_env_maps_model_alias_to_concrete_model(self) -> None:
        os.environ["ASR_MODEL_ALIAS"] = "sensevoice"

        config = AppConfig.from_env(Path("D:/088 Coding/ASR_Meeting"))

        self.assertEqual(config.funasr_model_name, "iic/SenseVoiceSmall")

    def test_explicit_model_name_overrides_model_alias(self) -> None:
        os.environ["ASR_MODEL_ALIAS"] = "sensevoice"
        os.environ["FUNASR_MODEL_NAME"] = "paraformer-zh"

        config = AppConfig.from_env(Path("D:/088 Coding/ASR_Meeting"))

        self.assertEqual(config.funasr_model_name, "paraformer-zh")

    def test_to_public_dict_exposes_emotion_and_speed_settings(self) -> None:
        os.environ["FUNASR_CPU_THREADS"] = "8"
        os.environ["ASR_BATCH_MAX_SECONDS"] = "45"
        os.environ["ASR_MEETING_ENABLE_EMOTION"] = "0"
        os.environ["ASR_INFERENCE_DEVICE"] = "auto"
        config = AppConfig.from_env(Path("D:/088 Coding/ASR_Meeting"))

        payload = config.to_public_dict()

        self.assertEqual(payload["cpu_threads"], 8)
        self.assertEqual(payload["inference_device"], "auto")
        self.assertIn(payload["resolved_inference_device"], {"cpu", "cuda:0"})
        self.assertIn("gpu_available", payload)
        self.assertIn("gpu_name", payload)
        self.assertEqual(payload["asr_batch_max_seconds"], 45.0)
        self.assertFalse(payload["emotion_enabled"])
        self.assertIn("VAD -> ASR -> Spk -> Merge", payload["pipeline"])

    def test_from_env_rejects_unknown_inference_device(self) -> None:
        os.environ["ASR_INFERENCE_DEVICE"] = "tpu"

        config = AppConfig.from_env(Path("D:/088 Coding/ASR_Meeting"))

        self.assertEqual(config.inference_device, "cpu")

    def test_from_env_reads_frontend_dir_override(self) -> None:
        os.environ["ASR_MEETING_FRONTEND_DIR"] = "D:/portable/ASR Meeting/frontend/src"

        config = AppConfig.from_env(Path("D:/088 Coding/ASR_Meeting"))

        self.assertEqual(config.frontend_dir, Path("D:/portable/ASR Meeting/frontend/src"))

    def test_build_real_runner_uses_vendored_nano_remote_code(self) -> None:
        project_root = Path("D:/088 Coding/ASR_Meeting")
        os.environ["FUNASR_MODEL_NAME"] = "FunAudioLLM/Fun-ASR-Nano-2512"
        os.environ["FUNASR_CPU_THREADS"] = "4"

        config = AppConfig.from_env(project_root)
        runner = _build_real_runner(project_root, config)

        self.assertIsNotNone(runner)
        self.assertEqual(runner.device, "cpu")
        self.assertTrue(runner.trust_remote_code)
        self.assertEqual(
            runner.remote_code_path,
            "D:/088 Coding/ASR_Meeting/backend/vendor/fun_asr_nano/model.py",
        )

    def test_resolve_cached_model_reference_prefers_local_cache_directory(self) -> None:
        cache_root = Path("D:/088 Coding/ASR_Meeting/.tmp/test-cache")
        model_dir = cache_root / "models" / "iic" / "emotion2vec_plus_base"
        model_dir.mkdir(parents=True, exist_ok=True)
        try:
            resolved = _resolve_cached_model_reference(cache_root, "emotion2vec_plus_base")
            self.assertEqual(resolved, model_dir.as_posix())
        finally:
            shutil.rmtree(cache_root, ignore_errors=True)

    def test_resolve_cached_model_reference_keeps_original_name_when_cache_missing(self) -> None:
        cache_root = Path("D:/088 Coding/ASR_Meeting/.tmp/missing-cache")
        resolved = _resolve_cached_model_reference(cache_root, "cam++")
        self.assertEqual(resolved, "cam++")


if __name__ == "__main__":
    unittest.main()
