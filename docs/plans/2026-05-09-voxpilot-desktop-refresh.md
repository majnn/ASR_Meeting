# VoxPilot Desktop Refresh Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Rename the desktop client to VoxPilot and improve the task UI with visual stage icons while preventing background task windows from stealing focus.

**Architecture:** Keep the existing Electron shell and Python backend. Update desktop assets and package metadata only where user-facing branding appears, keep the backend runtime executable name compatible, and harden subprocess launch options in both Electron and Python media tools.

**Tech Stack:** Electron, vanilla HTML/CSS/JS, Python subprocess, unittest.

---

### Task 1: Brand And Stage UI Tests

**Files:**
- Modify: `tests/test_desktop_assets.py`

**Steps:**
1. Add assertions for VoxPilot product metadata, title text, and stage icons.
2. Run `python -m unittest tests.test_desktop_assets -v` and confirm the new assertions fail.

### Task 2: Hidden Process Tests

**Files:**
- Modify: `tests/test_media_pipeline.py`

**Steps:**
1. Assert media subprocess calls include hidden window startup options.
2. Run `python -m unittest tests.test_media_pipeline -v` and confirm the new assertions fail.

### Task 3: Implement UI And Process Changes

**Files:**
- Modify: `desktop/package.json`
- Modify: `desktop/main.js`
- Modify: `desktop/renderer/index.html`
- Modify: `desktop/renderer/app.js`
- Modify: `desktop/renderer/styles.css`
- Modify: `backend/src/media/probe.py`
- Modify: `backend/src/media/normalize.py`

**Steps:**
1. Rename visible desktop product to VoxPilot / 声航.
2. Add SVG icons to each pipeline stage.
3. Improve stage styling with a dashboard-like visual rhythm.
4. Add hidden subprocess startup info for Windows media commands.
5. Keep the packaged backend runtime path compatible with `ASR Meeting.exe`.

### Task 4: Verify And Rebuild

**Commands:**
- `python -m unittest discover -s tests -v`
- `node --check desktop/main.js`
- `node --check desktop/preload.js`
- `node --check desktop/renderer/app.js`
- `powershell -ExecutionPolicy Bypass -File scripts\build_portable.ps1`
- `npm run build:win`
