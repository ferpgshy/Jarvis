"""Impede publicar se a versão não bater nos três lugares: versao.py, topo do CHANGELOG.md e a tag (e o .exe compilado, se existir).
Uso: python ferramentas/verificar_versao.py [vX.Y.Z]   (sem a tag, confere só versao.py x CHANGELOG x .exe). Sai com erro se algo não bater."""
import pathlib, re, subprocess, sys
RAIZ = pathlib.Path(__file__).resolve().parent.parent
v = re.search(r'VERSAO\s*=\s*"([\d.]+)"', (RAIZ / "versao.py").read_text(encoding="utf-8")).group(1)
topo = re.search(r"^##\s*\[?v?([\d.]+)", (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1)
erros = [] if topo == v else [f"CHANGELOG.md começa em {topo}, mas versao.py diz {v}"]
if len(sys.argv) > 1 and sys.argv[1].lstrip("v") != v: erros.append(f"a tag é {sys.argv[1]}, mas versao.py diz {v} (a tag tem que ser v{v})")
exe = RAIZ / "dist" / "Jarvis-Launcher.exe"
if exe.exists():
    pv = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Item '{exe}').VersionInfo.ProductVersion"], capture_output=True, text=True).stdout.strip()
    if pv != v: erros.append(f"o Jarvis-Launcher.exe compilado é {pv}, mas versao.py diz {v} (rode launcher/compilar.py)")
if erros: print("NÃO PUBLICAR:\n- " + "\n- ".join(erros)); sys.exit(1)
print(f"ok: versão {v} bate em versao.py, CHANGELOG.md" + (", tag" if len(sys.argv) > 1 else "") + (" e Jarvis-Launcher.exe" if exe.exists() else ""))
