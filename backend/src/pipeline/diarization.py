from __future__ import annotations

import wave
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


@dataclass(slots=True, frozen=True)
class DiarizationSegment:
    start: float
    end: float
    speaker_id: str


class CampPlusDiarizationRunner:
    def __init__(
        self,
        *,
        model_name: str,
        vad_model_name: str,
        ncpu: int,
        device: str = "cpu",
        model_factory: Callable[..., Any] | None = None,
        cluster_backend_factory: Callable[[], Any] | None = None,
        audio_loader: Callable[[str], tuple[list[float], int]] | None = None,
        disable_update: bool = True,
    ) -> None:
        self.model_name = model_name
        self.vad_model_name = vad_model_name
        self.ncpu = ncpu
        self.device = device
        self.model_factory = model_factory
        self.cluster_backend_factory = cluster_backend_factory
        self.audio_loader = audio_loader or self._load_wav_audio
        self.disable_update = disable_update
        self._vad_model = None
        self._speaker_model = None
        self._cluster_backend = None

    def run(self, audio_path: str) -> list[dict[str, object]]:
        try:
            factory = self.model_factory or self._load_default_factory()
            cluster_factory = self.cluster_backend_factory or self._load_cluster_backend_factory()
        except ModuleNotFoundError as exc:
            raise RuntimeError("FunASR diarization dependencies are not installed in the project environment") from exc

        if self._cluster_backend is None:
            self._cluster_backend = cluster_factory().to(self.device)
        if self._vad_model is None:
            self._vad_model = factory(
                model=self.vad_model_name,
                device=self.device,
                ncpu=self.ncpu,
                disable_update=self.disable_update,
            )
        if self._speaker_model is None:
            self._speaker_model = factory(
                model=self.model_name,
                device=self.device,
                ncpu=self.ncpu,
                disable_update=self.disable_update,
            )

        vad_payload = self._vad_model.generate(input=audio_path)
        vad_segments_ms = self._extract_vad_segments(vad_payload)
        if not vad_segments_ms:
            return []

        audio_samples, sample_rate = self.audio_loader(audio_path)
        chunked_audio = [
            self._slice_audio(audio_samples, sample_rate, start_ms, end_ms)
            for start_ms, end_ms in vad_segments_ms
        ]
        chunked_audio = [chunk for chunk in chunked_audio if self._chunk_has_samples(chunk)]
        if not chunked_audio:
            return []

        speaker_payload = self._speaker_model.generate(input=chunked_audio)
        embeddings = self._collect_embeddings(speaker_payload)
        if not self._chunk_has_samples(embeddings):
            return []

        labels = self._cluster_backend(embeddings, oracle_num=None)
        return [
            {
                "speaker": int(label),
                "start": start_ms / 1000.0,
                "end": end_ms / 1000.0,
            }
            for (start_ms, end_ms), label in zip(vad_segments_ms, labels, strict=False)
        ]

    def _extract_vad_segments(self, payload: list[dict[str, object]]) -> list[tuple[int, int]]:
        if not payload:
            return []
        first = payload[0]
        raw_segments = first.get("value", [])
        segments: list[tuple[int, int]] = []
        for item in raw_segments:
            if len(item) < 2:
                continue
            start_ms = int(item[0])
            end_ms = int(item[1])
            if end_ms > start_ms:
                segments.append((start_ms, end_ms))
        return segments

    def _collect_embeddings(self, payload: list[dict[str, object]]) -> Any:
        embeddings: list[list[float]] = []
        for item in payload:
            embedding = item.get("spk_embedding")
            if embedding is None:
                continue
            if hasattr(embedding, "tolist"):
                embedding = embedding.tolist()
            if embedding and isinstance(embedding[0], list):
                embedding = embedding[0]
            embeddings.append([float(value) for value in embedding])
        try:
            import torch

            return torch.tensor(embeddings, dtype=torch.float32) if embeddings else []
        except ModuleNotFoundError:
            return embeddings

    def _slice_audio(
        self,
        audio_samples: list[float],
        sample_rate: int,
        start_ms: int,
        end_ms: int,
    ) -> Any:
        start = max(int(start_ms * sample_rate / 1000), 0)
        end = max(int(end_ms * sample_rate / 1000), start)
        chunk = audio_samples[start:end]
        try:
            import torch

            return torch.tensor(chunk, dtype=torch.float32)
        except ModuleNotFoundError:
            return chunk

    def _chunk_has_samples(self, chunk: Any) -> bool:
        try:
            return len(chunk) > 0
        except TypeError:
            return False

    def _load_default_factory(self) -> Callable[..., Any]:
        from funasr import AutoModel

        return AutoModel

    def _load_cluster_backend_factory(self) -> Callable[[], Any]:
        from funasr.models.campplus.cluster_backend import ClusterBackend

        return ClusterBackend

    def _load_wav_audio(self, audio_path: str) -> tuple[list[float], int]:
        with wave.open(str(Path(audio_path)), "rb") as handle:
            sample_rate = handle.getframerate()
            frames = handle.readframes(handle.getnframes())
        pcm = array("h")
        pcm.frombytes(frames)
        audio_samples = [sample / 32768.0 for sample in pcm]
        return audio_samples, sample_rate


class SpeakerDiarizationStage:
    def __init__(
        self,
        runner: Callable[[str], list[dict[str, object]]] | None = None,
        *,
        real_runner: CampPlusDiarizationRunner | Any | None = None,
    ) -> None:
        self._runner = runner or self._default_runner
        self._real_runner = real_runner

    def diarize(self, audio_path: str) -> list[DiarizationSegment]:
        payload: list[dict[str, object]]
        if self._real_runner is not None:
            try:
                payload = self._real_runner.run(audio_path)
            except Exception:
                payload = self._runner(audio_path)
        else:
            payload = self._runner(audio_path)
        ordered = sorted(payload, key=lambda item: float(item.get("start", 0.0)))
        return [
            DiarizationSegment(
                start=float(item.get("start", 0.0)),
                end=float(item.get("end", 0.0)),
                speaker_id=f"SPEAKER_{int(item.get('speaker', 0)) + 1:02d}",
            )
            for item in ordered
        ]

    def _default_runner(self, audio_path: str) -> list[dict[str, object]]:
        _ = audio_path
        return []
