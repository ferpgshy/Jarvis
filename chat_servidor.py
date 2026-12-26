"""A porta do chat: um servidor que só existe dentro deste PC (127.0.0.1) e só conversa com a janela que o próprio Jarvis abriu.
Quem protege: código de entrada que vale uma vez e 60 s, cookie que o JavaScript não lê, conferência de Host e Origin (site nenhum aberto no
navegador consegue falar com ele) e uma política que não deixa a página carregar nem mandar nada pra fora."""
import http.server, json, os, pathlib, re, secrets, shutil, socket, subprocess, threading, time, urllib.parse, webbrowser
import agentes_chat, arquivos, ponte, caixa, caminhos, catalogo, chat, chefe, conhecer, conversas, estudio, leitura, memoria, meu_pc, mcp_cliente as mcp, navegador, nome_usuario, palco, previa_longe, qr, recomenda, skills, voz_longe, web
from cerebro import sem_acento as sa

AQUI = pathlib.Path(__file__).resolve().parent / "janela_chat"
_E = {"srv": None, "porta": 0, "segredo": "", "bilhetes": {}, "abrir": None, "vivo": None, "pulsos": 0.0, "marcado": ""}; _T = threading.Lock()
TIPOS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml"}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; frame-src http://localhost:* http://*.localhost:*; media-src blob:; connect-src 'self'; manifest-src 'self'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
AJUSTES = {"chat_recomenda_skill": bool, "chat_memoria": bool, "chat_memoria_sozinho": bool, "chat_voz": bool, "busca_navegador": bool, "chat_modo": lambda v: v if v in ("rapido", "pensar") else "rapido"}
POSTS, GETS = {}, {}; CRUS = tuple("/api/" + x for x in ponte.CRUS)  # estes recebem o arquivo puro, não JSON
LONGE = chat.LONGE
def de_longe(): return getattr(LONGE, "id", "")


class Erro(Exception):
    def __init__(self, m, codigo=400): super().__init__(m); self.codigo = codigo

def _tipo_do(b):
    """O que é o arquivo, pelo começo dele: (tipo pro navegador, fim do nome)"""
    return ("image/png", ".png") if b[:4] == b"\x89PNG" else ("video/mp4", ".mp4") if b[4:8] == b"ftyp" else ("video/webm", ".webm") if b[:4] == b"\x1aE\xdf\xa3" else ("image/jpeg", ".jpg")
def rota(onde, nome):
    def f(fn): onde[nome] = fn; return fn
    return f


