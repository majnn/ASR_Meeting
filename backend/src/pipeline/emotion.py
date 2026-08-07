from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(slots=True, frozen=True)
class EmotionPrediction:
    emotion: str
    confidence: float


class Emotion2VecRunner:
    POSITIVE_LABELS = {"happy", "happiness", "excited", "surprise", "positive", "joy"}
    NEGATIVE_LABELS = {"angry", "anger", "sad", "fear", "negative", "disgust", "frustrated"}

    def __init__(
        self,
        *,
        model_name: str,
        ncpu: int,
        device: str = "cpu",
        model_factory: Callable[..., Any] | None = None,
        disable_update: bool = True,
        batch_size: int = 32,
    ) -> None:
        self.model_name = model_name
        self.ncpu = ncpu
        self.device = device
        self.model_factory = model_factory
        self.disable_update = disable_update
        self.batch_size = max(1, batch_size)
        self._model = None

    def run(self, segment_audio_paths: list[str]) -> list[dict[str, object]]:
        if not segment_audio_paths:
            return []
        try:
            factory = self.model_factory or self._load_default_factory()
        except ModuleNotFoundError as exc:
            raise RuntimeError("FunASR emotion dependencies are not installed in the project environment") from exc

        if self._model is None:
            self._model = factory(
                model=self.model_name,
                device=self.device,
                ncpu=self.ncpu,
                disable_update=self.disable_update,
            )
        normalized: list[dict[str, object]] = []
        total = len(segment_audio_paths)
        for start in range(0, total, self.batch_size):
            batch = segment_audio_paths[start:start + self.batch_size]
            print(f"Emotion batch {start // self.batch_size + 1}: {start + 1}-{start + len(batch)} / {total}")
            payload = self._model.generate(
                input=batch,
                granularity="utterance",
                extract_embedding=False,
            )
            normalized.extend(self._normalize_prediction(item) for item in payload)
        return normalized

    def _normalize_prediction(self, item: dict[str, object]) -> dict[str, object]:
        labels = [str(label).strip().lower() for label in item.get("labels", [])]
        scores = [float(score) for score in item.get("scores", [])]
        if labels and scores:
            best_index = max(range(len(scores)), key=lambda index: scores[index])
            best_label = labels[best_index]
            best_score = scores[best_index]
            return {
                "emotion": self._map_label(best_label),
                "confidence": best_score,
            }
        return {
            "emotion": str(item.get("emotion", "neutral")),
            "confidence": float(item.get("confidence", 0.0)),
        }

    def _map_label(self, label: str) -> str:
        if label in self.POSITIVE_LABELS:
            return "positive"
        if label in self.NEGATIVE_LABELS:
            return "negative"
        return "neutral"

    def _load_default_factory(self) -> Callable[..., Any]:
        from funasr import AutoModel

        return AutoModel


class EmotionStage:
    def __init__(
        self,
        runner: Callable[[list[str]], list[dict[str, object]]] | None = None,
        *,
        real_runner: Emotion2VecRunner | Any | None = None,
    ) -> None:
        self._runner = runner or self._default_runner
        self._real_runner = real_runner

    def classify(self, segment_audio_paths: list[str]) -> list[EmotionPrediction]:
        if not segment_audio_paths:
            return []
        if self._real_runner is not None:
            try:
                payload = self._real_runner.run(segment_audio_paths)
            except Exception:
                payload = self._runner(segment_audio_paths)
        else:
            payload = self._runner(segment_audio_paths)
        return [
            EmotionPrediction(
                emotion=str(item.get("emotion", "neutral")),
                confidence=float(item.get("confidence", 0.0)),
            )
            for item in payload
        ]

    def _default_runner(self, segment_audio_paths: list[str]) -> list[dict[str, object]]:
        return [
            {"emotion": "neutral", "confidence": 0.0}
            for _ in segment_audio_paths
        ]
