import { ApiClient } from "./api-client.js";

const client = new ApiClient();
const transcriptList = document.getElementById("transcript-list");
const fileInput = document.getElementById("file-input");
const fileMeta = document.getElementById("file-meta");
const railStatus = document.getElementById("rail-status");
const railMode = document.getElementById("rail-mode");
const railPipeline = document.getElementById("rail-pipeline");
const railRuntime = document.getElementById("rail-runtime");
const taskCard = document.getElementById("task-card");
const taskMeta = document.getElementById("task-meta");
const taskLogGrid = document.getElementById("task-log-grid");
const pathLogGrid = document.getElementById("path-log-grid");
const executionLogList = document.getElementById("execution-log-list");
const statusStrip = document.getElementById("status-strip");
const speakerFilter = document.getElementById("speaker-filter");
const emotionFilter = document.getElementById("emotion-filter");
const runTaskButton = document.getElementById("run-task-button");
const langZhButton = document.getElementById("lang-zh-button");
const langEnButton = document.getElementById("lang-en-button");
const errorPanel = document.getElementById("error-panel");
const errorDetails = document.getElementById("error-details");
const cpuThreadsInput = document.getElementById("cpu-threads-input");
const applyCpuThreadsButton = document.getElementById("apply-cpu-threads-button");
const inferenceDeviceSelect = document.getElementById("inference-device-select");
const applyInferenceDeviceButton = document.getElementById("apply-inference-device-button");
const emotionEnabledInput = document.getElementById("emotion-enabled-input");
const applyEmotionEnabledButton = document.getElementById("apply-emotion-enabled-button");
const createTaskButton = document.getElementById("create-task-button");
const openOutputFolderButton = document.getElementById("open-output-folder-button");

