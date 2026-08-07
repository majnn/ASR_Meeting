"""Backend entrypoint placeholder for the local meeting web app."""

from __future__ import annotations

import os
import threading
import webbrowser
from pathlib import Path

from backend.src.api.server import LocalAppServer
from backend.src.config import AppConfig, resolve_inference_device
from backend.src.model_diagnostics import build_model_diagnostics
from backend.src.pipeline.asr import FunASRModelRunner, FunASRTranscriptionStage
from backend.src.pipeline.diarization import CampPlusDiarizationRunner, SpeakerDiarizationStage
from backend.src.pipeline.emotion import Emotion2VecRunner, EmotionStage
from backend.src.pipeline.runtime import LocalRuntimePipeline
from backend.src.pipeline.segmenter import FunASRVadRunner
from backend.src.storage.task_store import FileSystemTaskStore


def _resolve_cached_model_reference(modelscope_cache: Path, model_name: str) -> str:
    model_name = model_name.strip()
    if not model_name:
        return model_name
    alias_map = {
        "FunAudioLLM/Fun-ASR-Nano-2512": modelscope_cache / "models" / "FunAudioLLM" / "Fun-ASR-Nano-2512",
        "fsmn-vad": modelscope_cache / "models" / "iic" / "speech_fsmn_vad_zh-cn-16k-common-pytorch",
        "cam++": modelscope_cache / "models" / "iic" / "speech_campplus_sv_zh-cn_16k-common",
        "emotion2vec_plus_base": modelscope_cache / "models" / "iic" / "emotion2vec_plus_base",
    }
    candidate = alias_map.get(model_name)
    if candidate and candidate.exists():
        return candidate.as_posix()
    return model_name


def _build_real_runner(project_root: Path, config: AppConfig) -> FunASRModelRunner | None:
    model_name = config.funasr_model_name
    if not model_name:
        return None
    resolved_model_name = _resolve_cached_model_reference(config.modelscope_cache, model_name)

    runner_kwargs: dict[str, object] = {
        "model_name": resolved_model_name,
        "ncpu": config.funasr_cpu_threads,
        "device": resolve_inference_device(config.inference_device),
    }

    if model_name == "FunAudioLLM/Fun-ASR-Nano-2512":
        vendor_model = project_root / "backend" / "vendor" / "fun_asr_nano" / "model.py"
        if vendor_model.exists():
            runner_kwargs["trust_remote_code"] = True
            runner_kwargs["remote_code_path"] = vendor_model.as_posix()

    return FunASRModelRunner(**runner_kwargs)


def _build_diarization_stage(config: AppConfig) -> SpeakerDiarizationStage:
    real_runner = CampPlusDiarizationRunner(
        model_name=_resolve_cached_model_reference(config.modelscope_cache, config.diarization_model_name),
        vad_model_name=_resolve_cached_model_reference(config.modelscope_cache, config.diarization_vad_model_name),
        ncpu=config.funasr_cpu_threads,
        device=resolve_inference_device(config.inference_device),
    )
    return SpeakerDiarizationStage(real_runner=real_runner)


def _build_emotion_stage(config: AppConfig) -> EmotionStage:
    real_runner = Emotion2VecRunner(
        model_name=_resolve_cached_model_reference(config.modelscope_cache, config.emotion_model_name),
        ncpu=config.funasr_cpu_threads,
        device=resolve_inference_device(config.inference_device),
    )
    return EmotionStage(real_runner=real_runner)


def _build_segmenter(config: AppConfig) -> FunASRVadRunner:
    return FunASRVadRunner(
        model_name=_resolve_cached_model_reference(config.modelscope_cache, config.asr_vad_model_name),
        ncpu=config.funasr_cpu_threads,
        device=resolve_inference_device(config.inference_device),
    )


def main(*, project_root: Path | None = None, open_browser: bool = False) -> None:
    project_root = project_root or Path(__file__).resolve().parents[2]
    config = AppConfig.from_env(project_root)
    os.environ.setdefault("MODELSCOPE_CACHE", config.modelscope_cache.as_posix())
    config.input_dir.mkdir(parents=True, exist_ok=True)
    config.result_dir.mkdir(parents=True, exist_ok=True)
    config.modelscope_cache.parent.mkdir(parents=True, exist_ok=True)
    config.modelscope_cache.mkdir(parents=True, exist_ok=True)

    task_store = FileSystemTaskStore(config.runtime_tasks_dir)
    frontend_root = config.frontend_dir
    resolved_device = resolve_inference_device(config.inference_device)

    real_runner = _build_real_runner(project_root, config)
    asr_stage = FunASRTranscriptionStage(
        model_name=config.funasr_model_name or "funasr-placeholder",
        ncpu=config.funasr_cpu_threads,
        real_runner=real_runner,
        max_batch_seconds=config.asr_batch_max_seconds,
        device=resolved_device,
    )
    segmenter = _build_segmenter(config)
    diarization_stage = _build_diarization_stage(config)
    emotion_stage = _build_emotion_stage(config)
    model_diagnostics = build_model_diagnostics(config)
    runtime_pipeline = LocalRuntimePipeline(
        task_store,
        segment_fn=segmenter.run,
        asr_stage=asr_stage,
        diarization_stage=diarization_stage,
        emotion_stage=emotion_stage,
        model_diagnostics=model_diagnostics,
        emotion_enabled=config.emotion_enabled,
    )

    server = LocalAppServer(
        host=config.host,
        port=config.port,
        task_store=task_store,
        frontend_root=frontend_root,
        input_root=config.input_dir,
        runtime_pipeline=runtime_pipeline,
        app_config=config.to_public_dict(),
    )
    print(f"ASR Meeting server running at {server.host}:{server.port}")
    print(f"Model cache: {config.modelscope_cache}")
    if config.funasr_model_name:
        print(
            "FunASR real runner enabled with "
            f"model={config.funasr_model_name} threads={config.funasr_cpu_threads} device={resolved_device}"
        )
        if real_runner and real_runner.remote_code_path:
            print(f"Using remote code: {real_runner.remote_code_path}")
    else:
        print("FunASR placeholder mode enabled; set FUNASR_MODEL_NAME to activate real inference")
    print(f"ASR VAD configured with {config.asr_vad_model_name}")
    print(f"ASR batch max seconds: {config.asr_batch_max_seconds}")
    print(
        "Model diagnostics: "
        f"cache={model_diagnostics['cache_dir']} missing={model_diagnostics['missing_models']}"
    )
    print(
        "Speaker diarization configured with "
        f"spk={config.diarization_model_name} vad={config.diarization_vad_model_name}"
    )
    print(f"Emotion analysis enabled: {config.emotion_enabled}")
    print(f"Emotion model configured with {config.emotion_model_name}")
    if open_browser:
        browser_url = f"http://{config.host}:{config.port}"
        threading.Timer(2.0, lambda: webbrowser.open(browser_url)).start()
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()


if __name__ == "__main__":
    main()