class Pedido(http.server.BaseHTTPRequestHandler):
    server_version = "Jarvis"; sys_version = ""; timeout = 60
    def log_message(self, *a): pass

    def _cabeca(self, codigo, tipo, tam=None, **extra):
        self.send_response(codigo); self.send_header("Content-Type", tipo)
        for k, v in {"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin", "Cross-Origin-Opener-Policy": "same-origin", "X-Frame-Options": "DENY",
                     "Permissions-Policy": "camera=(), microphone=(), geolocation=()", "Cache-Control": "no-store", **extra}.items(): self.send_header(k.replace("_", "-"), v)
        if tam is not None: self.send_header("Content-Length", str(tam))
        self.end_headers()
    def _json(self, d, codigo=200): b = json.dumps(d, ensure_ascii=False).encode(); self._cabeca(codigo, "application/json; charset=utf-8", len(b)); self.wfile.write(b)

    def _e_daqui(self):
        """Host tem que ser este endereço (barra site que aponta o nome dele pra 127.0.0.1); Origin, se veio, também (barra outro site)."""
        eu = f"127.0.0.1:{_E['porta']}"
        return self.headers.get_all("Host") == [eu] and self.headers.get("Origin", "http://" + eu) == "http://" + eu and self.headers.get("Sec-Fetch-Site", "same-origin") in ("same-origin", "none")
    def _entrou(self):
        c = dict(x.strip().split("=", 1) for x in (self.headers.get("Cookie") or "").split(";") if "=" in x)
        return bool(_E["segredo"]) and secrets.compare_digest(c.get("jarvis_chat", "").encode(), _E["segredo"].encode())

    def _pode_de_longe(self, u):
        """O que veio pelo site só alcança o que está na lista dele. A ponte já confere; aqui é a segunda tranca."""
        LONGE.id = self.headers.get("X-Jarvis-Longe") or ""
        if LONGE.id and u.path[5:] not in (ponte.GET_LONGE if self.command == "GET" else ponte.POST_LONGE): raise Erro("Isso só dá pra fazer na janela do Jarvis, no PC.", 403)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        try:
            if not self._e_daqui(): raise Erro("não", 403)
            if u.path == "/entrar":
                if not usa_bilhete(q.get("b", "")): raise Erro("Esse convite já foi usado. Abre o chat pelo Jarvis de novo.", 403)
                para = "/" + ("#" + q["ir"] if re.fullmatch(r"c\d+|memoria|conhecer|p\d+|ferramentas|remoto|code", q.get("ir", "")) else "")
                self._cabeca(303, "text/plain", 0, Location=para, Set_Cookie=f"jarvis_chat={_E['segredo']}; HttpOnly; SameSite=Strict; Path=/"); return
            if not self._entrou(): raise Erro("Abre o chat pelo Jarvis: ícone perto do relógio, launcher, ou fala \"Ei Jarvis, abre o chat\".", 403)
            self._pode_de_longe(u)
            if u.path.startswith("/api/"):
                f = GETS.get(u.path[5:])
                if not f: raise Erro("não tem", 404)
                r = f(q)
                if isinstance(r, bytes): self._cabeca(200, _tipo_do(r)[0], len(r)); self.wfile.write(r)
                else: self._json(r)
                return
            nome = "index.html" if u.path == "/" else u.path[1:]
            if not re.fullmatch(r"[a-z]+\.(?:html|css|js|svg)", nome) or not (AQUI / nome).is_file(): raise Erro("não tem", 404)
            b = (AQUI / nome).read_bytes(); self._cabeca(200, TIPOS[pathlib.Path(nome).suffix], len(b)); self.wfile.write(b)
        except Erro as e: self._erro(e)
        except (BrokenPipeError, ConnectionError): pass
        except Exception as e: print("[chat] pedido:", repr(e)); chat.GANCHO["erro"](chat.sem_conteudo(e) if u.path.startswith("/api/code/") else e, "chat: " + u.path); self._erro(Erro("Deu ruim aqui dentro.", 500))

    def _erro(self, e):
        try:
            if self.path.startswith("/api/"): self._json({"erro": str(e)}, e.codigo)
            else:
                b = ("<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Chat do Jarvis</title><body><p>" + str(e).replace("<", "")).encode(); self._cabeca(e.codigo, TIPOS[".html"], len(b)); self.wfile.write(b)
        except (BrokenPipeError, ConnectionError): pass

    def do_POST(self):
        u = urllib.parse.urlsplit(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        n = self.headers.get("Content-Length", ""); corpo = self.rfile.read(int(n)) if n.isdigit() and int(n) <= 65536 else None  # lido antes de negar: senão o Windows derruba a ligação e a janela não vê o motivo
        try:
            if not self._e_daqui() or self.headers.get("X-Jarvis") != "1": raise Erro("não", 403)
            if not self._entrou(): raise Erro("Abre o chat pelo Jarvis de novo.", 403)
            self._pode_de_longe(u); f = POSTS.get(u.path[5:]) if u.path.startswith("/api/") else None
            if not f: raise Erro("não tem", 404)
            maximo = leitura.LIMITE + 1024 if u.path in CRUS else 2_000_000
            if not n.isdigit(): raise Erro("faltou o tamanho", 411)
            if int(n) > maximo: raise Erro("Esse arquivo passa de 25 MB. Divide ele e manda a parte que importa.", 413)
            if corpo is None: corpo = self.rfile.read(int(n))
            if u.path in CRUS: self._json(f(q, corpo)); return
            try: d = json.loads(corpo or b"{}")
            except ValueError: raise Erro("isso não é JSON")
            if not isinstance(d, dict): raise Erro("isso não é JSON")
            if u.path in ("/api/manda", "/api/refaz", "/api/assiste", "/api/continua", "/api/viva", "/api/code/modelo"): self._ao_vivo(f, d); return
            self._json(f(d) or {"ok": True})
        except Erro as e: self._erro(e)
        except (leitura.NaoDeu, skills.NaoDeu, mcp.NaoDeu, navegador.NaoDeu, catalogo.NaoDeu, previa_longe.NaoDeu, estudio.NaoDeu) as e: self._erro(Erro(str(e), 422))
        except (BrokenPipeError, ConnectionError): pass
        except (KeyError, TypeError, ValueError) as e: print("[chat] pedido torto:", u.path, type(e).__name__); self._erro(Erro("pedido incompleto"))
        except Exception as e: print("[chat] pedido:", repr(e)); chat.GANCHO["erro"](chat.sem_conteudo(e) if u.path.startswith("/api/code/") else e, "chat: " + u.path); self._erro(Erro("Deu ruim aqui dentro.", 500))

    def _ao_vivo(self, f, d):
        """Uma linha de JSON por novidade, na hora que acontece."""
        self.close_connection = True; comecou = []
        def emite(x):
            if not comecou: comecou.append(1); self._cabeca(200, "application/x-ndjson; charset=utf-8", Connection="close")
            self.wfile.write(json.dumps(x, ensure_ascii=False).encode() + b"\n"); self.wfile.flush()
        f(d, emite)


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads = True; request_queue_size = 128; allow_reuse_address = False  # fila de 5 (a de fábrica): o Windows derrubava pedido quando a janela abria tudo de uma vez. no Windows, "reusar" deixaria outro programa sentar na mesma porta
    def server_bind(self): self.socket.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_EXCLUSIVEADDRUSE", ~socket.SO_REUSEADDR), 1); super().server_bind()
    def handle_error(self, *a): pass


def ligar():
    """Liga na primeira vez que precisa. A mesma porta e o mesmo cookie depois de reiniciar: a janela aberta volta sozinha."""
    with _T:
        if _E["srv"]: return _E["porta"]
        arq = chat._PASTA[0] / "porta.json"; arq.parent.mkdir(parents=True, exist_ok=True)
        try: g = json.loads(arq.read_text("utf-8")); porta, seg = int(g["porta"]), str(g["segredo"])
        except Exception: porta, seg = 0, ""
        if len(seg) < 40: seg = secrets.token_urlsafe(32)
        for p in (porta, 0):
            try: srv = Servidor(("127.0.0.1", p), Pedido); break
            except OSError: continue
        _E.update(srv=srv, porta=srv.server_address[1], segredo=seg); arq.write_text(json.dumps({"porta": _E["porta"], "segredo": seg}), "utf-8")
        threading.Thread(target=srv.serve_forever, args=(0.1,), daemon=True, name="chat").start(); print(f"[chat] ligado só neste PC, porta {_E['porta']}"); return _E["porta"]

def desligar():
    with _T:
        if _E["srv"]: _E["srv"].shutdown(); _E["srv"].server_close(); _E["srv"] = None

def bilhete():
    b = secrets.token_urlsafe(24); agora = time.time()
    with _T: _E["bilhetes"] = {k: v for k, v in _E["bilhetes"].items() if v > agora}; _E["bilhetes"][b] = agora + 60
    return b
def usa_bilhete(b):
    with _T: return _E["bilhetes"].pop(b, 0) > time.time()
def endereco(ir=""): return f"http://127.0.0.1:{ligar()}/entrar?b={bilhete()}" + (f"&ir={ir}" if ir else "")


# ---------- a janela ----------
def _edge():
    for p in (r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe", r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"):
        p = os.path.expandvars(p)
        if os.path.exists(p): return p
    return shutil.which("msedge")

def _janelas():
    """(a janela do Jarvis, se o chat já está carregado nela, a janela do Edge no PC sem WebView2). 0 no que não está aberto."""
    import ctypes
    from ctypes import wintypes as W
    u = ctypes.WinDLL("user32"); nossa, edge = [], []; P = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM); u.GetPropW.restype = ctypes.c_void_p; u.GetPropW.argtypes = [W.HWND, W.LPCWSTR]
    u.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]; u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
    def ve(h, _):
        if not u.IsWindowVisible(h): return True
        p = u.GetPropW(h, "JarvisJanela")  # a própria janela se marca: 1 aberta, 2 com o chat carregado
        if p: nossa.append((h, p == 2)); return True
        t, c = ctypes.create_unicode_buffer(80), ctypes.create_unicode_buffer(40); u.GetWindowTextW(h, t, 80); u.GetClassNameW(h, c, 40)
        if t.value.startswith("Chat do Jarvis") and c.value.startswith("Chrome_WidgetWin"): edge.append(h)
        return True
    u.EnumWindows(P(ve), 0); h, tem = nossa[0] if nossa else (0, False); return h, tem, edge[0] if edge else 0

def janela():
    """A janela onde o chat está carregado (0 se em nenhuma)."""
    h, tem, edge = _janelas(); return h if tem else edge

def _entrega(h, url):
    """Manda o convite pra janela do Jarvis (vazio: o chat já está nela, é só mostrar). -> 1 abriu, 3 o PC não tem WebView2, 0 não deu."""
    import ctypes
    from ctypes import wintypes as W
    class Pacote(ctypes.Structure): _fields_ = [("tipo", ctypes.c_size_t), ("bytes", W.DWORD), ("dados", ctypes.c_wchar_p)]
    u = ctypes.WinDLL("user32"); r = ctypes.c_size_t(0); p = Pacote(0x4A31, len(url) * 2, url); u.AllowSetForegroundWindow(-1)  # quem vem pra frente é ela
    u.SendMessageTimeoutW.argtypes = [W.HWND, W.UINT, W.WPARAM, ctypes.c_void_p, W.UINT, W.UINT, ctypes.c_void_p]
    return r.value if u.SendMessageTimeoutW(h, 0x4A, 0, ctypes.byref(p), 2, 4000, ctypes.byref(r)) else 0

