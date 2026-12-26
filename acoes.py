"""O que o Jarvis sabe fazer no Windows. Cada função devolve a frase que ele fala."""
import contextlib, asyncio, ctypes, datetime, json, os, re, subprocess, threading, time, urllib.parse, webbrowser
from ctypes import wintypes
import psutil
from rapidfuzz import fuzz, process
from comandos import norm
import spotify, relogio, sensores, notas, transferencia, arquivos, organiza, diario, spike

u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
u32.GetForegroundWindow.restype = wintypes.HWND
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
SEM_JANELA = subprocess.CREATE_NO_WINDOW
CFG, APPS, TIMERS, falar = {}, {}, [], print

def ps(cmd, t=30):
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; " + cmd],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=t, creationflags=SEM_JANELA)
    return (r.stdout + ("\nERRO: " + r.stderr if r.returncode or r.stderr.strip() else "")).strip()

def iniciar(cfg, fala):
    global CFG, falar
    CFG, falar = cfg, fala
    indexar()
    def refresca():  # programa instalado, removido ou atualizado (muda a pasta do atalho) depois que o Jarvis abriu
        while True:
            time.sleep(600)
            try: indexar()
            except Exception as e: print("[programas]", repr(e)[:120])
    threading.Thread(target=refresca, daemon=True, name="programas").start()
    return len(APPS)

def indexar():
    """Lista de programas do Menu Iniciar (nome -> id pra abrir)."""
    lista = json.loads(ps("Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress", 60) or "[]")
    if isinstance(lista, dict): lista = [lista]
    ruim = re.compile(r"uninstall|desinstalar|readme|manual|help|ajuda|documenta|website|reference|\\.txt$|\\.pdf$|\\.chm$", re.I)
    novo = {}
    for a in lista:
        if a.get("AppID") and not ruim.search(a["Name"] + " " + a["AppID"]): novo.setdefault(norm(a["Name"]), (a["Name"], a["AppID"]))
    for nome, uri in jogos_da_loja():  # jogos da Epic e da Steam quase nunca ficam no Menu Iniciar
        novo.setdefault(norm(nome), (nome, uri))
    if novo: APPS.clear(); APPS.update(novo)
    return len(APPS)

def jogos_da_loja():
    """Jogos da Epic e da Steam pelo desinstalador do Windows: o endereço de desinstalar vira o de abrir pela própria loja
    (com.epicgames.launcher://apps/<id>?action=launch, steam://rungameid/<id>). Devolve [(nome, endereço)]."""
    import winreg
    r = []
    for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for cam in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
            try: k = winreg.OpenKey(raiz, cam)
            except OSError: continue
            for i in range(winreg.QueryInfoKey(k)[0]):
                try:
                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as g:
                        nome = str(winreg.QueryValueEx(g, "DisplayName")[0]); des = str(winreg.QueryValueEx(g, "UninstallString")[0])
                except OSError: continue
                nome = re.sub(r"[®™©]", "", nome).strip()
                m = re.search(r"com\.epicgames\.launcher://apps/([^?\"\s]+)\?action=uninstall", des)
                if m: r.append((nome, f"com.epicgames.launcher://apps/{m.group(1)}?action=launch&silent=true")); continue
                m = re.search(r"steam://uninstall/(\d+)", des)
                if m: r.append((nome, f"steam://rungameid/{m.group(1)}"))
    return r

# ---------- app de clipe ----------
# Print fica de fora de propósito: o "tira print" do próprio Jarvis já funciona em qualquer PC. Apps, teclas e falas: captura.py e clipe.py.
def logo_do_clipe(app):
    """Ícone de verdade do app de clipe, pro cartão da ilha."""
    import captura, icones
    if ("clipe", app) not in _LOGOS:
        nomes = captura.APPS[app]["menu"] or ("game bar", "xbox game bar")
        try: alvo = next((i for n, i in APPS.values() if norm(n).startswith(nomes)), None); _LOGOS["clipe", app] = icones.do_app(alvo, 64) if alvo else None
        except Exception as e: print("[ilha] logo:", repr(e)); _LOGOS["clipe", app] = None
    return _LOGOS["clipe", app]
def exe_da_frente():
    """O .exe da janela da frente ("" se não der pra ver)."""
    pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), ctypes.byref(pid))
    try: return psutil.Process(pid.value).name()
    except psutil.Error: return ""
# ---------- janelas ----------
def janelas():
    out = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        n = u32.GetWindowTextLengthW(h)
        if u32.IsWindowVisible(h) and n:
            b = ctypes.create_unicode_buffer(n + 1); u32.GetWindowTextW(h, b, n + 1)
            pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            try: out.append((h, b.value, psutil.Process(pid.value).name()))
            except psutil.Error: pass
        return True
    u32.EnumWindows(cb, 0); return out

def tela_cheia_exclusiva():
    """Jogo em tela cheia EXCLUSIVA (DirectX): nenhuma janela aparece por cima, nem a ilha. O Windows informa isso (QUNS_RUNNING_D3D_FULL_SCREEN)."""
    try:
        q = ctypes.c_int(0)
        return ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(q)) == 0 and q.value == 3
    except Exception: return False

def processos():
    """Nomes (minúsculos) dos programas rodando."""
    return {(p.info["name"] or "").lower() for p in psutil.process_iter(["name"])}
def em_jogo():
    """Janela da frente cobrindo o monitor inteiro e que não é navegador/Explorer."""
    h = u32.GetForegroundWindow()
    if not h: return False
    r = wintypes.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
    class MI(ctypes.Structure): _fields_ = [("cb", wintypes.DWORD), ("m", wintypes.RECT), ("w", wintypes.RECT), ("f", wintypes.DWORD)]
    u32.MonitorFromWindow.restype = wintypes.HMONITOR
    mi = MI(); mi.cb = ctypes.sizeof(MI); u32.GetMonitorInfoW(wintypes.HMONITOR(u32.MonitorFromWindow(h, 2)), ctypes.byref(mi))
    if (r.left, r.top, r.right, r.bottom) != (mi.m.left, mi.m.top, mi.m.right, mi.m.bottom): return False
    pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    try: nome = psutil.Process(pid.value).name().lower()
    except psutil.Error: return True
    return nome not in {"snippingtool.exe", "screenclippinghost.exe", "sharex.exe", "lightshot.exe", "greenshot.exe",  # tirar print cobre a tela inteira, mas não é jogo
                        "explorer.exe", "brave.exe", "chrome.exe", "msedge.exe", "firefox.exe", "vlc.exe", "spotify.exe", "applicationframehost.exe", "searchhost.exe"}

def janela(cmd):
    if cmd in ("minimizar_tudo", "restaurar_tudo"):
        ps("(New-Object -ComObject Shell.Application)." + ("MinimizeAll()" if cmd == "minimizar_tudo" else "UndoMinimizeALL()")); return "Feito."
    h = u32.GetForegroundWindow()
    if cmd == "fechar": u32.PostMessageW(h, 0x0010, 0, 0)
    else: u32.ShowWindow(h, {"minimizar": 6, "maximizar": 3}[cmd])
    return "Feito."

