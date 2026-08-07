from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


MODEL_ALIASES = {
    "sensevoice": "iic/SenseVoiceSmall",
    "paraformer": "paraformer-zh",
    "paraformer-en": "paraformer-en",
    "fun-asr-nano": "FunAudioLLM/Fun-ASR-Nano-2512",
    "nano": "FunAudioLLM/Fun-ASR-Nano-2512",
}

INFERENCE_DEVICES = {"cpu", "cuda", "auto"}


@dataclass(slots=True, frozen=True)
class AppConfig:
    host: str
    port: int
    input_dir: Path
    result_dir: Path
    runtime_tasks_dir: Path
    frontend_dir: Path
    modelscope_cache: Path
    funasr_model_name: str | None
    funasr_cpu_threads: int
    asr_vad_model_name: str
    asr_batch_max_seconds: float
    diarization_model_name: str
    diarization_vad_model_name: str
    emotion_model_name: str
    emotion_enabled: bool
    inference_device: str = "cpu"

    def to_public_dict(self) -> dict[str, object]:
        from backend.src.model_diagnostics import build_model_diagnostics

        model_name = self.funasr_model_name or "funasr-placeholder"
        gpu_info = get_gpu_info()
        resolved_device = resolve_inference_device(self.inference_device, gpu_info)
        pipeline = "Probe -> Normalize -> VAD -> ASR -> Spk -> Emotion -> Merge"
        if not self.emotion_enabled:
            pipeline = "Probe -> Normalize -> VAD -> ASR -> Spk -> Merge"
        return {
            "mode": "offline-gpu" if resolved_device.startswith("cuda") else "offline-cpu",
            "pipeline": pipeline,
            "input_dir": self.input_dir.as_posix(),
            "result_dir": self.result_dir.as_posix(),
            "model_name": model_name,
            "cpu_threads": self.funasr_cpu_threads,
            "inference_device": self.inference_device,
            "resolved_inference_device": resolved_device,
            "gpu_available": gpu_info["available"],
            "gpu_name": gpu_info["name"],
            "modelscope_cache": self.modelscope_cache.as_posix(),
            "real_asr_enabled": self.funasr_model_name is not None,
            "asr_vad_model_name": self.asr_vad_model_name,
            "asr_batch_max_seconds": self.asr_batch_max_seconds,
            "diarization_model_name": self.diarization_model_name,
            "diarization_vad_model_name": self.diarization_vad_model_name,
            "emotion_model_name": self.emotion_model_name,
            "emotion_enabled": self.emotion_enabled,
            "model_diagnostics": build_model_diagnostics(self),
        }

    @classmethod
    def from_env(cls, project_root: Path) -> "AppConfig":
        host = os.environ.get("ASR_MEETING_HOST", "127.0.0.1")
        port = int(os.environ.get("ASR_MEETING_PORT", "8000"))
        input_dir = Path(os.environ.get("ASR_MEETING_INPUT_DIR", str(project_root / "input")))
        result_dir = Path(os.environ.get("ASR_MEETING_RESULT_DIR", str(project_root / "result")))
        runtime_tasks_dir = Path(os.environ.get("ASR_MEETING_TASK_DIR", str(result_dir)))
        frontend_dir = Path(os.environ.get("ASR_MEETING_FRONTEND_DIR", str(project_root / "frontend" / "src")))
        modelscope_cache = Path(os.environ.get("MODELSCOPE_CACHE", str(project_root / "models" / "modelscope-cache")))
        raw_model_name = os.environ.get("FUNASR_MODEL_NAME", "").strip()
        raw_model_alias = os.environ.get("ASR_MODEL_ALIAS", "").strip().lower()
        raw_cpu_threads = os.environ.get("FUNASR_CPU_THREADS", "1").strip() or "1"
        raw_inference_device = os.environ.get("ASR_INFERENCE_DEVICE", "cpu").strip().lower() or "cpu"
        asr_vad_model_name = os.environ.get("ASR_VAD_MODEL_NAME", "fsmn-vad").strip() or "fsmn-vad"
        asr_batch_max_seconds = float(os.environ.get("ASR_BATCH_MAX_SECONDS", "20").strip() or "20")
        diarization_model_name = os.environ.get("DIARIZATION_MODEL_NAME", "cam++").strip() or "cam++"
        diarization_vad_model_name = os.environ.get("DIARIZATION_VAD_MODEL_NAME", "fsmn-vad").strip() or "fsmn-vad"
        emotion_model_name = os.environ.get("EMOTION_MODEL_NAME", "emotion2vec_plus_base").strip() or "emotion2vec_plus_base"
        emotion_enabled = _parse_bool(os.environ.get("ASR_MEETING_ENABLE_EMOTION"), default=True)
        funasr_model_name = raw_model_name or MODEL_ALIASES.get(raw_model_alias) or None
        funasr_cpu_threads = max(1, int(raw_cpu_threads))
        inference_device = raw_inference_device if raw_inference_device in INFERENCE_DEVICES else "cpu"
        return cls(
            host=host,
            port=port,
            input_dir=input_dir,
            result_dir=result_dir,
            runtime_tasks_dir=runtime_tasks_dir,
            frontend_dir=frontend_dir,
            modelscope_cache=modelscope_cache,
            funasr_model_name=funasr_model_name,
            funasr_cpu_threads=funasr_cpu_threads,
            inference_device=inference_device,
            asr_vad_model_name=asr_vad_model_name,
            asr_batch_max_seconds=max(asr_batch_max_seconds, 1.0),
            diarization_model_name=diarization_model_name,
            diarization_vad_model_name=diarization_vad_model_name,
            emotion_model_name=emotion_model_name,
            emotion_enabled=emotion_enabled,
        )


def _parse_bool(raw_value: str | None, *, default: bool) -> bool:
    if raw_value is None:
        return default
    normalized = raw_value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def get_gpu_info() -> dict[str, object]:
    try:
        import torch
    except ModuleNotFoundError:
        return {"available": False, "name": None}
    try:
        available = bool(torch.cuda.is_available())
        name = torch.cuda.get_device_name(0) if available else None
    except Exception:
        return {"available": False, "name": None}
    return {"available": available, "name": name}


def resolve_inference_device(inference_device: str, gpu_info: dict[str, object] | None = None) -> str:
    normalized = inference_device.strip().lower()
    if normalized == "cpu":
        return "cpu"
    gpu_info = gpu_info or get_gpu_info()
    if normalized == "auto":
        return "cuda:0" if gpu_info.get("available") else "cpu"
    if normalized == "cuda":
        if not gpu_info.get("available"):
            raise RuntimeError("CUDA GPU is not available")
        return "cuda:0"
    return "cpu"
