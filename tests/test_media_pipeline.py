import unittest
from pathlib import Path

from backend.src.media.probe import MediaProbeResult, parse_ffprobe_json, probe_media, run_probe_command
from backend.src.media.normalize import build_normalize_command, normalized_audio_path, run_normalize_command


class MediaProbeTests(unittest.TestCase):
    def test_parse_probe_result_for_audio_input(self) -> None:
        payload = {
            "format": {
                "filename": "meeting.mp3",
                "duration": "125.5",
                "format_name": "mp3",
            },
            "streams": [
                {
                    "codec_type": "audio",
                    "sample_rate": "44100",
                    "channels": 2,
                }
            ],
        }

        result = parse_ffprobe_json(payload)

        self.assertEqual(
            result,
            MediaProbeResult(
                source_path="meeting.mp3",
                source_type="audio",
                duration_seconds=125.5,
                container="mp3",
                audio_codec=None,
                sample_rate=44100,
                channels=2,
            ),
        )

    def test_parse_probe_result_for_video_input(self) -> None:
        payload = {
            "format": {
                "filename": "meeting.mp4",
                "duration": "3600.0",
                "format_name": "mov,mp4,m4a,3gp,3g2,mj2",
            },
            "streams": [
                {"codec_type": "video", "codec_name": "h264"},
                {
                    "codec_type": "audio",
                    "codec_name": "aac",
                    "sample_rate": "48000",
                    "channels": 1,
                },
            ],
        }

        result = parse_ffprobe_json(payload)

        self.assertEqual(result.source_type, "video")
        self.assertEqual(result.audio_codec, "aac")
        self.assertEqual(result.sample_rate, 48000)
        self.assertEqual(result.channels, 1)

    def test_probe_media_uses_ffprobe_command(self) -> None:
        commands: list[list[str]] = []

        def fake_runner(command: list[str]) -> str:
            commands.append(command)
            return '{"format": {"filename": "meeting.wav", "duration": "10"}, "streams": [{"codec_type": "audio", "codec_name": "pcm_s16le", "sample_rate": "16000", "channels": 1}]}'

        result = probe_media(Path("meeting.wav"), runner=fake_runner)

        self.assertEqual(result.source_type, "audio")
        self.assertEqual(commands[0][0], "ffprobe")
        self.assertIn("-show_format", commands[0])
        self.assertIn("-show_streams", commands[0])

    def test_run_probe_command_decodes_process_output_as_utf8_with_replacement(self) -> None:
        calls: list[dict[str, object]] = []

        def fake_run(command: list[str], **kwargs: object) -> object:
            calls.append(kwargs)

            class Completed:
                stdout = "{}"

            return Completed()

        import backend.src.media.probe as probe_module

        original_run = probe_module.subprocess.run
        probe_module.subprocess.run = fake_run
        try:
            output = run_probe_command(["ffprobe", "meeting.m4a"])
        finally:
            probe_module.subprocess.run = original_run

        self.assertEqual(output, "{}")
        self.assertEqual(calls[0]["encoding"], "utf-8")
        self.assertEqual(calls[0]["errors"], "replace")
        self.assertEqual(calls[0]["creationflags"], getattr(probe_module.subprocess, "CREATE_NO_WINDOW", 0))
        self.assertIn("startupinfo", calls[0])


class MediaNormalizeTests(unittest.TestCase):
    def test_normalized_audio_path_uses_wav_extension(self) -> None:
        target = normalized_audio_path(Path("D:/tasks/task-001"), "clip.mkv")

        self.assertEqual(target, Path("D:/tasks/task-001/normalized.wav"))

    def test_build_normalize_command_targets_pcm_wav(self) -> None:
        command = build_normalize_command(
            source_path=Path("D:/tasks/task-001/source.m4a"),
            target_path=Path("D:/tasks/task-001/normalized.wav"),
        )

        self.assertEqual(command[0], "ffmpeg")
        self.assertEqual(command[-1], "D:/tasks/task-001/normalized.wav")
        self.assertIn("-ar", command)
        self.assertIn("16000", command)
        self.assertIn("-ac", command)
        self.assertIn("1", command)
        self.assertIn("pcm_s16le", command)

    def test_run_normalize_command_decodes_process_output_as_utf8_with_replacement(self) -> None:
        calls: list[dict[str, object]] = []

        def fake_run(command: list[str], **kwargs: object) -> object:
            calls.append(kwargs)

            class Completed:
                stdout = ""

            return Completed()

        import backend.src.media.normalize as normalize_module

        original_run = normalize_module.subprocess.run
        normalize_module.subprocess.run = fake_run
        try:
            target = run_normalize_command(["ffmpeg", "input.m4a", "normalized.wav"])
        finally:
            normalize_module.subprocess.run = original_run

        self.assertEqual(target, Path("normalized.wav"))
        self.assertEqual(calls[0]["encoding"], "utf-8")
        self.assertEqual(calls[0]["errors"], "replace")
        self.assertEqual(calls[0]["creationflags"], getattr(normalize_module.subprocess, "CREATE_NO_WINDOW", 0))
        self.assertIn("startupinfo", calls[0])


if __name__ == "__main__":
    unittest.main()