# ---------- apps ----------
PASTAS = {"downloads": "Downloads", "documentos": "Documents", "documents": "Documents", "imagens": "Pictures", "videos": "Videos", "musicas": "Music", "area de trabalho": "Desktop"}
SISTEMA = {  # telas do próprio Windows: "abre o bluetooth", "configurações de som", "lixeira"...
    "som": "ms-settings:sound", "audio": "ms-settings:sound", "microfone": "ms-settings:sound", "bluetooth": "ms-settings:bluetooth",
    "wifi": "ms-settings:network-wifi", "wi fi": "ms-settings:network-wifi", "rede": "ms-settings:network", "internet": "ms-settings:network",
    "tela": "ms-settings:display", "monitor": "ms-settings:display", "resolucao": "ms-settings:display", "video": "ms-settings:display",
    "windows update": "ms-settings:windowsupdate", "atualizacoes": "ms-settings:windowsupdate", "atualizacao do windows": "ms-settings:windowsupdate",
    "papel de parede": "ms-settings:personalization-background", "personalizacao": "ms-settings:personalization", "tema": "ms-settings:themes",
    "energia": "ms-settings:powersleep", "bateria": "ms-settings:batterysaver", "notificacoes": "ms-settings:notifications",
    "armazenamento": "ms-settings:storagesense", "aplicativos": "ms-settings:appsfeatures", "apps instalados": "ms-settings:appsfeatures",
    "programas instalados": "ms-settings:appsfeatures", "inicializacao": "ms-settings:startupapps", "mouse": "ms-settings:mousetouchpad",
    "teclado": "ms-settings:typing", "impressora": "ms-settings:printers", "impressoras": "ms-settings:printers", "privacidade": "ms-settings:privacy",
    "data e hora": "ms-settings:dateandtime", "hora": "ms-settings:dateandtime", "idioma": "ms-settings:regionlanguage", "conta": "ms-settings:yourinfo",
    "contas": "ms-settings:yourinfo", "modo de jogo": "ms-settings:gaming-gamemode", "jogos": "ms-settings:gaming-gamemode",
    "acessibilidade": "ms-settings:easeofaccess", "sobre": "ms-settings:about", "sistema": "ms-settings:about", "seguranca": "windowsdefender:",
    "antivirus": "windowsdefender:", "windows defender": "windowsdefender:", "seguranca do windows": "windowsdefender:",
    "lixeira": "shell:RecycleBinFolder", "este computador": "shell:MyComputerFolder", "meu computador": "shell:MyComputerFolder",
    "computador": "shell:MyComputerFolder", "meu pc": "shell:MyComputerFolder", "este pc": "shell:MyComputerFolder",
    "gerenciador de dispositivos": "devmgmt.msc", "limpeza de disco": "cleanmgr.exe"}
_GENERICAS = {"classic", "classico", "launcher", "app", "desktop", "beta", "client", "cliente", "player", "microsoft", "windows", "new", "novo"}
_PALAVRAS_VAZIAS = {"o", "a", "os", "as", "de", "do", "da", "dos", "das", "e", "meu", "minha", "meus", "minhas", "app", "aplicativo", "programa", "jogo"}
def _palavras(t): return [w for w in re.findall(r"[a-z0-9]+", t) if w not in _PALAVRAS_VAZIAS]

ULTIMO_NOME = ""  # e o nome dele
ULTIMO_APP = None  # id do último programa aberto (a ilha mostra o ícone real dele)

def acha_app(n, inteiro=False):
    """Programa instalado com esse nome, ou None. Toda palavra dita tem que bater com uma palavra do nome do programa
    (igual, começo de palavra ou quase igual): "riot client" acha "Cliente Riot", mas "banco do brasil" NÃO acha "Configuração do Sistema"."""
    if n in APPS: return APPS[n]  # inteiro=True: o pedido tem que cobrir o nome todo (fora palavras genéricas), "mapa" não é "Mapa de Caracteres"
    junto = re.sub(r"[^a-z0-9]", "", n)
    if not junto: return None
    pedido = _palavras(n) or [junto]; melhor = None
    def bate(w, x): return w == x or (len(w) >= 3 and x.startswith(w) and len(w) >= 0.7 * len(x)) or (len(w) >= 4 and abs(len(w) - len(x)) <= 1 and fuzz.ratio(w, x) >= 85)
    for k, v in APPS.items():
        nomek = _palavras(k)
        jk = re.sub(r"[^a-z0-9]", "", k)
        if inteiro and nomek and not all(any(bate(w, x) for w in pedido) for x in nomek if x not in _GENERICAS): continue
        if jk == junto or (len(junto) >= 6 and jk.endswith(junto)) or (nomek and all(any(bate(w, x) for x in nomek) for w in pedido)):
            nota = (fuzz.ratio(n, k), -len(k))  # o mais parecido; empate: o nome mais curto ("powershell" -> Windows PowerShell, não o ISE)
            if not melhor or nota > melhor[0]: melhor = (nota, v)
    return melhor[1] if melhor else None

# "abre o Jarvis", "o app do Jarvis", "o launcher do Jarvis", "suas configurações" ("usas", como o reconhecimento às vezes ouve): é o launcher
JARVIS_APP = re.compile(r"(?:(?:o )?(?:app|aplicativo|programa|launcher|painel|configurac\w*|config\w*|ajustes?) (?:do |da )?)?jarvis(?: launcher)?|jarvis (?:app|launcher)"
                        r"|(?:a |as |o |os )?(?:suas?|seus?|tuas?|teus?|usas?) (?:configurac\w*|config\w*|ajustes?|opcoes|preferencias|painel|launcher)")
def abrir_launcher():
    """O app do Jarvis é o Jarvis-Launcher (fica na pasta da instalação)."""
    import caminhos
    lanc = os.environ.get("JARVIS_LAUNCHER") or str(caminhos.DADOS.parent / "Jarvis-Launcher.exe")
    if not os.path.exists(lanc): return "Não achei o launcher do Jarvis nesta instalação."
    subprocess.Popen([lanc], cwd=os.path.dirname(lanc), creationflags=0x00000008 | 0x00000200); return "Abrindo o launcher do Jarvis."

