"""Arquivos por voz: "abre o último download", "mostra onde salvou", "qual foi o último download", "procura o arquivo X no PC".
Programa baixado (.exe, .msi, script...) só abre depois do seu "sim"."""
import ctypes, os, pathlib, re, subprocess, time, unicodedata, uuid
from ctypes import wintypes

PERIGOSOS = {".exe", ".msi", ".msix", ".appx", ".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".scr", ".com", ".pif", ".lnk", ".reg", ".jar", ".hta", ".cpl", ".msc"}
INCOMPLETOS = {".crdownload", ".part", ".partial", ".tmp", ".opdownload", ".download", ".!ut"}
PULA = {"appdata", "node_modules", ".git", "__pycache__", "$recycle.bin", "windows", ".venv", "venv", "site-packages", ".cache", "temp"}
ULTIMO_SALVO = [None]  # o print que o Jarvis salvou (pra "onde salvou")
ULTIMA_BUSCA = [None]

class GUID(ctypes.Structure): _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]
def pasta(guid):
    """Pasta conhecida do Windows (segue redirecionamento pro OneDrive)."""
    g = GUID(); u = uuid.UUID(guid); g.a, g.b, g.c = u.fields[0], u.fields[1], u.fields[2]; g.d[:] = u.bytes[8:]
    p = ctypes.c_wchar_p()
    if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) != 0: return None
    try: return pathlib.Path(p.value)
    finally: ctypes.windll.ole32.CoTaskMemFree(p)
DOWNLOADS, DESKTOP, DOCUMENTOS = "374DE290-123F-4565-9164-39C4925E467B", "B4BFCC3A-DB2C-424C-B029-7FE99A87C641", "FDD39AD0-238F-46AF-ADB4-6C85480369C7"
IMAGENS, VIDEOS, MUSICAS = "33E28130-4E1E-4676-835A-98395C3BC3BB", "18989B1D-99B5-455B-841C-AB7C74E4DDFC", "4BD8D571-6D19-48D3-BE97-422220080E43"
def downloads(): return pasta(DOWNLOADS) or pathlib.Path.home() / "Downloads"
def raizes():
    vistos, out = set(), []
    for g in (DESKTOP, DOWNLOADS, DOCUMENTOS, IMAGENS, VIDEOS, MUSICAS):
        p = pasta(g)
        if p and p.exists() and str(p).lower() not in vistos: vistos.add(str(p).lower()); out.append(p)
    od = os.environ.get("OneDrive")
    if od and pathlib.Path(od).exists() and od.lower() not in vistos: out.append(pathlib.Path(od))
    return out

def ultimo_download(pasta_=None):
    p = pasta_ or downloads(); melhor = None
    try:
        for e in os.scandir(p):
            if e.name.lower() == "desktop.ini" or e.name.startswith("~$"): continue
            ext = os.path.splitext(e.name)[1].lower()
            if ext in INCOMPLETOS: continue
            try: t = max(e.stat().st_mtime, e.stat().st_ctime)
            except OSError: continue
            if not melhor or t > melhor[0]: melhor = (t, pathlib.Path(e.path))
    except OSError: return None
    return melhor[1] if melhor else None

def _nome_falado(p): return p.stem if p.suffix else p.name
def _mostra(p): subprocess.Popen(["explorer", "/select,", str(p)], creationflags=0x08000000)
def perigoso(p): return p.is_file() and p.suffix.lower() in PERIGOSOS

def _abre(p):
    os.startfile(str(p)); return f"Abrindo {_nome_falado(p)}."

def ultimo(acao="abrir"):
    p = ultimo_download()
    if not p: return "A pasta Downloads está vazia."
    if acao == "dizer":
        quando = time.time() - p.stat().st_mtime
        q = "agora há pouco" if quando < 600 else f"há {int(quando // 3600)} hora{'s' if quando >= 7200 else ''}" if quando < 86400 else f"há {int(quando // 86400)} dia{'s' if quando >= 172800 else ''}"
        return f"O último download é {_nome_falado(p)}, {q}."
    if acao == "mostrar": _mostra(p); return f"Mostrei {_nome_falado(p)} na pasta."
    return _abre(p)

def onde_salvou():
    alvos = [x for x in (ULTIMO_SALVO[0], ultimo_download()) if x and x.exists()]
    if not alvos: return "Não salvei nada ainda."
    p = max(alvos, key=lambda x: x.stat().st_mtime); _mostra(p); return f"Está em {p.parent.name}. Mostrei na pasta."

