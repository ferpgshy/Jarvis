"""Resumo do dia: "o que eu fiz hoje?", "quanto tempo eu joguei?", "o que eu mais ouvi hoje?".
A cada 15 s anota qual programa está na frente (parado há mais de 5 min não conta) e, a cada 30 s, a música tocando.
Fica em dados/diario/AAAA-MM-DD.json, só no seu PC, e apaga sozinho depois de 30 dias."""
import ctypes, datetime, json, pathlib, re, threading, time
from ctypes import wintypes

PASTA = [None]; _T = threading.RLock(); DIA = {}  # {"data", "apps": {exe: seg}, "jogos": {exe: seg}, "musicas": {"titulo — artista": seg}, "pedidos": n}
u32 = ctypes.windll.user32
NOMES = {"chrome": "Chrome", "brave": "Brave", "msedge": "Edge", "firefox": "Firefox", "discord": "Discord", "spotify": "Spotify", "code": "VS Code", "explorer": "Explorador de Arquivos",
         "whatsapp.root": "WhatsApp", "whatsapp": "WhatsApp", "steamwebhelper": "Steam", "steam": "Steam", "valorant-win64-shipping": "Valorant", "riotclientux": "Riot Client",
         "riot client": "Riot Client", "medal": "Medal", "obs64": "OBS", "windowsterminal": "Terminal", "claude": "Claude", "winword": "Word", "excel": "Excel", "powerpnt": "PowerPoint",
         "league of legends": "League of Legends", "cs2": "CS2", "r5apex": "Apex", "fortniteclient-win64-shipping": "Fortnite", "notepad": "Bloco de Notas", "jarvis-launcher": "Jarvis"}
IGNORA = {"lockapp", "searchhost", "shellexperiencehost", "startmenuexperiencehost", "applicationframehost", "textinputhost", ""}

def nome_app(exe):
    b = re.sub(r"(?i)\.exe$", "", exe or "").lower(); return NOMES.get(b, b[:1].upper() + b[1:] if b else "")

def _arquivo(data): return PASTA[0] / f"{data}.json" if PASTA[0] else None
def _novo(data): return {"data": data, "apps": {}, "jogos": {}, "musicas": {}, "pedidos": 0}
def carregar(data):
    a = _arquivo(data)
    if a and a.exists():
        try: return {**_novo(data), **json.loads(a.read_text("utf-8"))}
        except (OSError, ValueError): pass
    return _novo(data)
def salvar():
    a = _arquivo(DIA.get("data", ""))
    if not a: return
    with _T: txt = json.dumps(DIA, ensure_ascii=False)
    try: tmp = a.with_suffix(".tmp"); tmp.write_text(txt, "utf-8"); tmp.replace(a)
    except OSError as e: print("[diario] não salvei:", repr(e))

def _hoje(): return datetime.date.today().isoformat()
def _virou_dia():
    d = _hoje()
    if DIA.get("data") != d:
        if DIA: salvar()
        DIA.clear(); DIA.update(carregar(d))

def registrar(exe, jogo, segundos, musica=None, seg_musica=0):
    with _T:
        _virou_dia(); b = re.sub(r"(?i)\.exe$", "", exe or "").lower()
        if b and b not in IGNORA:
            DIA["apps"][b] = DIA["apps"].get(b, 0) + segundos
            if jogo: DIA["jogos"][b] = DIA["jogos"].get(b, 0) + segundos
        if musica: DIA["musicas"][musica] = DIA["musicas"].get(musica, 0) + seg_musica
def pedido():
    with _T: _virou_dia(); DIA["pedidos"] = DIA.get("pedidos", 0) + 1

def _ocioso():
    class LII(ctypes.Structure): _fields_ = [("cb", wintypes.UINT), ("t", wintypes.DWORD)]
    l = LII(ctypes.sizeof(LII), 0); u32.GetLastInputInfo(ctypes.byref(l)); return (ctypes.windll.kernel32.GetTickCount() - l.t) / 1000

def iniciar(pasta, em_jogo, musica_info, passo=15):
    PASTA[0] = pathlib.Path(pasta); PASTA[0].mkdir(parents=True, exist_ok=True)
    with _T: DIA.clear(); DIA.update(carregar(_hoje()))
    for a in PASTA[0].glob("*.json"):  # 30 dias de histórico
        try:
            if (datetime.date.today() - datetime.date.fromisoformat(a.stem)).days > 30: a.unlink()
        except (ValueError, OSError): pass
    import atexit, psutil; atexit.register(salvar)
    def laco():
        n = 0
        while True:
            time.sleep(passo); n += 1
            try:
                jogo = em_jogo(); exe = ""
                if jogo or _ocioso() < 300:  # parado há 5 min (e sem jogo/vídeo em tela cheia): não conta
                    pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), ctypes.byref(pid))
                    try: exe = psutil.Process(pid.value).name()
                    except psutil.Error: exe = ""
                mus = None
                if n % 2 == 0 and musica_info:
                    try:
                        m = musica_info()
                        if m and m.get("tocando") and m.get("titulo") and not m.get("sem_nome"): mus = f"{m['titulo']} — {m.get('artista') or ''}".strip(" —")
                    except Exception: pass
                registrar(exe, jogo, passo, mus, passo * 2)
                if n % 20 == 0: salvar()  # a cada 5 min
            except Exception as e: print("[diario]", repr(e))
    threading.Thread(target=laco, daemon=True, name="diario").start()