const TRANSLATIONS = {
  zh: {
    pageTitle: "ASR 会议控制台",
    rail: { eyebrow: "本地控制台", status: "状态", mode: "模式", pipeline: "处理管线", runtime: "运行配置" },
    hero: {
      eyebrow: "会议智能",
      title: "上传录音或录像，所有数据都留在本机。",
      copy: "音频和视频会先在本地标准化，再通过纯 CPU 流水线完成转写、说话人分离和片段级情感分析。",
      metricInput: "输入",
      metricInputValue: "音频 / 视频",
      metricOutput: "输出",
      metricOutputValue: "TXT / JSON",
      metricEmotion: "情感",
      metricEmotionValue: "三分类",
    },
    upload: {
      stage: "阶段 01",
      title: "上传任务",
      dropTitle: "拖入文件或点击选择",
      dropSubtitle: "支持音频和视频，进入推理前会先统一标准化。",
      noFile: "尚未选择文件",
      selected: "已选择文件",
      createTask: "创建本地任务",
    },
    progress: {
      stage: "阶段 02",
      title: "任务进度",
      taskId: "任务 ID",
      notCreated: "尚未创建",
      currentStage: "当前阶段",
      waiting: "等待中",
      duration: "时长",
      source: "来源",
      waitingForUpload: "等待上传文件",
      refresh: "刷新任务状态",
      runTask: "运行任务",
    },
    taskLog: {
      eyebrow: "运行时",
      title: "任务日志",
      stage: "阶段",
      vadSegments: "VAD 片段",
      asrBatches: "ASR 批次",
      asrSegments: "ASR 片段",
      diarization: "说话人分离",
      emotion: "情感片段",
      fallback: "回退",
      asrModel: "ASR 模型",
      asrVad: "ASR VAD",
      diarizationModel: "说话人模型",
      emotionModel: "情感模型",
      yes: "是",
      no: "否",
    },
    paths: {
      eyebrow: "目录",
      title: "项目路径",
      input: "输入目录",
      result: "结果目录",
      models: "模型目录",
    },
    cpu: {
      eyebrow: "CPU",
      title: "处理线程",
      apply: "应用线程数",
    },
    device: {
      eyebrow: "设备",
      title: "推理设备",
      cpu: "CPU",
      gpu: "GPU",
      auto: "自动",
      apply: "应用",
      gpuUnavailable: "CUDA GPU 不可用",
    },
    emotionControl: {
      eyebrow: "情感",
      title: "情感识别",
      enabled: "启用",
      apply: "应用",
      on: "开",
      off: "关",
    },
    errors: {
      eyebrow: "诊断",
      title: "错误详情",
      none: "当前没有错误。",
      taskFailurePrefix: "任务失败",
      requestFailurePrefix: "请求失败",
    },
    results: {
      stage: "阶段 03",
      title: "转写结果",
      exportTxt: "导出 TXT",
      exportJson: "导出 JSON",
      openOutputFolder: "打开输出文件夹",
      noSegments: "当前还没有可展示的转写片段。",
      allSpeakers: "全部说话人",
      allEmotions: "全部情感",
      play: "播放片段",
      sourceAudio: "原始音频",
      normalizedReady: "标准化完成",
    },
    transcript: { language: "语言", asr: "ASR", emotion: "情感" },
    status: {
      idle: "空闲",
      ready: "准备就绪",
      uploading: "上传中",
      running: "运行中",
      noFile: "请先选择文件",
      createTaskFirst: "请先创建任务",
      txtExported: "TXT 导出文件已写入任务目录",
      jsonExported: "JSON 导出文件已写入任务目录",
      segmentAudioMissing: "该片段音频暂不可用",
      requestFailed: "请求失败",
      outputFolderOpened: "已打开输出文件夹",
    },
    runtime: {
      placeholder: "占位模式 / 待接入",
      pipelineUnavailable: "处理管线不可用",
      offlineCpu: "离线 / CPU",
      offlineGpu: "离线 / GPU",
      offlineAuto: "离线 / 自动",
      threads: "线程",
    },
    stageNames: {
      uploaded: "已上传",
      probing: "媒体探测",
      normalizing: "标准化",
      segmenting: "分段",
      transcribing: "转写",
      diarizing: "说话人分离",
      emotion_analyzing: "情感分析",
      merging: "合并",
      completed: "完成",
      failed: "失败",
      waiting: "等待中",
    },
    emotions: { positive: "积极", neutral: "中性", negative: "消极" },
  },
  en: {
    pageTitle: "ASR Meeting Console",
    rail: { eyebrow: "Local Console", status: "Status", mode: "Mode", pipeline: "Pipeline", runtime: "Runtime Profile" },
    hero: {
      eyebrow: "Meeting Intelligence",
      title: "Upload a recording. Keep every byte local.",
      copy: "Audio and video files are normalized locally, then processed with a CPU-only pipeline for transcription, speaker diarization, and segment emotion analysis.",
      metricInput: "Input",
      metricInputValue: "Audio / Video",
      metricOutput: "Output",
      metricOutputValue: "TXT / JSON",
      metricEmotion: "Emotion",
      metricEmotionValue: "3-Class",
    },
    upload: {
      stage: "Stage 01",
      title: "Upload Task",
      dropTitle: "Drop file or click to browse",
      dropSubtitle: "Supports audio and video. Everything is normalized before inference.",
      noFile: "No file selected",
      selected: "Selected file",
      createTask: "Create Local Task",
    },
    progress: {
      stage: "Stage 02",
      title: "Task Progress",
      taskId: "Task ID",
      notCreated: "Not created",
      currentStage: "Current Stage",
      waiting: "Waiting",
      duration: "Duration",
      source: "Source",
      waitingForUpload: "Waiting for file upload",
      refresh: "Refresh Task State",
      runTask: "Run Task",
    },
    taskLog: {
      eyebrow: "Runtime",
      title: "Task Log",
      stage: "Stage",
      vadSegments: "VAD Segments",
      asrBatches: "ASR Batches",
      asrSegments: "ASR Segments",
      diarization: "Diarization",
      emotion: "Emotion Segments",
      fallback: "Fallback",
      asrModel: "ASR Model",
      asrVad: "ASR VAD",
      diarizationModel: "Diarization Model",
      emotionModel: "Emotion Model",
      yes: "yes",
      no: "no",
    },
    paths: {
      eyebrow: "Paths",
      title: "Project Paths",
      input: "Input",
      result: "Result",
      models: "Models",
    },
    cpu: {
      eyebrow: "CPU",
      title: "CPU Threads",
      apply: "Apply Threads",
    },
    device: {
      eyebrow: "Device",
      title: "Inference Device",
      cpu: "CPU",
      gpu: "GPU",
      auto: "Auto",
      apply: "Apply",
      gpuUnavailable: "CUDA GPU is not available",
    },
    emotionControl: {
      eyebrow: "Emotion",
      title: "Emotion Analysis",
      enabled: "Enabled",
      apply: "Apply",
      on: "on",
      off: "off",
    },
    errors: {
      eyebrow: "Diagnostics",
      title: "Error Details",
      none: "No errors right now.",
      taskFailurePrefix: "Task failure",
      requestFailurePrefix: "Request failure",
    },
    results: {
      stage: "Stage 03",
      title: "Transcript Review",
      exportTxt: "Export TXT",
      exportJson: "Export JSON",
      openOutputFolder: "Open Output Folder",
      noSegments: "No transcript segments available yet.",
      allSpeakers: "All Speakers",
      allEmotions: "All Emotions",
      play: "Play Segment",
      sourceAudio: "source audio",
      normalizedReady: "normalized ready",
    },
    transcript: { language: "Lang", asr: "ASR", emotion: "Emotion" },
    status: {
      idle: "Idle",
      ready: "Ready",
      uploading: "Uploading",
      running: "Running",
      noFile: "Select a file first",
      createTaskFirst: "Create a task first",
      txtExported: "TXT export file created in task directory",
      jsonExported: "JSON export file created in task directory",
      segmentAudioMissing: "Segment audio is not available",
      requestFailed: "Request failed",
      outputFolderOpened: "Output folder opened",
    },
    runtime: {
      placeholder: "Placeholder / Pending",
      pipelineUnavailable: "Pipeline unavailable",
      offlineCpu: "Offline / CPU",
      offlineGpu: "Offline / GPU",
      offlineAuto: "Offline / Auto",
      threads: "threads",
    },
    stageNames: {
      uploaded: "uploaded",
      probing: "probing",
      normalizing: "normalizing",
      segmenting: "segmenting",
      transcribing: "transcribing",
      diarizing: "diarizing",
      emotion_analyzing: "emotion",
      merging: "merging",
      completed: "completed",
      failed: "failed",
      waiting: "waiting",
    },
    emotions: { positive: "Positive", neutral: "Neutral", negative: "Negative" },
  },
};

