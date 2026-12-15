"""GitHub de mentira pra testar o Jarvis-Launcher sem publicar nada.
Responde como o GitHub: /releases/latest (302 pra tag), /archive/refs/tags/vX.zip, /raw/vX/CHANGELOG.md e /releases/latest/download/Jarvis-Launcher.exe.
A versão "publicada" e o .exe do launcher vêm de ferramentas/github_falso.json (dá pra mudar com o servidor rodando).
Uso: python ferramentas/github_falso.py [porta]   e no launcher: JARVIS_LAUNCHER_BASE=http://127.0.0.1:porta"""
import io, json, pathlib, re, subprocess, sys, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
RAIZ = pathlib.Path(__file__).resolve().parent.parent; ESTADO = pathlib.Path(__file__).with_suffix(".json")

def estado(): return json.loads(ESTADO.read_text(encoding="utf-8-sig")) if ESTADO.exists() else {"latest": "1.0.0", "launcher": str(RAIZ / "dist" / "Jarvis-Launcher.exe")}

def arquivos():
    nomes = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    return [n for n in nomes if (RAIZ / n).is_file()]

def changelog(v):
    txt = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    return txt if f"## {v}" in txt else txt.replace("# Novidades do Jarvis\n", f"# Novidades do Jarvis\n\n## {v}\n- Versão de teste {v}: melhorias e correções.\n- Atualização sem perder suas configurações.\n", 1)

def zip_da_tag(v):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n in arquivos():
            dado = (RAIZ / n).read_bytes()
            if n == "versao.py": dado = re.sub(rb'VERSAO = "[\d.]+"', f'VERSAO = "{v}"'.encode(), dado)
            if n == "CHANGELOG.md": dado = changelog(v).encode("utf-8")
            z.writestr(f"Jarvis-{v}/{n}", dado)
    return b.getvalue()

class H(BaseHTTPRequestHandler):
    def responde(s, cod, corpo=b"", tipo="application/octet-stream", extra=None):
        s.send_response(cod); s.send_header("Content-Type", tipo); s.send_header("Content-Length", str(len(corpo)))
        for k, v in (extra or {}).items(): s.send_header(k, v)
        s.end_headers(); s.wfile.write(corpo)
    def do_GET(s):
        e = estado(); base = f"http://127.0.0.1:{s.server.server_port}"
        if s.path == "/releases/latest": return s.responde(302, extra={"Location": f"{base}/releases/tag/v{e['latest']}"})
        m = re.fullmatch(r"/archive/refs/tags/v([\d.]+)\.zip", s.path)
        if m: return s.responde(200, zip_da_tag(m.group(1)), "application/zip")
        m = re.fullmatch(r"/raw/v([\d.]+)/CHANGELOG\.md", s.path)
        if m: return s.responde(200, changelog(m.group(1)).encode("utf-8"), "text/plain; charset=utf-8")
        if s.path == "/releases/latest/download/Jarvis-Launcher.exe": return s.responde(200, pathlib.Path(e["launcher"]).read_bytes())
        s.responde(404, b"nao achei")
    def log_message(s, f, *a): print("[github falso]", f % a, flush=True)

if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"GitHub falso em http://127.0.0.1:{porta} | estado em {ESTADO}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", porta), H).serve_forever()
