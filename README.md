# ASR Meeting

Local-first meeting transcription project built around FunASR for offline, CPU-only processing.

## V1 Scope

V1 focuses on:

- local browser-based UI
- offline processing only
- CPU-only inference
- uploaded audio/video files as the primary input
- automatic media normalization before ASR
- speaker diarization with generic labels such as `SPEAKER_01`
- segment-level 3-class emotion analysis

V1 does not yet include production-ready real-time transcription.

## Local Environment

This project keeps its Python virtual environment inside the repository root as `.venv`.

Use the project-local interpreter on Windows:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip --version
```

Runtime input, output, and model files live in repository-root folders:

- `input/`
- `result/`
- `models/`

The `.tmp/` directory is reserved for development scratch files and tests only.

## Recommended Model

The project design uses `FunAudioLLM/Fun-ASR-Nano-2512` as the quality-first default model for local CPU inference.

The current project runtime loads Nano through vendored upstream compatibility files under `backend/vendor/fun_asr_nano`. This is required because the published Python package does not yet register `FunASRNano` by itself on Windows.

## Start the Local App

Recommended one-click startup:

```powershell
.\start_local_web.bat
```

This launcher will:

- use the project-local `.venv`
- set `FUNASR_MODEL_NAME=FunAudioLLM/Fun-ASR-Nano-2512`
- set `FUNASR_CPU_THREADS` to the machine logical CPU count unless you override it
- set `ASR_BATCH_MAX_SECONDS=45` unless you override it
- set `ASR_MEETING_ENABLE_EMOTION=true` unless you override it
- set `ASR_MEETING_INPUT_DIR` to `input\`
- set `ASR_MEETING_RESULT_DIR` to `result\`
- set `MODELSCOPE_CACHE` to `models\modelscope-cache`
- start the local server
- open the browser automatically

Manual startup is also available:

```powershell
$env:ASR_MEETING_INPUT_DIR='D:\088 Coding\ASR_Meeting\input'
$env:ASR_MEETING_RESULT_DIR='D:\088 Coding\ASR_Meeting\result'
$env:MODELSCOPE_CACHE='D:\088 Coding\ASR_Meeting\models\modelscope-cache'
$env:FUNASR_MODEL_NAME='FunAudioLLM/Fun-ASR-Nano-2512'
$env:FUNASR_CPU_THREADS=[Environment]::ProcessorCount
$env:ASR_BATCH_MAX_SECONDS='45'
$env:ASR_MEETING_ENABLE_EMOTION='true'
.\.venv\Scripts\python.exe -m backend.src.main
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Runtime Configuration

Supported environment variables:

- `ASR_MEETING_HOST`
- `ASR_MEETING_PORT`
- `ASR_MEETING_INPUT_DIR`
- `ASR_MEETING_RESULT_DIR`
- `ASR_MODEL_ALIAS`
- `FUNASR_MODEL_NAME`
- `FUNASR_CPU_THREADS`
- `ASR_BATCH_MAX_SECONDS`
- `ASR_MEETING_ENABLE_EMOTION`
- `MODELSCOPE_CACHE`

Supported `ASR_MODEL_ALIAS` values:

- `sensevoice`
- `paraformer`
- `paraformer-en`
- `fun-asr-nano`
- `nano`

`FUNASR_MODEL_NAME` still wins if both variables are set.

If `FUNASR_MODEL_NAME` is unset, the app stays in placeholder mode and does not try to initialize a real FunASR model.

## Speed Tuning

If CPU usage stays below 50%, increase the worker count first:

```powershell
$env:FUNASR_CPU_THREADS=[Environment]::ProcessorCount
```

For long recordings, you can also reduce per-batch overhead by increasing the ASR batch window:

```powershell
$env:ASR_BATCH_MAX_SECONDS='45'
```

Emotion analysis is useful but adds another model pass over every transcript segment. Disable it when throughput matters more than segment-level emotion labels:

```powershell
$env:ASR_MEETING_ENABLE_EMOTION='false'
```

The web UI also exposes CPU threads and emotion analysis controls under the runtime panel. These apply to new task runs in the current server session.

## Current Demo Flow

1. Upload a local audio/video file.
2. Create a local task.
3. Run the task.
4. Read the generated transcript result.

Each completed task writes:

- `result.json`
- `transcript.json`
- `transcript.txt`
- `transcript.srt`

To create a lightweight benchmark input manifest:

```powershell
.\.venv\Scripts\python.exe -m backend.src.benchmark input .tmp\benchmark
```

## Current Nano Status

- `Fun-ASR-Nano-2512` now initializes successfully in the project-local environment.
- Real CPU inference has been verified on the bundled sample audio.
- The stable integration path currently avoids built-in VAD because the upstream `funasr` VAD merge path still throws an internal error for this model combination.

## Test Suite

```powershell
$env:PYTHONPATH='D:\088 Coding\ASR_Meeting'
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```