const STATUS_ORDER = ["uploaded", "probing", "normalizing", "segmenting", "transcribing", "diarizing", "emotion_analyzing", "merging", "completed"];

let activeTaskId = null;
let cachedSegments = [];
let appConfig = null;
let currentLanguage = window.localStorage.getItem("asr-meeting-language") || "zh";
let currentTask = null;
let currentAudio = null;
let activeSegmentId = null;
let refreshTimerId = null;
let selectedDurationSeconds = 0;
const VIDEO_EXTENSIONS = new Set([".mp4", ".m4v", ".mkv", ".mov", ".avi", ".wmv", ".flv", ".webm", ".mpeg", ".mpg"]);

function t(path) {
  const steps = path.split(".");
  let value = TRANSLATIONS[currentLanguage];
  for (const step of steps) {
    value = value?.[step];
  }
  return typeof value === "string" ? value : path;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function inferSourceType(file) {
  const mime = String(file?.type || "").toLowerCase();
  if (mime.startsWith("video/")) {
    return "video";
  }
  if (mime.startsWith("audio/")) {
    return "audio";
  }
  const name = String(file?.name || "");
  const dotIndex = name.lastIndexOf(".");
  const extension = dotIndex >= 0 ? name.slice(dotIndex).toLowerCase() : "";
  return VIDEO_EXTENSIONS.has(extension) ? "video" : "audio";
}

function readMediaDuration(file, sourceType) {
  return new Promise((resolve) => {
    if (!file) {
      resolve(0);
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    const media = document.createElement(sourceType === "video" ? "video" : "audio");

    const cleanup = () => {
      media.removeAttribute("src");
      media.load();
      URL.revokeObjectURL(objectUrl);
    };

    media.preload = "metadata";
    media.onloadedmetadata = () => {
      const duration = Number.isFinite(media.duration) ? media.duration : 0;
      cleanup();
      resolve(duration);
    };
    media.onerror = () => {
      cleanup();
      resolve(0);
    };
    media.src = objectUrl;
  });
}

function renderErrorDetails(message = "") {
  const cleaned = String(message ?? "").trim();
  if (!cleaned) {
    errorPanel.hidden = true;
    errorDetails.textContent = t("errors.none");
    return;
  }
  errorPanel.hidden = false;
  errorDetails.textContent = cleaned;
}

function renderExecutionLog(entries = []) {
  if (!entries.length) {
    executionLogList.innerHTML = '<div class="execution-log-item"><strong>No execution events yet.</strong></div>';
    return;
  }
  executionLogList.innerHTML = entries
    .slice()
    .reverse()
    .map(
      (entry) => `
        <article class="execution-log-item">
          <div class="execution-log-meta">${escapeHtml(entry.timestamp || "")} / ${escapeHtml(entry.level || "info")} / ${escapeHtml(entry.stage || "")}</div>
          <strong>${escapeHtml(entry.message || "")}</strong>
        </article>
      `,
    )
    .join("");
}

function renderPathLog(config) {
  pathLogGrid.innerHTML = `
    <div><span>${escapeHtml(t("paths.input"))}</span><strong>${escapeHtml(config?.input_dir ?? "--")}</strong></div>
    <div><span>${escapeHtml(t("paths.result"))}</span><strong>${escapeHtml(config?.result_dir ?? "--")}</strong></div>
    <div><span>${escapeHtml(t("paths.models"))}</span><strong>${escapeHtml(config?.modelscope_cache ?? "--")}</strong></div>
  `;
}

function resetPendingSelection() {
  selectedDurationSeconds = 0;
  if (fileInput) {
    fileInput.value = "";
  }
  fileMeta.innerHTML = `<span>${escapeHtml(t("upload.noFile"))}</span>`;
}

function clearActiveTaskView() {
  activeTaskId = null;
  currentTask = null;
  cachedSegments = [];
  activeSegmentId = null;
  if (refreshTimerId) {
    clearInterval(refreshTimerId);
    refreshTimerId = null;
  }
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
  updateTaskCard(null);
  renderTranscript([]);
  resetSpeakerFilter([]);
  resetEmotionFilter();
  renderExecutionLog([]);
  updateStatusStrip("");
  setRailStatus("idle");
}

function setLanguage(language) {
  currentLanguage = language === "en" ? "en" : "zh";
  window.localStorage.setItem("asr-meeting-language", currentLanguage);
  document.documentElement.lang = currentLanguage === "zh" ? "zh-CN" : "en";
  document.title = t("pageTitle");
  langZhButton.classList.toggle("active", currentLanguage === "zh");
  langEnButton.classList.toggle("active", currentLanguage === "en");

  for (const node of document.querySelectorAll("[data-i18n]")) {
    node.textContent = t(node.dataset.i18n);
  }

  refreshStatusChipLabels();
  applyAppConfig(appConfig);
  renderPathLog(appConfig);
  updateTaskCard(currentTask);
  resetSpeakerFilter(cachedSegments);
  resetEmotionFilter();
  renderTranscript(cachedSegments);
  if (currentTask?.error_message) {
    renderErrorDetails(`${t("errors.taskFailurePrefix")}: ${currentTask.error_message}`);
  }
}

function formatConfidence(value) {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return "--";
  }
  return `${Math.round(value * 100)}%`;
}

function formatDuration(value) {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return "--";
  }
  return `${value.toFixed(1)} s`;
}

