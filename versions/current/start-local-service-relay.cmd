@echo off
chcp 65001 >nul
setlocal
title DeepSeek Local Service (Third-party API)
cd /d "%~dp0"
if errorlevel 1 (
  echo Cannot open script directory: %~dp0
  goto :failed
)

rem ============================================================
rem  第三方 / 中转 API 配置：只改下面三行
rem  DEEPSEEK_API_URL = 中转站的 OpenAI 兼容地址，必须以 /chat/completions 结尾
rem  DEEPSEEK_MODEL   = 中转站实际存在的模型名，常见：deepseek-chat / deepseek-v3
rem  DEEPSEEK_SIMPLE  = 1 表示不发送 thinking / reasoning_effort / response_format
rem                      中转站报 400 unknown field 时保持 1
rem ============================================================
set "DEEPSEEK_API_URL=https://YOUR-RELAY-DOMAIN/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-chat"
set "DEEPSEEK_SIMPLE=1"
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

echo API URL : %DEEPSEEK_API_URL%
echo Model   : %DEEPSEEK_MODEL%
echo Simple  : %DEEPSEEK_SIMPLE%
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
