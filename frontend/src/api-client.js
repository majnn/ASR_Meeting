export class ApiClient {
  constructor(baseUrl = `${window.location.origin}`) {
    this.baseUrl = baseUrl;
  }

  async _readError(response) {
    const contentType = response.headers.get("Content-Type", "");
    if (contentType.includes("application/json")) {
      const payload = await response.json();
      return payload.error || payload.message || JSON.stringify(payload);
    }
    return response.text();
  }

  async _requestJson(path, options = {}) {
    const response = await fetch(`${this.baseUrl}${path}`, options);
    if (!response.ok) {
      const message = (await this._readError(response)) || `${response.status} ${response.statusText}`;
      throw new Error(message);
    }
    return response.json();
  }

  async listTasks() {
    return this._requestJson("/api/tasks");
  }

  async getAppConfig() {
    return this._requestJson("/api/app-config");
  }

  async updateCpuThreads(cpuThreads) {
    return this._requestJson("/api/app-config/cpu-threads", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cpu_threads: cpuThreads }),
    });
  }

  async updateInferenceDevice(inferenceDevice) {
    return this._requestJson("/api/app-config/inference-device", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ inference_device: inferenceDevice }),
    });
  }

  async updateEmotionEnabled(emotionEnabled) {
    return this._requestJson("/api/app-config/emotion", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ emotion_enabled: emotionEnabled }),
    });
  }

  async createTask(payload) {
    return this._requestJson("/api/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  }

  async uploadTask(file, payload) {
    return this._requestJson("/api/tasks/upload", {
      method: "POST",
      headers: {
        "Content-Type": "application/octet-stream",
        "X-Task-Id": payload.task_id,
        "X-File-Name-Encoded": encodeURIComponent(file.name),
        "X-Source-Type": payload.source_type,
        "X-Duration-Seconds": String(payload.duration_seconds ?? 0),
      },
      body: file,
    });
  }

  async runTask(taskId) {
    return this._requestJson(`/api/tasks/${taskId}/run`, {
      method: "POST",
      body: "",
    });
  }

  async getTask(taskId) {
    return this._requestJson(`/api/tasks/${taskId}`);
  }

  async getResult(taskId) {
    const response = await fetch(`${this.baseUrl}/api/tasks/${taskId}/result`);
    if (!response.ok) {
      return [];
    }
    return response.json();
  }

  getSegmentAudioUrl(taskId, segmentId) {
    return `${this.baseUrl}/api/tasks/${taskId}/segments/${segmentId}/audio`;
  }

  getExportUrl(taskId, exportKind) {
    return `${this.baseUrl}/api/tasks/${taskId}/exports/${exportKind}`;
  }

  async openOutputFolder(taskId) {
    return this._requestJson(`/api/tasks/${taskId}/open-output-folder`, {
      method: "POST",
      body: "",
    });
  }
}