def abrir(nome):
    global ULTIMO_APP, ULTIMO_NOME
    n = norm(nome)
    n = re.sub(r"^(?:o|a|os|as|de|do|da|dos|das)\s+", "", n)
    n = norm({norm(k): v for k, v in CFG["apelidos_apps"].items()}.get(n, n))
    if n in ("site", "programa", "app", "aplicativo", "jogo", "pasta", "isso", "ele", "ela", "algo", "alguma coisa", ""): return "Abrir o quê? Fala o nome."
    tela = re.sub(r"^(?:as\s+)?(?:configurac(?:ao|oes)|config|ajustes?)(?:\s+(?:de|do|da|dos|das))?\s*", "", n) if re.match(r"(?:as\s+)?(?:configurac|config|ajuste)", n) else None
    if tela is not None and not tela: os.startfile("ms-settings:"); return "Abrindo as configurações."
    alvo = SISTEMA.get(tela if tela is not None else n)
    if alvo: os.startfile(alvo); return f"Abrindo {nome}."
    pasta = re.sub(r"^(?:a\s+)?(?:pasta\s+(?:de\s+|do\s+|da\s+)?)?(?:meus\s+|minhas\s+)?", "", n)
    if pasta in PASTAS: os.startfile("shell:" + {"Documents": "Personal", "Pictures": "My Pictures", "Videos": "My Video", "Music": "My Music"}.get(PASTAS[pasta], PASTAS[pasta])); return f"Abrindo {pasta}."
    if n == "navegador": webbrowser.open("https://www.google.com"); return "Abrindo o navegador."
    if JARVIS_APP.fullmatch(n): return abrir_launcher()
    app = acha_app(n, inteiro=n in CFG["sites"])  # com site conhecido, só um programa de nome igual ganha do site. programa instalado vem antes do site: "battle.net" é o app, não o domínio; "outlook" instalado abre o app
    if not app and n in CFG["sites"]: webbrowser.open(CFG["sites"][n]); return f"Abrindo {nome}."
    if not app: return site(n)  # não é programa: abre o site oficial (1º resultado), nunca a página de pesquisa
    if ":\\" in app[1] and not os.path.exists(app[1].split("|")[0]):  # programa atualizou e mudou de pasta (ex.: Roblox): refaz a lista e tenta de novo
        indexar(); app = acha_app(n) or app
    riot = _jogo_riot(app[0])
    if riot and processos() & {x.lower() for x in riot}:  # já está rodando: só traz pra frente (sem teclado), nada de "clica em Jogar"
        ULTIMO_APP, ULTIMO_NOME = app[1], app[0]
        try: h = next((h for h, _, x in janelas() if x.lower() in {y.lower() for y in riot}), None)
        except Exception: h = None
        if h and h != u32.GetForegroundWindow():
            if u32.IsIconic(h): u32.ShowWindow(h, 9)
            u32.SetForegroundWindow(h)
        return f"O {app[0]} já está aberto."
    subprocess.Popen(["explorer.exe", app[1] if "://" in app[1] else "shell:AppsFolder\\" + app[1]]); ULTIMO_APP, ULTIMO_NOME = app[1], app[0]  # pra ilha mostrar o ícone dele
    if _jogo_riot(app[0]):  # a Riot desligou a abertura automática ("autoLaunch.disabled"): o atalho só abre o cliente na página do jogo
        return f"Abrindo o {app[0]} no Riot Client. Clica em Jogar, que a Riot não deixa abrir o jogo sozinho."
    return f"Abrindo {app[0]}."

# Jogos da Riot: o atalho passa --launch-product pro Riot Client, mas a Riot desligou o auto-launch (flag "autoLaunch.disabled"
# no log do cliente): ele só abre a página do jogo e espera o clique em Jogar, com o cliente aberto ou fechado.
JOGOS_RIOT = {"valorant": ("VALORANT-Win64-Shipping.exe", "VALORANT.exe"), "league of legends": ("LeagueClient.exe", "League of Legends.exe")}
def _jogo_riot(nome):
    n = norm(nome)
    return next((v for k, v in JOGOS_RIOT.items() if k in n), None)


def site(nome):
    """Abre o SITE de X direto (não a pesquisa): site do config, endereço falado, senão o 1º resultado do DuckDuckGo (!ducky).
    Não chuta "x.com": um palpite pode cair em site falso parecido."""
    n = norm(nome); n = re.sub(r"^(?:o|a|do|da|de)\s+", "", n)
    if n in CFG["sites"]: url = CFG["sites"][n]
    elif re.fullmatch(r"[\w-]+(\.[\w-]+)*\.(com|br|net|org|io|gg|tv|dev|app)(\.br)?", n): url = "https://" + n
    else: url = "https://duckduckgo.com/?q=" + urllib.parse.quote_plus("!ducky " + n)
    webbrowser.open(url); return f"Abrindo o site {n}."

SAIR_LIMPO = {"steam.exe": ["-shutdown"]}  # apps de bandeja com comando oficial de sair (fecha direito, sem matar)
PROTEGIDOS = {"explorer.exe", "csrss.exe", "winlogon.exe", "lsass.exe", "services.exe", "dwm.exe", "svchost.exe", "system", "wininit.exe", "smss.exe"}
def fechar(nome, forcar=False):
    n = norm(nome); n = norm({norm(k): v for k, v in CFG["apelidos_apps"].items()}.get(n, n)); meu = os.getpid()
    alvo = [(h, t, p) for h, t, p in janelas() if p.lower() not in PROTEGIDOS and max(fuzz.ratio(n, norm(p[:-4])), fuzz.partial_ratio(n, norm(t)) if len(n) > 3 else 0) >= 85]
    if forcar:
        procs = [p for p in psutil.process_iter(["name", "pid"]) if p.info["name"] and p.info["pid"] != meu and p.info["name"].lower() not in PROTEGIDOS
                 and (fuzz.ratio(n, norm(p.info["name"].removesuffix(".exe"))) >= 85 or p.info["name"] in {a[2] for a in alvo})]
        for p in procs:
            try: p.kill()
            except psutil.Error: pass
        return f"Finalizei {nome}." if procs else f"{nome} não está aberto."
    for h, _, _ in alvo: u32.PostMessageW(h, 0x0010, 0, 0)
    if alvo: return f"Fechando {nome}."
    # sem janela visível: pode estar só na bandeja (perto do relógio)
    procs = [p for p in psutil.process_iter(["name", "exe", "pid"]) if p.info["name"] and p.info["pid"] != meu and p.info["name"].lower() not in PROTEGIDOS
             and fuzz.ratio(n, norm(p.info["name"].removesuffix(".exe"))) >= 85]
    if not procs: return f"Não achei {nome} aberto."
    principal = min(procs, key=lambda p: len(p.info["name"]))  # steam.exe, não steamwebhelper.exe
    sair = SAIR_LIMPO.get(principal.info["name"].lower())
    if sair and principal.info["exe"]:
        subprocess.Popen([principal.info["exe"], *sair], creationflags=SEM_JANELA); return f"Fechando {nome}."
    return f"{nome} está aberto só na bandeja. Pra fechar de vez, fala: força o fechamento do {nome}."