function translateStage(status) {
  return t(`stageNames.${status || "waiting"}`);
}

function translateEmotion(emotion) {
  return t(`emotions.${emotion || "neutral"}`);
}

function refreshStatusChipLabels() {
  const chips = [...statusStrip.querySelectorAll(".status-chip")];
  for (const chip of chips) {
    chip.textContent = translateStage(chip.dataset.statusKey);
  }
}

function updateStatusStrip(status) {
  const chips = [...statusStrip.querySelectorAll(".status-chip")];
  const activeIndex = STATUS_ORDER.indexOf(status);
  for (const [index, chip] of chips.entries()) {
    chip.classList.remove("active", "done");
    if (activeIndex === -1) {
      continue;
    }
    if (index < activeIndex) {
      chip.classList.add("done");
    } else if (index === activeIndex) {
      chip.classList.add("active");
    }
  }
}

function setRailStatus(keyOrValue, isRaw = false) {
  railStatus.textContent = isRaw ? keyOrValue : t(`status.${keyOrValue}`);
}

function runtimeModeLabel(config) {
  if (!config) {
    return t("runtime.offlineCpu");
  }
  if (config.inference_device === "auto") {
    return t("runtime.offlineAuto");
  }
  return String(config.resolved_inference_device || "").startsWith("cuda") ? t("runtime.offlineGpu") : t("runtime.offlineCpu");
}

