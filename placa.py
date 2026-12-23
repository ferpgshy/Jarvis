"""Onde roda o trabalho pesado (IA e voz): config "processamento" = "cpu" (zero VRAM), "gpu" (sempre na placa) ou "misto"
(na placa quando ela está livre; com jogo em tela cheia ou placa ocupada, na CPU, igual o "automático" dos jogos).
O uso da placa vem do driver da NVIDIA (nvml.dll, ~2 ms). Sem NVIDIA, o misto decide só pelo jogo em tela cheia."""
import ctypes, os, threading, time

MODOS = ("cpu", "gpu", "misto")


def modo(cfg):
    m = str(cfg.get("processamento") or "").lower()
    if m in MODOS: return m
    return "misto" if cfg.get("placa_de_video") else "cpu"  # config antiga (1.0.91): liga/desliga


class _U(ctypes.Structure): _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]
class _M(ctypes.Structure): _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]
_NV = [None, None]  # dll, handle (False = não tem)


def tamanho():
    """GB de memória da placa inteira, ou 0 sem placa NVIDIA."""
    if not estado(): return 0
    m = _M(); return m.total / 1e9 if not _NV[0].nvmlDeviceGetMemoryInfo(_NV[1], ctypes.byref(m)) else 0
def estado():
    """(uso da placa em %, GB livres) ou None sem placa NVIDIA."""
    if _NV[0] is False: return None
    try:
        if _NV[0] is None:
            n = ctypes.WinDLL(r"C:\Windows\System32\nvml.dll"); h = ctypes.c_void_p()
            if n.nvmlInit_v2() or n.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h)): raise OSError("nvml")
            _NV[:] = [n, h]
        n, h = _NV; u, m = _U(), _M(); usos = []
        for i in range(3):  # o uso pula muito: média de 3 leituras
            if n.nvmlDeviceGetUtilizationRates(h, ctypes.byref(u)): raise OSError("nvml")
            usos.append(u.gpu); time.sleep(0.01) if i < 2 else None
        n.nvmlDeviceGetMemoryInfo(h, ctypes.byref(m))
        return sum(usos) / 3, m.free / 1e9
    except Exception:
        _NV[0] = False; return None


PICOS = 4  # quantas vezes olha de novo antes de dizer que a placa está ocupada (0,5 s no total; sem isso, um pico de 30 ms decidia)
_CHEIA = [0.0]  # quando confirmou que está ocupada: por 5 s uma olhada só já basta, senão cada passo do pedido esperava de novo
PORQUE = [""]  # por que o último pedido foi pro processador (vai no relatório de lentidão)
USO_MAX, LIVRE_MIN = 60, 2.0  # misto: placa acima de 60% de uso ou com menos de 2 GB livres = ocupada (jogo, render, vídeo)


_MEU, _TM = [0, 0.0], threading.Lock()  # quantos trabalhos do próprio Jarvis estão na placa agora, e quando o último acabou
NA_PLACA = [lambda: False]  # o cerebro.py põe aqui: a IA do Jarvis já está carregada na placa? (a memória que falta é dela)
class meu:
    """Enquanto dura, o uso alto da placa é do próprio Jarvis. Sem isto, ele media 86% logo depois de responder, achava que tinha
    jogo e mandava o passo seguinte do Code pro processador (medido em 23/12/2026). corpo: o pedido pro Ollama (num_gpu 0 = foi pra CPU)."""
    def __init__(s, corpo=None): s.vale = ((corpo or {}).get("options") or {}).get("num_gpu") != 0
    def __enter__(s):
        if s.vale:
            with _TM: _MEU[0] += 1
        return s
    def __exit__(s, *a):
        if s.vale:
            with _TM: _MEU[0] -= 1; _MEU[1] = time.time()


_ABERTOS = [0.0, set(), []]  # cache de 3 s: caminhos dos .exe abertos (minúsculas) e (pid, nome) de cada um


def _abertos():
    if time.time() - _ABERTOS[0] > 3:
        import psutil
        exes, procs = set(), []
        for p in psutil.process_iter(["exe", "name"]):
            try:
                if p.info["exe"]: exes.add(p.info["exe"].lower())
                procs.append((p.pid, (p.info["name"] or "").lower()))
            except Exception: pass
        _ABERTOS[:] = [time.time(), exes, procs]
    return _ABERTOS[1]


# IA local que usa a placa de vídeo (no Misto, o Jarvis cede a placa pra ela). Claude, ChatGPT e Gemini rodam na nuvem e não usam a placa.
import re
IA_NA_PLACA = re.compile(r"^(?:lm studio|lms|llama-server|llama-cli|ollama|ollama app|koboldcpp\w*|jan|gpt4all|msty|anythingllm|chatrtx|comfyui|invokeai\w*|fooocus\w*|"
                         r"stablediffusion\w*|amuse|diffusionbee|upscayl|topaz \w+ ai|video ai|photo ai|gigapixel\w*|vllm|tabby\w*|localai|text-generation-webui|"
                         r"claude|chatgpt|copilot|perplexity|gemini\w*|grok|deepseek\w*)\.exe$")
IA_PYTHON = re.compile(r"comfy|webui|stable.?diffusion|text.generation|invokeai|fooocus|forge|vllm|whisperx|faster.whisper|kohya|ollama|llama", re.I)


