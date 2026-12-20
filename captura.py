"""O programa de clipe favorito (Medal, NVIDIA, AMD, Xbox ou Steam): teclas, pasta, o clipe que acabou de nascer e os atalhos dos outros.
As falas são fixas (clipe.py); aqui se decide que tecla apertar e o que a ilha mostra. "Clipe salvo" só aparece com o arquivo na pasta.
Só LÊ o que é dos outros programas, menos em desliga()/devolve(), que o launcher chama quando a pessoa manda, e que guardam como estava."""
import ctypes, json, os, pathlib, re, struct, sys, threading, time

APPS = {
    "medal": {"nome": "Medal", "art": "o", "menu": ("medal",), "exes": ("medal.exe",), "teclas": {"clipar": "alt+f8", "gravar": "alt+f7", "marcar": "f8"}, "abre": "medal://settings/capture-hotkeys", "caminho": "Configurações, Capturar Teclas de Atalho"},
    "nvidia": {"nome": "NVIDIA App", "art": "o", "menu": ("nvidia app", "geforce experience"), "exes": ("nvidia overlay.exe", "nvidia share.exe"), "teclas": {"clipar": "alt+f10", "gravar": "alt+f9"}, "abre": "nvidiaapp:", "caminho": "Alt+Z, Configurações, Atalhos do teclado"},
    "amd": {"nome": "AMD Software", "art": "o", "menu": ("amd software", "radeon software"), "exes": ("amdrsserv.exe",), "teclas": {"clipar": "ctrl+shift+s", "gravar": ""}, "abre": "radeon:", "caminho": "Configurações, Teclas de atalho"},
    "xbox": {"nome": "Xbox Game Bar", "art": "o", "menu": (), "exes": (), "teclas": {"clipar": "win+alt+g", "gravar": "win+alt+r"}, "abre": "ms-gamebar:", "caminho": "Win+G, Configurações, Atalhos"},
    "steam": {"nome": "Steam", "art": "a", "menu": ("steam",), "exes": ("steam.exe",), "teclas": {"gravar": "ctrl+f11", "marcar": "ctrl+f12"}, "abre": "steam://open/settings", "caminho": "Configurações, Gravação de jogo"}}
ACOES = ("clipar", "marcar", "gravar")
FALA_TECLA = {"clipar": "clipar", "gravar": "gravar", "marcar": "marcar"}
FRASE = {"clipar": "clipa|clipe|salva o clipe|clipa isso", "gravar": "grava|começa a gravar|para de gravar", "marcar": "marca|marcador"}

# ---------- favorito e teclas ----------
def instalados(menu):
    """Quais apps existem neste PC, pela lista do Menu Iniciar (nomes em minúsculas). O Xbox Game Bar vem no Windows."""
    return [a for a, d in APPS.items() if not d["menu"] or any(n.startswith(m) for m in d["menu"] for n in menu)]
def favorito(cfg): f = str(cfg.get("clipe_app") or "").lower(); return f if f in APPS else ""
def teclas(cfg, app=None):
    """{ação: tecla} que o Jarvis aperta nesse app: as de fábrica com as que a pessoa mudou por cima."""
    app = app or favorito(cfg)
    if not app: return {}
    minhas = (cfg.get("clipe_teclas") or {}).get(app) or {}
    return {a: str(minhas.get(a, t) or "").lower() for a, t in APPS[app]["teclas"].items()}
def como_atalhos(cfg):
    """Os atalhos de voz que a pessoa cadastrou e, depois, os do app de clipe (falas fixas)."""
    meus = [a for a in (cfg.get("atalhos_voz") or []) if a.get("frase") and a.get("teclas")]
    return meus + [{"frase": FRASE[a], "teclas": t, "clipe": a} for a, t in teclas(cfg).items() if t]
def falta_tecla(cfg, acao):
    """O que falar quando o pedido é de clipe mas o favorito não tem (ou não cadastrou) essa tecla."""
    f = favorito(cfg)
    if not f or not acao: return ""
    a = "gravar" if acao == "parar" else acao; d = APPS[f]; art = d["art"].upper()
    if a not in d["teclas"]: return f"{art} {d['nome']} não tem tecla de {a}. " + ("Marca o momento e corta o clipe depois." if f == "steam" and a == "clipar" else "Dá pra trocar o programa no launcher, em Clipes.")
    return "" if teclas(cfg).get(a) else f"Falta a tecla de {a} d{d['art']} {d['nome']}. Cadastra no launcher, em Clipes."
