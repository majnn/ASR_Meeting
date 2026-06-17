from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    UPLOADED = "uploaded"
    PROBING = "probing"
    NORMALIZING = "normalizing"
    SEGMENTING = "segmenting"
    TRANSCRIBING = "transcribing"
    DIARIZING = "diarizing"
    EMOTION_ANALYZING = "emotion_analyzing"
    MERGING = "merging"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(slots=True)
class ArtifactManifest:
    source_path: str | None = None
    normalized_audio_path: str | None = None
    transcript_json_path: str | None = None

    def to_dict(self) -> dict[str, str]:
        return {
            key: value
            for key, value in {
                "source_path": self.source_path,
                "normalized_audio_path": self.normalized_audio_path,
                "transcript_json_path": self.transcript_json_path,
            }.items()
            if value is not None
        }

    @classmethod
    def from_dict(cls, payload: dict[str, str] | None) -> "ArtifactManifest":
        payload = payload or {}
        return cls(
            source_path=payload.get("source_path"),
            normalized_audio_path=payload.get("normalized_audio_path"),
            transcript_json_path=payload.get("transcript_json_path"),
        )


@dataclass(slots=True)
class RuntimeSummary:
    current_stage: str
    vad_segments: int
    asr_batches: int
    asr_segments: int
    diarization_segments: int
    emotion_segments: int
    fallback_used: bool
    models: dict[str, str]
    vad_total_speech_seconds: float = 0.0
    vad_segment_ranges: list[dict[str, float]] = field(default_factory=list)
    model_diagnostics: dict[str, object] = field(default_factory=dict)
    postprocess: dict[str, object] = field(default_factory=dict)
    emotion_enabled: bool = True
    stage_diagnostics: dict[str, dict[str, str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "current_stage": self.current_stage,
            "vad_segments": self.vad_segments,
            "asr_batches": self.asr_batches,
            "asr_segments": self.asr_segments,
            "diarization_segments": self.diarization_segments,
            "emotion_segments": self.emotion_segments,
            "fallback_used": self.fallback_used,
            "models": dict(self.models),
            "vad_total_speech_seconds": self.vad_total_speech_seconds,
            "vad_segment_ranges": [dict(item) for item in self.vad_segment_ranges],
            "model_diagnostics": dict(self.model_diagnostics),
            "postprocess": dict(self.postprocess),
            "emotion_enabled": self.emotion_enabled,
            "stage_diagnostics": {str(key): dict(value) for key, value in self.stage_diagnostics.items()},
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object] | None) -> "RuntimeSummary":
        payload = payload or {}
        return cls(
            current_stage=str(payload.get("current_stage", "uploaded")),
            vad_segments=int(payload.get("vad_segments", 0)),
            asr_batches=int(payload.get("asr_batches", 0)),
            asr_segments=int(payload.get("asr_segments", 0)),
            diarization_segments=int(payload.get("diarization_segments", 0)),
            emotion_segments=int(payload.get("emotion_segments", 0)),
            fallback_used=bool(payload.get("fallback_used", False)),
            models={str(key): str(value) for key, value in dict(payload.get("models", {})).items()},
            vad_total_speech_seconds=float(payload.get("vad_total_speech_seconds", 0.0)),
            vad_segment_ranges=[
                {
                    "start": float(item.get("start", 0.0)),
                    "end": float(item.get("end", 0.0)),
                    "duration": float(item.get("duration", 0.0)),
                }
                for item in list(payload.get("vad_segment_ranges", []))
            ],
            model_diagnostics=dict(payload.get("model_diagnostics", {})),
            postprocess=dict(payload.get("postprocess", {})),
            emotion_enabled=bool(payload.get("emotion_enabled", True)),
            stage_diagnostics={
                str(key): {str(item_key): str(item_value) for item_key, item_value in dict(value).items()}
                for key, value in dict(payload.get("stage_diagnostics", {})).items()
            },
        )


@dataclass(slots=True)
class SegmentResult:
    segment_id: str
    start: float
    end: float
    speaker_id: str
    text: str
    emotion: str
    confidence_asr: float
    confidence_emotion: float
    language: str

    def to_dict(self) -> dict[str, str | float]:
        return {
            "segment_id": self.segment_id,
            "start": self.start,
            "end": self.end,
            "speaker_id": self.speaker_id,
            "text": self.text,
            "emotion": self.emotion,
            "confidence_asr": self.confidence_asr,
            "confidence_emotion": self.confidence_emotion,
            "language": self.language,
        }


@dataclass(slots=True)
class TaskRecord:
    task_id: str
    project_name: str
    source_filename: str
    source_type: str
    duration_seconds: float
    status: TaskStatus
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None
    artifacts: ArtifactManifest
    execution_log: list[dict[str, str]] = field(default_factory=list)
    runtime_summary: RuntimeSummary = field(
        default_factory=lambda: RuntimeSummary(
            current_stage=TaskStatus.UPLOADED.value,
            vad_segments=0,
            asr_batches=0,
            asr_segments=0,
            diarization_segments=0,
            emotion_segments=0,
            fallback_used=False,
            models={},
        )
    )

    def to_dict(self) -> dict[str, object]:
        return {
            "task_id": self.task_id,
            "project_name": self.project_name,
            "source_filename": self.source_filename,
            "source_type": self.source_type,
            "duration_seconds": self.duration_seconds,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "error_message": self.error_message,
            "artifacts": self.artifacts.to_dict(),
            "execution_log": list(self.execution_log),
            "runtime_summary": self.runtime_summary.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> "TaskRecord":
        started_at = payload.get("started_at")
        finished_at = payload.get("finished_at")
        return cls(
            task_id=str(payload["task_id"]),
            project_name=str(payload.get("project_name", "default-project")),
            source_filename=str(payload["source_filename"]),
            source_type=str(payload["source_type"]),
            duration_seconds=float(payload["duration_seconds"]),
            status=TaskStatus(str(payload["status"])),
            created_at=datetime.fromisoformat(str(payload["created_at"])),
            started_at=datetime.fromisoformat(str(started_at)) if started_at else None,
            finished_at=datetime.fromisoformat(str(finished_at)) if finished_at else None,
            error_message=str(payload["error_message"]) if payload.get("error_message") else None,
            artifacts=ArtifactManifest.from_dict(payload.get("artifacts")),
            execution_log=[
                {
                    "timestamp": str(item.get("timestamp", "")),
                    "level": str(item.get("level", "info")),
                    "stage": str(item.get("stage", "")),
                    "message": str(item.get("message", "")),
                }
                for item in list(payload.get("execution_log", []))
            ],
            runtime_summary=RuntimeSummary.from_dict(payload.get("runtime_summary")),
        )
