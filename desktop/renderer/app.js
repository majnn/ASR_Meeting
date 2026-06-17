const TRANSLATIONS = {
  zh: {
    navTranscribe: "转写",
    navRuntime: "运行",
    navArchive: "归档",
    backend: "后端",
    model: "模型",
    output: "输出目录",
    booting: "启动中",
    checking: "检查中",
    online: "在线",
    ready: "就绪",
    needsModel: "需要模型",
    desktopConsole: "桌面控制台",
    title: "本地会议转写驾驶舱",
    openOutput: "打开输出目录",
    refresh: "刷新",
    input: "输入",
    dropRecording: "拖入录音文件",
    selectFile: "选择音频或视频",
    fileHint: "文件只保存在本机。",
    createTask: "创建任务",
    run: "运行",
    pipeline: "流程",
    noActiveTask: "暂无任务",
    upload: "上传",
    probe: "探测",
    normalize: "标准化",
    speaker: "说话人",
    emotion: "情绪",
    done: "完成",
    status: "状态",
    duration: "时长",
    segments: "片段",
    taskId: "任务 ID",
    waiting: "等待中",
    transcript: "字幕",
    review: "查看",
    transcriptEmpty: "转写片段会显示在这里。",
    transcriptNotReady: "暂时还没有字幕片段。",
    liveConsole: "实时控制台",
    logStream: "运行日志",
    pause: "暂停",
    resume: "继续",
    clear: "清空",
    statusReady: "就绪",
    selectBeforeCreate: "请先选择一段录音再创建任务。",
    createBeforeRun: "请先创建任务再运行。",
    taskCreated: "已创建任务",
    connected: "VoxPilot 已连接",
    backendOnline: "后端 API 已在线。",
  },
  en: {
    navTranscribe: "Transcribe",
    navRuntime: "Runtime",
    navArchive: "Archive",
    backend: "Backend",
    model: "Model",
    output: "Output",
    booting: "Booting",
    checking: "Checking",
    online: "Online",
    ready: "Ready",
    needsModel: "Needs model",
    desktopConsole: "Desktop Console",
    title: "Local transcription cockpit",
    openOutput: "Open Output",
    refresh: "Refresh",
    input: "Input",
    dropRecording: "Drop a recording",
    selectFile: "Select audio or video",
    fileHint: "Files stay on this machine.",
    createTask: "Create Task",
    run: "Run",
    pipeline: "Pipeline",
    noActiveTask: "No active task",
    upload: "Upload",
    probe: "Probe",
    normalize: "Normalize",
    speaker: "Speaker",
    emotion: "Emotion",
    done: "Done",
    status: "Status",
    duration: "Duration",
    segments: "Segments",
    taskId: "Task ID",
    waiting: "Waiting",
    transcript: "Transcript",
    review: "Review",
    transcriptEmpty: "Transcription segments will appear here.",
    transcriptNotReady: "No transcript segments yet.",
    liveConsole: "Live Console",
    logStream: "Runtime log stream",
    pause: "Pause",
    resume: "Resume",
    clear: "Clear",
    statusReady: "Ready",
    selectBeforeCreate: "Select a recording before creating a task.",
    createBeforeRun: "Create a task before running.",
    taskCreated: "Created task",
    connected: "VoxPilot connected",
    backendOnline: "Backend API is online.",
  },
};

const state = {
  backendUrl: "",
  activeTaskId: null,
  selectedFile: null,
  selectedDurationSeconds: 0,
  outputPath: "",
  backendOnline: false,
  modelChecked: false,
  modelReady: false,
  task: null,
  pausedLogs: false,
  seenExecutionLogs: new Set(),
  language: localStorage.getItem("asr-meeting-language") || "zh",
};

const els = {
  backendStatus: document.getElementById("backend-status"),
  modelStatus: document.getElementById("model-status"),
  outputPath: document.getElementById("output-path"),
  dropZone: document.getElementById("drop-zone"),
  fileInput: document.getElementById("file-input"),
  fileName: document.getElementById("file-name"),
  fileDetail: document.getElementById("file-detail"),
  createTaskButton: document.getElementById("create-task-button"),
  runTaskButton: document.getElementById("run-task-button"),
  refreshButton: document.getElementById("refresh-button"),
  openOutputButton: document.getElementById("open-output-button"),
  exportTxtButton: document.getElementById("export-txt-button"),
  exportJsonButton: document.getElementById("export-json-button"),
  taskTitle: document.getElementById("task-title"),
  taskStatus: document.getElementById("task-status"),
  taskDuration: document.getElementById("task-duration"),
  segmentCount: document.getElementById("segment-count"),
  taskId: document.getElementById("task-id"),
  transcriptList: document.getElementById("transcript-list"),
  consoleStream: document.getElementById("console-stream"),
  pauseLogButton: document.getElementById("pause-log-button"),
  clearLogButton: document.getElementById("clear-log-button"),
  stageRail: document.getElementById("stage-rail"),
};