def _t(s):
    s = int(s); h, m = divmod(s // 60, 60)
    if h and m: return f"{'uma hora' if h == 1 else 'duas horas' if h == 2 else f'{h} horas'} e {m} minuto{'s' if m > 1 else ''}"
    if h: return "uma hora" if h == 1 else "duas horas" if h == 2 else f"{h} horas"
    return f"{m} minuto{'s' if m != 1 else ''}" if m else "menos de um minuto"

def resumo(dia="hoje", foco="tudo"):
    data = (datetime.date.today() - datetime.timedelta(days=1 if dia == "ontem" else 0)).isoformat()
    with _T:
        if dia == "hoje": _virou_dia(); d = json.loads(json.dumps(DIA))
        else: d = carregar(data)
    quando = "Hoje" if dia == "hoje" else "Ontem"
    total = sum(d["apps"].values()); jogo = sum(d["jogos"].values())
    if total < 60: return f"{quando} eu ainda não tenho quase nada anotado." if dia == "hoje" else "De ontem eu não tenho registro."
    if foco == "jogo":
        if not jogo: return f"{quando} você não jogou nada."
        j = sorted(d["jogos"].items(), key=lambda x: -x[1])
        return f"{quando} você jogou {_t(jogo)}" + (f", a maior parte {nome_app(j[0][0])}" if len(j) > 1 else f" de {nome_app(j[0][0])}") + "."
    if foco == "musica":
        if not d["musicas"]: return f"{quando} eu não vi música tocando."
        m = sorted(d["musicas"].items(), key=lambda x: -x[1])[:3]
        return f"A que mais tocou {quando.lower()}: {m[0][0].replace(' — ', ', de ')}." + (f" Depois: {'; '.join(x[0].replace(' — ', ', de ') for x in m[1:])}." if len(m) > 1 else "")
    if foco == "pc": return f"{quando} você ficou {_t(total)} usando o PC."
    apps = sorted(d["apps"].items(), key=lambda x: -x[1])[:3]
    f = [f"{quando} você usou o PC por {_t(total)}.", "Mais usados: " + "; ".join(f"{nome_app(a)}, {_t(s)}" for a, s in apps) + "."]
    if jogo: f.append(f"Jogou {_t(jogo)}.")
    if d["musicas"]: f.append(f"A música que mais tocou foi {max(d['musicas'].items(), key=lambda x: x[1])[0].replace(' — ', ', de ')}.")
    if d.get("pedidos"): f.append(f"E você falou comigo {d['pedidos']} vez{'es' if d['pedidos'] > 1 else ''}.")
    return " ".join(f)

def comando(cmd, **k): return resumo(**k)

def regra(t):
    dia = "ontem" if re.search(r"\bontem\b", t) else "hoje"
    if not re.search(r"\b(?:hoje|ontem|do dia|no dia|o dia|meu dia)\b", t): return None
    if re.search(r"\bquanto tempo\b.*\b(?:joguei|jogando|jogo|de jogo)\b|\b(?:joguei|jogando) quanto\b", t): return ("diario", {"cmd": "resumo", "dia": dia, "foco": "jogo"})
    if re.search(r"\b(?:o que|qual|que musica|quais musicas)\b.*\b(?:mais )?(?:ouvi|escutei|tocou)\b", t): return ("diario", {"cmd": "resumo", "dia": dia, "foco": "musica"})
    if re.search(r"\bquanto tempo\b.*\b(?:no pc|no computador|usando o pc|na frente do pc)\b", t): return ("diario", {"cmd": "resumo", "dia": dia, "foco": "pc"})
    if re.search(r"\bo que (?:eu )?fiz\b|\bresumo do dia\b|\bresumo de (?:hoje|ontem)\b|\bcomo foi (?:o )?(?:meu )?(?:dia|hoje|ontem)\b|\bme (?:da|de|faz|faca) (?:um )?resumo\b", t):
        return ("diario", {"cmd": "resumo", "dia": dia, "foco": "tudo"})
    return None
