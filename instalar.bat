@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv || goto erro
.venv\Scripts\python -m pip install -r requirements.txt || goto erro
.venv\Scripts\python instalar.py || goto erro
echo Tudo instalado. Abre o jarvis.bat.
pause
exit /b
:erro
echo Deu erro, copia o texto acima.
pause
