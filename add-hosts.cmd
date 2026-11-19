@echo off
findstr /C:"swiss-tool-app" "%SystemRoot%\System32\drivers\etc\hosts" >nul 2>&1
if %ERRORLEVEL%==0 (
  echo Vec postoji: swiss-tool-app
) else (
  echo 127.0.0.1   swiss-tool-app>>"%SystemRoot%\System32\drivers\etc\hosts"
  echo Dodato: 127.0.0.1   swiss-tool-app
)
pause
