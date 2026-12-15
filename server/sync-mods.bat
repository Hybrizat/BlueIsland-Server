@echo off
rem Sync the server-side mods from the pack before starting the server.
rem Put this file, packwiz-installer-bootstrap.jar and packwiz-installer.jar
rem in the server root (the folder containing run.bat).
rem Change "java" below if Java is not on PATH.
setlocal
java -jar packwiz-installer-bootstrap.jar --bootstrap-no-update --bootstrap-main-jar packwiz-installer.jar -g -s server https://hybrizat.github.io/BlueIsland-Server/pack.toml
if errorlevel 1 (
  echo.
  echo [BlueIsland-Server] Mod sync failed. Not starting the server.
  exit /b 1
)
echo [BlueIsland-Server] Mods are up to date.
endlocal