function t(key) {
  return TRANSLATIONS[state.language]?.[key] || TRANSLATIONS.en[key] || key;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function compactPath(value) {
  const text = String(value || "--");
  return text.length > 48 ? `...${text.slice(-45)}` : text;
}

function setLanguage(language) {
  state.language = language === "en" ? "en" : "zh";
  localStorage.setItem("asr-meeting-language", state.language);
  document.documentElement.lang = state.language === "zh" ? "zh-CN" : "en";
  for (const node of document.querySelectorAll("[data-i18n]")) {
    node.textContent = t(node.dataset.i18n);
  }
  for (const button of document.querySelectorAll("#language-toggle button")) {
    button.classList.toggle("active", button.dataset.language === state.language);
  }
  if (!state.selectedFile) {
    els.fileName.textContent = t("selectFile");
    els.fileDetail.textContent = t("fileHint");
  }
  els.backendStatus.textContent = state.backendOnline ? t("online") : t("booting");
  els.modelStatus.textContent = state.modelChecked ? (state.modelReady ? t("ready") : t("needsModel")) : t("checking");
  if (!state.task) {
    els.taskTitle.textContent = t("noActiveTask");
    els.taskStatus.textContent = t("waiting");
  }
  if (state.pausedLogs) {
    els.pauseLogButton.textContent = t("resume");
  }
}

async function requestJson(path, options = {}) {
  const response = await fetch(`${state.backendUrl}${path}`, options);
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

function renderLogLine(entry) {
  if (state.pausedLogs || !entry?.message) {
    return;
  }
  const item = document.createElement("div");
  const level = String(entry.level || "info").toLowerCase();
  item.className = `log-line ${level}`;
  item.innerHTML = `<span>[${escapeHtml(new Date(entry.timestamp || Date.now()).toLocaleTimeString())}]</span> <b>${escapeHtml(level.toUpperCase())}</b> <code>${escapeHtml(entry.message)}</code>`;
  els.consoleStream.appendChild(item);
  while (els.consoleStream.children.length > 600) {
    els.consoleStream.firstElementChild?.remove();
  }
  els.consoleStream.scrollTop = els.consoleStream.scrollHeight;
}

function updateStageRail(status) {
  const order = ["uploaded", "probing", "normalizing", "segmenting", "transcribing", "diarizing", "emotion_analyzing", "completed"];
  const activeIndex = order.indexOf(status);
  for (const node of els.stageRail.querySelectorAll("[data-stage]")) {
    const index = order.indexOf(node.dataset.stage);
    node.classList.toggle("active", index === activeIndex);
    node.classList.toggle("done", activeIndex >= 0 && index < activeIndex);
  }
}

function formatDuration(value) {
  return Number.isFinite(value) && value > 0 ? `${value.toFixed(1)} s` : "--";
}

async function refreshConfig() {
  const config = await requestJson("/api/app-config");
  state.outputPath = config.result_dir || "";
  state.backendOnline = true;
  state.modelChecked = true;
  state.modelReady = Boolean(config.model_diagnostics?.ready);
  els.backendStatus.textContent = t("online");
  els.modelStatus.textContent = state.modelReady ? t("ready") : t("needsModel");
  els.outputPath.textContent = compactPath(state.outputPath);
  els.outputPath.title = state.outputPath;
  return config;
}

async function readMediaDuration(file) {
  return new Promise((resolve) => {
    if (!file) {
      resolve(0);
      return;
    }
    const media = document.createElement(file.type?.startsWith("video/") ? "video" : "audio");
    const url = URL.createObjectURL(file);
    media.preload = "metadata";
    media.onloadedmetadata = () => {
      const duration = Number.isFinite(media.duration) ? media.duration : 0;
      URL.revokeObjectURL(url);
      resolve(duration);
    };
    media.onerror = () => {
      URL.revokeObjectURL(url);
      resolve(0);
    };
    media.src = url;
  });
}

function inferSourceType(file) {
  return file?.type?.startsWith("video/") ? "video" : "audio";
}

async function setSelectedFile(file) {
  state.selectedFile = file || null;
  state.selectedDurationSeconds = await readMediaDuration(file);
  els.fileName.textContent = file ? file.name : t("selectFile");
  els.fileDetail.textContent = file ? `${Math.round(file.size / 1024)} KB / ${formatDuration(state.selectedDurationSeconds)}` : t("fileHint");
}

async function handleDroppedFiles(event) {
  event.preventDefault();
  els.dropZone.classList.remove("drag-over");
  await setSelectedFile(event.dataTransfer?.files?.[0] || null);
}

async function createTask() {
  if (!state.selectedFile) {
    renderLogLine({ level: "warning", message: t("selectBeforeCreate") });
    return;
  }
  const taskId = `task-${Date.now()}`;
  const file = state.selectedFile;
  const created = await requestJson("/api/tasks/upload", {
    method: "POST",
    headers: {
      "Content-Type": "application/octet-stream",
      "X-Task-Id": taskId,
      "X-File-Name-Encoded": encodeURIComponent(file.name),
      "X-Source-Type": inferSourceType(file),
      "X-Duration-Seconds": String(state.selectedDurationSeconds || 0),
    },
    body: file,
  });
  state.activeTaskId = created.task_id;
  renderTask(created);
  renderLogLine({ level: "info", message: `${t("taskCreated")} ${created.task_id}` });
}

async function runTask() {
  if (!state.activeTaskId) {
    renderLogLine({ level: "warning", message: t("createBeforeRun") });
    return;
  }
  const task = await requestJson(`/api/tasks/${state.activeTaskId}/run`, { method: "POST", body: "" });
  renderTask(task);
  await pollActiveTask();
}

function renderTask(task) {
  state.task = task;
  els.taskTitle.textContent = task?.source_filename || t("noActiveTask");
  els.taskStatus.textContent = task?.status || t("waiting");
  els.taskDuration.textContent = formatDuration(task?.duration_seconds);
  els.taskId.textContent = task?.task_id || "--";
  const summary = task?.runtime_summary || {};
  els.segmentCount.textContent = String(summary.asr_segments || summary.vad_segments || 0);
  updateStageRail(task?.status || "");
  for (const entry of task?.execution_log || []) {
    const key = `${entry.timestamp}/${entry.level}/${entry.stage}/${entry.message}`;
    if (!state.seenExecutionLogs.has(key)) {
      state.seenExecutionLogs.add(key);
      renderLogLine(entry);
    }
  }
}

async function renderTranscript() {
  if (!state.activeTaskId) {
    return;
  }
  const response = await fetch(`${state.backendUrl}/api/tasks/${state.activeTaskId}/result`);
  if (!response.ok) {
    return;
  }
  const segments = await response.json();
  if (!segments.length) {
    els.transcriptList.innerHTML = `<article class="empty-state">${escapeHtml(t("transcriptNotReady"))}</article>`;
    return;
  }
  els.transcriptList.innerHTML = segments
    .map(
      (segment) => `
        <article class="segment-card">
          <div>
            <time>${Number(segment.start || 0).toFixed(1)} - ${Number(segment.end || 0).toFixed(1)}</time>
            <strong>${escapeHtml(segment.speaker_id || "SPEAKER_01")}</strong>
          </div>
          <p>${escapeHtml(segment.text || "")}</p>
          <span class="emotion ${escapeHtml(segment.emotion || "neutral")}">${escapeHtml(segment.emotion || "neutral")}</span>
        </article>
      `,
    )
    .join("");
}

async function pollActiveTask() {
  if (!state.activeTaskId) {
    await refreshConfig().catch(() => undefined);
    return;
  }
  const task = await requestJson(`/api/tasks/${state.activeTaskId}`);
  renderTask(task);
  await renderTranscript();
}

function triggerExport(kind) {
  if (!state.activeTaskId) {
    return;
  }
  const anchor = document.createElement("a");
  anchor.href = `${state.backendUrl}/api/tasks/${state.activeTaskId}/exports/${kind}`;
  anchor.download = "";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
}

els.fileInput.addEventListener("change", () => setSelectedFile(els.fileInput.files?.[0]).catch((error) => renderLogLine({ level: "error", message: error.message })));
els.dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  els.dropZone.classList.add("drag-over");
});
els.dropZone.addEventListener("dragleave", () => els.dropZone.classList.remove("drag-over"));
els.dropZone.addEventListener("drop", (event) => handleDroppedFiles(event).catch((error) => renderLogLine({ level: "error", message: error.message })));
els.createTaskButton.addEventListener("click", () => createTask().catch((error) => renderLogLine({ level: "error", message: error.message })));
els.runTaskButton.addEventListener("click", () => runTask().catch((error) => renderLogLine({ level: "error", message: error.message })));
els.refreshButton.addEventListener("click", () => pollActiveTask().catch((error) => renderLogLine({ level: "error", message: error.message })));
els.openOutputButton.addEventListener("click", () => window.desktopAPI.openOutputFolder(state.outputPath).catch((error) => renderLogLine({ level: "error", message: error.message })));
els.exportTxtButton.addEventListener("click", () => triggerExport("txt"));
els.exportJsonButton.addEventListener("click", () => triggerExport("json"));
els.pauseLogButton.addEventListener("click", () => {
  state.pausedLogs = !state.pausedLogs;
  els.pauseLogButton.textContent = state.pausedLogs ? t("resume") : t("pause");
});
els.clearLogButton.addEventListener("click", () => {
  els.consoleStream.innerHTML = "";
});
document.getElementById("language-toggle").addEventListener("click", (event) => {
  const language = event.target?.dataset?.language;
  if (language) {
    setLanguage(language);
  }
});

async function bootstrap() {
  setLanguage(state.language);
  state.backendUrl = await window.desktopAPI.getBackendUrl();
  window.desktopAPI.onBackendLog(renderLogLine);
  renderLogLine({ level: "info", message: `${t("connected")} ${state.backendUrl}` });
  const waitForBackend = setInterval(async () => {
    try {
      await refreshConfig();
      clearInterval(waitForBackend);
      renderLogLine({ level: "info", message: t("backendOnline") });
    } catch (_error) {
      els.backendStatus.textContent = t("booting");
    }
  }, 1000);
  setInterval(() => {
    pollActiveTask().catch(() => undefined);
  }, 3000);
}

bootstrap();