def migra(cfg, menu):
    """Primeira vez: acha o favorito (o que já estava cadastrado, senão o primeiro instalado) e passa pra ele as teclas que a pessoa já usava.
    Devolve o que salvar na config, ou {}."""
    import clipe
    if favorito(cfg): return {}
    velho = str(cfg.get("atalhos_preset") or "").lower(); tem = instalados(menu); lista = cfg.get("atalhos_voz") or []
    app = next((a for a, d in APPS.items() if velho and (velho.startswith(a) or velho in d["nome"].lower())), None) or tem[0]
    minhas, outras = {}, []
    for a in lista:
        c = clipe.classe_do_atalho(str(a.get("frase") or "").lower())
        if c in APPS[app]["teclas"] and c not in minhas and a.get("teclas"): minhas[c] = str(a["teclas"]).lower()
        elif not (c in ACOES and c in minhas): outras.append(a)
    if not minhas and app == "medal": minhas = teclas_do_medal()
    return {"clipe_app": app, "clipe_teclas": {app: minhas} if minhas else {}, "atalhos_voz": outras}

# ---------- o que cada app guarda (só leitura) ----------
def _reg(caminho, nome, padrao=None):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, caminho) as k: return winreg.QueryValueEx(k, nome)[0]
    except OSError: return padrao
def _jsonb(b, i=0):
    """Lê o JSON binário do SQLite (o Medal guarda as opções assim)."""
    t, n = b[i] & 15, b[i] >> 4; i += 1
    if n > 11: q = {12: 1, 13: 2, 14: 4, 15: 8}[n]; n = int.from_bytes(b[i:i + q], "big"); i += q
    d, f = b[i:i + n], i + n
    if t in (11, 12):
        l = []
        while i < f: x, i = _jsonb(b, i); l.append(x)
        return (l if t == 11 else dict(zip(l[::2], l[1::2]))), f
    txt = d.decode("utf-8", "replace")
    return {0: lambda: None, 1: lambda: True, 2: lambda: False, 3: lambda: int(txt), 4: lambda: int(txt, 0), 5: lambda: float(txt), 6: lambda: float(txt), 8: lambda: json.loads(f'"{txt}"'), 9: lambda: json.loads(f'"{txt}"')}.get(t, lambda: txt)(), f
_MEDAL = {"quando": 0.0, "dado": {}}
def medal(pasta=None):
    """{"Hotkeys": [...], "ClipFolder": "..."} do banco do Medal, aberto só pra leitura. {} se não der. Guardado por 20 s."""
    if pasta is None and time.time() - _MEDAL["quando"] < 20: return _MEDAL["dado"]
    import sqlite3
    out = {}
    try:
        bancos = [p for p in pathlib.Path(pasta or os.path.expandvars(r"%APPDATA%\Medal")).glob("medal-*.db") if "guest" not in p.name]
        if bancos:
            c = sqlite3.connect("file:" + max(bancos, key=lambda p: p.stat().st_mtime).as_posix().replace("#", "%23").replace("?", "%3f") + "?mode=ro", uri=True, timeout=1)
            try:
                for k, v in c.execute("select key, value from key_values where key in ('Hotkeys', 'ClipFolder')"):
                    try: out[k] = _jsonb(bytes(v))[0] if isinstance(v, (bytes, memoryview)) else json.loads(v)
                    except Exception: pass
            finally: c.close()
    except Exception as e: print("[clipe] não li o Medal:", repr(e))
    if pasta is None: _MEDAL.update(quando=time.time(), dado=out)
    return out
def capturando(app, log=None):
    """O app está pegando um jogo agora? O Medal anota isso no log dele. None = não sei (outro app, log sem a resposta)."""
    if app != "medal": return None
    try:
        with open(log or os.path.expandvars(r"%APPDATA%\Medal\.logs\recorder-management.log"), "rb") as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - 65536)); e = re.findall(rb"recorder state: \w+ -> (\w+)", f.read())
        return {b"capturing": True, b"active": True, b"ready": False, b"inactive": False, b"running": False, b"updating": False}.get(e[-1]) if e else None
    except OSError: return None
