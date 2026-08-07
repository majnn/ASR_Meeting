from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(slots=True, frozen=True)
class VADSegment:
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


class FunASRVadRunner:
    def __init__(
        self,
        *,
        model_name: str,
        ncpu: int,
        device: str = "cpu",
        model_factory: Callable[..., Any] | None = None,
        disable_update: bool = True,
    ) -> None:
        self.model_name = model_name
        self.ncpu = ncpu
        self.device = device
        self.model_factory = model_factory
        self.disable_update = disable_update
        self._model = None

    def run(self, audio_path: str) -> list[VADSegment]:
        try:
            factory = self.model_factory or self._load_default_factory()
        except ModuleNotFoundError as exc:
            raise RuntimeError("FunASR VAD is not installed in the project environment") from exc

        if self._model is None:
            self._model = factory(
                model=self.model_name,
                device=self.device,
                ncpu=self.ncpu,
                disable_update=self.disable_update,
            )
        payload = self._model.generate(input=audio_path)
        if not payload:
            return []
        first = payload[0]
        raw_segments = [
            {"start": int(item[0]), "end": int(item[1])}
            for item in first.get("value", [])
            if len(item) >= 2
        ]
        return normalize_vad_segments(raw_segments)

    def _load_default_factory(self) -> Callable[..., Any]:
        from funasr import AutoModel

        return AutoModel


def normalize_vad_segments(raw_segments: list[dict[str, int]]) -> list[VADSegment]:
    normalized = [
        VADSegment(start=segment["start"] / 1000.0, end=segment["end"] / 1000.0)
        for segment in raw_segments
    ]
    return sorted(normalized, key=lambda segment: segment.start)


def build_batches(segments: list[VADSegment], max_batch_seconds: float) -> list[list[VADSegment]]:
    ordered = sorted(segments, key=lambda segment: segment.start)
    if not ordered:
        return []

    batches: list[list[VADSegment]] = []
    current_batch: list[VADSegment] = []
    current_duration = 0.0

    for segment in ordered:
        if current_batch and current_duration + segment.duration > max_batch_seconds:
            batches.append(current_batch)
            current_batch = []
            current_duration = 0.0

        current_batch.append(segment)
        current_duration += segment.duration

    if current_batch:
        batches.append(current_batch)

    return batches
