@echo off
chcp 65001 >nul
setlocal
title DeepSeek Local Service (OpenDesign Go)
cd /d "%~dp0"
if errorlevel 1 (
  echo Cannot open script directory: %~dp0
  goto :failed
)

rem ============================================================
rem  OpenDesign Go（amr-link）预设，一般不需要改
rem  API 地址来源：OpenDesign 控制台「API Key」页 / 模型页
rem  模型 ID 以控制台显示为准，DeepSeek V4.1 Flash = deepseek-v4.1-flash
rem  DEEPSEEK_SIMPLE=2：发送 reasoning_effort + response_format，不发 thinking
rem  若中转报 response_format 不支持，把 2 改成 1
rem ============================================================
set "DEEPSEEK_API_URL=https://amr-link.open-design.ai/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-v4.1-flash"
set "DEEPSEEK_SIMPLE=2"
rem ============================================================

if not exist "deepseek-local.mjs" (
  echo Missing deepseek-local.mjs.
  echo Extract the entire ZIP before running this launcher.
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

echo Provider : OpenDesign Go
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
