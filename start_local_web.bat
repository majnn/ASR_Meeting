@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Project-local Python was not found: .venv\Scripts\python.exe
  echo Please create the project virtual environment first.
  pause
  exit /b 1
)

set "PYTHONPATH=%CD%"
set "MODELSCOPE_CACHE=%CD%\models\modelscope-cache"
if not exist "%MODELSCOPE_CACHE%" mkdir "%MODELSCOPE_CACHE%"
if not exist "%CD%\input" mkdir "%CD%\input"
if not exist "%CD%\result" mkdir "%CD%\result"
if not exist "%CD%\models" mkdir "%CD%\models"
if not defined ASR_MEETING_HOST set "ASR_MEETING_HOST=127.0.0.1"
if not defined ASR_MEETING_PORT set "ASR_MEETING_PORT=8000"
if not defined ASR_MEETING_INPUT_DIR set "ASR_MEETING_INPUT_DIR=%CD%\input"
if not defined ASR_MEETING_RESULT_DIR set "ASR_MEETING_RESULT_DIR=%CD%\result"
if not defined FUNASR_MODEL_NAME set "FUNASR_MODEL_NAME=FunAudioLLM/Fun-ASR-Nano-2512"
if not defined FUNASR_CPU_THREADS set "FUNASR_CPU_THREADS=%NUMBER_OF_PROCESSORS%"
if not defined ASR_BATCH_MAX_SECONDS set "ASR_BATCH_MAX_SECONDS=45"
if not defined ASR_MEETING_ENABLE_EMOTION set "ASR_MEETING_ENABLE_EMOTION=true"

echo Starting ASR Meeting Web...
echo Host: %ASR_MEETING_HOST%
echo Port: %ASR_MEETING_PORT%
echo Model: %FUNASR_MODEL_NAME%
echo CPU Threads: %FUNASR_CPU_THREADS%
echo ASR Batch Max Seconds: %ASR_BATCH_MAX_SECONDS%
echo Emotion Analysis: %ASR_MEETING_ENABLE_EMOTION%
echo Input Dir: %ASR_MEETING_INPUT_DIR%
echo Result Dir: %ASR_MEETING_RESULT_DIR%
echo Model Cache: %MODELSCOPE_CACHE%
echo.

start "ASR Meeting Browser" powershell -NoProfile -Command "Start-Sleep -Seconds 2; Start-Process 'http://%ASR_MEETING_HOST%:%ASR_MEETING_PORT%'"
".venv\Scripts\python.exe" -m backend.src.main

endlocal