def abrir(ir=""):
    """Abre o chat dentro da janela do Jarvis, indo direto pra uma conversa se pedirem. Só existe uma janela: aberta, troca de página; fechada, abre."""
    ligar(); chat.disco(); h, tem, edge = _janelas()
    if edge: import ctypes; _E["abrir"] = ir or None; u = ctypes.WinDLL("user32"); u.ShowWindow(edge, 9) if u.IsIconic(edge) else None; u.SetForegroundWindow(edge); return "Abrindo o chat."
    if h:
        r = _entrega(h, "" if tem else endereco(ir))
        if r == 0 and tem: r, tem = _entrega(h, endereco(ir)), False  # dizia que estava carregado e não estava
        if r == 1: _E["abrir"] = (ir or None) if tem else None; return "Abrindo o chat."
        if r == 3: return _pelo_edge(ir)
    lanc = pathlib.Path(os.environ.get("JARVIS_LAUNCHER") or chat._PASTA[0].parent.parent / "Jarvis-Launcher.exe")
    if not lanc.exists(): return _pelo_edge(ir)
    try: p = subprocess.Popen([str(lanc), "/chat"], cwd=str(lanc.parent), env={**os.environ, "JARVIS_CHAT": endereco(ir)}, creationflags=0x00000008 | 0x00000200, close_fds=True)  # o convite vai pela variável de ambiente: não aparece na lista de tarefas
    except OSError as e: print("[chat] janela:", repr(e)); return _pelo_edge(ir)
    threading.Thread(target=_vigia, args=(p, ir), daemon=True).start(); return "Abrindo o chat."

def _vigia(p, ir):
    """O launcher não conseguiu (PC sem WebView2): abre pelo Edge. Conseguiu: some o perfil da janela antiga, que chegava a centenas de MB."""
    try: r = p.wait(20)
    except subprocess.TimeoutExpired: r = None
    if r in (2, 3): print("[chat] sem o WebView2 neste PC: abri pelo Edge"); _pelo_edge(ir)
    elif r is None: shutil.rmtree(chat._PASTA[0] / "janela", ignore_errors=True)

