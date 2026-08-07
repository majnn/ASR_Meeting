from pathlib import Path
import unittest


class FrontendAssetsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.frontend_root = Path("D:/088 Coding/ASR_Meeting/frontend/src")

    def test_index_exposes_language_toggle_controls(self) -> None:
        html = (self.frontend_root / "index.html").read_text(encoding="utf-8")

        self.assertIn('id="lang-zh-button"', html)
        self.assertIn('id="lang-en-button"', html)
        self.assertIn('id="language-toggle"', html)
        self.assertIn('id="error-panel"', html)
        self.assertIn('id="error-details"', html)
        self.assertIn('id="execution-log-list"', html)
        self.assertIn('id="path-log-grid"', html)
        self.assertIn('id="cpu-threads-input"', html)
        self.assertIn('id="apply-cpu-threads-button"', html)
        self.assertIn('id="inference-device-select"', html)
        self.assertIn('id="apply-inference-device-button"', html)
        self.assertIn('id="emotion-enabled-input"', html)
        self.assertIn('id="apply-emotion-enabled-button"', html)
        self.assertIn('id="open-output-folder-button"', html)
        self.assertNotIn('accept="audio/*,video/*"', html)

    def test_app_wires_i18n_and_segment_audio_helpers(self) -> None:
        script = (self.frontend_root / "app.js").read_text(encoding="utf-8")
        client = (self.frontend_root / "api-client.js").read_text(encoding="utf-8")

        self.assertIn("const TRANSLATIONS =", script)
        self.assertIn("function setLanguage(", script)
        self.assertIn("getSegmentAudioUrl(", client)
        self.assertIn("play-segment-button", script)
        self.assertIn("active-segment", script)
        self.assertIn("scrollIntoView", script)
        self.assertIn("setActiveSegment(", script)
        self.assertIn("renderErrorDetails(", script)
        self.assertIn("task?.error_message", script)
        self.assertIn("_readError(", client)
        self.assertIn("inferSourceType(", script)
        self.assertIn("renderExecutionLog(", script)
        self.assertIn("setInterval(", script)
        self.assertIn("getExportUrl(", client)
        self.assertIn('export-txt-button', script)
        self.assertIn('export-json-button', script)
        self.assertIn("renderPathLog(", script)
        self.assertIn("readMediaDuration(", script)
        self.assertIn("updateCpuThreads(", client)
        self.assertIn("updateInferenceDevice(", client)
        self.assertIn("updateEmotionEnabled(", client)
        self.assertIn("inferenceDeviceSelect", script)
        self.assertIn("applyInferenceDeviceButton", script)
        self.assertIn("encodeURIComponent(file.name)", client)
        self.assertIn("emotionEnabledInput", script)
        self.assertIn("applyEmotionEnabledButton", script)
        self.assertIn("openOutputFolder(", client)
        self.assertIn("openOutputFolderButton", script)


if __name__ == "__main__":
    unittest.main()