function runtimeDeviceLabel(config) {
  const resolvedDevice = String(config?.resolved_inference_device || "cpu");
  if (!resolvedDevice.startsWith("cuda")) {
    return "CPU";
  }
  return config?.gpu_name ? `GPU: ${config.gpu_name}` : "GPU";
}

function applyAppConfig(config) {
  appConfig = config;
  if (!config) {
    railMode.textContent = t("runtime.offlineCpu");
    railPipeline.textContent = t("runtime.pipelineUnavailable");
    railRuntime.textContent = t("runtime.placeholder");
    renderPathLog(null);
    return;
  }
  railMode.textContent = runtimeModeLabel(config);
  railPipeline.textContent = config.pipeline ?? t("runtime.pipelineUnavailable");
  const emotionState = config.emotion_enabled ? t("emotionControl.on") : t("emotionControl.off");
  railRuntime.textContent = config.real_asr_enabled
    ? `${config.model_name} / ${runtimeDeviceLabel(config)} / ${config.cpu_threads} ${t("runtime.threads")} / ${t("emotionControl.title")}: ${emotionState}`
    : t("runtime.placeholder");
  if (cpuThreadsInput) {
    cpuThreadsInput.value = String(config.cpu_threads ?? 1);
  }
  if (inferenceDeviceSelect) {
    inferenceDeviceSelect.value = config.inference_device ?? "cpu";
  }
  if (emotionEnabledInput) {
    emotionEnabledInput.checked = config.emotion_enabled !== false;
  }
  renderPathLog(config);
}

function renderTranscript(segments) {
  transcriptList.innerHTML = "";
  const filtered = segments.filter((segment) => {
    const speakerOk = speakerFilter.value === "all" || segment.speaker_id === speakerFilter.value;
    const emotionOk = emotionFilter.value === "all" || segment.emotion === emotionFilter.value;
    return speakerOk && emotionOk;
  });

  if (!filtered.length) {
    transcriptList.innerHTML = `<article class="transcript-item empty"><div class="text">${escapeHtml(t("results.noSegments"))}</div></article>`;
    return;
  }

  for (const segment of filtered) {
    const item = document.createElement("article");
    item.className = `transcript-item${segment.segment_id === activeSegmentId ? " active-segment" : ""}`;
    item.dataset.segmentId = segment.segment_id;
    item.tabIndex = 0;
    item.innerHTML = `
      <div class="segment-time">
        <time>${Number(segment.start).toFixed(1)} - ${Number(segment.end).toFixed(1)}</time>
        <button class="secondary-button play-segment-button" data-segment-id="${escapeHtml(segment.segment_id)}" type="button">${escapeHtml(t("results.play"))}</button>
      </div>
      <div class="speaker">${escapeHtml(segment.speaker_id ?? "SPEAKER_01")}</div>
      <div>
        <div class="text">${escapeHtml(segment.text ?? "")}</div>
        <div class="segment-meta">
          <span>${escapeHtml(t("transcript.language"))}: ${escapeHtml(segment.language ?? "auto")}</span>
          <span>${escapeHtml(t("transcript.asr"))}: ${escapeHtml(formatConfidence(segment.confidence_asr))}</span>
          <span>${escapeHtml(t("transcript.emotion"))}: ${escapeHtml(formatConfidence(segment.confidence_emotion))}</span>
        </div>
      </div>
      <div class="emotion ${escapeHtml(segment.emotion ?? "neutral")}">${escapeHtml(translateEmotion(segment.emotion))}</div>
    `;
    transcriptList.appendChild(item);
  }
}