def _videos_youtube(busca):
    """Vídeos da busca do YouTube: [(id, título, duração)]. Lê o JSON que vem na página (sem chave de API)."""
    import requests
    h = requests.get("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(busca), headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "pt-BR,pt;q=0.9"}, timeout=8).text
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", h, re.S); achados = []
    def anda(x):
        if isinstance(x, dict):
            if "videoRenderer" in x:
                v = x["videoRenderer"]; achados.append((v.get("videoId"), "".join(r.get("text", "") for r in v.get("title", {}).get("runs", [])), (v.get("lengthText") or {}).get("simpleText"))); return
            for y in x.values(): anda(y)
        elif isinstance(x, list):
            for y in x: anda(y)
    if m: anda(json.loads(m.group(1)))
    return [a for a in achados if a[0]]

def youtube(busca):
    """Abre UM vídeo (nunca a página de pesquisa): o de título mais parecido com o pedido, com um empurrão pra ordem do YouTube."""
    try: videos = _videos_youtube(busca)
    except Exception as e: print("[youtube]", repr(e)[:200]); videos = []
    if not videos: return f"Não consegui abrir um vídeo de {busca} no YouTube."
    q = norm(busca)
    def nota(i_v):
        i, (vid, titulo, dur) = i_v
        horas = dur and dur.count(":") == 2  # live ou vídeo de horas perde um pouco
        return max(fuzz.token_set_ratio(q, norm(titulo)), fuzz.partial_ratio(q, norm(titulo))) - 1.5 * i - (10 if not dur or horas else 0)
    vid, titulo, _ = max(enumerate(videos), key=nota)[1]
    webbrowser.open("https://www.youtube.com/watch?v=" + vid); return f"Abrindo {titulo[:80]}."

BUSCAS = {"google": "https://www.google.com/search?q=", "internet": "https://www.google.com/search?q=", "web": "https://www.google.com/search?q=",
          "youtube": "https://www.youtube.com/results?search_query=", "steam": "https://store.steampowered.com/search/?term=", "github": "https://github.com/search?q=",
          "mercado livre": "https://lista.mercadolivre.com.br/", "amazon": "https://www.amazon.com.br/s?k=", "wikipedia": "https://pt.wikipedia.org/w/index.php?search="}
def pesquisar(texto, onde="google"):
    if onde == "spotify": os.startfile("spotify:search:" + urllib.parse.quote(texto))
    else: webbrowser.open(BUSCAS.get(onde, BUSCAS["google"]) + urllib.parse.quote_plus(texto))
    return f"Pesquisando {texto}."

# ---------- som ----------
def _com(f):
    import comtypes
    comtypes.CoInitialize()
    try: return f()
    finally: comtypes.CoUninitialize()

def volume(valor=None, delta=None, app=None):
    app = {"navegador": "brave", "youtube": "brave"}.get(norm(app), app) if app else None
    if app and "spotify" in norm(app) and CFG.get("spotify_client_id"):  # slider do próprio Spotify
        try:
            r = spotify.volume(CFG["spotify_client_id"], valor, delta)
            if r: return r
        except Exception as e: print("[spotify volume]", repr(e)[:200])  # cai no mixer do Windows
    from pycaw.pycaw import AudioUtilities
    def go():
        if app:
            achou = None
            for s in AudioUtilities.GetAllSessions():
                if s.Process and fuzz.partial_ratio(norm(app), norm(s.Process.name())) >= 85:
                    v = s.SimpleAudioVolume; achou = max(0, min(1, valor / 100 if valor is not None else v.GetMasterVolume() + delta / 100)); v.SetMasterVolume(achou, None)
            return f"{app} em {round(achou * 100)}." if achou is not None else f"{app} não está tocando nada agora."
        v = AudioUtilities.GetSpeakers().EndpointVolume
        novo = max(0, min(1, valor / 100 if valor is not None else v.GetMasterVolumeLevelScalar() + delta / 100)); v.SetMasterVolumeLevelScalar(novo, None)
        return f"Volume em {round(novo * 100)}."
    return _com(go)

def mudo(ligar=True):
    from pycaw.pycaw import AudioUtilities
    _com(lambda: AudioUtilities.GetSpeakers().EndpointVolume.SetMute(1 if ligar else 0, None)); return "" if ligar else "Som ligado."

def midia_do_windows(go, limite=5.0):
    """Roda uma consulta ao controle de mídia do Windows numa linha só dela e com limite. Numa linha que já abriu o mixer ou um ícone
    (COM de apartamento único), a resposta do Windows nunca chegava e quem chamou travava pra sempre."""
    res = {}
    def roda():
        try: res["r"] = asyncio.run(go())
        except Exception as e: res["e"] = e
    t = threading.Thread(target=roda, daemon=True, name="midia-windows"); t.start(); t.join(limite)
    if t.is_alive(): raise TimeoutError("o Windows não respondeu o que está tocando")
    if "e" in res: raise res["e"]
    return res.get("r")

async def _sessao():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
    m = await M.request_async(); todas = list(m.get_sessions())
    return next((s for s in todas if "spotify" in s.source_app_user_model_id.lower()), None) or m.get_current_session()
def midia(cmd):
    async def go():
        s = await _sessao()
        if not s: return "Não tem nada tocando."
        await {"pausar": s.try_pause_async, "tocar": s.try_play_async, "proxima": s.try_skip_next_async, "anterior": s.try_skip_previous_async}[cmd](); return ""
    return midia_do_windows(go)
def tocando_agora():
    async def go():
        s = await _sessao()
        if not s: return "Não tem nada tocando."
        p = await s.try_get_media_properties_async()
        if not (p.title or "").strip(): return f"Está tocando um som no {nome_da_fonte(s.source_app_user_model_id)}, mas sem nome."
        return f"{p.title}, de {p.artist}." if p.artist else f"{p.title}."
    return midia_do_windows(go)
def musica_info():
    """Pra ilha: o que está tocando pelo controle de mídia do Windows (sem API, sem internet). None se nada."""
    async def go():
        s = await _sessao()
        if not s: return None
        p = await s.try_get_media_properties_async(); tl = s.get_timeline_properties(); st = s.get_playback_info().playback_status
        chave = (p.title, p.artist)
        if _CAPA[0] != chave:  # a capa só é lida quando a música muda (o resto é consultado a cada 2 s)
            dados = None
            try:
                if p.thumbnail:
                    from winrt.windows.storage.streams import DataReader
                    fl = await p.thumbnail.open_read_async(); n = fl.size; rd = DataReader(fl.get_input_stream_at(0)); await rd.load_async(n)
                    buf = bytearray(n); rd.read_bytes(buf); dados = bytes(buf)
            except Exception: dados = None
            _CAPA[:] = [chave, dados]
        titulo = (p.title or "").strip(); sem_nome = not titulo
        if sem_nome: titulo = f"Som no {nome_da_fonte(s.source_app_user_model_id)}"  # vídeo do Instagram etc.: o navegador avisa que toca, mas sem título
        return {"fonte": (s.source_app_user_model_id or "").lower(), "titulo": titulo, "sem_nome": sem_nome, "artista": "" if sem_nome else p.artist, "tocando": int(st) == 4, "pos": tl.position.total_seconds() if tl else 0, "fim": tl.end_time.total_seconds() if tl else 0, "capa": _CAPA[1]}
    return midia_do_windows(go)
_LOGOS = {}
def logo(app):
    """Ícone de verdade do app instalado (Spotify, Discord, WhatsApp), pros cartões da ilha. None: a ilha desenha um no lugar."""
    if app not in _LOGOS:
        import icones
        try: alvo = next((i for n, i in APPS.values() if norm(n) == app), None); _LOGOS[app] = icones.do_app(alvo, 64) if alvo else None
        except Exception as e: print("[ilha] logo:", repr(e)); _LOGOS[app] = None
    return _LOGOS[app]

@contextlib.contextmanager
def medidor_do_spotify():
    """Entrega uma função que lê o volume do som do Spotify AGORA (0 a 1), como as barrinhas do mixer. Só lê."""
    import comtypes
    from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
    comtypes.CoInitialize(); ms, visto = [], [0.0]
    def ler():
        if not ms and time.time() - visto[0] > 2:
            visto[0] = time.time()
            for x in AudioUtilities.GetAllSessions():
                if x.Process and x.Process.name().lower() == "spotify.exe": ms.append(x._ctl.QueryInterface(IAudioMeterInformation))
        try: return max((m.GetPeakValue() for m in ms), default=0.0)
        except Exception: ms.clear(); return 0.0
    try: yield ler
    finally: ms.clear(); comtypes.CoUninitialize()

_CAPA = [None, None]  # (título, artista) -> bytes da capa (PNG/JPEG) da música atual
_FONTES = {"brave": "Brave", "chrome": "Chrome", "msedge": "Edge", "edge": "Edge", "firefox": "Firefox", "opera": "Opera", "vivaldi": "Vivaldi",
           "spotify": "Spotify", "vlc": "VLC", "discord": "Discord", "deezer": "Deezer", "tidal": "Tidal", "itunes": "iTunes", "music.ui": "Media Player", "zunemusic": "Media Player"}
def nome_da_fonte(aumid):
    """De onde vem o som, pelo id que o Windows dá ("Brave", "Chrome"...)."""
    a = (aumid or "").lower()
    for nome, app_id in list(APPS.values()):
        if str(app_id).lower() == a: return nome
    for k, v in _FONTES.items():
        if k in a: return v
    base = re.sub(r"\.exe$", "", re.split(r"[\\/!]", aumid or "")[-1], flags=re.I)
    return (base[:1].upper() + base[1:]) if base else "navegador"

def tocar(busca, tipo="track", dito=None, do_zero=False): return spotify.tocar(busca, tipo, CFG["spotify_client_id"], dito, do_zero)
def spotify_cmd(cmd, busca=""): return spotify.controle(cmd, busca, CFG["spotify_client_id"])

# ---------- sistema ----------
def desligar(segundos=None): subprocess.run(["shutdown", "/s", "/t", str(segundos or 15)], creationflags=SEM_JANELA); return f"Desligando em {_tempo(segundos or 15)}. Se mudar de ideia, fala cancela."
def reiniciar(segundos=None): subprocess.run(["shutdown", "/r", "/t", str(segundos or 15)], creationflags=SEM_JANELA); return f"Reiniciando em {_tempo(segundos or 15)}. Se mudar de ideia, fala cancela."
def cancelar():
    r = subprocess.run(["shutdown", "/a"], capture_output=True, creationflags=SEM_JANELA).returncode == 0; n = len(TIMERS) + relogio.cancelar_curtos()  # alarme marcado fica: só "cancela o alarme" tira
    while TIMERS: TIMERS.pop().cancel()
    return "Cancelado." if r or n else "Não tinha nada agendado."
def bloquear(): u32.LockWorkStation(); return ""
def suspender(): ctypes.windll.powrprof.SetSuspendState(0, 0, 0); return ""
def sair_da_conta(): subprocess.run(["shutdown", "/l"], creationflags=SEM_JANELA); return ""
def esvaziar_lixeira(): ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7); return "Lixeira vazia."
def _tempo(s): return f"{s} segundos" if s < 60 else f"{round(s / 60)} minuto{'s' if round(s / 60) > 1 else ''}" if s < 3600 else f"{s / 3600:.1f} horas".replace(".0", "").replace(".", ",")
def lembrete(segundos, texto=""):  # a IA usa este; a regra usa o relogio direto
    return relogio.lembrete(texto=texto if texto != "tempo esgotado" else "", segundos=int(segundos))
