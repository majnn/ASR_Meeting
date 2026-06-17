from __future__ import annotations

from pathlib import Path

from backend.src.config import AppConfig


MODEL_CACHE_ALIASES = {
    "FunAudioLLM/Fun-ASR-Nano-2512": Path("models") / "FunAudioLLM" / "Fun-ASR-Nano-2512",
    "fsmn-vad": Path("models") / "iic" / "speech_fsmn_vad_zh-cn-16k-common-pytorch",
    "cam++": Path("models") / "iic" / "speech_campplus_sv_zh-cn_16k-common",
    "emotion2vec_plus_base": Path("models") / "iic" / "emotion2vec_plus_base",
}


def build_model_diagnostics(config: AppConfig) -> dict[str, object]:
    configured_models = {
        "asr": config.funasr_model_name or "funasr-placeholder",
        "asr_vad": config.asr_vad_model_name,
        "diarization": config.diarization_model_name,
        "diarization_vad": config.diarization_vad_model_name,
    }
    if config.emotion_enabled:
        configured_models["emotion"] = config.emotion_model_name
    resolved_paths: dict[str, str] = {}
    missing_models: list[str] = []

    for role, model_name in configured_models.items():
        if model_name == "funasr-placeholder":
            continue
        expected_path = _expected_cache_path(config.modelscope_cache, model_name)
        if expected_path is None:
            continue
        resolved_paths[role] = str(expected_path)
        if not expected_path.exists():
            missing_models.append(role)

    return {
        "cache_dir": str(config.modelscope_cache),
        "configured_models": configured_models,
        "resolved_paths": resolved_paths,
        "missing_models": missing_models,
        "ready": not missing_models,
    }


def _expected_cache_path(modelscope_cache: Path, model_name: str) -> Path | None:
    aliased = MODEL_CACHE_ALIASES.get(model_name)
    if aliased is not None:
        return modelscope_cache / aliased
    candidate = Path(model_name)
    if candidate.is_absolute():
        return candidate
    if "/" in model_name:
        owner, name = model_name.split("/", 1)
        return modelscope_cache / "models" / owner / name
    return None
