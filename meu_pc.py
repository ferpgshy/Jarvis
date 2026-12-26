"""O PC que responde o chat do site: o que ele tem, onde a IA está rodando agora e como está a internet dele. Só vai pro navegador da própria pessoa, cifrado."""
import http.client, os, socket, threading, time, urllib.parse
import cerebro, chat, placa, ponte

VALE = 30 * 60; _NET = {"quando": 0.0, "desce": None, "sobe": None, "ida": None, "erro": ""}; _T = threading.Lock(); _FIXO = {}


def _registro(raiz, nome):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, raiz) as k: return " ".join(str(winreg.QueryValueEx(k, nome)[0]).split())
    except OSError: return ""
def _placa():
    """O nome da placa de vídeo. Com duas (a do processador e a de verdade), a que a IA usa."""
    import ctypes
    if placa.estado():
        n = ctypes.create_string_buffer(96)
        if not placa._NV[0].nvmlDeviceGetName(placa._NV[1], n, 96): return n.value.decode("utf-8", "replace")
    raiz = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"; return next((x for i in range(4) if (x := _registro(rf"{raiz}\{i:04}", "DriverDesc")) and "Basic" not in x), "")
def _peca():
    """O que não muda enquanto o Jarvis está aberto."""
    if not _FIXO:
        import ctypes, psutil
        k = ctypes.c_ulonglong(); inteira = ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(k)); m = k.value / 2 ** 20 if inteira else psutil.virtual_memory().total / 2 ** 30; so = _registro(r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "CurrentBuild")
        _FIXO.update(processador=_registro(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"), nucleos=psutil.cpu_count(False) or psutil.cpu_count(), fios=psutil.cpu_count(), ram=round(m), placa=_placa(), vram=round(placa.tamanho() * 1e9 / 2 ** 30), windows="Windows 11" if so.isdigit() and int(so) >= 22000 else "Windows 10")
    return _FIXO

def _cabo():
    """Por onde a internet sai: cabo ou Wi-Fi."""
    import psutil
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s: s.connect(("192.0.2.1", 9)); eu = s.getsockname()[0]  # não manda nada: só pergunta ao Windows qual placa de rede ele usaria
        nome = next(n for n, xs in psutil.net_if_addrs().items() if any(x.address == eu for x in xs))
    except (OSError, StopIteration): return ""
    return "Wi-Fi" if any(x in nome.lower() for x in ("wi-fi", "wifi", "wireless", "sem fio")) else "cabo" if "ethernet" in nome.lower() else ""

def mede(segredo, forca=False):
    """A internet deste PC, medida com o próprio site: descer 2 MB e subir 1 MB. No máximo uma vez a cada meia hora, ou no clique."""
    with _T:
        if time.time() - _NET["quando"] < (60 if forca else VALE): return _NET
        try:
            u = urllib.parse.urlsplit(ponte.SITE); C = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection; con = C(u.hostname, u.port, timeout=20); cab = {"User-Agent": "Jarvis", "Authorization": "Bearer " + segredo, "Content-Type": "application/octet-stream"}
            def vai(corpo=b"", n=0):
                t = time.perf_counter(); con.request("POST", f"/api/ponte/mede?n={n}", corpo, cab); r = con.getresponse(); b = r.read(); return time.perf_counter() - t, r.status, len(b)
            vai(); ida = min(vai()[0] for _ in range(3)); d, s1, n1 = vai(n=2_000_000); s, s2, _ = vai(os.urandom(1_000_000)); con.close()
            if s1 != 200 or s2 != 200: raise OSError(f"{s1} {s2}")
            _NET.update(quando=time.time(), ida=round(ida * 1000), desce=round(n1 * 8 / 1e6 / max(0.001, d - ida), 1), sobe=round(8 / max(0.001, s - ida), 1), erro="")
        except (OSError, http.client.HTTPException) as e: _NET.update(quando=time.time() - VALE + 60, erro="Não consegui medir agora."); print("[ponte] internet:", type(e).__name__)
        return _NET

def mostra(p, forca=False):
    """Tudo que a pessoa precisa saber de longe. p: a ponte"""
    import psutil, versao
    m = psutil.virtual_memory(); g = placa.estado(); f = cerebro.ficha(chat.CFG); ia = chat.CFG.get("cerebro") == "local"; onde = chat.onde() if ia else ""; b = psutil.sensors_battery()
    return {"nome": p.pc.get("nome", ""), "versao": versao.VERSAO, "pecas": _peca(), "agora": {"cpu": round(psutil.cpu_percent(0.15)), "ram": round((m.total - m.available) / 2 ** 30, 1), "placa": round(g[0]) if g else None, "vram": round(max(0, _peca()["vram"] - g[1] * 1e9 / 2 ** 30), 1) if g else None},
            "ia": {"ligada": ia, "nome": f["nome"] if ia else "", "onde": onde, "jogo": bool(chat.GANCHO["jogo"]()), "porque": placa.PORQUE[0] if onde == "cpu" else ""}, "bateria": {"tem": bool(b), "pct": round(b.percent) if b else None, "tomada": bool(b.power_plugged) if b else True},
            "internet": {"por": _cabo(), **{k: _NET[k] for k in ("desce", "sobe", "ida", "erro")}, "quando": _NET["quando"] if _NET["ida"] else 0, **({k: v for k, v in mede(p._segredo(), forca).items()} if forca or time.time() - _NET["quando"] > VALE else {})}}