def hora(): a = datetime.datetime.now(); return f"{a.hour} e {a.minute:02d}." if a.minute else f"{a.hour} em ponto."
def data():
    a = datetime.datetime.now(); return f"{['segunda','terça','quarta','quinta','sexta','sábado','domingo'][a.weekday()]}, {a.day} de {['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'][a.month-1]}."
CLIMA_PT = {"haze": "névoa seca", "mist": "névoa", "fog": "neblina", "smoke": "fumaça", "dust": "poeira", "sand": "areia no ar", "clear": "céu limpo", "sunny": "ensolarado",
            "partly cloudy": "parcialmente nublado", "cloudy": "nublado", "overcast": "encoberto", "light rain": "chuva fraca", "rain": "chuva", "heavy rain": "chuva forte",
            "light drizzle": "garoa", "drizzle": "garoa", "patchy rain nearby": "chuva isolada por perto", "patchy rain possible": "possibilidade de chuva isolada",
            "thundery outbreaks possible": "possibilidade de trovoadas", "thunderstorm": "tempestade", "light rain shower": "pancada de chuva fraca"}
DIAS_CLIMA = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
def clima(quando="hoje", cidade=""):
    """Previsão pelo wttr.in (grátis, sem chave). Sem cidade na frase, usa a que o lugar.py achou."""
    import requests
    c = cidade or CFG.get("cidade", "")
    busca = c if cidade else CFG.get("cidade_ponto") or c  # o ponto no mapa não confunde cidades de mesmo nome
    d = None
    for vez in range(2):  # o site falha à toa de vez em quando: tenta mais uma
        try:
            r = requests.get("https://wttr.in/" + urllib.parse.quote(busca, safe=",") + "?format=j1&lang=pt", timeout=8)
            try: d = r.json(); d["weather"][0], d["current_condition"][0]; break
            except ValueError:  # cidade que ele não conhece volta como texto puro ("location not found"), não como JSON
                if cidade and "not found" in r.text[:200].lower(): return f"Não achei a cidade {cidade} no clima. Fala de novo só o nome dela."
                raise
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as e: print("[clima]", type(e).__name__); d = None; vez or time.sleep(0.6)
    if d is None: return "Não consegui ver o clima agora. O site da previsão não respondeu."
    i = {"hoje": 0, "amanha": 1, "depois": 2}.get(quando)
    if i is None: i = (DIAS_CLIMA.index(quando) - datetime.date.today().weekday()) % 7 if quando in DIAS_CLIMA else 0
    if i >= len(d["weather"]): return "Só consigo ver o clima até depois de amanhã."
    dia = d["weather"][i]; chuva = max(int(h["chanceofrain"]) for h in dia["hourly"])
    onde = f" em {c}" if c else ""
    chuva_txt = f", com {chuva} por cento de chance de chuva" if chuva >= 20 else ", sem chuva prevista"
    if i: return f"{('Amanhã', 'Depois de amanhã')[i - 1]}{onde}: máxima de {dia['maxtempC']} e mínima de {dia['mintempC']} graus{chuva_txt}."
    a = d["current_condition"][0]; desc = (a.get("lang_pt") or a["weatherDesc"])[0]["value"].strip().lower()
    desc = CLIMA_PT.get(desc, desc)  # o wttr.in às vezes não traduz
    return f"Agora{onde} faz {a['temp_C']} graus, {desc}. Hoje máxima de {dia['maxtempC']} e mínima de {dia['mintempC']}{chuva_txt}."

