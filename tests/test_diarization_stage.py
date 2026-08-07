import unittest
from typing import Any

from backend.src.pipeline.diarization import (
    CampPlusDiarizationRunner,
    DiarizationSegment,
    SpeakerDiarizationStage,
)


class SpeakerDiarizationStageTests(unittest.TestCase):
    def test_diarization_stage_formats_generic_speaker_labels(self) -> None:
        responses = [
            {"speaker": 0, "start": 0.0, "end": 1.5},
            {"speaker": 2, "start": 2.0, "end": 3.0},
        ]

        def fake_runner(audio_path):
            self.assertEqual(audio_path, "normalized.wav")
            return responses

        stage = SpeakerDiarizationStage(runner=fake_runner)

        result = stage.diarize("normalized.wav")

        self.assertEqual(
            result,
            [
                DiarizationSegment(start=0.0, end=1.5, speaker_id="SPEAKER_01"),
                DiarizationSegment(start=2.0, end=3.0, speaker_id="SPEAKER_03"),
            ],
        )

    def test_diarization_stage_returns_segments_in_time_order(self) -> None:
        stage = SpeakerDiarizationStage(
            runner=lambda _: [
                {"speaker": 1, "start": 5.0, "end": 6.0},
                {"speaker": 0, "start": 1.0, "end": 2.0},
            ]
        )

        result = stage.diarize("normalized.wav")

        self.assertEqual(
            result,
            [
                DiarizationSegment(start=1.0, end=2.0, speaker_id="SPEAKER_01"),
                DiarizationSegment(start=5.0, end=6.0, speaker_id="SPEAKER_02"),
            ],
        )

    def test_stage_uses_real_runner_when_available(self) -> None:
        class FakeRealRunner:
            def run(self, audio_path: str) -> list[dict[str, Any]]:
                self.audio_path = audio_path
                return [{"speaker": 1, "start": 0.0, "end": 2.5}]

        real_runner = FakeRealRunner()
        stage = SpeakerDiarizationStage(real_runner=real_runner)

        result = stage.diarize("normalized.wav")

        self.assertEqual(real_runner.audio_path, "normalized.wav")
        self.assertEqual(result, [DiarizationSegment(start=0.0, end=2.5, speaker_id="SPEAKER_02")])


class CampPlusDiarizationRunnerTests(unittest.TestCase):
    def test_runner_uses_vad_chunks_and_cluster_labels(self) -> None:
        events: list[tuple[str, object]] = []

        class FakeVadModel:
            def generate(self, input, **kwargs):
                events.append(("vad", input))
                return [{"value": [[0, 1000], [1000, 2500]]}]

        class FakeSpeakerModel:
            def generate(self, input, **kwargs):
                events.append(("speaker", len(input)))
                return [
                    {"spk_embedding": [0.1, 0.2]},
                    {"spk_embedding": [0.9, 1.0]},
                ]

        def fake_factory(**kwargs):
            if kwargs["model"] == "fsmn-vad":
                return FakeVadModel()
            if kwargs["model"] == "cam++":
                return FakeSpeakerModel()
            raise AssertionError(f"Unexpected model: {kwargs['model']}")

        class FakeClusterBackend:
            def to(self, device):
                events.append(("cluster-to", device))
                return self

            def __call__(self, embeddings, oracle_num=None):
                events.append(("cluster-call", len(embeddings)))
                return [1, 0]

        def fake_audio_loader(audio_path: str):
            events.append(("load-audio", audio_path))
            return [0.0] * 40000, 16000

        runner = CampPlusDiarizationRunner(
            model_name="cam++",
            vad_model_name="fsmn-vad",
            ncpu=2,
            device="cuda:0",
            model_factory=fake_factory,
            cluster_backend_factory=FakeClusterBackend,
            audio_loader=fake_audio_loader,
        )

        result = runner.run("normalized.wav")

        self.assertEqual(
            result,
            [
                {"speaker": 1, "start": 0.0, "end": 1.0},
                {"speaker": 0, "start": 1.0, "end": 2.5},
            ],
        )
        self.assertEqual(
            events,
            [
                ("cluster-to", "cuda:0"),
                ("vad", "normalized.wav"),
                ("load-audio", "normalized.wav"),
                ("speaker", 2),
                ("cluster-call", 2),
            ],
        )


if __name__ == "__main__":
    unittest.main()
