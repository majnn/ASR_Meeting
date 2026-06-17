const { app, BrowserWindow, ipcMain, shell } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs");

const BACKEND_PORT = process.env.ASR_MEETING_PORT || "8910";
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`;
const PRODUCT_NAME = "VoxPilot";

let mainWindow = null;
let backendProcess = null;

app.setName("VoxPilot");

function projectRoot() {
  return path.resolve(__dirname, "..");
}

function portableRuntimeRoot() {
  if (app.isPackaged) {
    return path.join(process.resourcesPath, "runtime");
  }
  return projectRoot();
}

function ensureDirectory(targetPath) {
  fs.mkdirSync(targetPath, { recursive: true });
  return targetPath;
}

function resolveOutputFolder(folderPath) {
  const fallback = path.join(portableRuntimeRoot(), "result");
  const rawPath = String(folderPath || "").trim();
  const candidate = rawPath && rawPath !== "--" ? rawPath : fallback;
  const resolved = path.resolve(candidate);
  return fs.existsSync(resolved) ? resolved : ensureDirectory(fallback);
}

function buildHiddenProcessOptions({ cwd, env }) {
  return {
    cwd,
    env,
    detached: false,
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true,
  };
}

function emitBackendLog(level, message) {
  if (!mainWindow || mainWindow.isDestroyed()) {
    return;
  }
  mainWindow.webContents.send("backend-log", {
    timestamp: new Date().toISOString(),
    level,
    message: String(message || "").trim(),
  });
}

function resolvePythonCommand(root) {
  const localPython = path.join(root, ".venv", "Scripts", "python.exe");
  if (fs.existsSync(localPython)) {
    return { command: localPython, args: ["-m", "backend.src.main"] };
  }
  const portableExe = path.join(root, "ASR Meeting.exe");
  if (fs.existsSync(portableExe)) {
    return { command: portableExe, args: [] };
  }
  return { command: "python", args: ["-m", "backend.src.main"] };
}

function startBackend() {
  if (backendProcess) {
    return;
  }
  const root = portableRuntimeRoot();
  const runtimeRoot = app.isPackaged ? root : projectRoot();
  const python = resolvePythonCommand(root);
  const env = {
    ...process.env,
    PYTHONPATH: runtimeRoot,
    ASR_MEETING_HOST: "127.0.0.1",
    ASR_MEETING_PORT: BACKEND_PORT,
    ASR_MEETING_INPUT_DIR: path.join(root, "input"),
    ASR_MEETING_RESULT_DIR: path.join(root, "result"),
    ASR_MEETING_FRONTEND_DIR: path.join(root, "frontend", "src"),
    MODELSCOPE_CACHE: path.join(root, "models", "modelscope-cache"),
    FUNASR_MODEL_NAME: process.env.FUNASR_MODEL_NAME || "FunAudioLLM/Fun-ASR-Nano-2512",
    FUNASR_CPU_THREADS: process.env.FUNASR_CPU_THREADS || String(Math.max(1, require("os").cpus().length)),
    ASR_BATCH_MAX_SECONDS: process.env.ASR_BATCH_MAX_SECONDS || "45",
    ASR_MEETING_ENABLE_EMOTION: process.env.ASR_MEETING_ENABLE_EMOTION || "true",
    ASR_MEETING_OPEN_BROWSER: "false",
  };

  backendProcess = spawn(python.command, python.args, buildHiddenProcessOptions({
    cwd: runtimeRoot,
    env,
  }));

  emitBackendLog("info", `Starting backend: ${python.command} ${python.args.join(" ")}`);

  backendProcess.stdout?.on("data", (chunk) => {
    for (const line of String(chunk).split(/\r?\n/).filter(Boolean)) {
      emitBackendLog("info", line);
    }
  });
  backendProcess.stderr?.on("data", (chunk) => {
    for (const line of String(chunk).split(/\r?\n/).filter(Boolean)) {
      emitBackendLog(line.toLowerCase().includes("error") ? "error" : "warning", line);
    }
  });
  backendProcess.on("exit", (code) => {
    emitBackendLog(code === 0 ? "info" : "error", `Backend exited with code ${code}`);
    backendProcess = null;
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 1180,
    minHeight: 760,
    title: "VoxPilot",
    backgroundColor: "#071019",
    titleBarStyle: "hiddenInset",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
  });

  mainWindow.loadFile(path.join(__dirname, "renderer", "index.html"));
}

app.whenReady().then(() => {
  startBackend();
  createWindow();
});

app.on("window-all-closed", () => {
  app.quit();
});

app.on("before-quit", () => {
  if (backendProcess) {
    backendProcess.kill();
    backendProcess = null;
  }
});

ipcMain.handle("get-backend-url", () => BACKEND_URL);

ipcMain.handle("open-output-folder", async (_event, folderPath) => {
  const target = resolveOutputFolder(folderPath);
  const errorMessage = await shell.openPath(target);
  if (errorMessage) {
    throw new Error(errorMessage);
  }
  return target;
});
