from pathlib import Path
import unittest


class DesktopAssetsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("D:/088 Coding/ASR_Meeting")

    def test_electron_package_declares_desktop_entrypoints(self) -> None:
        package_json = (self.root / "desktop" / "package.json").read_text(encoding="utf-8")

        self.assertIn('"main": "main.js"', package_json)
        self.assertIn('"description": "VoxPilot desktop client"', package_json)
        self.assertIn('"electron"', package_json)
        self.assertIn('"start"', package_json)
        self.assertIn('"build:win"', package_json)
        self.assertIn('"target": "dir"', package_json)
        self.assertIn('"productName": "VoxPilot"', package_json)
        self.assertIn('"appId": "com.local.voxpilot"', package_json)

    def test_main_process_starts_backend_and_streams_logs(self) -> None:
        main_js = (self.root / "desktop" / "main.js").read_text(encoding="utf-8")

        self.assertIn("BrowserWindow", main_js)
        self.assertIn("spawn(", main_js)
        self.assertIn("backend-log", main_js)
        self.assertIn("ASR_MEETING_PORT", main_js)
        self.assertIn("backend.src.main", main_js)
        self.assertIn('app.setName("VoxPilot")', main_js)
        self.assertIn('title: "VoxPilot"', main_js)
        self.assertIn("open-output-folder", main_js)
        self.assertIn("ensureDirectory", main_js)
        self.assertIn("resolveOutputFolder", main_js)
        self.assertIn("buildHiddenProcessOptions", main_js)

    def test_preload_exposes_safe_desktop_api(self) -> None:
        preload_js = (self.root / "desktop" / "preload.js").read_text(encoding="utf-8")

        self.assertIn("contextBridge", preload_js)
        self.assertIn("onBackendLog", preload_js)
        self.assertIn("getBackendUrl", preload_js)
        self.assertIn("openOutputFolder", preload_js)

    def test_renderer_has_modern_console_workspace(self) -> None:
        html = (self.root / "desktop" / "renderer" / "index.html").read_text(encoding="utf-8")
        script = (self.root / "desktop" / "renderer" / "app.js").read_text(encoding="utf-8")
        styles = (self.root / "desktop" / "renderer" / "styles.css").read_text(encoding="utf-8")

        self.assertIn("console-stream", html)
        self.assertIn("drop-zone", html)
        self.assertIn("VoxPilot", html)
        self.assertIn("声航", html)
        self.assertIn('id="language-toggle"', html)
        self.assertIn("data-i18n", html)
        self.assertIn("stage-icon", html)
        self.assertIn("<svg", html)
        self.assertIn("transcript-list", html)
        self.assertIn("window.desktopAPI", script)
        self.assertIn("TRANSLATIONS", script)
        self.assertIn("setLanguage", script)
        self.assertIn("handleDroppedFiles", script)
        self.assertIn("state.outputPath", script)
        self.assertIn("renderLogLine", script)
        self.assertIn("pollActiveTask", script)
        self.assertIn('openOutputFolder(state.outputPath)', script)
        self.assertIn("--cyan", styles)
        self.assertIn("backdrop-filter", styles)
        self.assertIn("linear-gradient", styles)
        self.assertIn(".statusbar", styles)
        self.assertIn(".stage-card", styles)
        self.assertIn(".stage-icon", styles)
        self.assertIn("minmax(0, 1fr)", styles)
        self.assertIn("#0c0c0c", styles)
        self.assertIn("Consolas", styles)
        self.assertIn("drop-zone.drag-over", styles)

    def test_desktop_docs_explain_runtime_and_console_logs(self) -> None:
        docs = (self.root / "docs" / "desktop-client.md").read_text(encoding="utf-8")

        self.assertIn("Electron", docs)
        self.assertIn("backend-log", docs)
        self.assertIn("realtime console", docs)
        self.assertIn("npm run build:win", docs)
        self.assertIn("win-unpacked", docs)


if __name__ == "__main__":
    unittest.main()
