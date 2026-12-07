@echo off
setlocal
title Biblr 0.3.0 - Limpeza segura do repositorio

if not exist ".git" (
  echo ERRO: execute este arquivo na raiz do clone Git do Biblr.
  echo Extraia o pacote nesta pasta e execute novamente.
  pause
  exit /b 1
)
if not exist "video-biblico-pipeline\pyproject.toml" (
  echo ERRO: pasta video-biblico-pipeline nao encontrada.
  pause
  exit /b 1
)

echo.
echo Esta operacao remove somente duplicatas conhecidas:
echo   - Read.md (substituido por README.md)
echo   - video-biblico-pipeline.zip (arquivo redundante)
echo   - video-biblico-pipeline\Biblr-Piloto-Render-Rute (snapshot antigo)
echo.
echo O plano PILOTO-RENDER-RUTE.md ja foi preservado em docs.
echo Nenhum arquivo de workspace ou configuracao local sera removido.
echo.
choice /M "Continuar com a limpeza"
if errorlevel 2 exit /b 1

if exist "Read.md" del /q "Read.md"
if exist "video-biblico-pipeline.zip" del /q "video-biblico-pipeline.zip"
if exist "video-biblico-pipeline\Biblr-Piloto-Render-Rute" rmdir /s /q "video-biblico-pipeline\Biblr-Piloto-Render-Rute"

echo.
echo Limpeza aplicada. Confira as alteracoes antes do commit:
git status --short
echo.
echo Proximos testes:
echo   cd video-biblico-pipeline
echo   python -m pytest -q
echo   python scripts\vbp.py demo
echo.
pause
