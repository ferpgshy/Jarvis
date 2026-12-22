"""Publica uma versão do Jarvis no GitHub. Só rode quando for publicar de verdade.
Antes: suba VERSAO em versao.py e escreva o topo do CHANGELOG.md com a mesma versão.
Uso: python ferramentas/publicar.py
Passos: confere versão -> compila o launcher -> atualiza o SHA-256 no README -> roda os testes -> procura segredos
-> commit e push -> gh release create (só o Jarvis-Launcher.exe) -> baixa o zip da tag e confere que é igual ao testado."""
import hashlib, io, pathlib, re, subprocess, sys, tempfile, time, urllib.request, zipfile
RAIZ = pathlib.Path(__file__).resolve().parent.parent; REPO = "ferpgshy/Jarvis"
def roda(*cmd, **kw):
    print("$", " ".join(map(str, cmd))); r = subprocess.run(cmd, cwd=RAIZ, **kw)
    if r.returncode: sys.exit(f"falhou: {' '.join(map(str, cmd))}")
    return r
def sai(msg): print("PAROU:", msg); sys.exit(1)

v = re.search(r'VERSAO\s*=\s*"([\d.]+)"', (RAIZ / "versao.py").read_text(encoding="utf-8")).group(1); tag = f"v{v}"
if subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"], cwd=RAIZ, capture_output=True).returncode == 0: sai(f"a tag {tag} já existe: suba a versão em versao.py e no CHANGELOG.md")
roda(sys.executable, "launcher/compilar.py")
roda(sys.executable, "ferramentas/verificar_versao.py", tag)
exe = RAIZ / "dist" / "Jarvis-Launcher.exe"; sha = hashlib.sha256(exe.read_bytes()).hexdigest().upper()
readme = RAIZ / "README.md"; txt = readme.read_text(encoding="utf-8")
txt = re.sub(r"(<!--sha-->).*?(<!--/sha-->)", rf"\g<1>`{sha}` (versão {v})\g<2>", txt, flags=re.S); readme.write_text(txt, encoding="utf-8")
roda(sys.executable, "ferramentas/paginas_site.py")  # versão, novidades e resolvidos aparecem no site
roda(str(RAIZ / ".venv" / "Scripts" / "python.exe"), "-m", "unittest", "discover", "-s", "tests")

# nenhum segredo nos arquivos que vão pro GitHub
arquivos = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8").stdout.split()
padrao = re.compile(r"(?:sk-ant-[\w-]{10,}|ghp_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|BEGIN (?:RSA|OPENSSH|EC) PRIVATE|\"(?:access|refresh)_token\"\s*:\s*\"[\w-]{20,}|VERCEL_OIDC_TOKEN|client_secret\s*[:=]\s*\S{10,})")
achados = [f for f in arquivos if f != "ferramentas/publicar.py" and (RAIZ / f).is_file() and (RAIZ / f).stat().st_size < 2_000_000 and padrao.search((RAIZ / f).read_text(encoding="utf-8", errors="ignore"))]
if achados: sai("possível segredo em: " + ", ".join(achados))
if any(f in arquivos for f in ("config.json", "spotify_token.json", "gasto.json", "jarvis.log")): sai("dado pessoal ia pro GitHub (config.json, token, log)")

roda("git", "add", "-A"); subprocess.run(["git", "commit", "-m", f"Jarvis {v}", "-m", "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"], cwd=RAIZ)
roda("git", "tag", tag); roda("git", "push", "origin", "HEAD", tag)
notas = re.search(rf"^##\s*\[?v?{re.escape(v)}\]?[^\n]*\n(.*?)(?=^##\s|\Z)", (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8"), re.M | re.S).group(1).strip()
with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f: f.write(notas + f"\n\nSHA-256 do Jarvis-Launcher.exe: `{sha}`\n"); notas_arq = f.name
roda("gh", "release", "create", tag, str(exe), "--repo", REPO, "--title", f"Jarvis {v}", "--notes-file", notas_arq, "--latest")

# o zip da tag (o que o launcher baixa) tem que ser igual ao que foi testado
dado = subprocess.run(["gh", "api", f"repos/{REPO}/zipball/{tag}"], cwd=RAIZ, capture_output=True).stdout
with zipfile.ZipFile(io.BytesIO(dado)) as z:
    nomes = {n.split("/", 1)[1]: z.read(n) for n in z.namelist() if not n.endswith("/") and "/" in n}
diferentes = [n for n, b in nomes.items() if (RAIZ / n).is_file() and (RAIZ / n).read_bytes() != b]
if diferentes: sai("o zip da tag ficou diferente do testado: " + ", ".join(diferentes[:10]))
print(f"\nPublicado {tag}. {len(nomes)} arquivos no zip conferidos. Download: https://github.com/{REPO}/releases/latest/download/Jarvis-Launcher.exe")
# os prints do launcher no site: só agora, porque o quadro de novidades dele vem desta versão no GitHub
print("esperando o GitHub espalhar a versão pra refazer os prints do launcher..."); time.sleep(75)
if subprocess.run([sys.executable, "ferramentas/prints_launcher.py"], cwd=RAIZ).returncode == 0:
    roda("git", "add", "site"); subprocess.run(["git", "commit", "-m", f"Site: prints do launcher na {v}", "-m", "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"], cwd=RAIZ); roda("git", "push", "origin", "HEAD")
else: print("ATENÇÃO: os prints do launcher no site ficaram da versão anterior")
vis = subprocess.run(["gh", "repo", "view", REPO, "--json", "visibility", "-q", ".visibility"], capture_output=True, text=True).stdout.strip()
if vis != "PUBLIC": print("ATENÇÃO: o repositório é", vis, "- o launcher dos usuários só consegue baixar com ele público.")