function setActiveSegment(segmentId, { scroll = true } = {}) {
  activeSegmentId = segmentId;
  for (const item of transcriptList.querySelectorAll(".transcript-item")) {
    item.classList.toggle("active-segment", item.dataset.segmentId === segmentId);
  }
  if (!scroll || !segmentId) {
    return;
  }
  const activeItem = transcriptList.querySelector(`.transcript-item[data-segment-id="${segmentId}"]`);
  activeItem?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function resetSpeakerFilter(segments) {
  const previous = speakerFilter.value;
  speakerFilter.innerHTML = `<option value="all">${escapeHtml(t("results.allSpeakers"))}</option>`;
  const speakers = [...new Set(segments.map((segment) => segment.speaker_id).filter(Boolean))];
  for (const speaker of speakers) {
    const option = document.createElement("option");
    option.value = speaker;
    option.textContent = speaker;
    speakerFilter.appendChild(option);
  }
  speakerFilter.value = speakers.includes(previous) ? previous : "all";
}

function resetEmotionFilter() {
  const previous = emotionFilter.value;
  const options = [
    { value: "all", label: t("results.allEmotions") },
    { value: "positive", label: translateEmotion("positive") },
    { value: "neutral", label: translateEmotion("neutral") },
    { value: "negative", label: translateEmotion("negative") },
  ];
  emotionFilter.innerHTML = "";
  for (const optionData of options) {
    const option = document.createElement("option");
    option.value = optionData.value;
    option.textContent = optionData.label;
    emotionFilter.appendChild(option);
  }
  emotionFilter.value = options.some((option) => option.value === previous) ? previous : "all";
}

function updateTaskCard(task) {
  currentTask = task ?? null;
  if (openOutputFolderButton) {
    openOutputFolderButton.disabled = !task?.task_id;
  }
  taskCard.innerHTML = `
    <div><span>${escapeHtml(t("progress.taskId"))}</span><strong>${escapeHtml(task?.task_id ?? t("progress.notCreated"))}</strong></div>
    <div><span>${escapeHtml(t("progress.currentStage"))}</span><strong>${escapeHtml(translateStage(task?.status))}</strong></div>
    <div><span>${escapeHtml(t("progress.duration"))}</span><strong>${escapeHtml(formatDuration(task?.duration_seconds))}</strong></div>
  `;

  const normalizedLabel = task?.artifacts?.normalized_audio_path ? ` / ${t("results.normalizedReady")}` : "";
  taskMeta.innerHTML = `
    <span>${escapeHtml(t("progress.source"))}</span>
    <strong>${escapeHtml(task?.source_filename ?? t("progress.waitingForUpload"))}</strong>
    <span>${escapeHtml(task?.source_type ?? t("results.sourceAudio"))}${escapeHtml(normalizedLabel)}</span>
    <span>${escapeHtml(appConfig?.model_name ?? "funasr-placeholder")}</span>
  `;

  if (task?.error_message) {
    renderErrorDetails(`${t("errors.taskFailurePrefix")}: ${task.error_message}`);
  } else {
    renderErrorDetails("");
  }

  renderTaskLog(task?.runtime_summary);
  renderExecutionLog(task?.execution_log ?? []);
  updateStatusStrip(task?.status ?? "");
}

function renderTaskLog(summary) {
  const models = summary?.models ?? {};
  taskLogGrid.innerHTML = `
    <div><span>${escapeHtml(t("taskLog.stage"))}</span><strong>${escapeHtml(translateStage(summary?.current_stage))}</strong></div>
    <div><span>${escapeHtml(t("taskLog.vadSegments"))}</span><strong>${escapeHtml(summary?.vad_segments ?? 0)}</strong></div>
    <div><span>${escapeHtml(t("taskLog.asrBatches"))}</span><strong>${escapeHtml(summary?.asr_batches ?? 0)}</strong></div>
    <div><span>${escapeHtml(t("taskLog.asrSegments"))}</span><strong>${escapeHtml(summary?.asr_segments ?? 0)}</strong></div>
    <div><span>${escapeHtml(t("taskLog.diarization"))}</span><strong>${escapeHtml(summary?.diarization_segments ?? 0)}</strong></div>
    <div><span>${escapeHtml(t("taskLog.emotion"))}</span><strong>${escapeHtml(summary?.emotion_enabled === false ? t("emotionControl.off") : (summary?.emotion_segments ?? 0))}</strong></div>
    <div><span>${escapeHtml(t("taskLog.fallback"))}</span><strong>${escapeHtml(summary?.fallback_used ? t("taskLog.yes") : t("taskLog.no"))}</strong></div>
    <div><span>${escapeHtml(t("taskLog.asrModel"))}</span><strong>${escapeHtml(models.asr ?? appConfig?.model_name ?? "unknown")}</strong></div>
    <div><span>${escapeHtml(t("taskLog.asrVad"))}</span><strong>${escapeHtml(models.asr_vad ?? appConfig?.asr_vad_model_name ?? "unknown")}</strong></div>
    <div><span>${escapeHtml(t("taskLog.diarizationModel"))}</span><strong>${escapeHtml(models.diarization ?? appConfig?.diarization_model_name ?? "unknown")}</strong></div>
    <div><span>${escapeHtml(t("taskLog.emotionModel"))}</span><strong>${escapeHtml(models.emotion ?? appConfig?.emotion_model_name ?? "unknown")}</strong></div>
  `;
}

async function refreshActiveTask() {
  if (!activeTaskId) {
    setRailStatus("idle");
    updateStatusStrip("");
    return;
  }
  const task = await client.getTask(activeTaskId);
  updateTaskCard(task);
  railStatus.textContent = translateStage(task.status);
  cachedSegments = await client.getResult(activeTaskId);
  if (!cachedSegments.some((segment) => segment.segment_id === activeSegmentId)) {
    activeSegmentId = cachedSegments[0]?.segment_id ?? null;
  }
  resetSpeakerFilter(cachedSegments);
  resetEmotionFilter();
  renderTranscript(cachedSegments);
  setActiveSegment(activeSegmentId, { scroll: false });
  syncAutoRefresh(task);
}

function syncAutoRefresh(task) {
  const runningStatuses = new Set([
    "uploaded",
    "probing",
    "normalizing",
    "segmenting",
    "transcribing",
    "diarizing",
    "emotion_analyzing",
    "merging",
  ]);
  if (refreshTimerId) {
    clearInterval(refreshTimerId);
    refreshTimerId = null;
  }
  if (!task || !runningStatuses.has(task.status)) {
    return;
  }
  refreshTimerId = setInterval(() => {
    refreshActiveTask().catch(() => undefined);
  }, 3000);
}

async function playSegmentAudio(segmentId) {
  if (!activeTaskId) {
    setRailStatus("createTaskFirst");
    return;
  }
  setActiveSegment(segmentId);
  const url = client.getSegmentAudioUrl(activeTaskId, segmentId);
  if (currentAudio) {
    currentAudio.pause();
  }
  currentAudio = new Audio(url);
  currentAudio.addEventListener("ended", () => {
    setActiveSegment(segmentId, { scroll: false });
  }, { once: true });
  try {
    await currentAudio.play();
  } catch (_error) {
    setRailStatus("segmentAudioMissing");
  }
}

function reportRequestError(error) {
  setRailStatus("requestFailed");
  renderErrorDetails(`${t("errors.requestFailurePrefix")}: ${error.message || String(error)}`);
}

function triggerExportDownload(exportKind) {
  if (!activeTaskId) {
    setRailStatus("createTaskFirst");
    return;
  }
  const url = client.getExportUrl(activeTaskId, exportKind);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "";
  anchor.rel = "noopener";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setRailStatus(exportKind === "txt" ? "txtExported" : "jsonExported");
}

async function openOutputFolder() {
  if (!activeTaskId) {
    setRailStatus("createTaskFirst");
    return;
  }
  try {
    const payload = await client.openOutputFolder(activeTaskId);
    setRailStatus(`${t("status.outputFolderOpened")}: ${payload.path}`, true);
    renderErrorDetails("");
  } catch (error) {
    reportRequestError(error);
  }
}

fileInput.addEventListener("change", async () => {
  const file = fileInput.files?.[0];
  if (!file) {
    selectedDurationSeconds = 0;
    fileMeta.innerHTML = `<span>${escapeHtml(t("upload.noFile"))}</span>`;
    return;
  }
  const sourceType = inferSourceType(file);
  selectedDurationSeconds = await readMediaDuration(file, sourceType);
  fileMeta.innerHTML = `
    <span>${escapeHtml(t("upload.selected"))}</span>
    <strong>${escapeHtml(file.name)}</strong>
    <span>${escapeHtml(Math.round(file.size / 1024))} KB</span>
    <span>${escapeHtml(formatDuration(selectedDurationSeconds))}</span>
  `;
  setRailStatus("ready");
  renderErrorDetails("");
});

document.getElementById("create-task-button").addEventListener("click", async () => {
  const file = fileInput.files?.[0];
  if (!file) {
    setRailStatus("noFile");
    return;
  }

  const taskId = `task-${Date.now()}`;
  const sourceType = inferSourceType(file);
  setRailStatus("uploading");
  createTaskButton.disabled = true;
  try {
    const created = await client.uploadTask(file, {
      task_id: taskId,
      source_filename: file.name,
      source_type: sourceType,
      duration_seconds: selectedDurationSeconds,
    });

    activeTaskId = created.task_id;
    railStatus.textContent = translateStage(created.status);
    updateTaskCard(created);
    cachedSegments = [];
    activeSegmentId = null;
    if (currentAudio) {
      currentAudio.pause();
      currentAudio = null;
    }
    resetSpeakerFilter(cachedSegments);
    resetEmotionFilter();
    renderTranscript(cachedSegments);
    syncAutoRefresh(created);
    resetPendingSelection();
  } catch (error) {
    reportRequestError(error);
  } finally {
    createTaskButton.disabled = false;
  }
});

runTaskButton.addEventListener("click", async () => {
  if (!activeTaskId) {
    setRailStatus("createTaskFirst");
    return;
  }
  setRailStatus("running");
  try {
    const task = await client.runTask(activeTaskId);
    updateTaskCard(task);
    syncAutoRefresh(task);
    await refreshActiveTask();
  } catch (error) {
    reportRequestError(error);
    try {
      await refreshActiveTask();
    } catch (_refreshError) {
      return;
    }
  }
});

transcriptList.addEventListener("click", async (event) => {
  const button = event.target.closest(".play-segment-button");
  if (button) {
    await playSegmentAudio(button.dataset.segmentId);
    return;
  }
  const item = event.target.closest(".transcript-item[data-segment-id]");
  if (!item) {
    return;
  }
  await playSegmentAudio(item.dataset.segmentId);
});

transcriptList.addEventListener("keydown", async (event) => {
  if (event.key !== "Enter" && event.key !== " ") {
    return;
  }
  const item = event.target.closest(".transcript-item[data-segment-id]");
  if (!item) {
    return;
  }
  event.preventDefault();
  await playSegmentAudio(item.dataset.segmentId);
});

document.getElementById("refresh-task-button").addEventListener("click", async () => {
  try {
    await refreshActiveTask();
  } catch (error) {
    reportRequestError(error);
  }
});

document.getElementById("export-txt-button").addEventListener("click", () => {
  triggerExportDownload("txt");
});

document.getElementById("export-json-button").addEventListener("click", () => {
  triggerExportDownload("json");
});

openOutputFolderButton?.addEventListener("click", () => {
  openOutputFolder();
});

speakerFilter.addEventListener("change", () => renderTranscript(cachedSegments));
emotionFilter.addEventListener("change", () => renderTranscript(cachedSegments));
langZhButton.addEventListener("click", () => setLanguage("zh"));
langEnButton.addEventListener("click", () => setLanguage("en"));
applyCpuThreadsButton.addEventListener("click", async () => {
  const cpuThreads = Math.max(1, Number.parseInt(cpuThreadsInput.value || "1", 10) || 1);
  try {
    applyAppConfig(await client.updateCpuThreads(cpuThreads));
    setRailStatus("ready");
    renderErrorDetails("");
  } catch (error) {
    reportRequestError(error);
  }
});

applyInferenceDeviceButton.addEventListener("click", async () => {
  try {
    applyAppConfig(await client.updateInferenceDevice(inferenceDeviceSelect.value));
    setRailStatus("ready");
    renderErrorDetails("");
  } catch (error) {
    reportRequestError(error);
  }
});

applyEmotionEnabledButton.addEventListener("click", async () => {
  try {
    applyAppConfig(await client.updateEmotionEnabled(emotionEnabledInput.checked));
    setRailStatus("ready");
    renderErrorDetails("");
  } catch (error) {
    reportRequestError(error);
  }
});

async function bootstrapApp() {
  setLanguage(currentLanguage);
  try {
    clearActiveTaskView();
    resetPendingSelection();
    applyAppConfig(await client.getAppConfig());
  } catch (error) {
    reportRequestError(error);
  }
}

bootstrapApp();