def ia_na_placa(procs=None, meu=None):
    """Outra IA local aberta (fora do próprio Jarvis e do Ollama dele)? Devolve o nome do programa."""
    import os, psutil
    meu = meu if meu is not None else os.getpid()
    if procs is None: _abertos(); procs = _ABERTOS[2]
    for pid, nome in procs:
        achou = IA_NA_PLACA.match(nome)
        if not achou and nome in ("python.exe", "pythonw.exe"):
            try: achou = IA_PYTHON.search(" ".join(psutil.Process(pid).cmdline()[1:4]))
            except Exception: achou = None
        if not achou: continue
        try:
            if any(p.pid == meu for p in psutil.Process(pid).parents()) or pid == meu: continue  # o Ollama que o Jarvis abriu
        except Exception: pass
        return nome
    return None


_EXES = {}  # pasta do jogo -> nomes dos .exe dentro dela (montado uma vez: jogo com anti-cheat esconde o caminho do processo)
_IGNORA = ("unins", "crash", "setup", "redist", "report", "update", "install", "vc_", "dxsetup", "eac", "easyanticheat", "be_service", "cef", "helper", "launcher",
           "webview", "msedge", "notification", "python", "node", "java", "ffmpeg", "7z", "dotnet", "steamerror", "unitycrash", "handler", "service")
# programa que fica aberto o tempo todo não é jogo: com ele na lista, o Misto ficaria sempre na CPU
SEMPRE_ABERTOS = ("wallpaper engine", "wallpaper64", "wallpaper32", "lively", "rainmeter")


def _exes_da_pasta(pasta):
    if pasta not in _EXES:
        nomes, vistos = set(), 0
        for raiz, dirs, arqs in os.walk(pasta):
            vistos += 1
            if vistos > 400 or raiz.count(os.sep) - pasta.count(os.sep) > 4: dirs[:] = []
            nomes |= {a.lower() for a in arqs if a.lower().endswith(".exe") and not any(x in a.lower() for x in _IGNORA)}
        _EXES[pasta] = nomes
    return _EXES[pasta]


def jogo_aberto(cfg, abertos=None, nomes=None):
    """Algum jogo ligado na aba Jogos do launcher está aberto? Pelo caminho do programa (dentro da pasta dele) ou, quando o
    Windows esconde o caminho (jogo com anti-cheat, como Valorant e Rocket League), pelo nome do .exe. Devolve o nome do jogo."""
    pastas = [(str(j.get("pasta", "")).rstrip("\\/").lower() + "\\", j.get("nome", "")) for j in (cfg.get("jogos") or []) if isinstance(j, dict) and j.get("ativo", True) and j.get("pasta")
              and not any(x in (str(j.get("nome", "")) + str(j.get("pasta", ""))).lower() for x in SEMPRE_ABERTOS)]
    if not pastas: return None
    for exe in (abertos if abertos is not None else _abertos()):
        for pasta, nome in pastas:
            if exe.startswith(pasta): return nome or True
    if nomes is None and abertos is not None: nomes = {os.path.basename(e).lower() for e in abertos}  # lista dada (testes): só ela, nunca o PC de verdade
    if nomes is None: _abertos(); nomes = {n for _, n in _ABERTOS[2]}
    for pasta, nome in pastas:
        if nomes & _exes_da_pasta(pasta): return nome or True
    return None


def outra_ia(cfg):
    """Opção "outra_ia" (aba Jogos do launcher): "cpu" = com Claude, ChatGPT, Gemini, LM Studio e parecidos abertos, o Jarvis
    deixa a placa e usa a CPU; "placa" (padrão) = segue na placa (se a outra IA pesar de verdade, o uso medido da placa já tira ele)."""
    return ia_na_placa() if str(cfg.get("outra_ia", "placa")).lower() == "cpu" else None


def livre(em_jogo=None, ler=None, cfg=None, abertos=None):
    """Misto: dá pra usar a placa agora? Não, com jogo em tela cheia, com um jogo da lista aberto, com outra IA local aberta
    ou com a placa ocupada (uso alto ou pouca memória livre: pega até IA que não está na lista)."""
    PORQUE[0] = ""
    if cfg is not None and jogo_aberto(cfg, abertos): PORQUE[0] = "jogo aberto"; return False
    if cfg is not None and abertos is None and outra_ia(cfg): PORQUE[0] = "outra IA aberta"; return False
    if em_jogo is None:
        try:
            import acoes
            em_jogo = acoes.em_jogo()
        except Exception: em_jogo = False
    if em_jogo: PORQUE[0] = "jogo em tela cheia"; return False
    ler = ler or estado; e = ler()
    while e and e[0] >= USO_MAX and not _MEU[0] and time.time() - _MEU[1] < 1: time.sleep(0.12); e = ler()  # o driver ainda mostra o que o Jarvis acabou de usar: espera baixar. Se é de outro programa, continua alto
    vale = lambda e: e is not None and (e[0] < USO_MAX or _MEU[0] > 0) and (e[1] >= LIVRE_MIN or NA_PLACA[0]())  # sem NVIDIA, o Misto fica na CPU
    for _ in range(PICOS if time.time() - _CHEIA[0] > 5 else 0):  # um pico de um instante (abrir janela, vídeo na tela) mandava o pedido pro processador, 5 a 10 vezes mais lento. Ocupada é a que CONTINUA ocupada
        if e is None or vale(e): break
        time.sleep(0.12); e = ler()
    ok = vale(e); _CHEIA[0] = 0.0 if ok else time.time(); PORQUE[0] = "" if ok or e is None else f"placa ocupada por outro programa ({e[0]:.0f}% de uso)" if e[0] >= USO_MAX and not _MEU[0] else f"só {e[1]:.1f} GB livres na placa"; return ok


def usar(cfg, **k):
    """Esse pedido vai pra placa?"""
    m = modo(cfg)
    return m == "gpu" or (m == "misto" and livre(cfg=cfg, **k))
