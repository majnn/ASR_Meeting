# FunASR Local Meeting Web App Design

**Date:** 2026-04-22
**Status:** Approved
**Scope:** V1

---

## 1. Goal

Build a local-first browser-based meeting transcription app that runs fully offline on a CPU-only laptop. The app must accept uploaded audio and video files, normalize them into a model-friendly format, and generate:

- timestamped transcript text
- speaker diarization labels such as `SPEAKER_01`
- segment-level emotion labels
- exportable results for review and archiving

V1 prioritizes existing file upload and offline processing over real-time transcription.

---

## 2. Product Boundaries

### In Scope

- Local web UI opened in a browser
- Offline processing on a local machine
- CPU-only inference
- Upload of audio and video files
- Automatic audio extraction and normalization
- Long recording support for 1-2 hour meetings
- ASR with FunASR-based models
- Speaker diarization without identifying real names
- Segment-level emotion classification
- Export to `txt` and `json`

### Out of Scope for V1

- Real-time microphone transcription as a shipping feature
- Speaker identity recognition by person name
- Fine-grained multi-label emotion taxonomy
- Cloud sync or external API dependency
- Multi-user deployment
- High-concurrency batch farm processing

---

## 3. Recommended Architecture

V1 uses a task-based local pipeline with a browser UI and a local backend service.

### Frontend

- Browser-based local web app
- Upload page for audio/video files
- Task status page with stage-level progress
- Results page with transcript, speaker labels, emotion labels, and export actions

### Backend

- Local HTTP service
- Task queue for asynchronous processing
- Per-task working directory with persisted intermediate artifacts
- Stage-based execution so failures are observable and recoverable

### Processing Pipeline

1. Save uploaded source file
2. Probe media metadata
3. Extract/normalize audio to `16kHz`, `mono`, `PCM 16-bit`, `wav`
4. Run VAD and build processing chunks
5. Run ASR on chunks with CPU-aware batching
6. Run speaker diarization and align results to transcript segments
7. Run segment-level emotion classification
8. Merge all outputs into a unified task result
9. Render and export results

---

## 4. Model Strategy

### ASR

- Primary direction: FunASR-based offline ASR
- Quality-first default: `Fun-ASR-Nano`
- Long-term optional speed mode: `Paraformer-large INT8`

Reasoning:

- Fun-ASR-Nano better matches noisy meeting and mixed-language scenarios
- Paraformer can be added later as a speed-focused option
- V1 should avoid a dual-mode UI until the baseline flow is proven stable

### Speaker Diarization

- Use `CAM++`
- Output generic speaker labels only, such as `SPEAKER_01`, `SPEAKER_02`

Reasoning:

- This satisfies the need to know who spoke when without adding speaker enrollment or voiceprint management

### Emotion Recognition

- V1 uses simple 3-class segment-level labels:
  - `positive`
  - `neutral`
  - `negative`

Reasoning:

- Easier to implement and validate on CPU-only hardware
- More stable than a large fine-grained emotion taxonomy
- Good enough for meeting review and follow-up analysis

---

## 5. Media Input Design

The input layer must be intentionally permissive because real-world meeting files may arrive in many formats.

### Input Policy

- Accept common audio files
- Accept common video files
- Treat the source file as an input artifact, not a model input

### Standardization Policy

All source media must be transformed into one normalized audio asset before any speech processing begins:

- container: `wav`
- sample rate: `16kHz`
- channels: `mono`
- encoding: `PCM 16-bit`

### Why Normalize First

- Keeps downstream models on one consistent input contract
- Improves debugging and reproducibility
- Simplifies long-audio chunking
- Makes it easier to inspect, replay, and reprocess failed tasks

---

## 6. Long Recording Strategy

The system must not attempt to process an entire 1-2 hour meeting as a single opaque inference call.

### Required Strategy

- Use media normalization first
- Use VAD to remove long silence and find speech regions
- Group speech regions into manageable work batches
- Persist intermediate outputs to disk
- Merge final results in timestamp order

### Benefits

- Lower peak memory pressure
- Better CPU utilization
- Reduced risk of total task loss on failure
- Cleaner progress reporting for long-running jobs

---

## 7. Task Lifecycle

Each uploaded file becomes one local task.

### Task States

1. `uploaded`
2. `probing`
3. `normalizing`
4. `segmenting`
5. `transcribing`
6. `diarizing`
7. `emotion_analyzing`
8. `merging`
9. `completed`
10. `failed`

### Task Persistence

Each task should persist:

- original file path
- normalized audio path
- stage status
- duration
- logs or error message
- segment-level outputs
- final export files

This allows page refresh, restart visibility, and failure diagnosis.

---

## 8. CPU and Threading Strategy

The app is designed for local laptops without GPU support.

### Principles

- Do not consume all CPU cores by default
- Make thread count configurable
- Favor stability over absolute peak throughput
- Keep only limited intra-task parallelism in V1

### Practical Defaults

- Use a conservative default thread count based on a fraction of logical cores
- Avoid multiple heavy tasks running in parallel in V1
- Keep VAD and export stages lightweight
- Treat ASR as the main CPU-intensive stage

---

## 9. Result Data Model

V1 should store a task-level record plus a list of ordered transcript segments.

### Task-Level Fields

- `task_id`
- `source_filename`
- `source_type`
- `duration_seconds`
- `status`
- `created_at`
- `started_at`
- `finished_at`
- `error_message`
- `artifacts`

### Segment-Level Fields

- `segment_id`
- `start`
- `end`
- `speaker_id`
- `text`
- `emotion`
- `confidence_asr`
- `confidence_emotion`
- `language`

This structure supports UI rendering and later export to `txt`, `json`, `docx`, `xlsx`, or `srt`.

---

## 10. Frontend Design

V1 frontend should remain simple and practical.

### Page 1: Upload

- Drag-and-drop or file picker
- Support audio and video uploads
- Show basic file details
- Submit file to create a processing task

### Page 2: Task Status

- Show current task stage
- Show stage progress and overall status
- Show error reason if the task fails
- Support revisiting a task after refresh

### Page 3: Results

- Show transcript in time order
- Show speaker label for each segment
- Show emotion label for each segment
- Allow filtering by speaker
- Allow filtering by emotion
- Export `txt` and `json`

---

## 11. Error Handling

The system must fail explicitly and locally, not silently.

### Failure Cases to Cover

- unsupported or unreadable media
- probe failure
- normalization failure
- no usable speech found
- ASR failure
- diarization failure
- emotion stage failure
- merge/export failure

### Error Handling Policy

- record the failing stage
- keep human-readable error text
- keep intermediate files when helpful
- do not crash the whole app because one task fails

---

## 12. Acceptance Criteria for V1

V1 is successful if it can:

- run locally in a browser-backed interface
- accept uploaded audio and video files
- normalize source media into standard WAV
- process 1-2 hour recordings without collapsing
- output timestamped transcript text
- output diarized speaker labels
- output 3-class segment emotion labels
- export `txt` and `json`

---

## 13. Future Extensions

These are explicitly deferred but should remain architecturally possible:

- real-time microphone transcription
- selectable quality/speed ASR modes
- richer emotion taxonomy
- automatic meeting summary generation
- `docx`, `xlsx`, and `srt` export
- packaged Windows desktop app shell

---

## 14. Final Recommendation

Proceed with a browser-based local application using a staged task pipeline. Keep V1 focused on uploaded file processing, CPU-only stability, generic speaker diarization, and simple 3-class emotion analysis. This gives the project the best chance of becoming genuinely usable before adding real-time or desktop packaging work.
