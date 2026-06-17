# VoxPilot Desktop Client

The desktop client is an Electron shell around the local ASR backend. It is intended for users who should not see a browser address bar or project folder.

## Development

Install dependencies:

```powershell
cd desktop
npm install
```

Run the desktop client:

```powershell
cd desktop
npm start
```

The Electron main process starts the Python backend, captures stdout/stderr, and forwards log lines to the renderer through the `backend-log` IPC event.

## Build

First build the backend portable runtime:

```powershell
.\scripts\build_portable.ps1
```

Then build the desktop client:

```powershell
cd desktop
npm run build:win
```

The packaged app includes the runtime folder from `dist\ASR Meeting` for backend compatibility.
The output is `dist-desktop\win-unpacked\VoxPilot.exe`. Share the whole `win-unpacked` folder, not only the exe.

## Interface

The renderer is a desktop-first dark workstation interface:

- left status rail for backend, model, and output path
- upload and task controls in the main workspace
- icon-based pipeline stage rail for live task status
- transcript review panel
- realtime console log panel with pause and clear controls

The console panel combines backend process logs and task execution logs polled from the local API.