def _n(t): return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
def procurar(nome, limite_s=6.0, maximo=150000, raizes_=None):
    """Procura pelo nome nas pastas do usuário (Área de Trabalho, Downloads, Documentos, Imagens, Vídeos, Músicas, OneDrive)."""
    palavras = [w for w in re.findall(r"[a-z0-9]+", _n(nome)) if w not in {"o", "a", "de", "do", "da", "arquivo", "pasta", "documento"}]
    if not palavras: return []
    fim = time.time() + limite_s; achados, vistos = [], 0; pilha = list(raizes_ or raizes())
    while pilha and time.time() < fim and vistos < maximo:
        d = pilha.pop()
        try: it = list(os.scandir(d))
        except OSError: continue
        for e in it:
            vistos += 1; nm = _n(e.name)
            if e.name.startswith(".") and e.is_dir(follow_symlinks=False): continue
            try: dir_ = e.is_dir(follow_symlinks=False)
            except OSError: continue
            if dir_ and nm in PULA: continue
            alvo = re.sub(r"[^a-z0-9]+", " ", nm)
            if all(w in alvo for w in palavras):
                try: t = e.stat().st_mtime
                except OSError: t = 0
                exato = re.sub(r"[^a-z0-9]+", " ", _n(os.path.splitext(e.name)[0] if not dir_ else e.name)).strip() == " ".join(palavras)
                achados.append((exato, not dir_, t, pathlib.Path(e.path)))
            if dir_: pilha.append(e.path)
    achados.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return [a[3] for a in achados]

def buscar(nome, abrir=False):
    r = procurar(nome); ULTIMA_BUSCA[0] = r
    if not r: return f"Não achei nada com {nome} nas suas pastas."
    p = r[0]
    if abrir and p.is_file():
        if perigoso(p): _mostra(p); return f"Achei {_nome_falado(p)}, mas é um programa. Mostrei na pasta em vez de abrir."
        return _abre(p)
    _mostra(p); extra = f" Tem mais {len(r) - 1} parecido{'s' if len(r) > 2 else ''}." if len(r) > 1 else ""
    return f"Achei {_nome_falado(p)} em {p.parent.name}. Mostrei na pasta.{extra}"

def comando(cmd, **k): return {"ultimo": ultimo, "onde": onde_salvou, "buscar": buscar}[cmd](**k)

def regra(t):
    dl = r"(?:ultimo|ultima) (?:download|arquivo baixado|coisa (?:que eu )?baix\w*|que eu baixei|baixado)|(?:o )?que eu (?:acabei de )?baixei|(?:o )?(?:arquivo|download) que eu (?:acabei de )?baix\w*"
    if re.search(dl, t):
        if re.search(r"\b(?:qual|que|como (?:se )?chama|nome)\b", t) and not re.search(r"\babr\w*\b", t): return ("arquivo", {"cmd": "ultimo", "acao": "dizer"})
        if re.search(r"\b(?:mostr\w*|pasta|onde (?:ta|esta|fica)|seleciona)\b", t): return ("arquivo", {"cmd": "ultimo", "acao": "mostrar"})
        if re.search(r"\b(?:abr\w*|execut\w*|rod\w*|inici\w*|instal\w*)\b", t): return ("arquivo", {"cmd": "ultimo", "acao": "abrir"})
    if re.search(r"\b(?:abr\w*|mostr\w*|cade|onde)\b.*\b(?:pasta )?onde (?:voce |vc |ele |isso |o print |a foto )?(?:salvou|foi salvo|baixou|ta salvo|esta salvo)\b|^onde (?:voce |vc )?salvou\b", t): return ("arquivo", {"cmd": "onde"})
    if re.search(r"\bvideos?\b", t) and (re.search(r"\b(?:youtube|google|internet)\b", t) or not re.search(r"\b(?:pc|computador|arquivo|pasta|downloads?|disco|meus?|minhas?)\b", t)): return None  # "procura um vídeo de carros": é YouTube, não arquivo
    m = re.match(r"^(?:(?:procur\w*|ach\w*|busc\w*|encontr\w*|localiz\w*|cade)\s+)(?:(?:o|a|um|uma|meu|minha)\s+)?(?:arquivo|documento|pasta|planilha|foto|video|pdf)\s+(?:(?:chamad[oa]|com o nome(?: de)?|de nome|do|da|de)\s+)?(.+?)(?:\s+(?:no|do|nesse|neste|em todo o|no meu)\s+(?:pc|computador))?$", t)
    if m: return ("arquivo", {"cmd": "buscar", "nome": m.group(1), "abrir": False})
    m = re.match(r"^(?:abr\w*)\s+(?:o|a)\s+(?:arquivo|documento|planilha|pdf)\s+(?:(?:chamad[oa]|com o nome(?: de)?|do|da|de)\s+)?(.+)$", t)
    if m: return ("arquivo", {"cmd": "buscar", "nome": m.group(1), "abrir": True})
    return None
