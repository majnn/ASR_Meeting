# Local Run Guide

## Prerequisites

- Windows with Python 3.11 available to create `.venv`
- Project-local virtual environment at `D:\088 Coding\ASR_Meeting\.venv`
- Media tooling available for real pipeline execution:
  - `ffprobe`
  - `ffmpeg`
- Project-local Python dependencies installed in `.venv`, including:
  - `funasr`
  - `onnxruntime`
  - `torch` CPU build
  - `torchaudio` CPU build
  - `transformers`
  - `openai-whisper`
- V1 currently uses a lightweight local HTTP server plus static frontend assets.

## Recommended Startup

Double-click or run:

```powershell
.\start_local_web.bat
```

This launcher uses the project-local environment and sets:

- `FUNASR_MODEL_NAME=FunAudioLLM/Fun-ASR-Nano-2512`
- `FUNASR_CPU_THREADS=4`
- `ASR_MEETING_HOST=127.0.0.1`
- `ASR_MEETING_PORT=8000`
- `ASR_MEETING_INPUT_DIR=D:\088 Coding\ASR_Meeting\input`
- `ASR_MEETING_RESULT_DIR=D:\088 Coding\ASR_Meeting\result`
- `MODELSCOPE_CACHE=D:\088 Coding\ASR_Meeting\models\modelscope-cache`

It will also open the browser automatically.

## Nano Integration Notes

The current project uses vendored upstream compatibility files under `backend/vendor/fun_asr_nano` to load `Fun-ASR-Nano-2512`.

Reason:

- the model itself downloads correctly from ModelScope or Hugging Face
- but the published `funasr` Python package on Windows does not currently register `FunASRNano` by itself
- the vendored upstream source does register it, so the project runtime now injects that path automatically

Real CPU inference has been verified successfully on the bundled Nano sample audio.

## Manual Startup

From the project root:

```powershell
$env:ASR_MEETING_INPUT_DIR='D:\088 Coding\ASR_Meeting\input'
$env:ASR_MEETING_RESULT_DIR='D:\088 Coding\ASR_Meeting\result'
$env:MODELSCOPE_CACHE='D:\088 Coding\ASR_Meeting\models\modelscope-cache'
$env:FUNASR_MODEL_NAME='FunAudioLLM/Fun-ASR-Nano-2512'
$env:FUNASR_CPU_THREADS='4'
.\.venv\Scripts\python.exe -m backend.src.main
```

The server starts on `http://127.0.0.1:8000` by default.

## What Works Right Now

- Serves the local frontend from `frontend/src`
- Exposes JSON task endpoints:
  - `GET /api/tasks`
  - `POST /api/tasks`
  - `POST /api/tasks/upload`
  - `POST /api/tasks/{task_id}/run`
  - `GET /api/tasks/{task_id}`
  - `GET /api/tasks/{task_id}/result`
- Stores uploaded source files under `input/<project-name>/`
- Stores runtime result files under `result/<project-name>/<task-id>/`
- Stores model cache under `models/modelscope-cache`
- Executes real `ffprobe` and `ffmpeg` when available
- Uses real `Fun-ASR-Nano-2512` initialization when configured
- Keeps placeholder mode safe unless `FUNASR_MODEL_NAME` is explicitly set
- Generates `result.json`, `transcript.txt`, and `transcript.json` on task run
- Generates `transcript.srt` for subtitle workflows

## Current V1 State

Implemented:

- task storage
- upload-backed task creation
- media probe/normalize command building and runtime execution
- segmentation helpers
- ASR/diarization/emotion wrappers
- merge/orchestrator skeletons
- local API server
- static frontend shell
- txt/json exporters
- upload -> run -> result local task loop
- project-local Python 3.11 environment for FunASR dependencies
- one-click startup script for `Fun-ASR-Nano-2512`
- model aliases through `ASR_MODEL_ALIAS`
- benchmark manifest generation through `python -m backend.src.benchmark`
- vendored Nano compatibility runtime
- verified Nano initialization and plain CPU transcription path

Not fully integrated yet:

- stable built-in Nano + VAD combined path inside upstream `funasr`
- real diarization and emotion inference
- automatic task execution immediately after upload

## Manual Flow

1. Start the local server.
2. Open `http://127.0.0.1:8000`.
3. Choose an audio or video file.
4. Click `Create Local Task`.
5. Click `Run Task`.
6. Refresh task state to load generated transcript segments.

## Tests

Run the focused regression checks with the project-local interpreter:

```powershell
$env:PYTHONPATH='D:\088 Coding\ASR_Meeting'
.\.venv\Scripts\python.exe -m unittest tests.test_asr_real_runner -v
.\.venv\Scripts\python.exe -m unittest tests.test_config -v
.\.venv\Scripts\python.exe -m unittest tests.test_local_server -v
.\.venv\Scripts\python.exe -m unittest tests.test_run_task_flow -v
```
