"""FPS, ping e temperatura. Só LÊ: o FPS vem do RivaTuner (RTSS) e as temperaturas do MSI Afterburner, pela memória
compartilhada que eles mesmos publicam (sem admin, sem tocar no jogo). Sem eles: a placa NVIDIA pelo nvidia-smi."""
import ctypes, re, struct, subprocess, threading, time
from ctypes import wintypes

k32 = ctypes.windll.kernel32; u32 = ctypes.windll.user32
k32.OpenFileMappingW.restype = wintypes.HANDLE; k32.OpenFileMappingW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
k32.MapViewOfFile.restype = ctypes.c_void_p; k32.MapViewOfFile.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]
k32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]; k32.CloseHandle.argtypes = [wintypes.HANDLE]
SEM_JANELA = subprocess.CREATE_NO_WINDOW
NAO_JOGO = {"medal.exe", "medalencoder.exe", "whatsapp.root.exe", "whatsapp.exe", "discord.exe", "riot client.exe", "steamwebhelper.exe", "pythonw.exe", "python.exe",
            "amdinstallmanager.exe", "brave.exe", "chrome.exe", "msedge.exe", "firefox.exe", "explorer.exe", "spotify.exe", "obs64.exe", "nvidia overlay.exe"}

def _le(nome, tamanho_cab):
    """Copia a memória compartilhada (só leitura). None se o programa não está aberto. Abre e fecha na hora: não segura nada."""
    h = k32.OpenFileMappingW(0x0004, False, nome)  # FILE_MAP_READ; não cria se não existir
    if not h: return None
    try:
        p = k32.MapViewOfFile(h, 0x0004, 0, 0, 0)
        if not p: return None
        try: return p, ctypes.string_at(p, tamanho_cab)
        except OSError: k32.UnmapViewOfFile(p); return None
    finally: k32.CloseHandle(h)

def _pid_da_frente():
    pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), ctypes.byref(pid)); return pid.value

def fps_apps():
    """[(pid, exe, fps)] dos apps que o RTSS está medindo."""
    r = _le("RTSSSharedMemoryV2", 20)
    if not r: return None
    p, cab = r
    try:
        sig, ver, tam, ini, n = struct.unpack("<5I", cab)
        if sig != 0x52545353: return None
        out = []
        for i in range(min(n, 512)):
            e = ctypes.string_at(p + ini + i * tam, 284); pid = struct.unpack("<I", e[:4])[0]
            if not pid: continue
            exe = e[4:264].split(b"\0")[0].decode("mbcs", "replace").replace("/", "\\").split("\\")[-1]
            _, t0, t1, quadros, _ = struct.unpack("<5I", e[264:284])
            if t1 > t0 and quadros: out.append((pid, exe, 1000.0 * quadros / (t1 - t0)))
        return out
    finally: k32.UnmapViewOfFile(p)

def afterburner():
    """{"GPU temperature": 65.0, "CPU temperature": 79.5, ...} do MSI Afterburner, ou None."""
    r = _le("MAHMSharedMemory", 20)
    if not r: return None
    p, cab = r
    try:
        sig, ver, cabt, n, tam = struct.unpack("<5I", cab)
        if sig != 0x4D41484D: return None
        out = {}
        for i in range(min(n, 512)):
            e = ctypes.string_at(p + cabt + i * tam, 1304)
            out[e[:260].split(b"\0")[0].decode("mbcs", "replace")] = struct.unpack("<f", e[1300:1304])[0]
        return out
    finally: k32.UnmapViewOfFile(p)

def temperaturas():
    """(gpu, cpu) em graus; None no que não deu pra ler."""
    ab = afterburner() or {}
    gpu, cpu = ab.get("GPU temperature") or ab.get("GPU1 temperature"), ab.get("CPU temperature")
    if gpu is None:
        try:
            s = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5, creationflags=SEM_JANELA).stdout
            gpu = float(s.split()[0])
        except (OSError, ValueError, IndexError, subprocess.SubprocessError): pass
    return (round(gpu) if gpu else None), (round(cpu) if cpu else None)

def _nome(exe):
    n = re.sub(r"(?i)(-win64-shipping)?\.exe$", "", exe); return {"VALORANT": "Valorant", "cs2": "CS2", "r5apex": "Apex", "FortniteClient": "Fortnite", "League of Legends": "League of Legends"}.get(n, n)

