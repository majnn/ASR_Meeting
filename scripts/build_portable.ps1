param(
  [switch]$SkipModels,
  [switch]$SkipFfmpeg
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$Python = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$DistRoot = Join-Path $RepoRoot "dist"
$AppName = "ASR Meeting"
$AppDir = Join-Path $DistRoot $AppName
$EntryModule = "backend.src.portable"
$EntryPoint = Join-Path $RepoRoot "backend\src\portable.py"

if (-not (Test-Path $Python)) {
  throw "Project Python was not found at $Python. Create .venv before building."
}

Push-Location $RepoRoot
try {
  & $Python -m PyInstaller --version | Out-Null
  if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller is not installed. Run: .\.venv\Scripts\python.exe -m pip install pyinstaller"
  }

  & $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name $AppName `
    --paths $RepoRoot `
    --collect-all funasr `
    --collect-all modelscope `
    --hidden-import backend.vendor.fun_asr_nano.model `
    --hidden-import backend.vendor.fun_asr_nano.ctc `
    --hidden-import backend.vendor.fun_asr_nano.tools.utils `
    $EntryPoint

  if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
  }

  $FrontendTarget = Join-Path $AppDir "frontend\src"
  New-Item -ItemType Directory -Force -Path $FrontendTarget | Out-Null
  Copy-Item -Path (Join-Path $RepoRoot "frontend\src\*") -Destination $FrontendTarget -Recurse -Force

  $VendorTarget = Join-Path $AppDir "backend\vendor"
  New-Item -ItemType Directory -Force -Path $VendorTarget | Out-Null
  Copy-Item -Path (Join-Path $RepoRoot "backend\vendor\*") -Destination $VendorTarget -Recurse -Force

  foreach ($Folder in @("input", "result")) {
    New-Item -ItemType Directory -Force -Path (Join-Path $AppDir $Folder) | Out-Null
  }

  if (-not $SkipModels) {
    $ModelsSource = Join-Path $RepoRoot "models"
    if (Test-Path $ModelsSource) {
      Copy-Item -Path $ModelsSource -Destination (Join-Path $AppDir "models") -Recurse -Force
    } else {
      New-Item -ItemType Directory -Force -Path (Join-Path $AppDir "models\modelscope-cache") | Out-Null
    }
  }

  if (-not $SkipFfmpeg) {
    $FfmpegSource = Join-Path $RepoRoot "ffmpeg"
    if (Test-Path $FfmpegSource) {
      Copy-Item -Path $FfmpegSource -Destination (Join-Path $AppDir "ffmpeg") -Recurse -Force
    } else {
      $FfmpegTarget = Join-Path $AppDir "ffmpeg"
      New-Item -ItemType Directory -Force -Path $FfmpegTarget | Out-Null
      foreach ($Tool in @("ffmpeg.exe", "ffprobe.exe")) {
        $Command = Get-Command $Tool -ErrorAction SilentlyContinue
        if ($Command) {
          Copy-Item -Path $Command.Source -Destination (Join-Path $FfmpegTarget $Tool) -Force
        }
      }
      if (-not (Test-Path (Join-Path $FfmpegTarget "ffmpeg.exe"))) {
        Write-Warning "ffmpeg.exe was not found. Put ffmpeg.exe and ffprobe.exe under $FfmpegTarget before sharing the portable folder."
      }
    }
  }

  Copy-Item -Path (Join-Path $RepoRoot "docs\portable-build.md") -Destination (Join-Path $AppDir "README-PORTABLE.md") -Force
  Write-Host "Portable build ready: $AppDir"
  Write-Host "Double-click: $(Join-Path $AppDir 'ASR Meeting.exe')"
}
finally {
  Pop-Location
}