def _pelo_edge(ir=""):
    """O jeito antigo: uma janela do Edge sem abas."""
    exe = _edge(); url = endereco(ir)
    if not exe: webbrowser.open(url); return "Abrindo o chat no navegador."
    perfil = chat._PASTA[0] / "janela"  # perfil separado: a janela do chat não enxerga os sites nem as contas do seu navegador
    subprocess.Popen([exe, "--app=" + url, f"--user-data-dir={perfil}", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--disable-extensions", "--disable-background-mode", "--disable-features=msImplicitSignin,msEdgeSidebarV2", "--window-size=1320,880"],
                     creationflags=0x00000008 | 0x00000200, close_fds=True)
    return "Abrindo o chat."


# ---------- o que a janela pede ----------
def _msg(m): return {"id": m["id"], "papel": m["papel"], "texto": m["texto"], "extra": json.loads(m["extra"] or "{}"), "quando": m["quando"]}
def _onde():
    try: import cerebro; lugar = chat.onde(); cerebro_ok = chat.CFG.get("cerebro") == "local"; nome = cerebro.ficha(chat.CFG)["nome"]
    except Exception: lugar, cerebro_ok, nome = "cpu", False, ""
    return {"lugar": lugar, "jogo": bool(chat.GANCHO["jogo"]()), "ia": cerebro_ok, "modelo": nome, "busca": web.configurou()}
def _id(v): return chat.acha(v)
def _proj(v): return int(v) if v not in (None, "", 0) else None

@rota(GETS, "tudo")
def _tudo(q):
    b = chat.disco(); palco.retoma_tudo()
    return {"nome": chat.CFG.get("nome_usuario") or "", "andando": palco.andando(), "projetos": b.projetos(), "conversas": b.conversas(), "memorias": len(b.memorias()), "remoto": ponte.resumo(), "conhecer": conhecer.estado(b, chat.CFG.get("chat_memoria", True)), "cores": conversas.CORES, "ajustes": {k: chat.CFG.get(k, {"chat_modo": "rapido"}.get(k, True)) for k in AJUSTES}, "onde": _onde(), "mudou": b.mudou,
            "agentes": [{k: a[k] for k in ("id", "nome", "descricao", "cor", "metodo", "chave", "avatar")} for a in b.agentes()], "skills": [{k: s[k] for k in ("id", "nome", "descricao")} for s in skills.lista() if s["ligada"]]}
@rota(GETS, "pulso")
def _pulso(q):
    _E["pulsos"] = time.time(); ir, _E["abrir"] = _E["abrir"], None; palco.retoma_tudo()
    v, _E["vivo"] = _E["vivo"], None  # "vamos conversar" por voz: vale por pouco tempo, pra não ligar o microfone de surpresa se a janela só abrir bem depois
    return {"mudou": chat.disco().mudou, "abrir": ir, "vivo": v[0] if v and time.time() - v[1] < 40 else None, "onde": _onde(), "andando": palco.andando(), "esperando": palco.esperando(), "ponte": ponte.AGORA[0].pedido() if ponte.AGORA[0] else None, "remoto": ponte.resumo()}
def pulso_longe(): return {"mudou": chat.disco().mudou, "onde": _onde(), "andando": palco.andando(), "esperando": palco.esperando()}  # só olha: o que é da janela daqui (abrir numa conversa, ligar o microfone) continua sendo dela
@rota(GETS, "conversa")
def _conversa(q):
    b, i, t = _id(q["id"]); c = b.conversa(i)
    if not c: raise Erro("Essa conversa não existe mais.", 404)
    return {**c, "id": q["id"] if t else i, "temp": t, "andando": bool(palco.agora(f"t{i}" if t else i)), "mensagens": [_msg(m) for m in b.mensagens(i)], "arquivos": b.arquivos(None, i), **({"equipe": [chefe.ficha(b, x) for x in b.tarefas(i) if x["estado"] != "tirada"]} if c["chefe"] else {})}
@rota(GETS, "projeto")
def _projeto(q):
    b = chat.disco(); p = b.projeto(int(q["id"]))
    if not p: raise Erro("Esse projeto não existe mais.", 404)
    minhas = {s["id"]: s for s in skills.lista()}
    return {**p, "conversas": b.conversas(p["id"]), "arquivos": b.arquivos(p["id"]), "memorias": [memoria.pra_tela(m) for m in b.memorias(p["id"]) if m["projeto"] == p["id"]],
            "skills": [{k: minhas[i][k] for k in ("id", "nome", "descricao", "ligada")} for i in p["skills"] if i in minhas], **(code_servidor.do_projeto(p) if p["pasta"] else {})}
@rota(GETS, "rapido")
def _rapido(q):
    """O texto que a pessoa marcou antes de chamar o chat rápido. Entrega uma vez só."""
    t, _E["marcado"] = _E["marcado"], ""; b = chat.disco(); return {"marcado": t, "nome": chat.CFG.get("nome_usuario") or "", "projetos": b.projetos(), "onde": _onde()}
@rota(POSTS, "guarda")
def _guarda(d):
    """Botão "Guardar no projeto" do chat rápido: a conversa vai pra dentro dele."""
    b, i, _ = _id(d["conversa"]); p = _proj(d.get("projeto"))
    if not p: raise Erro("Esse projeto não existe mais.", 404)
    _pode_mover(b, i, p); b.muda_conversa(i, projeto=p)
def _pode_mover(b, i, p):
    """Conversa do chat vai pra projeto do chat. A sessão do Code é da pasta dela, e o projeto da pasta só tem sessão do Code."""
    x = b.projeto(p) if p else None
    if p and not x: raise Erro("Esse projeto não existe mais.", 404)
    if (b.conversa(i) or {}).get("chefe"): raise Erro("O chat pai fica no projeto dele.", 422)
    if (b.conversa(i) or {}).get("pasta"): raise Erro("Essa sessão do Code fica no projeto da pasta dela.", 422)
    if x and x["pasta"]: raise Erro("Esse projeto é de uma pasta do Code. Começa uma sessão nova nele.", 422)
@rota(POSTS, "abre")
def _abre(d): abrir(f"c{int(d['conversa'])}" if d.get("conversa") else "")
@rota(GETS, "memorias")
def _memorias(q): return {"memorias": sorted((memoria.pra_tela(m) for m in chat.disco().memorias()), key=lambda m: (-m["nota"], -m["quando"]))}
@rota(GETS, "busca")
def _busca(q): return {"achados": chat.disco().procura(q.get("q", "")[:200])}
@rota(GETS, "imagem")
def _imagem(q):
    b, i, _ = _id(q["id"]); x = b.imagem(i)
    if not x: raise Erro("não tem", 404)
    return x
@rota(POSTS, "imagem/salva")
def _i_salva(d):
    """O "Salvar" de uma imagem da conversa: vai pra Downloads da pessoa. Nunca por cima de um arquivo que já está lá."""
    b, i, _ = _id(d["id"]); x = b.imagem(i)
    if not x: raise Erro("Essa imagem não está mais guardada.", 404)
    nome = re.sub(r"[\x00-\x1f\\/:*?\"<>|]", "_", pathlib.PurePath(b.arquivo(i)["nome"]).stem).strip(" .")[:80].rstrip(" ."); casa = arquivos.downloads()
    if not nome or re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", nome.split(".")[0].strip()): nome = "imagem"
    for n in range(1, 1000):
        p = casa / (nome + (f" ({n})" if n > 1 else "") + _tipo_do(x)[1])
        try:
            with open(p, "xb") as f: f.write(x)
            return {"nome": p.name}
        except FileExistsError: continue
        except OSError: break
    raise Erro("Não consegui salvar na pasta Downloads.", 422)

# ---------- criar imagem e vídeo ----------
@rota(GETS, "estudio")
def _estudio(q): return {**estudio.situacao(), "cpu": chat.placa.modo(chat.CFG) == "cpu"}
@rota(POSTS, "estudio/baixa")
def _e_baixa(d): estudio.baixa(str(d.get("qual"))); return estudio.situacao()
@rota(POSTS, "estudio/para")
def _e_para(d): estudio.para_de_baixar()
@rota(POSTS, "estudio/tira")
def _e_tira(d): estudio.tira("video" if d.get("qual") == "video" else "imagem"); return estudio.situacao()

@rota(POSTS, "manda")
def _manda(d, emite): _pedido(d)[1].assiste(emite)
def _pedido(d, falado=False, longe=None):
    """Uma mensagem da pessoa, digitada ou falada, vira um trabalho andando. -> (o endereço da conversa, o palco dele)"""
    longe = de_longe() if longe is None else longe; texto = str(d.get("texto") or "").strip()[:20_000]; arqs = d.get("arquivos") or []
    if not texto and not arqs: raise Erro("Escreve alguma coisa.")
    if d.get("conversa"): b, c, t = _id(d["conversa"])
    else:
        t = bool(d.get("temp")); b = chat.temp() if t else chat.disco(); p = None if t else b.projeto(_proj(d.get("projeto")) or 0)
        if p and p["pasta"]: d = {**d, "pasta": p["pasta"]}
        pc, cc = code_servidor.prepara(d) if d.get("pasta") else ("", ""); c = b.nova_conversa(projeto=b.projeto_da_pasta(pc) if pc and not t else p["id"] if p and not pc else None, pasta=pc, code=cc)
        if d.get("skill") and not pc: b.muda_conversa(c, skill=str(d["skill"]))
    if not b.conversa(c): raise Erro("Essa conversa não existe mais.", 404)
    ids = [_id(a)[1] for a in arqs if _id(a)[2] == t][:10]
    if d.get("desde"):  # "Voltar pra cá": a mensagem escolhida e as de depois saem, e esta entra no lugar
        ms = b.mensagens(c); k = _id(d["desde"])[1]
        if not any(m["id"] == k and m["papel"] == "eu" for m in ms): raise Erro("Essa mensagem não existe mais.", 404)
        for m in ms:
            if m["id"] >= k: b.apaga_mensagem(m["id"])
    ag = chat.disco().agente(int(d["agente"])) if d.get("agente") else None; b.agente_da_conversa(c, ag["id"] if ag else None)
    pub = f"t{c}" if t else c
    def faz(p): LONGE.id = longe; p.emite({"t": "conversa", "id": pub}); chat.responde(b, c, texto, ids, "pensar" if d.get("modo") == "pensar" else "rapido", p.emite, marcado=str(d.get("marcado") or ""), ag=ag, pode=d.get("janela") is True, alguem=p.alguem, falado=falado)
    return pub, _no_palco(pub, faz)
def _no_palco(id, faz, emite=None):
    """O trabalho anda por conta própria, e esta ligação só assiste: a janela fechou, ele continua."""
    try: p = palco.comeca(id, faz)
    except palco.Ocupado: raise Erro("Ainda estou respondendo nesta conversa. Espera acabar, ou clica em parar.", 409)
    if emite: p.assiste(emite)
    return p
@rota(POSTS, "assiste")
def _assiste(d, emite):
    """Abriu uma conversa que está no meio de uma resposta: mostra tudo até aqui e segue ao vivo."""
    p = palco.agora(d["conversa"])
    if not p: raise Erro("Já acabou.", 404)
    p.assiste(emite)
@rota(POSTS, "continua")
def _continua(d, emite):
    """O botão Continuar: o pedido que parou no meio segue de onde estava."""
    try: p = palco.continua(int(d["conversa"]))
    except palco.Ocupado: p = palco.agora(d["conversa"])
    if not p: raise Erro("Não tem mais o que continuar aqui. Me pede de novo.", 404)
    p.assiste(emite)
@rota(POSTS, "refaz")
def _refaz(d, emite):
    b, c, _ = _id(d["conversa"]); ms = b.mensagens(c); eu = next((m for m in reversed(ms) if m["papel"] == "eu"), None)
    if not eu: raise Erro("Não tem o que refazer.")
    if palco.agora(d["conversa"]): raise Erro("Ainda estou respondendo nesta conversa.", 409)
    if any(json.loads(m["extra"]).get("fez") for m in ms if m["id"] > eu["id"]) or any(k.get("tipo") == "feito" or k.get("estado") in ("feito", "guardada") for m in ms if m["id"] > eu["id"] for k in json.loads(m["extra"]).get("cartoes", [])): raise Erro("Essa resposta já mexeu em alguma coisa. Manda o pedido de novo se quiser repetir.")
    for m in ms:
        if m["id"] > eu["id"]: b.apaga_mensagem(m["id"])
    ex = json.loads(eu["extra"]); b.andando_tira(c); longe = de_longe()
    _no_palco(d["conversa"], lambda p: (setattr(LONGE, "id", longe), chat.responde(b, c, eu["texto"], ex.get("arquivos", []), "pensar" if d.get("modo") == "pensar" else "rapido", p.emite, id_eu=eu["id"], marcado=ex.get("marcado", ""), ag=chat.disco().agente(b.conversa(c)["agente"] or 0), pode=d.get("janela") is True, alguem=p.alguem)), emite)
def _faz_quem_esperava():
    """O gerador terminou de baixar: faz o pedido de cada conversa que ficou esperando por ele, com a janela aberta ou não. Com jogo aberto não faz: o cartão fica lá, com o botão."""
    if chat.GANCHO["jogo"](): return
    for b, t in ((chat.disco(), ""), (chat.temp(), "t")):
        for c in b.esperam_o_gerador():
            if not estudio.tem(c["pacote"]): continue
            try: _refaz({"conversa": f"{t}{c['id']}", "janela": True}, None)
            except Exception as e: print("[estudio] pedido que esperava:", repr(e))
estudio.PRONTO[0] = _faz_quem_esperava
@rota(POSTS, "chefe/abre")
def _chefe_abre(d):
    """O chat pai do projeto: abre o que tem, ou cria. Um só por projeto."""
    b = chat.disco(); p = b.projeto(int(d["projeto"]))
    if not p: raise Erro("Esse projeto não existe mais.", 404)
    return {"id": b.novo_chefe(p["id"], json.dumps(code_servidor.padrao()) if p["pasta"] else "")}
@rota(POSTS, "recado")
def _recado(d):
    """O que ela escreveu enquanto o chat pai trabalha: ele pega no próximo passo, sem parar ninguém."""
    b, i, t = _id(d["conversa"]); x = str(d.get("texto") or "").strip()[:4000]; p = palco.agora(d["conversa"])
    if t or not (b.conversa(i) or {}).get("chefe"): raise Erro("Aqui não dá pra mandar enquanto eu respondo.", 422)
    if not x: raise Erro("Escreve alguma coisa.")
    if not p: raise Erro("Já acabou.", 404)
    p.recado(x)
@rota(POSTS, "para")
def _para(d): chat.para(str(d["conversa"]) if d.get("conversa") else None)  # só a conversa que a pessoa está vendo: as outras seguem

@rota(POSTS, "decide")
def _decide(d):
    """O clique em Permitir ou Não, no meio de uma tarefa."""
    if not caixa.decide(d["id"], d["r"]): raise Erro("Essa pergunta já passou.", 404)

# ---------- agentes, skills e o que eles usam ----------
@rota(GETS, "ferramentas")
def _ferramentas(q):
    b = chat.disco()
    return {"agentes": b.agentes(), "skills": skills.lista(), "grupos": [{"id": k, "nome": v, "falta": _falta(k)} for k, v in caixa.GRUPOS.items() if caixa.tem(k)], "metodos": agentes_chat.METODOS, "cores": conversas.CORES, "mcp": mcp.pra_janela(bool(de_longe())), "buscadores": {**web.pra_janela(), "navegador": bool(chat.CFG.get("busca_navegador", True)), "cansou": web._PAUSA.get("navegador", 0) > time.time(), "abre": navegador.configurado() and not navegador.por_que_nao()}, "chrome": {"configurado": navegador.configurado(), "ligado": navegador.ligado()}}
def _falta(g):
    if g == "mcp": return "" if any(s["ligado"] for s in mcp.pra_janela()) else "Nenhum servidor MCP ligado ainda."  # não acorda os programas só pra desenhar a tela
    if g == "navegador": return "" if navegador.ligado() else "O Chrome está fechado ou desligado." if navegador.configurado() else "Falta ligar o Chrome, na aba Conexões."
    m = [f.pronta() for f in caixa.todas([g]).values()]; return "" if m and not all(m) else (m[0] if m else "Ainda não configurado.")
@rota(POSTS, "agente/grava")
def _ag_grava(d):
    fs = [str(x)[:120] for x in d.get("ferramentas") or [] if x in caixa.GRUPOS or (str(x).startswith("mcp:") and str(x)[4:] in mcp.servidores())]
    if not str(d.get("nome") or "").strip(): raise Erro("Dá um nome pro agente.")
    if not str(d.get("instrucoes") or "").strip(): raise Erro("Escreve como ele deve trabalhar.")
    if not fs: raise Erro("Escolhe pelo menos uma ferramenta.")
    return {"id": chat.disco().grava_agente(int(d["id"]) if d.get("id") else None, str(d["nome"]), str(d.get("descricao") or ""), str(d["instrucoes"]), d.get("metodo") if d.get("metodo") in agentes_chat.METODOS else "agir", fs, str(d.get("cor") or ""), str(d.get("avatar") or ""))}
@rota(POSTS, "agente/apaga")
def _ag_apaga(d):
    if not chat.disco().apaga_agente(int(d["id"])): raise Erro("Esse vem com o Jarvis e não dá pra apagar.")
# ---------- a loja: agentes e skills de fora ----------
def _pergunta(*a):
    """A IA local, só se ela já dá conta agora: com ela desligada a loja funciona igual, só sem traduzir."""
    return chat._curta(*a) if chat.CFG.get("cerebro") == "local" and chat.cerebro._subir_ollama(chat.CFG) else ""
@rota(GETS, "loja/agentes")
def _lj_agentes(q):
    r = catalogo.agentes(str(q.get("q") or "")[:80], q.get("c") or "", max(0, min(99, int(q.get("p") or 0)))); tem = {json.loads(a.get("origem") or "{}").get("id"): a["id"] for a in chat.disco().agentes()}
    for a in r["itens"]: a["ja"] = tem.get(a["id"], 0)
    return r
@rota(GETS, "loja/agente")
def _lj_agente(q): return catalogo.agente(str(q.get("id") or ""))
@rota(POSTS, "loja/agente/poe")
def _lj_agente_poe(d): return {"id": catalogo.poe_agente(chat.disco(), str(d.get("id") or ""))}
@rota(GETS, "loja/skills")
def _lj_skills(q): return catalogo.skills_da_loja(str(q.get("q") or "")[:80], _pergunta)
@rota(GETS, "loja/skill")
def _lj_skill(q): return catalogo.skill(str(q.get("id") or ""))
@rota(POSTS, "loja/skill/explica")
def _lj_explica(d): return {"pt": catalogo.explica(str(d.get("id") or ""), _pergunta)}
@rota(POSTS, "loja/skill/poe")
def _lj_skill_poe(d): return {"id": catalogo.poe_skill(str(d.get("id") or ""), bool(d.get("liga")))}

@rota(POSTS, "skill/grava")
def _sk_grava(d): return {"id": skills.grava(str(d.get("nome") or ""), str(d.get("descricao") or ""), str(d.get("texto") or ""), d.get("id"))}
@rota(POSTS, "skill/importa")
def _sk_importa(q, dado): return {"id": skills.importa(q.get("nome", "skill.md"), dado)}
@rota(POSTS, "skill/muda")
def _sk_muda(d):
    if not skills.acha(str(d["id"])): raise Erro("Essa skill não existe mais.", 404)
    skills.muda(str(d["id"]), **{k: d[k] for k in ("ligada", "sozinha") if k in d})
@rota(POSTS, "skill/apaga")
def _sk_apaga(d): skills.apaga(str(d["id"]))

@rota(POSTS, "buscador/poe")
def _bus_poe(d):
    e = web.poe_chave(str(d["id"]), d.get("chave"))
    if e: raise Erro(e)
@rota(POSTS, "buscador/tira")
def _bus_tira(d): web.tira_chave(str(d["id"]))
@rota(POSTS, "buscador/esquece")
def _bus_esquece(d): web.esquece()

@rota(GETS, "chrome")
def _chrome(q): return {"configurado": navegador.configurado(), "ligado": navegador.ligado()}
@rota(POSTS, "chrome/prepara")
def _chrome_prepara(d): return navegador.prepara()
@rota(POSTS, "chrome/pasta")
def _chrome_pasta(d): os.startfile(str(navegador.pasta()))
@rota(POSTS, "chrome/esquece")
def _chrome_esquece(d): navegador.esquece()
@rota(POSTS, "mcp/le")
def _mcp_le(d):
    """Lê o JSON colado ou o formulário e devolve o comando exato, pra pessoa conferir antes de ligar. Não guarda nem roda nada."""
    s = mcp.le_padrao(d["texto"]) if d.get("texto") else {str(d.get("nome") or ""): mcp.confere(str(d.get("nome") or ""), d.get("servidor") or {})}
    return {"servidores": [{"nome": n, "comando": mcp.comando(x), "servidor": x} for n, x in s.items()]}
@rota(POSTS, "mcp/poe")
def _mcp_poe(d):
    """O clique em Ligar, depois de ver o comando. O comando que a pessoa viu tem que ser o que vai rodar."""
    s = mcp.confere(str(d["nome"]), d["servidor"])
    if de_longe() and not s.get("url"): raise Erro("Esse servidor é um programa que roda no PC. Por segurança, ele só entra pela janela do Jarvis, lá. De longe dá pra ligar os que funcionam por endereço.", 403)
    if "••••" in json.dumps(s, ensure_ascii=False): raise Erro("A chave apareceu escondida. Escreve o endereço inteiro de novo.", 422)
    if mcp.comando(s) != d.get("visto"): raise Erro("O comando mudou no meio do caminho. Confere de novo.")
    mcp.poe(str(d["nome"]), s, era=str(d["velho"]) if d.get("velho") else None); return _mcp_liga(d)
@rota(POSTS, "mcp/liga")
def _mcp_liga(d):
    try: return {"n": len(mcp.liga(str(d["nome"])).ferramentas), "erro": ""}
    except mcp.NaoDeu as e: return {"n": 0, "erro": str(e)}
@rota(POSTS, "mcp/muda")
def _mcp_muda(d): mcp.muda(str(d["nome"]), d.get("ligado"), d.get("sempre"))
@rota(POSTS, "mcp/tira")
def _mcp_tira(d): mcp.tira(str(d["nome"]))

@rota(POSTS, "cartao")
def _cartao(d):
    """Clique num cartão: confirmar, desfazer, guardar ou recusar. O que vai ser feito sai do que está guardado, nunca do que a página mandou."""
    b, m, t = _id(d["mensagem"]); msg = b.mensagem(m)
    if not msg: raise Erro("Essa mensagem não existe mais.", 404)
    ex = json.loads(msg["extra"]); c = ex["cartoes"][int(d["i"])]; f = d["faz"]; texto = ""
    if c["tipo"] == "confirma" and c["estado"] == "aberto":
        if f == "sim":
            c["estado"] = "feito"; b.muda_mensagem(m, json.dumps(ex, ensure_ascii=False)); x = chat.GANCHO["executa"](c["acao"], c["args"], True); c["resultado"] = x.get("texto") or (x.get("cartao") or {}).get("detalhe") or "Feito."
        elif f == "nao": c["estado"] = "recusado"
    elif c["tipo"] == "feito" and c.get("desfaz") and f == "desfaz" and c.get("estado") != "desfeito":
        x = chat.GANCHO["executa"]("_desfaz", c["desfaz"], True); c["estado"] = "desfeito" if x.get("ok") else "nao_deu"
    elif c["tipo"] == "memoria" and not t:
        if f == "sim" and c["estado"] == "pergunta": c["projeto"] = _proj(d.get("projeto")) if "projeto" in d else c.get("projeto"); c["memoria"] = b.nova_memoria(c["texto"], c["projeto"], "Da conversa " + (b.conversa(msg["conversa"]) or {}).get("nome", ""), c.get("assunto") or "", c.get("nota") or 3); c["estado"] = "guardada"
        elif f == "nao" and c["estado"] == "pergunta": b.recusa(c["texto"]); c["estado"] = "recusada"
        elif f == "desfaz" and c["estado"] == "guardada" and c.get("antes"): b.muda_memoria(c["memoria"], texto=c["antes"]); c["estado"] = "voltou"
        elif f == "desfaz" and c["estado"] == "guardada": b.apaga_memoria(c["memoria"]); b.recusa(c["texto"]); c["estado"] = "recusada"
    elif c["tipo"] == "google" and f == "sim" and not de_longe(): webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(c["detalhe"]))
    b.muda_mensagem(m, json.dumps(ex, ensure_ascii=False)); return {"c": c}

