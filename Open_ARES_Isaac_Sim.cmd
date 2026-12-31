@echo off
setlocal
rem Reuse the window for this exact ARES project. Other Kit projects are independent.
set "ROOT=%ISAAC_SIM_PATH%"
if not defined ROOT set "ROOT=%ISAAC_PATH%"
if not defined ROOT set "ROOT=C:\Omniverse\isaac-sim-standalone-5.1.0-windows-x86_64"
if not exist "%ROOT%\isaac-sim.bat" (
    echo Set ISAAC_SIM_PATH to the Isaac Sim folder containing isaac-sim.bat.
    pause
    exit /b 1
)
pushd "%~dp0" || exit /b 1
set "ARES_SCENE=%~dp0ARES_DXB_2050_Habitat.usda"
set "ARES_ENTRY=%~dp0generate_ares_dxb_isaac_sim.py"
rem Check the window first, then check this script's command line during startup.
rem Repeated clicks while Kit loads should not start additional RTX renderers.
powershell.exe -NoProfile -NoLogo -NonInteractive -Command ^
    "$scene=$env:ARES_SCENE.Replace('\','/'); $entry=$env:ARES_ENTRY.Replace('\','/');" ^
    "$kit=@(Get-Process -Name kit -ErrorAction SilentlyContinue | Sort-Object StartTime -Descending);" ^
    "foreach ($p in $kit) { if ($p.MainWindowTitle.Replace('\','/').TrimEnd('*').EndsWith($scene,[StringComparison]::OrdinalIgnoreCase)) { [void](New-Object -ComObject WScript.Shell).AppActivate($p.Id); Write-Output 'ARES is already open. Use Window / ARES Camera 06 - Humanoids to restore the panel.'; exit 10 } }" ^
    "foreach ($p in $kit) { if ($p.StartTime -gt (Get-Date).AddMinutes(-2)) { $cmd=(Get-CimInstance Win32_Process -Filter ('ProcessId='+$p.Id) -ErrorAction SilentlyContinue).CommandLine; if ($cmd -and $cmd.Replace('\','/').IndexOf($entry,[StringComparison]::OrdinalIgnoreCase) -ge 0) { Write-Output 'ARES is starting.'; exit 10 } } }; exit 0"
if "%ERRORLEVEL%"=="10" (
    popd
    exit /b 0
)
rem Start the Windows RTX renderer on Direct3D 12 before creating the two views.
rem The local replay uses USD playback and needs no Kit HTTP listener.
rem These flags are limited to ARES and leave the user's saved settings alone.
call "%ROOT%\isaac-sim.bat" --/app/vulkan=false --/renderer/asyncInit=false --/renderer/multiGpu/enabled=false --/app/asyncRendering=false --/app/useFabricSceneDelegate=false --/app/renderer/skipWhileMinimized=true --/app/renderer/sleepMsOutOfFocus=32 --/exts/omni.services.transport.server.http/http/enabled=false --/app/settings/persistent=false --/app/content/emptyStageOnStart=true --/persistent/rtx/modes/pt/enabled=true --/persistent/rtx/modes/rt2/enabled=true --/rtx/rendermode=PathTracing --/rtx/pathtracing/spp=1 --/rtx/pathtracing/totalSpp=96 --/rtx/pathtracing/maxBounces=4 --/rtx/pathtracing/optixDenoiser/enabled=true --exec "%ARES_ENTRY%"
set "STATUS=%ERRORLEVEL%"
popd
if not "%STATUS%"=="0" pause
exit /b %STATUS%
