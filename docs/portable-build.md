# ASR Meeting Portable Build

This project can be distributed as a Windows portable folder. The user does not need to install Python or open the source project.

## Build

From the repository root:

```powershell
.\scripts\build_portable.ps1
```

The script uses PyInstaller to create:

```text
dist\ASR Meeting\
  ASR Meeting.exe
  frontend\
  backend\
  models\
  ffmpeg\
  input\
  result\
  README-PORTABLE.md
```

If PyInstaller is missing, install it into the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
```

## Use

Send the whole `dist\ASR Meeting\` folder to another Windows machine.

The user can double-click `ASR Meeting.exe`. The app starts a local server, opens the browser UI, reads models from `models\modelscope-cache`, and writes transcript outputs under `result\`.

## Notes

- Keep the folder together. Do not send only `ASR Meeting.exe`.
- The build script copies `ffmpeg.exe` and `ffprobe.exe` from the repository `ffmpeg\` folder when present. If that folder is missing, it tries to copy them from the current machine's `PATH`.
- Put `ffmpeg.exe` and `ffprobe.exe` under `ffmpeg\` before sharing if the build script warns that ffmpeg was not found.
- Use `.\scripts\build_portable.ps1 -SkipModels` to create a smaller test package without bundled model files.
- Use `.\scripts\build_portable.ps1 -SkipFfmpeg` if ffmpeg is supplied by the target machine.
