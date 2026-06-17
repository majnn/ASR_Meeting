# FunASR Local Meeting Web App Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a local CPU-only web app that accepts uploaded audio/video files, normalizes them, runs offline meeting transcription with speaker diarization and 3-class emotion analysis, and exports structured results.

**Architecture:** Use a local browser frontend plus a local backend with a staged asynchronous task pipeline. Persist per-task artifacts on disk so long recordings can be processed safely and the UI can show progress, failures, and results without losing context.

**Tech Stack:** Python, local web backend, browser frontend, FFmpeg/ffprobe, FunASR, CAM++, local emotion classifier, filesystem task storage, tests with pytest or unittest.

---

### Task 1: Scaffold the project structure

**Files:**
- Create: `backend/`
- Create: `frontend/`
- Create: `docs/plans/`
- Create: `tests/`
- Create: `backend/src/`

**Step 1: Create the base directories**

Create a minimal directory layout for backend code, frontend assets, and tests.

**Step 2: Add a README section describing V1 scope**

Document that V1 is local, offline, CPU-only, upload-first, and not yet real-time.

**Step 3: Add a basic app entrypoint placeholder**

Create the backend application entrypoint with a clear startup path.

**Step 4: Verify the structure exists**

Run a directory listing command and verify expected folders are present.

**Step 5: Commit**

```bash
git add backend frontend tests docs/plans
git commit -m "chore: scaffold local meeting web app structure"
```

### Task 2: Define task and artifact data models

**Files:**
- Create: `backend/src/domain/models.py`
- Create: `tests/test_domain_models.py`

**Step 1: Write the failing tests**

Add tests for:

- task status enum values
- task metadata serialization
- segment result serialization
- artifact path storage

**Step 2: Run tests to verify failure**

Run the domain model tests and confirm they fail because the models do not exist yet.

**Step 3: Write the minimal implementation**

Implement dataclasses or pydantic models for:

- task record
- segment result
- artifact manifest
- task status enum

**Step 4: Run tests to verify success**

Run the domain tests again and confirm they pass.

**Step 5: Commit**

```bash
git add backend/src/domain/models.py tests/test_domain_models.py
git commit -m "feat: add task and segment domain models"
```

### Task 3: Implement local task storage

**Files:**
- Create: `backend/src/storage/task_store.py`
- Create: `tests/test_task_store.py`

**Step 1: Write the failing tests**

Cover:

- create task directory
- save task metadata
- update status
- load persisted task
- list tasks

**Step 2: Run tests to verify failure**

Run the storage tests and confirm missing implementation.

**Step 3: Write the minimal implementation**

Implement a filesystem-backed store using one directory per task and JSON metadata files.

**Step 4: Run tests to verify success**

Run storage tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/storage/task_store.py tests/test_task_store.py
git commit -m "feat: add filesystem-backed task storage"
```

### Task 4: Add media probing and normalization

**Files:**
- Create: `backend/src/media/probe.py`
- Create: `backend/src/media/normalize.py`
- Create: `tests/test_media_probe.py`
- Create: `tests/test_media_normalize.py`

**Step 1: Write the failing tests**

Add tests for:

- probe result parsing
- audio/video input detection
- normalized target path generation
- ffmpeg command construction for `16kHz mono PCM WAV`

**Step 2: Run tests to verify failure**

Run media tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement wrappers that build and run:

- `ffprobe` for source metadata
- `ffmpeg` for extracting or converting to normalized WAV

**Step 4: Run tests to verify success**

Run media tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/media/probe.py backend/src/media/normalize.py tests/test_media_probe.py tests/test_media_normalize.py
git commit -m "feat: add media probing and normalization"
```

### Task 5: Add VAD-based segmentation and batching

**Files:**
- Create: `backend/src/pipeline/segmenter.py`
- Create: `tests/test_segmenter.py`

**Step 1: Write the failing tests**

Cover:

- empty-speech handling
- VAD segment normalization
- batch grouping behavior for long recordings
- stable timestamp ordering

**Step 2: Run tests to verify failure**

Run segmentation tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement helpers that:

- run VAD
- produce speech segments
- group segments into work batches

**Step 4: Run tests to verify success**

Run segmentation tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/pipeline/segmenter.py tests/test_segmenter.py
git commit -m "feat: add speech segmentation and batching"
```

### Task 6: Add ASR stage wrapper

**Files:**
- Create: `backend/src/pipeline/asr.py`
- Create: `tests/test_asr_stage.py`

**Step 1: Write the failing tests**

Cover:

- ASR stage initialization
- chunk input invocation
- transcript segment mapping
- CPU thread configuration

**Step 2: Run tests to verify failure**

Run ASR stage tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement a stage wrapper that accepts normalized chunk inputs and returns transcript segments with timestamps.

**Step 4: Run tests to verify success**

Run ASR tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/pipeline/asr.py tests/test_asr_stage.py
git commit -m "feat: add FunASR transcription stage wrapper"
```

### Task 7: Add speaker diarization stage wrapper

**Files:**
- Create: `backend/src/pipeline/diarization.py`
- Create: `tests/test_diarization_stage.py`

**Step 1: Write the failing tests**

Cover:

- diarization stage invocation
- speaker label formatting
- stable speaker segment ordering
- no-name generic speaker behavior

**Step 2: Run tests to verify failure**

Run diarization tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement a wrapper around diarization inference that returns timestamped speaker spans using generic labels.

**Step 4: Run tests to verify success**