@rota(POSTS, "conversa/muda")
def _c_muda(d):
    b, i, _ = _id(d["id"])
    if "projeto" in d and _proj(d["projeto"]) != (b.conversa(i) or {}).get("projeto"): _pode_mover(b, i, _proj(d["projeto"]))
    b.muda_conversa(i, nome=d.get("nome"), projeto=_proj(d["projeto"]) if "projeto" in d else "igual", skill=str(d["skill"] or "") if "skill" in d else None, **{k: d[k] for k in ("fixada", "arquivada", "nao_lida") if isinstance(d.get(k), bool)})
@rota(POSTS, "conversa/ramifica")
def _c_ramifica(d):
    """"Seguir daqui em outra conversa": uma cópia com tudo que veio ANTES desta mensagem. A janela põe o texto dela no campo."""
    r = chat.disco().ramifica(int(d["id"]), int(d["ate"]))
    if not r: raise Erro("Essa mensagem não existe mais.", 404)
    return {"id": r[0], "arquivos": r[1]}
@rota(POSTS, "conversa/duplica")
def _c_duplica(d):
    n = chat.disco().duplica_conversa(int(d["id"]))
    if not n: raise Erro("Essa conversa não existe mais.", 404)
    return {"id": n}
@rota(POSTS, "cola")
def _cola(d):
    """O "Colar" do botão direito: só no clique da pessoa, e só texto."""
    import acoes; return {"texto": (acoes.colado() or "")[:20_000]}
