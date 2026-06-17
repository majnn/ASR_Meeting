const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("desktopAPI", {
  getBackendUrl: () => ipcRenderer.invoke("get-backend-url"),
  openOutputFolder: (folderPath) => ipcRenderer.invoke("open-output-folder", folderPath),
  onBackendLog: (callback) => {
    const listener = (_event, payload) => callback(payload);
    ipcRenderer.on("backend-log", listener);
    return () => ipcRenderer.removeListener("backend-log", listener);
  },
});
