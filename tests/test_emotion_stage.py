import unittest

from backend.src.pipeline.emotion import Emotion2VecRunner, EmotionPrediction, EmotionStage


class EmotionStageTests(unittest.TestCase):
    def test_emotion_stage_returns_three_class_predictions(self) -> None:
        responses = [
            {"emotion": "positive", "confidence": 0.81},
            {"emotion": "neutral", "confidence": 0.74},
            {"emotion": "negative", "confidence": 0.9},
        ]

        def fake_runner(segment_audio_paths):
            self.assertEqual(segment_audio_paths, ["seg1.wav", "seg2.wav", "seg3.wav"])
            return responses

        stage = EmotionStage(runner=fake_runner)

        result = stage.classify(["seg1.wav", "seg2.wav", "seg3.wav"])

        self.assertEqual(
            result,
            [
                EmotionPrediction(emotion="positive", confidence=0.81),
                EmotionPrediction(emotion="neutral", confidence=0.74),
                EmotionPrediction(emotion="negative", confidence=0.9),
            ],
        )

    def test_emotion_stage_returns_empty_for_no_segments(self) -> None:
        stage = EmotionStage()
        self.assertEqual(stage.classify([]), [])

    def test_emotion_stage_uses_real_runner_when_available(self) -> None:
        class FakeRealRunner:
            def run(self, segment_audio_paths):
                self.paths = segment_audio_paths
                return [{"emotion": "negative", "confidence": 0.67}]

        real_runner = FakeRealRunner()
        stage = EmotionStage(real_runner=real_runner)

        result = stage.classify(["seg1.wav"])

        self.assertEqual(real_runner.paths, ["seg1.wav"])
        self.assertEqual(result, [EmotionPrediction(emotion="negative", confidence=0.67)])


class Emotion2VecRunnerTests(unittest.TestCase):
    def test_runner_maps_labels_to_three_class_output(self) -> None:
        class FakeModel:
            def generate(self, input, **kwargs):
                return [
                    {"labels": ["happy", "neutral"], "scores": [0.9, 0.1]},
                    {"labels": ["angry", "sad"], "scores": [0.8, 0.2]},
                    {"labels": ["neutral", "surprise"], "scores": [0.6, 0.4]},
                ]

        runner = Emotion2VecRunner(
            model_name="emotion2vec_plus_base",
            ncpu=2,
            device="cuda:0",
            model_factory=lambda **kwargs: FakeModel(),
        )

        result = runner.run(["seg1.wav", "seg2.wav", "seg3.wav"])

        self.assertEqual(
            result,
            [
                {"emotion": "positive", "confidence": 0.9},
                {"emotion": "negative", "confidence": 0.8},
                {"emotion": "neutral", "confidence": 0.6},
            ],
        )

    def test_runner_batches_large_segment_lists(self) -> None:
        calls = []
        factory_kwargs = {}

        class FakeModel:
            def generate(self, input, **kwargs):
                calls.append(list(input))
                return [{"emotion": "neutral", "confidence": 0.5} for _ in input]

        def fake_factory(**kwargs):
            factory_kwargs.update(kwargs)
            return FakeModel()

        runner = Emotion2VecRunner(
            model_name="emotion2vec_plus_base",
            ncpu=2,
            device="cuda:0",
            model_factory=fake_factory,
            batch_size=2,
        )

        result = runner.run(["seg1.wav", "seg2.wav", "seg3.wav", "seg4.wav", "seg5.wav"])

        self.assertEqual(len(result), 5)
        self.assertEqual(factory_kwargs["device"], "cuda:0")
        self.assertEqual(calls, [["seg1.wav", "seg2.wav"], ["seg3.wav", "seg4.wav"], ["seg5.wav"]])


if __name__ == "__main__":
    unittest.main()