def _combo(txt):
    """"ALT + F8" -> "alt+f8"."""
    return "+".join({"control": "ctrl", "lctrl": "ctrl", "lalt": "alt", "lshift": "shift", "meta": "win"}.get(p, p) for p in re.split(r"\s*\+\s*", str(txt or "").strip().lower()) if p)
def _do_medal():
    r = {}
    for h in medal().get("Hotkeys") or []:
        if not isinstance(h, dict) or h.get("device") not in (None, "keyboard"): continue
        a, *op = str(h.get("action") or "").split(";"); q = {"clip": "clipar", "segment_toggle": "gravar", "bookmark": "marcar"}.get(a)
        if q and h.get("inputs"): r.setdefault(q, (_combo(h["inputs"]), next((int(x[7:]) for x in op if re.fullmatch(r"length=\d+", x)), None)))
    return r
def teclas_do_medal(): return {a: c for a, (c, _) in _do_medal().items()}
def segundos_do_clipe(app, tecla=""):
    """Quantos segundos o app salva quando você clipa. None se ele não conta."""
    if app == "medal": return (_do_medal().get("clipar") or (None, None))[1]
    if app == "nvidia":
        v = _reg(r"Software\NVIDIA Corporation\Global\ShadowPlay\NVSPCAPS", "DVRBufferLen"); return struct.unpack("<I", v)[0] if isinstance(v, bytes) and len(v) == 4 else None
    return None
def falado(seg):
    """180 -> "3 min"; 90 -> "1 min 30 s"; 30 -> "30 s"."""
    seg = int(round(seg or 0)); m, s = divmod(seg, 60); return f"{m} min {s} s" if m and s else f"{m} min" if m else f"{s} s"
def relogio(seg): seg = int(seg); h, r = divmod(seg, 3600); return f"{h}:{r // 60:02d}:{r % 60:02d}" if h else f"{r // 60}:{r % 60:02d}"