def fps():
    apps = fps_apps()
    if apps is None: return "Pra medir o FPS eu leio o RivaTuner, e ele não está aberto. Abre o MSI Afterburner ou o RivaTuner."
    frente = _pid_da_frente()
    jogo = next((a for a in apps if a[0] == frente), None) or max((a for a in apps if a[1].lower() not in NAO_JOGO), key=lambda a: a[2], default=None)
    if not jogo: return "Não tem jogo rodando agora pra medir o FPS."
    return f"{_nome(jogo[1])} a {round(jogo[2])} FPS."

def ping(alvo="1.1.1.1"):
    try:
        s = subprocess.run(["ping", "-n", "4", "-w", "1000", alvo], capture_output=True, timeout=10, creationflags=SEM_JANELA).stdout.decode("cp850", "replace")
    except (OSError, subprocess.SubprocessError): return "Não consegui medir o ping."
    resp = [int(x) for x in re.findall(r"(?:tempo|time)[=<](\d+)\s*ms", s)]; perdidos = re.search(r"\((\d+)% ", s)
    if not resp: return "A internet não respondeu. Pode estar fora do ar."
    media = round(sum(resp) / len(resp)); perda = int(perdidos.group(1)) if perdidos else 0
    qual = "ótimo" if media < 30 else "bom" if media < 60 else "alto" if media < 120 else "muito alto"
    return f"O ping está em {media} milissegundos até a internet, {qual}." + (f" Perdeu {perda}% dos pacotes." if perda else "")

def temperatura():
    g, c = temperaturas()
    if g is None and c is None: return "Não consegui ler a temperatura. Com o MSI Afterburner aberto eu leio a da placa e a do processador."
    p = []
    if g is not None: p.append(f"placa de vídeo em {g} graus")
    if c is not None: p.append(f"processador em {c} graus")
    return (" e ".join(p)).capitalize() + "."

# ---------- aviso de temperatura alta ----------
_AVISO = {"gpu": 0.0, "cpu": 0.0, "acima": set(), "seguidas": {}}
def vigiar(cfg, avisar, intervalo=20):
    """Thread leve: lê a cada 20 s e avisa uma vez quando passa do limite (de novo só se esfriar 5 graus ou depois de 10 min)."""
    def laco():
        while True:
            time.sleep(intervalo)
            try:
                if cfg.get("avisar_temperatura", True): checa(cfg, avisar)
            except Exception as e: print("[sensores]", repr(e))
    threading.Thread(target=laco, daemon=True, name="sensores").start()

def checa(cfg, avisar, leitura=None, agora=None):
    g, c = leitura if leitura is not None else temperaturas(); t = agora if agora is not None else time.time(); avisos = []
    for chave, valor, lim, nome in (("gpu", g, cfg.get("limite_temp_gpu", 85), "a placa de vídeo"), ("cpu", c, cfg.get("limite_temp_cpu", 90), "o processador")):
        if valor is None: continue
        if valor <= lim - 5: _AVISO["acima"].discard(chave)
        seg = _AVISO.setdefault("seguidas", {}); seg[chave] = seg.get(chave, 0) + 1 if valor >= lim else 0
        if seg[chave] < cfg.get("leituras_temp", 2): continue  # pico de um instante (jogo carregando) não avisa: tem que ficar quente ~40 s
        if chave not in _AVISO["acima"] or t - _AVISO[chave] > 600:
            _AVISO["acima"].add(chave); _AVISO[chave] = t; avisos.append(f"{nome} chegou a {valor} graus")
    if avisos:
        txt = "Atenção: " + " e ".join(avisos) + "."; print("[sensores]", txt); avisar(txt)
    return avisos

def comando(cmd, **k): return {"fps": fps, "ping": ping, "temperatura": temperatura}[cmd]()

def regra(t):
    if re.search(r"\bfps\b|\bframes? por segundo\b|\bquadros por segundo\b|\bframerate\b", t): return ("sensor", {"cmd": "fps"})
    if re.search(r"\bping\b|\b(?:to|estou|ta|esta) (?:com |dando )?(?:lag|lagado|lagando)\b|\blatencia\b|\bcomo (?:ta|esta) (?:a )?(?:minha )?(?:internet|conexao)\b|\ba internet (?:ta|esta) (?:boa|ruim|lenta)\b", t):
        return ("sensor", {"cmd": "ping"})
    if re.search(r"\btemperatura\b.*\b(?:gpu|placa|cpu|processador|pc|computador)\b|\b(?:quantos|quanto de) graus\b.*\b(?:gpu|placa|cpu|processador|pc)\b|\b(?:gpu|placa|cpu|processador|pc)\b.*\b(?:esquentando|quente|fervendo|temperatura)\b", t):
        return ("sensor", {"cmd": "temperatura"})
    return None
