"""O chat no site usa os MESMOS arquivos da janela do Jarvis, na mesma versão do PC de cada um. Isto monta site/app/<versão>/ de cada versão publicada (da tag dela) e
o versoes.json. Rode antes de mandar o site pro ar: python ferramentas/app_site.py. Nada disto vai pro git: sai tudo das tags."""
import json, pathlib, re, shutil, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent; APP = RAIZ / "site" / "app"; PRIMEIRA = (2, 7, 7)
num = lambda v: tuple(int(x) for x in v.split("."))

def _git(*a): return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, check=True).stdout
def monta(v, le):
    """le(nome) -> os bytes daquele arquivo de janela_chat"""
    ordem = re.findall(r'<script src="/([a-z]+)\.js"></script>', le("index.html").decode()); d = APP / v; d.mkdir(parents=True, exist_ok=True)
    for n in ordem: (d / f"{n}.js").write_bytes(le(f"{n}.js"))
    (d / "chat.css").write_bytes(le("chat.css")); return {"v": v, "js": ordem}
def tudo():
    import importlib; sys.path.insert(0, str(RAIZ)); atual = importlib.import_module("versao").VERSAO
    tags = sorted((t[1:] for t in _git("tag", "-l", "v*").decode().split() if re.fullmatch(r"v\d+\.\d+\.\d+", t) and num(t[1:]) >= PRIMEIRA), key=num); vs = []
    for d in APP.iterdir():
        if d.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+", d.name): shutil.rmtree(d)
    for t in tags: vs.append(monta(t, lambda n, t=t: _git("show", f"v{t}:janela_chat/{n}")))
    if atual not in tags: vs.append(monta(atual, lambda n: (RAIZ / "janela_chat" / n).read_bytes()))  # ainda não publicada: a que está aqui
    (APP / "versoes.json").write_text(json.dumps(vs), encoding="utf-8"); return vs

if __name__ == "__main__": print("chat no site:", ", ".join(x["v"] for x in tudo()))