def status_pc():
    f = f"Processador em {psutil.cpu_percent(0.5):.0f} por cento"; tg, tc = sensores.temperaturas()
    if tc: f += f" e {tc} graus"
    f += f", memória em {psutil.virtual_memory().percent:.0f} por cento"
    try:
        g = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, creationflags=SEM_JANELA).stdout.split(",")
        f += f", placa de vídeo em {round(float(g[0]))} por cento e {round(float(g[1]))} graus"  # driver novo manda temperatura com casas decimais
    except (OSError, ValueError, IndexError): pass
    return f + "."
def area(cmd):
    if cmd == "copiar_selecao": return transferencia.copiar_selecao(em_jogo, lambda: tecla("ctrl+c"))
    return getattr(transferencia, cmd)()

# ---------- teclado (travado com jogo aberto, por causa de anti-cheat) ----------
TECLAS = {"enter": 13, "esc": 27, "escape": 27, "tab": 9, "espaco": 32, "ctrl": 17, "control": 17, "shift": 16, "alt": 18, "win": 91, "windows": 91, "delete": 46, "backspace": 8, "apagar": 8, "home": 36, "end": 35,
          "cima": 38, "baixo": 40, "esquerda": 37, "direita": 39, "printscreen": 44, "insert": 45, "pageup": 33, "pagedown": 34, **{f"f{i}": 111 + i for i in range(1, 25)}}
def tecla(combo):
    if em_jogo(): return "Tem jogo na tela, não mexo no teclado por causa do anti-cheat."
    vk = [TECLAS.get(p) or (ord(p.upper()) if len(p) == 1 and p.isalnum() else None) for p in norm(combo.replace("+", " ")).split()]
    if not vk or None in vk: return "Não conheço essa tecla."
    for v in vk: u32.keybd_event(v, 0, 0, 0)
    for v in reversed(vk): u32.keybd_event(v, 0, 2, 0)
    return ""
_MUDO = {"teclas": [], "timer": None, "alternou": False}
def mudo_chamada(ligar):
    """Muta a call (ex.: Discord) do "Ei Jarvis" até ele entender o pedido.
    Modo "alternar" (padrão; atalho "Ativar/desativar microfone"): aperta uma vez pra mutar e outra pra desmutar.
    Modo "segurar" (atalho "Pressionar para silenciar"): segura a tecla e solta. Trava: desfaz sozinho em 60 s."""
    if ligar and not CFG.get("mutar_chamada", True): return  # a pessoa desligou em Configurações (desmutar continua valendo, se já estava mutada)
    if str(CFG.get("mutar_chamada_modo") or "alternar") == "alternar": return _mudo_alternar(ligar)
    import atexit
    vk = []
    if ligar:
        teclas = str(CFG.get("mutar_chamada_teclas") or "").strip()
        if not teclas or _MUDO["teclas"]: return
        vk = [TECLAS.get(p) or (ord(p.upper()) if len(p) == 1 and p.isalnum() else None) for p in norm(teclas.replace("+", " ")).split()]
        if not vk or None in vk: return
        for v in vk: _manda_tecla(v, False)
        _MUDO["teclas"] = vk; print(f"[mudo] segurando {teclas} (call muda)")
        t = threading.Timer(60, lambda: mudo_chamada(False)); t.daemon = True; t.start(); _MUDO["timer"] = t
        if not _MUDO.get("atexit"): atexit.register(lambda: mudo_chamada(False)); _MUDO["atexit"] = True
    else:
        if _MUDO["timer"]: _MUDO["timer"].cancel(); _MUDO["timer"] = None
        if _MUDO["teclas"]: print("[mudo] soltei (call ouvindo de novo)")
        for v in reversed(_MUDO["teclas"]): _manda_tecla(v, True)
        _MUDO["teclas"] = []

COMO_ESTA = [None]  # quem sabe como o microfone da call está de verdade (o Discord conectado). None: ninguém sabe
_MUDO_TRAVA = threading.Lock()
def _mudo_alternar(ligar):
    """Fora do laço que ouve: perguntar pro Discord não pode atrasar o "pode falar". A trava mantém a ordem (muta, depois desmuta)."""
    t = threading.Thread(target=_alterna, args=(ligar,), daemon=True); t.start(); t.join(0.4)

def _call_muda():
    """True/False: o microfone da call está mudo ou aberto AGORA. None: não dá pra saber (sem o Discord conectado)."""
    try: return COMO_ESTA[0]() if COMO_ESTA[0] else None
    except Exception as e: print("[mudo] não deu pra ver no Discord:", type(e).__name__); return None

def _alterna(ligar):
    with _MUDO_TRAVA: _alterna_agora(ligar)

def _alterna_agora(ligar):
    teclas = str(CFG.get("mutar_chamada_teclas") or "").strip()
    vk = [TECLAS.get(p) or (ord(p.upper()) if len(p) == 1 and p.isalnum() else None) for p in norm(teclas.replace("+", " ")).split()] if teclas else []
    if not vk or None in vk: return
    if ligar == _MUDO["alternou"]: return  # já está como pedido (ex.: "Ei Jarvis" duas vezes): não inverte
    if _call_muda() is ligar:  # a tecla INVERTE: quem já estava mudo na call era desmutado bem na hora de falar com ele
        _MUDO["alternou"] = False; print("[mudo]", "você já estava mudo na call: não mexi" if ligar else "a call já estava ouvindo: não mexi")
        if _MUDO["timer"]: _MUDO["timer"].cancel(); _MUDO["timer"] = None
        return
    for v in vk: _manda_tecla(v, False); time.sleep(0.02)
    time.sleep(0.05)
    for v in reversed(vk): _manda_tecla(v, True); time.sleep(0.02)
    _MUDO["alternou"] = ligar; print(f"[mudo] apertei {teclas}: call {'muda' if ligar else 'ouvindo de novo'}")
    if _MUDO["timer"]: _MUDO["timer"].cancel(); _MUDO["timer"] = None
    if ligar:
        t = threading.Timer(60, lambda: _mudo_alternar(False)); t.daemon = True; t.start(); _MUDO["timer"] = t
        import atexit
        if not _MUDO.get("atexit"): atexit.register(lambda: _alterna(False)); _MUDO["atexit"] = True  # fechando, o Python não deixa mais abrir thread

