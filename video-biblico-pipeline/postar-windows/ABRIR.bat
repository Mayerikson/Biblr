@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Abre o programa da pasta POSTAR. Nao instala, nao apaga e nao publica nada.
rem So letras sem acento aqui: as mensagens com acento ficam em programa\textos.
chcp 65001 >nul
title Pasta POSTAR
set "AQUI=%~dp0"
if not exist "%AQUI%programa\abrir.py" goto sem_extrair
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
rem Tambem aceita a pasta do video solta em cima deste arquivo.
set "BIBLR_PASTA=%~1"
for %%V in (315 314 313 312 311) do (
  if not defined PY call :tentar "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
  if not defined PY call :tentar "%ProgramFiles%\Python%%V\python.exe"
)
if defined PY goto abrir
py -3 -I -B "%AQUI%programa\checar_python.py" >nul 2>nul
if not errorlevel 1 goto com_py
python -I -B "%AQUI%programa\checar_python.py" >nul 2>nul
if not errorlevel 1 goto com_python
type "%AQUI%programa\textos\falta-python.txt"
goto fim

:abrir
"%PY%" -X utf8 -I -B "%AQUI%programa\abrir.py"
goto fim

:com_py
py -3 -X utf8 -I -B "%AQUI%programa\abrir.py"
goto fim

:com_python
python -X utf8 -I -B "%AQUI%programa\abrir.py"
goto fim

:tentar
if not exist "%~1" exit /b 0
"%~1" -I -B "%AQUI%programa\checar_python.py" >nul 2>nul
if not errorlevel 1 set "PY=%~1"
exit /b 0

:sem_extrair
echo.
echo PAROU. Este arquivo precisa da pasta "programa", que vem no mesmo zip.
echo Clique com o botao direito no zip, escolha "Extrair Tudo" e abra o ABRIR.bat da pasta extraida.

:fim
echo.
echo Pode fechar esta janela.
pause
