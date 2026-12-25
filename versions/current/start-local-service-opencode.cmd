@echo off
setlocal
title DeepSeek Local Service (OpenCode Go)
cd /d "%~dp0"
if errorlevel 1 (
  echo Cannot open script directory: %~dp0
  goto :failed
)

rem ============================================================
rem  OpenCode Go preset (https://opencode.ai/docs/console/go/)
rem  Endpoint from model metadata: .../inference/go/openai/v1
rem  Model: deepseek-v4.1-flash (DeepSeek V4.1 Flash 1214)
rem  DEEPSEEK_SIMPLE=2: reasoning_effort + response_format json_object
rem ============================================================
set "DEEPSEEK_API_URL=https://opencode.ai/inference/go/openai/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-v4.1-flash"
set "DEEPSEEK_SIMPLE=2"
set "DEEPSEEK_USER_AGENT=xuexitong-helper/1.0"
rem ============================================================

if not exist "deepseek-local.mjs" (
  echo Missing deepseek-local.mjs.
  goto :failed
)
if not exist "deepseek-request.mjs" (
  echo Missing deepseek-request.mjs.
  goto :failed
)
if not exist "xuexitong-console.js" (
  echo Missing xuexitong-console.js.
  goto :failed
)

set "NODE_EXE=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
if not exist "%NODE_EXE%" (
  set "NODE_EXE="
  for /f "delims=" %%I in ('where node.exe 2^>nul') do if not defined NODE_EXE set "NODE_EXE=%%I"
)
if not defined NODE_EXE (
  echo Node.js was not found. Install Node.js and try again.
  goto :failed
)

echo Provider : OpenCode Go
echo API URL  : %DEEPSEEK_API_URL%
echo Model    : %DEEPSEEK_MODEL%
echo Mode     : %DEEPSEEK_SIMPLE%
echo.
echo Starting DeepSeek local service...
"%NODE_EXE%" "deepseek-local.mjs"
set "EXIT_CODE=%ERRORLEVEL%"
echo.
echo Local service exited with code %EXIT_CODE%.
pause
exit /b %EXIT_CODE%

:failed
echo.
echo Startup failed.
pause
exit /b 1