def _manda_tecla(v, solta):
    """Aperta/solta uma tecla pelo CÓDIGO FÍSICO (scan code), como um teclado de verdade: app de jogo e de clipe costuma ler assim."""
    class KI(ctypes.Structure): _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("f", wintypes.DWORD), ("t", wintypes.DWORD), ("x", ctypes.c_size_t)]
    class IN(ctypes.Structure): _fields_ = [("type", wintypes.DWORD), ("ki", KI), ("pad", ctypes.c_ubyte * 8)]
    sc = u32.MapVirtualKeyW(v, 0)
    f = (2 if solta else 0) | (1 if v in {91, 92, 37, 38, 39, 40, 45, 46, 36, 35, 33, 34} else 0) | (8 if sc else 0)  # 8 = KEYEVENTF_SCANCODE
    e = IN(1, KI(0 if sc else v, sc, f, 0, 0)); u32.SendInput(1, ctypes.byref(e), ctypes.sizeof(IN))

def vks(teclas):
    """Códigos do Windows de "alt+f8". [] se tiver tecla que não conheço."""
    v = [TECLAS.get(p) or (ord(p.upper()) if len(p) == 1 and p.isalnum() else None) for p in norm(teclas.replace("+", " ")).split()]; return [] if None in v else v

def atalho(teclas, nome=""):
    """Atalho de voz que a PRÓPRIA pessoa cadastrou no launcher (ex.: "clipa" = Alt+F8 do Medal).
    Funciona em jogo (é pra isso que serve: clipe). Quem não quiser desliga "Funcionar durante jogos" no launcher.
    O que a IA pedir pra apertar continua bloqueado em jogo (função tecla), porque não foi a pessoa quem cadastrou."""
    if em_jogo() and not CFG.get("atalhos_em_jogo", True):
        return "Tem jogo na tela e os atalhos em jogo estão desligados no launcher."
    vk = vks(teclas)
    if not vk: return f"Não conheço a tecla do atalho {nome or teclas}."
    for v in vk: _manda_tecla(v, False); time.sleep(0.03)
    time.sleep(0.15)  # segura 150 ms: app de clipe que confere o teclado de tempos em tempos perde toque rápido (o Medal só grava longo com 1 s)
    for v in reversed(vk): _manda_tecla(v, True); time.sleep(0.03)
    print(f"[atalho] apertei {teclas} ({nome}){' com jogo na tela' if em_jogo() else ' (sem jogo em tela cheia: o app de clipe pode não estar gravando)'}")
    return ""

def digitar(texto):
    if em_jogo(): return "Tem jogo na tela, não mexo no teclado por causa do anti-cheat."
    class KI(ctypes.Structure): _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("f", wintypes.DWORD), ("t", wintypes.DWORD), ("x", ctypes.c_size_t)]
    class IN(ctypes.Structure): _fields_ = [("type", wintypes.DWORD), ("ki", KI), ("pad", ctypes.c_ubyte * 8)]
    b = texto.encode("utf-16-le")
    for c in (int.from_bytes(b[i:i + 2], "little") for i in range(0, len(b), 2)):
        for f in (4, 6): e = IN(1, KI(0, c, f, 0, 0)); u32.SendInput(1, ctypes.byref(e), ctypes.sizeof(IN))
        time.sleep(0.005)
    return ""
def tirar_print():
    r = ps("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; Add-Type '[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();' -Name D -Namespace W; [void][W.D]::SetProcessDPIAware(); "
       "$b=[Windows.Forms.SystemInformation]::VirtualScreen; $i=New-Object Drawing.Bitmap $b.Width,$b.Height; [Drawing.Graphics]::FromImage($i).CopyFromScreen($b.Location,[Drawing.Point]::Empty,$b.Size); "
       "$d=[Environment]::GetFolderPath('MyPictures')+'\\Jarvis'; [void](mkdir $d -Force); $i.Save($d+'\\print_'+(Get-Date -f 'yyyyMMdd_HHmmss')+'.png')")
    if "ERRO" in r: return "Não consegui tirar o print."
    try: arquivos.ULTIMO_SALVO[0] = max((arquivos.pasta(arquivos.IMAGENS) / "Jarvis").glob("print_*.png"), key=lambda x: x.stat().st_mtime)  # "onde salvou"
    except (ValueError, OSError, TypeError): pass
    return "Print salvo na pasta Imagens, Jarvis."

# ---------- PowerShell livre (só o cérebro usa) ----------
LEITURA = re.compile(r"^Get-(Process|Service|PSDrive|Volume|Date|ComputerInfo|NetIPAddress|NetAdapter|CimInstance|StartApps|HotFix)\b[^;&<>`$(){}|\n]*(\|\s*(Select|Sort|Measure|Format)-\w+[^;&<>`$(){}|\n]*)*$", re.I)
def powershell(comando, descricao=""): return ps(comando, 90)[:3000] or "ok"

def ar(cmd, valor=None):
    """Ar-condicionado LG (ThinQ)."""
    import lg
    return lg.controle(cmd, valor)

def copiar(texto):
    """Põe o texto na área de transferência (Ctrl+V cola)."""
    k32.GlobalAlloc.restype = ctypes.c_void_p; k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    k32.GlobalLock.restype = ctypes.c_void_p; k32.GlobalLock.argtypes = [ctypes.c_void_p]; k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u32.SetClipboardData.restype = ctypes.c_void_p; u32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]; u32.OpenClipboard.argtypes = [wintypes.HWND]
    dados = (texto + "\0").encode("utf-16-le")
    for _ in range(10):  # outro programa pode estar com a área de transferência aberta: tenta de novo
        if u32.OpenClipboard(None): break
        time.sleep(0.05)
    else: return False
    try:
        u32.EmptyClipboard(); h = k32.GlobalAlloc(0x0002, len(dados))  # GMEM_MOVEABLE
        p = k32.GlobalLock(h); ctypes.memmove(p, dados, len(dados)); k32.GlobalUnlock(h)
        return bool(u32.SetClipboardData(13, h))  # CF_UNICODETEXT; a partir daqui o Windows é dono da memória
    finally: u32.CloseClipboard()

def colado():
    """Texto que está na área de transferência (None se não for texto)."""
    k32.GlobalLock.restype = ctypes.c_void_p; k32.GlobalLock.argtypes = [ctypes.c_void_p]; k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u32.GetClipboardData.restype = ctypes.c_void_p; u32.OpenClipboard.argtypes = [wintypes.HWND]
    for _ in range(10):  # outro programa pode estar com ela aberta: tenta de novo, igual ao copiar()
        if not u32.IsClipboardFormatAvailable(13): return None  # imagem, arquivo ou nada: nem abre, pra não atrapalhar quem está copiando (o PrintScreen abre duas vezes seguidas)
        if u32.OpenClipboard(None): break
        time.sleep(0.05)
    else: return None
    try:
        h = u32.GetClipboardData(13)
        if not h: return None
        p = k32.GlobalLock(h)
        try: return ctypes.wstring_at(p)
        finally: k32.GlobalUnlock(h)
    finally: u32.CloseClipboard()

