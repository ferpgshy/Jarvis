"""Atualiza o Jarvis instalado NESTE PC em segundo plano (sem janela) e confere o resultado.
Rodar FORA do app Claude (no terminal normal): de dentro dele, %LOCALAPPDATA% vira uma pasta isolada do app.
Uso: python ferramentas/atualizar_meu.py [versão esperada]"""
import os, pathlib, re, subprocess, sys, time

RAIZ = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Jarvis"; EXE = RAIZ / "Jarvis-Launcher.exe"; LOG = RAIZ / "launcher.log"
if "\\Packages\\" in str(pathlib.Path(os.environ["LOCALAPPDATA"]).resolve()) or not EXE.exists():
    sys.exit(f"Não achei o Jarvis instalado em {RAIZ} (ou estou dentro de uma pasta isolada).")
versao = lambda: re.search(r'"([\d.]+)"', (RAIZ / "app" / "versao.py").read_text(encoding="utf-8")).group(1)
def launcher():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Item '{EXE}').VersionInfo.ProductVersion"], capture_output=True, text=True)
    return r.stdout.strip()
alvo = sys.argv[1] if len(sys.argv) > 1 else None
print(f"antes: Jarvis {versao()} | launcher {launcher()}")
for t in range(1, 15):
    subprocess.run([str(EXE), "/atualizar", "/silencioso"])
    time.sleep(3)
    if (not alvo or (versao() == alvo and launcher() == alvo)): break
    print(f"tentativa {t}: o GitHub ainda não espalhou a {alvo}, espero 30 s"); time.sleep(30)
time.sleep(8)
rodando = subprocess.run(["powershell", "-NoProfile", "-Command", "@(Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object { $_.ExecutablePath -like '*\\Jarvis\\runtime\\*' }).Count"], capture_output=True, text=True).stdout.strip()
print(f"depois: Jarvis {versao()} | launcher {launcher()} | dados: {', '.join(sorted(p.name for p in (RAIZ / 'dados').iterdir()))} | rodando: {rodando != '0'}")
print("\n".join(l for l in LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-4:]))
