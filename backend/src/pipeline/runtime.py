from __future__ import annotations

import json
import wave
from array import array
from datetime import datetime
from pathlib import Path
from typing import Callable

from backend.src.domain.models import ArtifactManifest, RuntimeSummary, TaskRecord, TaskStatus
from backend.src.exporters.json_exporter import write_json_export
from backend.src.exporters.srt_exporter import write_srt_export
from backend.src.exporters.txt_exporter import write_txt_export
from backend.src.media.normalize import normalize_media, normalized_audio_path
from backend.src.media.probe import MediaProbeResult, probe_media
from backend.src.pipeline.asr import FunASRTranscriptionStage
from backend.src.pipeline.diarization import SpeakerDiarizationStage
from backend.src.pipeline.emotion import EmotionStage
from backend.src.pipeline.merge import merge_results
from backend.src.pipeline.postprocess import BasicTextPostprocessor
from backend.src.pipeline.segmenter import VADSegment, build_batches
from backend.src.storage.task_store import FileSystemTaskStore


class LocalRuntimePipeline:
    def __init__(
        self,
        store: FileSystemTaskStore,
        *,
        probe_fn: Callable[[Path], MediaProbeResult | dict[str, object]] | None = None,
        normalize_fn: Callable[[Path, Path], Path] | None = None,
        segment_fn: Callable[[str, float], list[VADSegment]] | None = None,
        asr_stage: object | None = None,
        diarization_stage: object | None = None,
        emotion_stage: object | None = None,
        postprocess_stage: object | None = None,
        model_diagnostics: dict[str, object] | None = None,
        emotion_enabled: bool = True,
    ) -> None:
        self.store = store
        self.probe_fn = probe_fn or self._probe
        self.normalize_fn = normalize_fn or self._normalize
        self.segment_fn = segment_fn or self._default_segmenter
        self.asr_stage = asr_stage or FunASRTranscriptionStage(model_name="funasr-placeholder", ncpu=1)
        self.diarization_stage = diarization_stage or SpeakerDiarizationStage()
        self.emotion_stage = emotion_stage or EmotionStage()
        self.postprocess_stage = postprocess_stage or BasicTextPostprocessor()
        self.model_diagnostics = model_diagnostics or {}
        self.emotion_enabled = emotion_enabled

    def update_cpu_threads(self, cpu_threads: int) -> None:
        normalized = max(1, int(cpu_threads))
        self._update_runner_threads(self.segment_fn, normalized)
        self._update_runner_threads(self.asr_stage, normalized)
        self._update_runner_threads(getattr(self.asr_stage, "_real_runner", None), normalized)
        self._update_runner_threads(self.diarization_stage, normalized)
        self._update_runner_threads(getattr(self.diarization_stage, "_real_runner", None), normalized)
        self._update_runner_threads(self.emotion_stage, normalized)
        self._update_runner_threads(getattr(self.emotion_stage, "_real_runner", None), normalized)

    def update_emotion_enabled(self, enabled: bool) -> None:
        self.emotion_enabled = bool(enabled)

    def update_inference_device(self, device: str) -> None:
        self._update_runner_device(self.segment_fn, device)
        self._update_runner_device(self.asr_stage, device)
        self._update_runner_device(getattr(self.asr_stage, "_real_runner", None), device)
        self._update_runner_device(self.diarization_stage, device)
        self._update_runner_device(getattr(self.diarization_stage, "_real_runner", None), device)
        self._update_runner_device(self.emotion_stage, device)
        self._update_runner_device(getattr(self.emotion_stage, "_real_runner", None), device)

    def _update_runner_threads(self, target: object | None, cpu_threads: int) -> None:
        if target is None:
            return
        bound_self = getattr(target, "__self__", None)
        if bound_self is not None:
            self._update_runner_threads(bound_self, cpu_threads)
            return
        if hasattr(target, "ncpu"):
            setattr(target, "ncpu", cpu_threads)
        if hasattr(target, "_model"):
            setattr(target, "_model", None)

    def _update_runner_device(self, target: object | None, device: str) -> None:
        if target is None:
            return
        bound_self = getattr(target, "__self__", None)
        if bound_self is not None:
            self._update_runner_device(bound_self, device)
            return
        if hasattr(target, "device"):
            setattr(target, "device", device)
        for attribute_name in ("_model", "_vad_model", "_speaker_model", "_cluster_backend"):
            if hasattr(target, attribute_name):
                setattr(target, attribute_name, None)

    def run_task(self, task_id: str) -> dict[str, object]:
        record = self.store.load_task(task_id)
        started_at = record.started_at or datetime.now()
        task_dir = self.store.task_dir_for(task_id, record.project_name)
        source_path = Path(record.artifacts.source_path or task_dir / record.source_filename)
        run_lock = self.store.acquire_task_run_lock(task_id)
        if not run_lock.acquire(blocking=False):
            raise RuntimeError(f"Task is already running: {task_id}")
        try:
            stage_diagnostics: dict[str, dict[str, str]] = {}
            self._log(task_id, "info", TaskStatus.UPLOADED.value, f"Starting task for {record.source_filename}")
            self.store.update_status(task_id, TaskStatus.PROBING, started_at=started_at)
            self._log(task_id, "info", TaskStatus.PROBING.value, f"Probing source media: {source_path.name}")
            probe_result = self._safe_probe(source_path, record)
            self._ensure_audio_stream_available(probe_result)
            self._log(
                task_id,
                "info",
                TaskStatus.PROBING.value,
                f"Probe complete: type={probe_result.source_type} duration={probe_result.duration_seconds:.1f}s codec={probe_result.audio_codec or 'unknown'}",
            )

            self.store.update_status(task_id, TaskStatus.NORMALIZING)
            target_path = normalized_audio_path(task_dir, record.source_filename)
            self._log(task_id, "info", TaskStatus.NORMALIZING.value, f"Normalizing media to {target_path.name}")
            normalized_path = self._safe_normalize(source_path, target_path)
            self._log(task_id, "info", TaskStatus.NORMALIZING.value, f"Normalization ready: {normalized_path}")

            self.store.update_status(task_id, TaskStatus.SEGMENTING)
            self._log(task_id, "info", TaskStatus.SEGMENTING.value, "Running VAD segmentation")
            batch = self._safe_segment(normalized_path, probe_result.duration_seconds, stage_diagnostics)
            self._log(task_id, "info", TaskStatus.SEGMENTING.value, f"Segmentation complete: {len(batch)} segments")
            self.store.update_status(task_id, TaskStatus.TRANSCRIBING)
            self._log(task_id, "info", TaskStatus.TRANSCRIBING.value, "Starting ASR transcription")
            if hasattr(self.asr_stage, "transcribe_file"):
                asr_segments = self.asr_stage.transcribe_file(str(normalized_path), batch)
            else:
                asr_segments = self.asr_stage.transcribe_batch(batch)
            self._log(task_id, "info", TaskStatus.TRANSCRIBING.value, f"ASR complete: {len(asr_segments)} transcript segments")

            self.store.update_status(task_id, TaskStatus.DIARIZING)
            diarization_segments = []
            self._log(task_id, "info", TaskStatus.DIARIZING.value, "Starting speaker diarization")
            try:
                diarization_segments = self.diarization_stage.diarize(str(normalized_path))
            except Exception as exc:
                self._record_stage_diagnostic(stage_diagnostics, TaskStatus.DIARIZING.value, "degraded", str(exc))
                diarization_segments = []
            self._log(task_id, "info", TaskStatus.DIARIZING.value, f"Diarization complete: {len(diarization_segments)} speaker ranges")

            emotion_inputs: list[str] = []
            emotions = []
            if self.emotion_enabled:
                emotion_inputs = self._build_segment_audio_files(task_dir, normalized_path, asr_segments)
                self.store.update_status(task_id, TaskStatus.EMOTION_ANALYZING)
                self._log(task_id, "info", TaskStatus.EMOTION_ANALYZING.value, f"Starting emotion analysis for {len(emotion_inputs)} segments")
                try:
                    emotions = self.emotion_stage.classify(emotion_inputs)
                except Exception as exc:
                    self._record_stage_diagnostic(stage_diagnostics, TaskStatus.EMOTION_ANALYZING.value, "degraded", str(exc))
                    emotions = []
                self._log(task_id, "info", TaskStatus.EMOTION_ANALYZING.value, f"Emotion analysis complete: {len(emotions)} predictions")
            else:
                self._log(task_id, "info", TaskStatus.MERGING.value, "Emotion analysis disabled; using neutral emotion labels")

            self.store.update_status(task_id, TaskStatus.MERGING)
            self._log(task_id, "info", TaskStatus.MERGING.value, "Merging ASR, speaker, and emotion outputs")
            result = merge_results(asr_segments, diarization_segments, emotions)
            fallback_used = False
            if not result or all(not str(item.get("text", "")).strip() for item in result):
                fallback_used = True
                self._log(task_id, "warning", TaskStatus.MERGING.value, "Falling back to placeholder transcript output")
                result = [
                    {
                        "segment_id": "seg-0001",
                        "start": 0.0,
                        "end": max(probe_result.duration_seconds, 1.0),
                        "speaker_id": "SPEAKER_01",
                        "text": f"Local task executed for {record.source_filename}",
                        "emotion": "neutral",
                        "confidence_asr": 1.0,
                        "confidence_emotion": 1.0,
                        "language": "auto",
                    }
                ]
            result = self._postprocess_result(result)
            result_path = task_dir / "result.json"
            result_path.write_text(json.dumps(result, ensure_ascii=True, indent=2), encoding="utf-8")
            write_txt_export(task_dir, result)
            write_srt_export(task_dir, result)
            json_export = write_json_export(task_dir, result)
            runtime_summary = self._build_runtime_summary(
                current_stage=TaskStatus.COMPLETED.value,
                vad_segments=batch,
                asr_segments=asr_segments,
                diarization_segments=diarization_segments,
                emotion_inputs=emotion_inputs,
                fallback_used=fallback_used,
                stage_diagnostics=stage_diagnostics,
            )
            updated = TaskRecord(
                task_id=record.task_id,
                project_name=record.project_name,
                source_filename=record.source_filename,
                source_type=probe_result.source_type,
                duration_seconds=probe_result.duration_seconds,
                status=TaskStatus.COMPLETED,
                created_at=record.created_at,
                started_at=started_at,
                finished_at=datetime.now(),
                error_message=None,
                artifacts=ArtifactManifest(
                    source_path=record.artifacts.source_path,
                    normalized_audio_path=str(normalized_path),
                    transcript_json_path=str(json_export),
                ),
                execution_log=self.store.load_task(task_id).execution_log,
                runtime_summary=runtime_summary,
            )
            self.store.save_task(updated)
            self._log(task_id, "info", TaskStatus.COMPLETED.value, f"Completed task with {len(result)} result segments")
            return updated.to_dict()
        except Exception as exc:
            self._log(task_id, "error", TaskStatus.FAILED.value, f"Task failed: {exc}")
            self.store.update_status(
                task_id,
                TaskStatus.FAILED,
                started_at=started_at,
                finished_at=datetime.now(),
                error_message=str(exc),
            )
            raise
        finally:
            run_lock.release()

    def _log(self, task_id: str, level: str, stage: str, message: str) -> None:
        timestamp = datetime.now().isoformat(timespec="seconds")
        print(f"[{timestamp}] [{level.upper()}] [{stage}] {message}")
        self.store.append_log(
            task_id,
            timestamp=timestamp,
            level=level,
            stage=stage,
            message=message,
        )

    def _safe_probe(self, source_path: Path, record: TaskRecord) -> MediaProbeResult:
        try:
            probe_result = self.probe_fn(source_path)
            if isinstance(probe_result, dict):
                probe_result = MediaProbeResult(**probe_result)
            return probe_result
        except Exception:
            return MediaProbeResult(
                source_path=str(source_path),
                source_type=record.source_type,
                duration_seconds=record.duration_seconds,
                container=source_path.suffix.lstrip(".") or "unknown",
                audio_codec=None,
                sample_rate=None,
                channels=None,
            )

    def _safe_normalize(self, source_path: Path, target_path: Path) -> Path:
        try:
            return self.normalize_fn(source_path, target_path)
        except Exception as exc:
            raise RuntimeError(f"Media normalization failed for {source_path.name}: {exc}") from exc

    def _ensure_audio_stream_available(self, probe_result: MediaProbeResult) -> None:
        has_audio_stream = any(
            value is not None for value in (probe_result.audio_codec, probe_result.sample_rate, probe_result.channels)
        )
        if has_audio_stream:
            return
        raise RuntimeError(
            f"No audio stream detected in source media: {Path(probe_result.source_path).name or probe_result.source_path}"
        )

    def _probe(self, source_path: Path) -> MediaProbeResult:
        return probe_media(source_path)

    def _normalize(self, source_path: Path, target_path: Path) -> Path:
        return normalize_media(source_path=source_path, task_dir=target_path.parent)

    def _safe_segment(
        self,
        normalized_path: Path,
        duration_seconds: float,
        stage_diagnostics: dict[str, dict[str, str]] | None = None,
    ) -> list[VADSegment]:
        try:
            segments = self.segment_fn(str(normalized_path), duration_seconds)
        except TypeError:
            try:
                segments = self.segment_fn(str(normalized_path))
            except Exception as exc:
                self._record_stage_diagnostic(
                    stage_diagnostics,
                    TaskStatus.SEGMENTING.value,
                    "degraded",
                    str(exc),
                )
                segments = []
        except Exception as exc:
            self._record_stage_diagnostic(
                stage_diagnostics,
                TaskStatus.SEGMENTING.value,
                "degraded",
                str(exc),
            )
            segments = []
        if segments:
            return segments
        if stage_diagnostics is None or TaskStatus.SEGMENTING.value not in stage_diagnostics:
            self._record_stage_diagnostic(
                stage_diagnostics,
                TaskStatus.SEGMENTING.value,
                "degraded",
                "VAD returned no segments; using full audio range",
            )
        return self._default_segmenter(str(normalized_path), duration_seconds)

    def _record_stage_diagnostic(
        self,
        stage_diagnostics: dict[str, dict[str, str]] | None,
        stage: str,
        status: str,
        message: str,
    ) -> None:
        if stage_diagnostics is None:
            return
        stage_diagnostics[stage] = {
            "status": status,
            "message": message,
        }

    def _default_segmenter(self, audio_path: str, duration_seconds: float) -> list[VADSegment]:
        _ = audio_path
        return [VADSegment(start=0.0, end=max(duration_seconds, 1.0))]

    def _build_runtime_summary(
        self,
        *,
        current_stage: str,
        vad_segments: list[VADSegment],
        asr_segments: list[object],
        diarization_segments: list[object],
        emotion_inputs: list[str],
        fallback_used: bool,
        stage_diagnostics: dict[str, dict[str, str]] | None = None,
    ) -> RuntimeSummary:
        max_batch_seconds = float(getattr(self.asr_stage, "max_batch_seconds", 20.0))
        asr_batches = len(build_batches(vad_segments, max_batch_seconds)) if vad_segments else 0
        return RuntimeSummary(
            current_stage=current_stage,
            vad_segments=len(vad_segments),
            asr_batches=asr_batches,
            asr_segments=len(asr_segments),
            diarization_segments=len(diarization_segments),
            emotion_segments=len(emotion_inputs),
            fallback_used=fallback_used,
            models={
                "asr": str(getattr(self.asr_stage, "model_name", "unknown")),
                "asr_vad": str(getattr(self.segment_fn, "model_name", "custom")),
                "diarization": str(getattr(getattr(self.diarization_stage, "_real_runner", None), "model_name", "custom")),
                "emotion": str(getattr(getattr(self.emotion_stage, "_real_runner", None), "model_name", "custom")),
            },
            vad_total_speech_seconds=self._vad_total_speech_seconds(vad_segments),
            vad_segment_ranges=self._vad_segment_ranges(vad_segments),
            model_diagnostics=dict(self.model_diagnostics),
            postprocess={
                "enabled": self.postprocess_stage is not None,
                "stage": str(getattr(self.postprocess_stage, "name", self.postprocess_stage.__class__.__name__)),
            },
            emotion_enabled=self.emotion_enabled,
            stage_diagnostics=dict(stage_diagnostics or {}),
        )

    def _postprocess_result(self, result: list[dict[str, object]]) -> list[dict[str, object]]:
        if self.postprocess_stage is None:
            return result
        return self.postprocess_stage.process(result)

    def _vad_total_speech_seconds(self, vad_segments: list[VADSegment]) -> float:
        return round(sum(max(float(segment.end) - float(segment.start), 0.0) for segment in vad_segments), 3)

    def _vad_segment_ranges(self, vad_segments: list[VADSegment]) -> list[dict[str, float]]:
        return [
            {
                "start": round(float(segment.start), 3),
                "end": round(float(segment.end), 3),
                "duration": round(max(float(segment.end) - float(segment.start), 0.0), 3),
            }
            for segment in vad_segments
        ]

    def _build_segment_audio_files(self, task_dir: Path, normalized_path: Path, asr_segments: list[object]) -> list[str]:
        if not asr_segments or normalized_path.suffix.lower() != ".wav" or not normalized_path.exists():
            return [str(normalized_path) for _ in asr_segments]

        segments_dir = task_dir / "segments"
        segments_dir.mkdir(parents=True, exist_ok=True)
        paths: list[str] = []
        try:
            with wave.open(str(normalized_path), "rb") as handle:
                sample_rate = handle.getframerate()
                sample_width = handle.getsampwidth()
                channels = handle.getnchannels()
                frames = handle.readframes(handle.getnframes())
        except wave.Error:
            return [str(normalized_path) for _ in asr_segments]

        pcm = array("h")
        pcm.frombytes(frames)
        frame_stride = max(channels, 1)

        for index, segment in enumerate(asr_segments, start=1):
            start_frame = max(int(float(segment.start) * sample_rate), 0)
            end_frame = max(int(float(segment.end) * sample_rate), start_frame)
            start_index = start_frame * frame_stride
            end_index = end_frame * frame_stride
            chunk = pcm[start_index:end_index]
            segment_path = segments_dir / f"segment-{index:04d}.wav"
            with wave.open(str(segment_path), "wb") as writer:
                writer.setnchannels(channels)
                writer.setsampwidth(sample_width)
                writer.setframerate(sample_rate)
                writer.writeframes(chunk.tobytes())
            paths.append(str(segment_path))
        return paths