Run diarization tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/pipeline/diarization.py tests/test_diarization_stage.py
git commit -m "feat: add speaker diarization stage wrapper"
```

### Task 8: Add emotion analysis stage wrapper

**Files:**
- Create: `backend/src/pipeline/emotion.py`
- Create: `tests/test_emotion_stage.py`

**Step 1: Write the failing tests**

Cover:

- 3-class emotion output
- confidence field presence
- segment-level classification behavior
- fallback for missing audio slice

**Step 2: Run tests to verify failure**

Run emotion tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement a segment-level emotion classifier wrapper that returns `positive`, `neutral`, or `negative`.

**Step 4: Run tests to verify success**

Run emotion tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/pipeline/emotion.py tests/test_emotion_stage.py
git commit -m "feat: add segment emotion analysis stage"
```

### Task 9: Add transcript merge logic

**Files:**
- Create: `backend/src/pipeline/merge.py`
- Create: `tests/test_merge_pipeline.py`

**Step 1: Write the failing tests**

Cover:

- transcript and speaker alignment
- emotion attachment per segment
- chronological sorting
- final result payload generation

**Step 2: Run tests to verify failure**

Run merge tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement merge logic that produces the final ordered task result object.

**Step 4: Run tests to verify success**

Run merge tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/pipeline/merge.py tests/test_merge_pipeline.py
git commit -m "feat: add transcript merge pipeline"
```

### Task 10: Add task orchestrator

**Files:**
- Create: `backend/src/pipeline/orchestrator.py`
- Create: `tests/test_orchestrator.py`

**Step 1: Write the failing tests**

Cover:

- stage transitions
- failure state recording
- intermediate artifact persistence
- completion state generation

**Step 2: Run tests to verify failure**

Run orchestrator tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement the local staged task runner that executes the pipeline and updates task state.

**Step 4: Run tests to verify success**

Run orchestrator tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/pipeline/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: add local task orchestrator"
```

### Task 11: Add backend API endpoints

**Files:**
- Create: `backend/src/api/app.py`
- Create: `backend/src/api/routes/tasks.py`
- Create: `tests/test_api_tasks.py`

**Step 1: Write the failing tests**

Cover:

- upload endpoint
- list tasks endpoint
- task detail endpoint
- result retrieval endpoint

**Step 2: Run tests to verify failure**

Run API tests and confirm failure.

**Step 3: Write the minimal implementation**

Add routes for:

- creating a task from upload
- polling task status
- retrieving results
- downloading exports

**Step 4: Run tests to verify success**

Run API tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/api/app.py backend/src/api/routes/tasks.py tests/test_api_tasks.py
git commit -m "feat: add task API endpoints"
```

### Task 12: Build the browser UI

**Files:**
- Create: `frontend/src/`
- Create: `frontend/src/pages/UploadPage.*`
- Create: `frontend/src/pages/TaskPage.*`
- Create: `frontend/src/pages/ResultPage.*`
- Create: `frontend/src/api/client.*`

**Step 1: Write the failing UI tests if the chosen frontend stack supports them**

Cover:

- upload flow
- task polling
- result rendering
- export actions

**Step 2: Run tests to verify failure**

Run frontend tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement:

- upload page
- status page
- result page
- speaker and emotion filters

**Step 4: Run tests to verify success**

Run frontend tests again and confirm pass.

**Step 5: Commit**

```bash
git add frontend/src
git commit -m "feat: add local meeting web UI"
```

### Task 13: Add export generation

**Files:**
- Create: `backend/src/exporters/txt_exporter.py`
- Create: `backend/src/exporters/json_exporter.py`
- Create: `tests/test_exporters.py`

**Step 1: Write the failing tests**

Cover:

- txt transcript rendering
- json result export
- deterministic export filenames

**Step 2: Run tests to verify failure**

Run exporter tests and confirm failure.

**Step 3: Write the minimal implementation**

Implement export generation and artifact registration.

**Step 4: Run tests to verify success**

Run exporter tests again and confirm pass.

**Step 5: Commit**

```bash
git add backend/src/exporters tests/test_exporters.py
git commit -m "feat: add txt and json exporters"
```

### Task 14: Add end-to-end smoke coverage

**Files:**
- Create: `tests/test_smoke_local_pipeline.py`
- Modify: `README.md`

**Step 1: Write the failing smoke test**

Cover a simple local pipeline flow from upload through result export using fixtures and stubs where necessary.

**Step 2: Run the smoke test to verify failure**

Run the smoke test and confirm failure.

**Step 3: Write the minimal implementation adjustments**

Fix any wiring issues needed for a complete local V1 path.

**Step 4: Run the smoke test and targeted suite**

Run the smoke test plus the most important backend tests and confirm pass.

**Step 5: Commit**

```bash
git add tests/test_smoke_local_pipeline.py README.md
git commit -m "test: add local pipeline smoke coverage"
```

### Task 15: Add local run documentation

**Files:**
- Modify: `README.md`
- Create: `docs/local-run.md`

**Step 1: Document prerequisites**

List CPU-only assumptions, model/runtime prerequisites, and FFmpeg requirements.

**Step 2: Document startup**

Describe how to run backend, frontend, and where task artifacts are stored.

**Step 3: Document V1 limitations**

Call out that V1 is upload-first and not yet real-time.

**Step 4: Review documentation for clarity**

Confirm a new developer can follow it without project history.

**Step 5: Commit**

```bash
git add README.md docs/local-run.md
git commit -m "docs: add local setup and usage guide"
```

---

Plan complete and saved to `docs/plans/2026-04-22-funasr-local-meeting-web.md`.

Two execution options:

1. Subagent-Driven (this session) - I dispatch fresh subagent per task, review between tasks, and keep momentum here.
2. Parallel Session (separate) - Open a new session and use `executing-plans` to work through the plan task-by-task.

Which approach?