@rota(POSTS, "conversa/apaga")
def _c_apaga(d):
    chat.para(d["id"])
    b, i, _ = _id(d["id"]); b.apaga_conversa(i)
@rota(POSTS, "temp/some")
def _t_some(d): chat.para("t"); chat.esvazia_temp()
@rota(POSTS, "projeto/novo")
def _p_novo(d): return {"id": chat.disco().novo_projeto(str(d.get("nome") or ""), str(d.get("cor") or ""))}
@rota(POSTS, "projeto/muda")
def _p_muda(d):
    mais = {k: d[k] for k in ("agentes", "skills") if isinstance(d.get(k), list)}
    if "agente" in d: mais["agente"] = _proj(d["agente"])
    chat.disco().muda_projeto(int(d["id"]), nome=d.get("nome"), cor=d.get("cor"), regra=d.get("regra"), **mais)
@rota(POSTS, "projeto/apaga")
def _p_apaga(d):
    b, i = chat.disco(), int(d["id"]); p = b.projeto(i)
    if d.get("com_conversas") or p and p["pasta"]:
        for c in b.conversas(i): chat.para(str(c["id"]))
    b.apaga_projeto(i, bool(d.get("com_conversas")))

# ---------- a skill certa pra tarefa ----------
def _lugar_de(d):
    """Onde ela está escrevendo -> (banco, conversa ou None, projeto ou None, o que a pasta usa ou None no chat, as skills que já valem ali)"""
    b, c = chat.disco(), None
    if d.get("conversa"): b, i, _ = _id(d["conversa"]); c = b.conversa(i)
    p = b.projeto((c["projeto"] if c else _proj(d.get("projeto"))) or 0); pasta = (c or {}).get("pasta") or (p or {}).get("pasta") or _pasta_de(d)
    if pasta and not p: p = chat.disco().acha_pasta(pasta)
    usa = set((p or {}).get("skills") or [])
    if c and c["skill"]: usa.add(c["skill"])
    if d.get("skill"): usa.add(str(d["skill"]))
    if not pasta: usa |= {s["id"] for s in skills.lista() if s["ligada"] and s["sozinha"]}
    return b, c, p, recomenda.pilha(pathlib.Path(pasta)) if pasta else None, usa
