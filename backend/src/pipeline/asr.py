from __future__ import annotations

import wave
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from backend.src.pipeline.segmenter import build_batches
from backend.src.pipeline.segmenter import VADSegment


@dataclass(slots=True, frozen=True)
class ASRSegment:
    start: float
    end: float
    text: str
    language: str
    confidence: float


class FunASRModelRunner:
    def __init__(
        self,
        *,
        model_name: str,
        ncpu: int,
        model_factory: Callable[..., Any] | None = None,
        device: str = "cpu",
        trust_remote_code: bool = False,
        remote_code_path: str | None = None,
        disable_update: bool = True,
    ) -> None:
        self.model_name = model_name
        self.ncpu = ncpu
        self.device = device
        self.model_factory = model_factory
        self.trust_remote_code = trust_remote_code
        self.remote_code_path = remote_code_path
        self.disable_update = disable_update
        self._model = None

    def run(self, audio_path: str) -> list[dict[str, object]]:
        return self.run_many([audio_path])

    def run_many(self, audio_paths: list[str]) -> list[dict[str, object]]:
        if not audio_paths:
            return []
        try:
            factory = self.model_factory or self._load_default_factory()
        except ModuleNotFoundError as exc:
            raise RuntimeError("FunASR is not installed in the project environment") from exc
        if self._model is None:
            model_kwargs: dict[str, object] = {
                "model": self.model_name,
                "device": self.device,
                "ncpu": self.ncpu,
                "disable_update": self.disable_update,
            }
            if self.trust_remote_code:
                model_kwargs["trust_remote_code"] = True
            if self.remote_code_path:
                model_kwargs["remote_code"] = self.remote_code_path
            self._model = factory(**model_kwargs)
        try:
            generated = self._model.generate(
                input=audio_paths,
                cache={},
                batch_size=len(audio_paths),
                language="auto",
                itn=True,
            )
        except NotImplementedError:
            generated = []
            for audio_path in audio_paths:
                generated.extend(
                    self._model.generate(
                        input=[audio_path],
                        cache={},
                        batch_size=1,
                        language="auto",
                        itn=True,
                    )
                )
        except TypeError:
            generated = []
            for audio_path in audio_paths:
                generated.extend(
                    self._model.generate(
                        input=audio_path,
                        language="auto",
                        use_itn=True,
                        merge_vad=True,
                    )
                )
        except ModuleNotFoundError as exc:
            raise RuntimeError("FunASR is not installed in the project environment") from exc
        return [
            {
                "text": str(item.get("text", "")),
                "language": str(item.get("lang", item.get("language", "auto"))),
                "confidence": float(item.get("confidence", 0.0)),
            }
            for item in generated
        ]

    def _load_default_factory(self) -> Callable[..., Any]:
        try:
            from funasr import AutoModel
        except ModuleNotFoundError as exc:
            raise RuntimeError("FunASR is not installed in the project environment") from exc
        return AutoModel


class FunASRTranscriptionStage:
    def __init__(
        self,
        *,
        model_name: str,
        ncpu: int,
        runner: Callable[[list[VADSegment]], list[dict[str, object]]] | None = None,
        real_runner: FunASRModelRunner | Any | None = None,
        max_batch_seconds: float = 20.0,
        device: str = "cpu",
    ) -> None:
        self.model_name = model_name
        self.ncpu = ncpu
        self.device = device
        self.max_batch_seconds = max_batch_seconds
        self._runner = runner or self._default_runner
        self._real_runner = real_runner
        if self._real_runner is None and self._should_enable_real_runner(model_name):
            self._real_runner = FunASRModelRunner(model_name=model_name, ncpu=ncpu, device=device)

    def transcribe_batch(self, batch: list[VADSegment]) -> list[ASRSegment]:
        if not batch:
            return []

        payload = self._runner(batch, model_name=self.model_name, ncpu=self.ncpu)
        return [
            ASRSegment(
                start=segment.start,
                end=segment.end,
                text=str(result.get("text", "")),
                language=str(result.get("language", "unknown")),
                confidence=float(result.get("confidence", 0.0)),
            )
            for segment, result in zip(batch, payload, strict=False)
        ]

    def transcribe_file(self, audio_path: str, batch: list[VADSegment]) -> list[ASRSegment]:
        if not batch:
            return []
        if self._real_runner is not None:
            segment_paths = self._build_segment_audio_files(audio_path, batch)
            results: list[ASRSegment] = []
            path_by_segment = {id(segment): path for segment, path in zip(batch, segment_paths, strict=False)}
            for segment_batch in build_batches(batch, self.max_batch_seconds):
                batch_paths = [path_by_segment[id(segment)] for segment in segment_batch]
                if hasattr(self._real_runner, "run_many"):
                    payload = self._real_runner.run_many(batch_paths)
                else:
                    payload = []
                    for batch_path in batch_paths:
                        payload.extend(self._real_runner.run(batch_path))
                for segment, item in zip(segment_batch, payload, strict=False):
                    results.append(
                        ASRSegment(
                            start=segment.start,
                            end=segment.end,
                            text=str(item.get("text", "")),
                            language=str(item.get("language", "unknown")),
                            confidence=float(item.get("confidence", 0.0)),
                        )
                    )
            return results
        return self.transcribe_batch(batch)

    def _build_segment_audio_files(self, audio_path: str, batch: list[VADSegment]) -> list[str]:
        source_path = Path(audio_path)
        if len(batch) <= 1 or source_path.suffix.lower() != ".wav" or not source_path.exists():
            return [audio_path for _ in batch]

        try:
            with wave.open(str(source_path), "rb") as handle:
                sample_rate = handle.getframerate()
                sample_width = handle.getsampwidth()
                channels = handle.getnchannels()
                frames = handle.readframes(handle.getnframes())
        except wave.Error:
            return [audio_path for _ in batch]

        pcm = array("h")
        pcm.frombytes(frames)
        frame_stride = max(channels, 1)
        segments_dir = source_path.parent / "asr-segments"
        segments_dir.mkdir(parents=True, exist_ok=True)
        paths: list[str] = []
        for index, segment in enumerate(batch, start=1):
            start_frame = max(int(segment.start * sample_rate), 0)
            end_frame = max(int(segment.end * sample_rate), start_frame)
            start_index = start_frame * frame_stride
            end_index = end_frame * frame_stride
            chunk = pcm[start_index:end_index]
            segment_path = segments_dir / f"asr-segment-{index:04d}.wav"
            with wave.open(str(segment_path), "wb") as writer:
                writer.setnchannels(channels)
                writer.setsampwidth(sample_width)
                writer.setframerate(sample_rate)
                writer.writeframes(chunk.tobytes())
            paths.append(str(segment_path))
        return paths

    def _default_runner(
        self,
        batch: list[VADSegment],
        *,
        model_name: str,
        ncpu: int,
    ) -> list[dict[str, object]]:
        _ = model_name, ncpu
        return [
            {"text": "", "language": "unknown", "confidence": 0.0}
            for _ in batch
        ]

    def _should_enable_real_runner(self, model_name: str) -> bool:
        normalized = model_name.strip().lower()
        return bool(normalized) and normalized != "funasr-placeholder"
