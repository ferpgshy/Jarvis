@echo off
chcp 65001 >nul
cd /d "%~dp0"
:inicio
.venv\Scripts\python jarvis.py %*
rem saida 3 = o codigo mudou e o Jarvis pediu pra abrir de novo; saida 4 = foi dormir, fecha a janela
if %errorlevel%==3 goto inicio
if %errorlevel%==4 exit
pause