@rota(POSTS, "recomenda")
def _rec(d):
    """Enquanto ela escreve: a skill que ajuda nisso e que ainda não vale ali. Só regra, nada sai do PC. ia: ela já mandou e a regra não conhecia, então a IA local tenta."""
    if not chat.CFG.get("chat_recomenda_skill", True): return {"r": None}
    x = str(d.get("texto") or "")[:2000]; _, c, p, pilha, usa = _lugar_de(d)
    if x.lstrip().startswith("/"): return {"r": None}
    n = len(chefe.partes(x)) if p and not (c or {}).get("chefe") and chefe.vale_dividir(x) else 0  # três coisas ou mais: a janela oferece o chat pai
    r = recomenda.pra(x, pilha, usa); conhece = bool(r or recomenda.atividades(x, pilha))
    if not conhece and d.get("ia") is True and chat.onde() == chat.GPU and not chat.GANCHO["jogo"]():
        a = recomenda.pela_ia(x, _pergunta, pilha is not None); r = recomenda.pra(x, pilha, usa, a) if a else None
    return {"r": r, "onde": "projeto" if p or pilha is not None else "conversa", "nome": (p or {}).get("nome", ""), "conhece": conhece, "partes": n}
@rota(POSTS, "recomenda/nao")
def _rec_nao(d): recomenda.dispensa(str(d.get("id") or ""))
@rota(POSTS, "skill/vincula")
def _sk_vincula(d):
    """Põe (ou tira) uma skill num projeto. Vem da loja se ela ainda não tem: aí só entra sozinha neste projeto."""
    b = chat.disco(); p = b.projeto(int(d["projeto"]))
    if not p: raise Erro("Esse projeto não existe mais.", 404)
    s = _minha(d)
    if d.get("tira"): b.muda_projeto(p["id"], skills=[x for x in p["skills"] if x != s["id"]])
    else: b.muda_projeto(p["id"], skills=[*p["skills"], s["id"]])
    return {"id": s["id"], "nome": s["nome"]}
def _minha(d):
    if d.get("loja"): nova = str(d["loja"]) not in catalogo._de_onde(); i = catalogo.poe_skill(str(d["loja"]), True); nova and d.get("projeto") and skills.muda(i, sozinha=False)
    else: i = str(d.get("id") or "")
    s = skills.acha(i)
    if not s: raise Erro("Essa skill não existe mais.", 404)
    if not s["ligada"] and not d.get("tira"): skills.muda(i, ligada=True)
    return s
@rota(POSTS, "skill/usa")
def _sk_usa(d):
    """Vale nesta conversa solta. Conversa que ainda não começou: a janela guarda e manda junto da primeira mensagem."""
    s = _minha(d)
    if d.get("conversa"): b, i, _ = _id(d["conversa"]); b.muda_conversa(i, skill=s["id"])
    return {"id": s["id"], "nome": s["nome"]}
@rota(POSTS, "memoria/nova")
def _m_nova(d):
    x = str(d.get("texto") or "")
    if chat.SEGREDO.search(x): raise Erro("Isso parece senha, documento ou cartão. Não guardo esse tipo de coisa.")
    return {"id": chat.disco().nova_memoria(x, _proj(d.get("projeto")), "Você escreveu aqui", memoria.quem_e_o_assunto(x), 5)}
@rota(GETS, "conhecer")
def _conhecer(q): b = chat.disco(); return {"perguntas": conhecer.pra_tela(b, {"nome": chat.CFG.get("nome_usuario"), "cidade": chat.CFG.get("cidade")}), "memorias": _do_conhecer(b), **conhecer.estado(b, chat.CFG.get("chat_memoria", True))}
def _do_conhecer(b): ids = {i for r in b.respostas().values() for i in r["memorias"]}; return [memoria.pra_tela(m) for m in b.memorias(None) if m["id"] in ids]
@rota(POSTS, "conhecer/responde")
def _conhecer_responde(d):
    b, id = chat.disco(), str(d.get("id"))
    try: conhecer.responde(b, id, d.get("valor"), d.get("pula") is True)
    except conhecer.Erro as e: raise Erro(str(e))
    if id == "nome" and d.get("pula") is not True:
        n = nome_usuario.nome({"nome_usuario": conhecer.nome(b)})  # o mesmo "Seu nome" das Configurações: vale por voz também
        if n: chat.CFG["nome_usuario"] = n; caminhos.salvar_config(nome_usuario=n)
    return {"memorias": _do_conhecer(b), **conhecer.estado(b)}