NAVEGADORES = {"brave.exe", "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "vivaldi.exe", "arc.exe"}
MEET = re.compile(r"\b([a-z]{3}-[a-z]{4}-[a-z]{3})\b")
_UIA = {}
def _barra_de_endereco(h):
    """Endereço da aba ativa de uma janela do Brave/Chrome/Edge, lido pela acessibilidade do Windows (sem apertar tecla nenhuma)."""
    try:
        import comtypes, comtypes.client
        try: comtypes.CoInitialize()
        except OSError: pass
        if "uia" not in _UIA:
            comtypes.client.GetModule("UIAutomationCore.dll")
            from comtypes.gen.UIAutomationClient import CUIAutomation, IUIAutomation, IUIAutomationValuePattern
            _UIA["uia"] = comtypes.client.CreateObject(CUIAutomation._reg_clsid_, interface=IUIAutomation); _UIA["vp"] = IUIAutomationValuePattern
        uia = _UIA["uia"]
        e = uia.ElementFromHandle(h).FindFirst(4, uia.CreatePropertyCondition(30003, 50004))  # 1º campo de texto: a barra de endereço
        return e.GetCurrentPattern(10002).QueryInterface(_UIA["vp"]).CurrentValue if e else None
    except Exception as ex: print("[meet] barra de endereço:", repr(ex)); return None

def _codigos_meet():
    """Códigos de sala do Meet abertos agora: no título (Chrome) e na barra de endereço das janelas de navegador com Meet."""
    achados = {}
    for h, t, p in janelas():
        for c in MEET.findall(t): achados[c] = "pelo título da aba"
        if p.lower() in NAVEGADORES and "meet" in t.lower():
            for c in re.findall(r"meet\.google\.com/([a-z]{3}-[a-z]{4}-[a-z]{3})", _barra_de_endereco(h) or ""): achados[c] = "pela barra de endereço"
    return achados

def reuniao(espera=25.0):
    """Reunião nova no Google Meet (meet.google.com/new, na sua conta do navegador) e o link copiado.
    Acha o código: título da aba -> barra de endereço (acessibilidade) -> Ctrl+L/Ctrl+C (só com o navegador na frente e sem jogo)."""
    antes = set(_codigos_meet())
    os.startfile("https://meet.google.com/new")
    ini = time.time(); fim = ini + espera; tentou_teclas = False; viu_meet = False
    while time.time() < fim:
        time.sleep(0.4)
        for c, onde in _codigos_meet().items():
            if c not in antes:
                link = f"https://meet.google.com/{c}"; print(f"[meet] {link} ({onde})")
                return "Reunião criada. O link está copiado, é só colar." if copiar(link) else f"Reunião criada, mas não consegui copiar. O código é {' '.join(c)}."
        viu_meet = viu_meet or any("meet" in t.lower() and p.lower() in NAVEGADORES for _, t, p in janelas())
        if not tentou_teclas and time.time() - ini > 8:  # último recurso: copia o endereço da aba do Meet que está na frente
            h = u32.GetForegroundWindow(); n = u32.GetWindowTextLengthW(h); b = ctypes.create_unicode_buffer(n + 1); u32.GetWindowTextW(h, b, n + 1)
            pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            try: proc = psutil.Process(pid.value).name().lower()
            except psutil.Error: proc = ""
            if proc in NAVEGADORES and "meet" in b.value.lower() and not em_jogo():
                tentou_teclas = True
                for combo in ("ctrl+l", "ctrl+c"): tecla(combo); time.sleep(0.2)
                tecla("esc"); m = re.search(r"meet\.google\.com/([a-z]{3}-[a-z]{4}-[a-z]{3})", colado() or "")
                if m and m.group(1) not in antes:
                    print(f"[meet] https://meet.google.com/{m.group(1)} (pela barra, com Ctrl+L)"); copiar(f"https://meet.google.com/{m.group(1)}")
                    return "Reunião criada. O link está copiado, é só colar."
    print(f"[meet] não achei o código em {espera:.0f} s (aba do Meet aberta: {viu_meet})")
    if viu_meet: return "Abri a reunião no navegador, mas não consegui pegar o link. Copia da barra de endereço."
    return "Abri o Meet, mas não peguei o link. Se ele pediu login, entra na sua conta Google e me pede de novo."

import cambio, discord_local
COMO_ESTA[0] = lambda: discord_local.microfone_mudo(CFG.get("discord_client_id"))
FUNCOES = {"discord": lambda **a: discord_local.comando(CFG, **a), "cotacao": cambio.cotacao, "reuniao": reuniao, "atalho": atalho, "ar": ar, "abrir": abrir, "fechar": fechar, "pesquisar": pesquisar, "youtube": youtube, "site": site, "tocar": tocar, "spotify": spotify_cmd,"midia": midia, "tocando_agora": tocando_agora, "volume": volume, "mudo": mudo, "janela": janela, "print": tirar_print,
           "digitar": digitar, "tecla": tecla, "bloquear": bloquear, "suspender": suspender, "desligar": desligar, "reiniciar": reiniciar, "sair_da_conta": sair_da_conta, "cancelar": cancelar,
           "esvaziar_lixeira": esvaziar_lixeira, "lembrete": lembrete, "relogio": relogio.comando, "sensor": sensores.comando, "nota": notas.comando, "area": area, "arquivo": arquivos.comando, "organizar": organiza.comando, "diario": diario.comando, "spike": spike.comando, "hora": hora, "data": data, "status_pc": status_pc, "clima": clima, "powershell": powershell}

def pergunta_antes(acao, args, do_cerebro=False):
    """Devolve a pergunta de confirmação, ou None se pode ir direto."""
    if acao in ("desligar", "reiniciar", "sair_da_conta") and CFG["confirmar_desligar"]: return {"desligar": "Desligar o PC", "reiniciar": "Reiniciar o PC", "sair_da_conta": "Sair da conta"}[acao] + ", confirma?"
    if acao == "esvaziar_lixeira": return "Esvaziar a lixeira apaga de vez. Confirma?"
    if acao == "organizar" and args.get("cmd") != "desfazer": return organiza.pergunta(args.get("pasta") or "")
    if acao == "nota" and args.get("qual") == "todas": return "Apagar todas as anotações? Confirma?"
    if acao == "arquivo" and args.get("cmd") == "ultimo" and args.get("acao") == "abrir":
        p = arquivos.ultimo_download()
        if p and arquivos.perigoso(p): return f"O último download é um programa, {p.name}. Abrir mesmo?"
    if acao == "fechar" and args.get("forcar"): return f"Forçar o fechamento de {args['nome']}? O que não foi salvo se perde."
    if do_cerebro and acao in ("digitar", "tecla"): return f"Vou {'digitar' if acao == 'digitar' else 'apertar'} {args.get('texto') or args.get('combo')}. Confirma?"
    if acao == "powershell" and not LEITURA.match(args.get("comando", "").strip()): return f"Preciso rodar um comando: {args.get('descricao') or 'sem descrição'}. Tá escrito na tela. Confirma?"
    return None