def pastas(app):
    """Onde o app salva os vídeos."""
    videos = pathlib.Path(os.path.expandvars(_reg(r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders", "My Video", "") or r"%USERPROFILE%\Videos"))
    if app == "medal": f = medal().get("ClipFolder"); return [pathlib.Path(f) / "Clips", pathlib.Path(f)] if f else [videos / "Medal" / "Clips", pathlib.Path("C:/Medal/Clips")]
    if app == "nvidia":
        v = _reg(r"Software\NVIDIA Corporation\Global\ShadowPlay\NVSPCAPS", "DefaultPathW"); p = v.decode("utf-16-le", "ignore").strip("\0 ") if isinstance(v, bytes) else ""; return [pathlib.Path(p) if p else videos]
    if app == "amd": return [videos / "Radeon ReLive"]
    if app == "xbox": return [videos / "Captures"]
    return []
VIDEO = (".mp4", ".mkv", ".mov")
def novo_video(raizes, desde):
    """O vídeo mais novo criado depois de `desde`, na pasta ou numa pasta de jogo dentro dela. None se não tem."""
    achou = None
    for r in raizes:
        try: lugares = [str(r)] + [d.path for d in os.scandir(r) if d.is_dir() and d.stat().st_mtime >= desde - 2]
        except OSError: continue
        for l in lugares:
            try:
                for f in os.scandir(l):
                    if f.name.lower().endswith(VIDEO):
                        st = f.stat()
                        if st.st_ctime >= desde and st.st_size > 0 and (achou is None or st.st_ctime > achou[0]): achou = (st.st_ctime, pathlib.Path(f.path))
            except OSError: continue
    return achou[1] if achou else None
def duracao(arq):
    """Segundos do mp4 (campo mvhd). None se ainda não dá pra ler."""
    try:
        with open(arq, "rb") as f:
            def caixas(fim):
                while f.tell() < fim - 8:
                    p = f.tell(); n, t = struct.unpack(">I4s", f.read(8)); cab = 8
                    if n == 1: n = struct.unpack(">Q", f.read(8))[0]; cab = 16
                    if n == 0: n = fim - p
                    if n < cab: return
                    yield t, p + cab, p + n
                    f.seek(p + n)
            f.seek(0, 2); tam = f.tell(); f.seek(0)
            for t, a, b in caixas(tam):
                if t != b"moov": continue
                f.seek(a)
                for t2, a2, b2 in caixas(b):
                    if t2 == b"mvhd":
                        f.seek(a2); v = f.read(32); esc, dur = struct.unpack(">IQ", v[20:32]) if v[0] == 1 else struct.unpack(">II", v[12:20]); return dur / esc if esc else None
    except (OSError, struct.error): pass
    return None
def jogo_do_video(arq, app):
    n = pathlib.Path(arq).parent.name; return "" if n.lower() in ("clips", "captures", "radeon relive", "medal", "videos", "vídeos", "") else n

_ABERTO = {}
def aberto(app):
    """O app de captura está rodando? None: não dá pra saber (Xbox). Guardado por 4 s."""
    exes = APPS[app]["exes"]
    if not exes: return None
    if time.time() - _ABERTO.get(app, (0, None))[0] > 4:
        import psutil
        _ABERTO[app] = (time.time(), any((p.info["name"] or "").lower() in exes for p in psutil.process_iter(["name"])))
    return _ABERTO[app][1]

# ---------- a foto do momento (pra ilha mostrar o clipe com a cara do jogo) ----------
def foto(w=256, h=144):
    """A tela do monitor do jogo, pequena. Uma vez por pedido, só na memória. None se não der (tela preta de jogo exclusivo)."""
    import numpy as np, spike
    u, g, W = spike.u32, spike.g32, ctypes.wintypes
    class MI(ctypes.Structure): _fields_ = [("cb", W.DWORD), ("m", W.RECT), ("w", W.RECT), ("f", W.DWORD)]
    try:
        u2 = ctypes.WinDLL("user32"); u2.MonitorFromWindow.restype = W.HMONITOR; u2.MonitorFromWindow.argtypes = [W.HWND, W.DWORD]; u2.GetMonitorInfoW.argtypes = [W.HMONITOR, ctypes.c_void_p]; u2.GetForegroundWindow.restype = W.HWND
        mi = MI(); mi.cb = ctypes.sizeof(MI); u2.GetMonitorInfoW(u2.MonitorFromWindow(u2.GetForegroundWindow(), 2), ctypes.byref(mi)); m = mi.m; L, A = m.right - m.left, m.bottom - m.top
        if L <= 0 or A <= 0: return None
        g2 = ctypes.WinDLL("gdi32"); g2.StretchBlt.argtypes = [W.HDC] + [ctypes.c_int] * 4 + [W.HDC] + [ctypes.c_int] * 4 + [W.DWORD]; g2.SetStretchBltMode.argtypes = [W.HDC, ctypes.c_int]
        tela = u.GetDC(None); dc = g.CreateCompatibleDC(tela); bmp = g.CreateCompatibleBitmap(tela, w, h); velho = g.SelectObject(dc, bmp)
        try:
            g2.SetStretchBltMode(dc, 4)  # média dos pontos (HALFTONE): pequena e lisa
            if not g2.StretchBlt(dc, 0, 0, w, h, tela, m.left, m.top, L, A, 0x00CC0020): return None
            bi = spike._BIH(ctypes.sizeof(spike._BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); buf = (ctypes.c_ubyte * (w * h * 4))(); g.GetDIBits(dc, bmp, 0, h, buf, ctypes.byref(bi), 0)
            a = np.frombuffer(buf, np.uint8).reshape(h, w, 4)[..., 2::-1].astype(np.float32) / 255
        finally: g.SelectObject(dc, velho); g.DeleteObject(bmp); g.DeleteDC(dc); u.ReleaseDC(None, tela)
        return a if a.max() > 0.06 else None
    except Exception as e: print("[clipe] sem foto da tela:", repr(e)); return None

# ---------- vigia: a tecla (por voz ou no teclado) e o vídeo que nasce ----------
class Vigia:
    """Mostra na ilha o que o app de clipe está fazendo. A tecla do teclado é só observada: nada é apertado nem bloqueado aqui."""
    LIMITE = 45  # s esperando o arquivo: gravação longa demora pra ser montada
    LIMITE_CLIPE = {"medal": 5}  # o Medal grava o clipe em 0,1 a 0,2 s; nos outros, até 20 s
    NA_HORA = 0.6  # s: até aqui o Medal já salvou, e a ilha vai direto pro "Clipe salvo"
    def __init__(s, cfg, ilha, vks, jogo=lambda: "", logo=lambda a: None, tira_foto=foto, dorme=time.sleep):
        s.cfg, s.ilha, s.vks, s.jogo, s.logo, s.tira_foto, s.dorme = cfg, ilha, vks, jogo, logo, tira_foto, dorme
        s.gravando = None; s.ignora = 0.0; s.vez = 0; s.trava = threading.Lock(); s.baixas = {}; s._vk = {}
    def comeca(s): threading.Thread(target=s._teclado, daemon=True, name="clipe-teclas").start(); return s

    def _mostra(s, fase, tt, ss="", some=None, **k):
        app = favorito(s.cfg); s.ilha.cartao("clipe", app=app, fase=fase, tt=tt, ss=ss, logo=s.logo(app), **k)
        if some: s.ilha.fecha_clipe(some)
    def contagem(s):
        """O pontinho com o tempo enquanto grava (a ilha pergunta a cada quadro)."""
        return {"texto": relogio(time.time() - s.gravando), "gravando": favorito(s.cfg)} if s.gravando else None

    def fez(s, acao, da_voz=False):
        """A tecla dessa ação foi apertada agora. da_voz: foi o Jarvis (a mesma tecla, vista no teclado logo em seguida, não conta de novo)."""
        app = favorito(s.cfg)
        if not app or acao not in ("clipar", "marcar", "gravar", "parar"): return
        agora = time.time()
        if da_voz: s.ignora = agora + 1.2
        elif agora < s.ignora: return
        if acao == "gravar" and s.gravando and not da_voz: acao = "parar"  # no teclado, a mesma tecla começa e para
        with s.trava: s.vez += 1; vez = s.vez
        threading.Thread(target=s._roda, args=(acao, app, agora, vez), daemon=True, name="clipe-" + acao).start()

    def _roda(s, acao, app, t0, vez):
        try:
            d = APPS[app]; O = d["art"].upper()
            if aberto(app) is False:
                s.gravando = None; return s._mostra("erro", f"{O} {d['nome']} está fechad{d['art']}", {"clipar": "não clipou", "marcar": "não marcou"}.get(acao, "não gravou"), 3.5)
            if acao == "marcar" and app == "medal" and not s.gravando: return s._mostra("marc", "Mandei marcar", "o Medal só marca durante a gravação", 3.4, foto=s.tira_foto())  # o marcador dele é da gravação longa
            if acao == "marcar": return s._mostra("marc", "Momento marcado", "na linha do tempo" if app == "steam" else "às " + time.strftime("%H:%M"), 2.6, foto=s.tira_foto())
            if acao == "gravar" and capturando(app) is False: s.gravando = None; return s._mostra("erro", "O Medal não gravou", "ele só grava com um jogo aberto", 4)
            if acao == "gravar": s.gravando = t0; return s._mostra("grav", "Gravando", s.jogo(), 2.8, desde=t0, foto=s.tira_foto())
            durou = t0 - s.gravando if acao == "parar" and s.gravando else None; s.gravando = None if acao == "parar" else s.gravando; f = s.tira_foto()
            if acao == "parar" and not pastas(app): return s._mostra("ok", "Gravação encerrada", " · ".join(x for x in (s.jogo(), relogio(durou) if durou else "") if x), 3.2, foto=f)
            seg = segundos_do_clipe(app) if acao == "clipar" else None; arq = None
            if app == "medal" and acao == "clipar":
                arq = s._espera(pastas(app), t0, vez, s.NA_HORA)
                if vez != s.vez: return
                if not arq and capturando(app) is False: return s._mostra("erro", "O Medal não clipou", "ele só grava com um jogo aberto", 4)
            if not arq:
                s._mostra("volta", ("Voltando " + falado(seg) if seg else "Salvando o momento") if acao == "clipar" else "Salvando a gravação", "segurando o momento" if acao == "clipar" else relogio(durou) if durou else "", foto=f, acao=acao)
                if app != "medal": s.dorme(max(0.0, 1.15 - (time.time() - t0)))  # nos que demoram, o movimento aparece inteiro
                arq = s._espera(pastas(app), t0, vez, s.LIMITE if acao == "parar" else min(s.LIMITE, s.LIMITE_CLIPE.get(app, 20)))
            if vez != s.vez: return  # veio outro pedido no meio: ele que manda na ilha
            if not arq: return s._mostra("erro", "Não vi o clipe na pasta" if acao == "clipar" else "Não vi a gravação na pasta", f"confere se {d['art']} {d['nome']} está gravando", 5)
            dur = next((x for x in (duracao(arq) for i in range(40) if not s.dorme(0.05 if i else 0)) if x), None) or durou
            s._mostra("ok", "Clipe salvo" if acao == "clipar" else "Gravação salva", " · ".join(x for x in (jogo_do_video(arq, app) or s.jogo(), falado(dur) if dur else "") if x), 3.4, foto=f)
            print(f"[clipe] {d['nome']}: {acao} -> vídeo novo em {time.time() - t0:.1f} s")
        except Exception as e: print("[clipe]", repr(e))
    def _espera(s, raizes, t0, vez, limite):
        fim = time.time() + limite
        while time.time() < fim and vez == s.vez:
            a = novo_video(raizes, t0 - 0.5)
            if a: return a
            s.dorme(0.04 if time.time() - t0 < 3 else 0.25)
        return None

    def _teclado(s):
        """Só olha se a combinação do favorito foi apertada (20x por segundo, alguns microssegundos)."""
        u = ctypes.windll.user32
        while True:
            try:
                app = favorito(s.cfg); t = teclas(s.cfg) if app else {}
                if not t or aberto(app) is False: s.dorme(2); continue
                for acao, combo in t.items():
                    if combo and combo not in s._vk: s._vk[combo] = s.vks(combo)
                s.passo(t, lambda vk: bool(u.GetAsyncKeyState(vk) & 0x8000))
            except Exception as e: print("[clipe] teclado:", repr(e)); s.dorme(5)
            s.dorme(0.05)
    MODS = {16, 17, 18, 91}
    def passo(s, t, baixa):
        """Vale o instante em que a tecla principal DESCE, com os modificadores certos: soltar o Alt antes do F8 não vira "F8 sozinho"."""
        desceu = {}
        for vk in {v[-1] for c in t.values() if (v := s._vk.get(c))}: agora = baixa(vk); desceu[vk] = agora and not s.baixas.get(vk, False); s.baixas[vk] = agora
        for acao, combo in t.items():
            vk = s._vk.get(combo) if combo else None
            if vk and desceu[vk[-1]] and all(baixa(v) for v in vk[:-1]) and not any(baixa(m) for m in s.MODS - set(vk)): s.fez(acao)

# ---------- atalhos dos outros (o launcher manda; guarda como estava pra devolver) ----------
def _le(raiz, cam, nome):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, cam) as k: v, t = winreg.QueryValueEx(k, nome); return [v.hex() if isinstance(v, bytes) else v, t]
    except OSError: return None
def _poe(cam, nome, v):
    """v = [valor, tipo] ou None (apaga: volta pro de fábrica do programa)."""
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, cam, 0, winreg.KEY_SET_VALUE) as k:
        if v is None:
            try: winreg.DeleteValue(k, nome)
            except FileNotFoundError: pass
        else: winreg.SetValueEx(k, nome, 0, v[1], bytes.fromhex(v[0]) if v[1] == 3 else v[0])
NV = r"Software\NVIDIA Corporation\Global\ShadowPlay\NVSPCAPS"
DESLIGA = {  # programa: [(chave, valor, [como fica desligado, tipo])]. 4 = DWORD, 3 = binário
    "xbox": [(r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", [0, 4]), (r"System\GameConfigStore", "GameDVR_Enabled", [0, 4])],
    "nvidia": [(NV, n + "Count", ["00000000", 3]) for n in ("DVRHKey", "ManualHKey", "IRToggleHKey")],
    "amd": [(r"Software\AMD\DVR", "HotkeysDisabled", [1, 4])]}
def desliga(fav, guardado, tem):
    """Desliga os atalhos dos outros instalados. Devolve o que estava antes (pra config), sem perder o que já estava guardado."""
    novo = dict(guardado or {})
    for app, itens in DESLIGA.items():
        if app == fav or app not in tem or app in novo: continue
        novo[app] = [_le(None, c, n) for c, n, _ in itens]
        for c, n, v in itens: _poe(c, n, v)
    return novo
def devolve(guardado, so=None):
    """Põe de volta como estava. so: só esse app (quando ele vira o favorito)."""
    fica = dict(guardado or {})
    for app in [so] if so else list(fica):
        for (c, n, _), v in zip(DESLIGA.get(app, ()), fica.pop(app, None) or ()): _poe(c, n, v)
    return fica

def _menu():
    """Nomes dos programas instalados, pela lista de desinstalar do Windows (rápido: o launcher está esperando)."""
    import winreg
    out = []
    for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for cam in (r"Software\Microsoft\Windows\CurrentVersion\Uninstall", r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
            try:
                with winreg.OpenKey(raiz, cam) as k:
                    for i in range(winreg.QueryInfoKey(k)[0]):
                        try:
                            with winreg.OpenKey(k, winreg.EnumKey(k, i)) as p: out.append(str(winreg.QueryValueEx(p, "DisplayName")[0]).lower())
                        except OSError: pass
            except OSError: pass
    return out
IDS = {"medal": "com.squirrel.medal.medal", "nvidia": "com.nvidia.nvapp", "amd": "CNEventWindowClass", "xbox": "Microsoft.XboxGamingOverlay_8wekyb3d8bbwe!App", "steam": r"{7C5A40EF-A0FB-4BFC-874A-C0F2E0B9FA8E}\Steam\Steam.exe"}
def icones_pro_launcher(tem):
    """Guarda o ícone de verdade de cada app em dados/icones_clipe (uma vez)."""
    import caminhos, zlib
    d = caminhos.DADOS / "icones_clipe"
    for a in tem:
        arq = d / (a + ".png")
        if arq.exists(): continue
        try:
            import icones, numpy as np
            i = icones.do_app(IDS[a], 96)
            if i is None: continue
            cor = i.copy(); cor[..., :3] /= np.maximum(cor[..., 3:], 1e-3); p = (cor * 255).clip(0, 255).astype(np.uint8); h, w = p.shape[:2]; c = lambda t, x: struct.pack(">I", len(x)) + t + x + struct.pack(">I", zlib.crc32(t + x))
            d.mkdir(exist_ok=True); arq.write_bytes(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + c(b"IDAT", zlib.compress(b"".join(b"\0" + p[y].tobytes() for y in range(h)))) + c(b"IEND", b""))
        except Exception as e: print("ícone:", a, repr(e))
def pelo_launcher(args):
    """python captura.py estado | desliga | devolve | favorito <app> | abre <app>: uma linha "CLIPES {json}" pro launcher."""
    import caminhos
    sys.stdout.reconfigure(encoding="utf-8"); cfg = caminhos.config(); cmd = args[0] if args else "estado"; tem = instalados(_menu()); icones_pro_launcher(tem)
    if cmd == "favorito" and len(args) > 1 and args[1] in APPS:
        g = devolve(cfg.get("clipe_desligados"), args[1]) if args[1] in (cfg.get("clipe_desligados") or {}) else cfg.get("clipe_desligados") or {}
        if cfg.get("clipe_so_o_favorito"): g = desliga(args[1], g, tem)
        mud = {"clipe_app": args[1], "clipe_desligados": g}
        if args[1] == "medal" and not (cfg.get("clipe_teclas") or {}).get("medal") and teclas_do_medal(): mud["clipe_teclas"] = {**(cfg.get("clipe_teclas") or {}), "medal": teclas_do_medal()}
        caminhos.salvar_config(**mud)
    elif cmd == "desliga": caminhos.salvar_config(clipe_so_o_favorito=True, clipe_desligados=desliga(favorito(cfg), cfg.get("clipe_desligados"), tem))
    elif cmd == "devolve": caminhos.salvar_config(clipe_so_o_favorito=False, clipe_desligados=devolve(cfg.get("clipe_desligados")))
    elif cmd == "abre" and len(args) > 1: os.startfile(APPS[args[1]]["abre"])
    if cmd != "estado": cfg = caminhos.config()
    print("CLIPES " + json.dumps({"tem": tem, "abertos": [a for a in tem if aberto(a)], "favorito": favorito(cfg), "no_app": teclas_do_medal() if "medal" in tem else {}, "desligados": sorted(cfg.get("clipe_desligados") or {})}, ensure_ascii=False))

if __name__ == "__main__": pelo_launcher(sys.argv[1:])