@rota(POSTS, "conhecer/depois")
def _conhecer_depois(d): conhecer.depois(chat.disco())
@rota(POSTS, "memoria/muda")
def _m_muda(d):
    if chat.SEGREDO.search(str(d.get("texto") or "")): raise Erro("Isso parece senha, documento ou cartão. Não guardo esse tipo de coisa.")
    chat.disco().muda_memoria(int(d["id"]), texto=d.get("texto"), projeto=_proj(d["projeto"]) if "projeto" in d else "igual", fixo=int(d["fixo"]) if "fixo" in d else None)
@rota(POSTS, "memoria/apaga")
def _m_apaga(d): chat.disco().apaga_memoria(int(d["id"]))
@rota(POSTS, "arquivo/novo")
def _a_novo(q, dado):
    t = q.get("temp") == "1" or str(q.get("conversa", "")).startswith("t"); b = chat.temp() if t else chat.disco(); nome = re.sub(r"[\x00-\x1f\\/:*?\"<>|]", "_", q.get("nome", "arquivo"))[-160:]
    c = _id(q["conversa"])[1] if q.get("conversa") else None; p = None if t else _proj(q.get("projeto"))
    if p and not b.projeto(p): raise Erro("Esse projeto não existe mais.", 404)
    if dado[:3] == b"\xff\xd8\xff" or dado[:8] == b"\x89PNG\r\n\x1a\n":
        if len(dado) > 6_000_000: raise Erro("Essa imagem ficou grande demais.")
        if p: raise Erro("Imagem eu olho na conversa. Solta ela lá junto com a pergunta.")
        i = b.novo_arquivo(nome, "IMG", "imagem", imagem=dado, conversa=c)
    else: x = leitura.ler(nome, dado); i = b.novo_arquivo(nome, x["tipo"], x["detalhe"], x["texto"], projeto=p, conversa=c)
    return {"arquivo": {**{k: v for k, v in b.arquivo(i).items() if k != "texto"}, "id": f"t{i}" if t else i}}
@rota(POSTS, "arquivo/apaga")
def _a_apaga(d): b, i, _ = _id(d["id"]); b.apaga_arquivo(i)
@rota(POSTS, "ouve")
def _ouve(d):
    if not chat.GANCHO["ouve"]: raise Erro("O microfone só funciona com o Jarvis aberto.")
    t = chat.GANCHO["ouve"]() or ""
    if t and d.get("ecode"): import conversa_voz; t = conversa_voz.do_code(t, _tem_shad(None, d))
    return {"texto": t}
def _tem_shad(i, d): import codigo; return codigo.usa_shad(chat.disco(), str(i or d.get("conversa") or ""), _pasta_de(d))
def _pasta_de(d):
    """A pasta que a tela mandou, só se for uma que vale. "" se não."""
    import pasta_code
    try: return str(pasta_code.valida(d["pasta"])) if d.get("pasta") else ""
    except pasta_code.Erro: return ""
@rota(POSTS, "viva")
def _viva(d, emite):
    """A conversa ao vivo: esta ligação fica aberta enquanto o microfone estiver. Fechou a janela, ele para de ouvir."""
    if not chat.GANCHO["viva"]: raise Erro("A conversa ao vivo só funciona com o Jarvis aberto.")
    import conversa_voz
    base = {k: d.get(k) for k in ("projeto", "temp", "pasta", "code", "agente")}
    def manda(texto, conversa): return _pedido({**({} if conversa else base), "agente": d.get("agente"), "conversa": conversa, "texto": texto, "modo": "rapido", "janela": True}, True, longe)
    tranca = threading.Lock(); cru = emite
    def emite(x):
        with tranca: cru(x)  # a voz que vai pro site e as novidades da tela saem de fios diferentes, pela mesma ligação
    longe = de_longe(); io = voz_longe.som(chat.GANCHO, emite, longe) if longe else chat.GANCHO["viva"]
    v = conversa_voz.Viva(io, manda, chat.para, lambda i: palco.agora(i), emite, str(d["conversa"]) if d.get("conversa") else None, bool(d.get("ecode")), shad=lambda i: _tem_shad(i, d)); v.quem = longe; conversa_voz.comeca(v)
@rota(POSTS, "ouve/som")
def _ouve_som(q, dado):
    """O botão de falar, no site: o microfone é o do celular, e quem entende continua sendo o ouvido deste PC."""
    t = voz_longe.texto(chat.GANCHO, dado)
    if t and q.get("ecode"): import conversa_voz; t = conversa_voz.do_code(t, _tem_shad(None, q))
    return {"texto": t}
@rota(POSTS, "viva/som")
def _viva_som(q, dado): return {"ok": voz_longe.chegou(de_longe(), dado)}
@rota(POSTS, "viva/faz")
def _viva_faz(d):
    import conversa_voz
    v = conversa_voz.AGORA[0]
    if not v or v.fim.is_set() or de_longe() and getattr(v, "quem", "") != de_longe(): raise Erro("A conversa ao vivo já acabou.", 404)  # quem está de longe não mexe no microfone de quem está no PC
    if not v.botao(str(d.get("o")), d): raise Erro("não tem")
@rota(POSTS, "ajuste")
def _ajuste(d):
    k = d["chave"]
    if k not in AJUSTES: raise Erro("não tem esse ajuste")
    v = AJUSTES[k](d["valor"]); chat.CFG[k] = v; caminhos.salvar_config(**{k: v}); return {"valor": v}
@rota(POSTS, "link")
def _link(d):
    u = str(d["url"])
    if not re.match(r"https?://[^\s\"'<>\\]+$", u) or len(u) > 2000: raise Erro("Esse link eu não abro.")
    webbrowser.open(u)

@rota(GETS, "pc")
def _pc(q): return meu_pc.mostra(_ponte(), q.get("mede") == "1")
# ---------- o acesso remoto: quem entra e quem sai, só pela janela daqui ----------
def _ponte():
    if not ponte.AGORA[0]: raise Erro("O acesso remoto só funciona com o Jarvis aberto.", 422)
    return ponte.AGORA[0]
@rota(GETS, "ponte/estado")
def _po_estado(q): return _ponte().estado()
@rota(POSTS, "ponte/liga")
def _po_liga(d): v = d.get("valor") is True; chat.CFG["acesso_remoto"] = v; caminhos.salvar_config(acesso_remoto=v); _ponte().mexeu(); return _ponte().estado()
@rota(POSTS, "ponte/conta")
def _po_conta(d): chat.GANCHO["launcher"]("/conta"); return {"ok": True}
@rota(POSTS, "ponte/decide")
def _po_decide(d):
    if not _ponte().decide(str(d["id"]), d.get("sim") is True): raise Erro("Esse pedido já venceu. Pede de novo no aparelho.", 404)
    return _ponte().estado()
@rota(POSTS, "ponte/tira")
def _po_tira(d): _ponte().tira(str(d["id"])); return _ponte().estado()
@rota(POSTS, "ponte/convite")
def _po_convite(d):
    if d.get("fim"): _ponte().convite_ = None; return {"ok": True}
    try: c = _ponte().convite(); return {**c, "qr": qr.desenha(c["url"])}
    except OSError: raise Erro("Não consegui falar com o site agora. Confere a internet e se este PC está ligado na sua conta.", 422)

import code_servidor  # as rotas do Code (no fim: elas usam o que está em cima)
