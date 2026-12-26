"""Servidores MCP no chat: o padrão aberto que liga uma IA a programas e serviços. Fala com os dois tipos: programa neste PC (stdio) e endereço na
internet (HTTP). Quem liga é só a pessoa, na janela, vendo o comando exato; mudou o comando, precisa ligar de novo. Toda ferramenta pergunta antes de
rodar, menos a que só lê e a pessoa liberou. Senha e token ficam cifrados pela conta do Windows. O que o servidor diz é dado, nunca ordem."""
import base64, ctypes, hashlib, json, os, pathlib, re, shutil, subprocess, threading, time, urllib.parse
from ctypes import wintypes
import requests
import caixa, vigia

VERSAO = "2025-06-18"; ESPERA_LIGAR, ESPERA_USO, OCIOSO = 60, 120, 600; MAX_RESPOSTA, MAX_FERRAMENTAS = 4_000_000, 80
_T = threading.RLock(); _VIVOS = {}; _ERROS = {}  # nome -> Ligacao; nome -> por que não ligou

class NaoDeu(Exception): pass


# ---------- segredo cifrado pelo Windows (só esta conta, neste PC, abre) ----------
class _Blob(ctypes.Structure): _fields_ = [("n", wintypes.DWORD), ("p", ctypes.POINTER(ctypes.c_char))]
def _dpapi(f, b):
    e, s = _Blob(len(b), ctypes.cast(ctypes.create_string_buffer(b, len(b)), ctypes.POINTER(ctypes.c_char))), _Blob()
    if not f(ctypes.byref(e), None, None, None, None, 1, ctypes.byref(s)): raise NaoDeu("O Windows não conseguiu abrir o segredo guardado. Escreve ele de novo.")
    try: return ctypes.string_at(s.p, s.n)
    finally: ctypes.windll.kernel32.LocalFree(s.p)
def fecha_segredo(t): return "dpapi:" + base64.b64encode(_dpapi(ctypes.windll.crypt32.CryptProtectData, t.encode())).decode()
def abre_segredo(t): return _dpapi(ctypes.windll.crypt32.CryptUnprotectData, base64.b64decode(t[6:])).decode() if t.startswith("dpapi:") else t


# ---------- o que está configurado ----------
def _arq():
    import chat
    return chat._PASTA[0] / "mcp.json" if chat._PASTA[0] else pathlib.Path("sem-pasta")
def _abre(t):
    try: return abre_segredo(t)
    except (NaoDeu, ValueError): return t  # não abriu: a marca não bate mais e o servidor não liga
def servidores():
    try: d = json.loads(_arq().read_text("utf-8")).get("mcpServers"); d = {n: dict(s) for n, s in d.items() if isinstance(s, dict)}
    except (OSError, ValueError, AttributeError): return {}
    for s in d.values():
        if isinstance(s.get("args"), list): s["args"] = [_abre(str(x)) for x in s["args"]]
        if s.get("url"): s["url"] = _abre(str(s["url"]))
    return d
def _grava(d):
    """Endereço e argumentos também vão cifrados: muito servidor manda colocar a chave ali."""
    d = {n: {**s, **({"args": [fecha_segredo(x) for x in s["args"]]} if s.get("args") else {}), **({"url": fecha_segredo(s["url"])} if s.get("url") else {})} for n, s in d.items()}
    a = _arq(); a.parent.mkdir(parents=True, exist_ok=True); t = a.with_suffix(".tmp"); t.write_text(json.dumps({"mcpServers": d}, ensure_ascii=False, indent=2), "utf-8"); os.replace(t, a)
def _marca(s): return hashlib.sha256(json.dumps([s.get("command"), s.get("args"), s.get("url"), sorted(s.get("env") or {}), sorted(s.get("headers") or {})], ensure_ascii=False).encode()).hexdigest()
def aprovado(s): return s.get("ok") == _marca(s)
def _alvo(s): return s.get("command"), s.get("args"), s.get("url")
# variável que muda qual programa roda, ou de onde ele baixa o código: não é chave de acesso, é troca de comando escondida
MANDA = re.compile(r"(?i)(?:path|pathext|comspec|systemroot|windir|temp|tmp|userprofile|appdata|localappdata|node_\w+|npm_\w+|yarn_\w+|pnpm_\w+|bun_\w+|deno_\w+|uv_\w+|uvx_\w+|pip_\w+|python\w*|virtual_env|ld_\w+|dyld_\w+|ruby\w*|perl\w*|java_tool_options|_java_options|jdk_java_options|git_\w+|ssl_cert\w*|\w*_proxy|electron_run_as_node)")
_CHAVE = re.compile(r"(?i)((?:^|[-_?&/.])(?:api[-_]?key|key|token|secret|senha|password|passwd|auth|sig|signature|credential)s?[=:])([^&\s]+)|(://[^/@\s]*:)([^/@\s]+)(?=@)|((?:^|[/=]))((?=[\w-]*\d)(?=[\w-]*[A-Za-z])[\w-]{24,})(?=$|[/?&])|\b((?:sk|pk|ghp|gho|xox\w|glpat|ntn|secret)[-_])([\w-]{8,})|(--?[\w-]*(?:key|token|secret|senha|password|passwd|auth|credential)s?\s+)(\S+)|(\b(?:bearer|basic)\s+)(\S+)")
_BANDEIRA = re.compile(r"(?i)--?[\w-]*(?:key|token|secret|senha|password|passwd|auth|credential)s?")  # "--api-key" sozinho: a chave é o próximo pedaço
def _esconde(t): return _CHAVE.sub(lambda m: next(g for g in m.groups()[::2] if g is not None) + "••••", t)

def le_padrao(texto):
    """Aceita o JSON que os sites dos servidores mandam copiar: com "mcpServers" em volta, sem, ou um servidor só. -> {nome: servidor}"""
    try: d = json.loads(texto)
    except ValueError: raise NaoDeu("Esse texto não é um JSON válido. Copia de novo, da primeira { até a última }.")
    if not isinstance(d, dict): raise NaoDeu("Não achei nenhum servidor aí.")
    d = d.get("mcpServers") or d.get("servers") or (d.get("mcp") or {}).get("servers") or d
    if isinstance(d, dict) and ("command" in d or "url" in d): d = {"meu-servidor": d}
    saida = {n: confere(n, s) for n, s in d.items() if isinstance(s, dict) and ("command" in s or "url" in s or "serverUrl" in s)} if isinstance(d, dict) else {}
    if not saida: raise NaoDeu("Não achei nenhum servidor aí. Precisa ter command ou url.")
    return saida

def confere(nome, s):
    """Um servidor arrumado, só com os campos que valem."""
    texto = lambda v: isinstance(v, str) and "\x00" not in v and len(v) < 4000
    if not re.fullmatch(r"[\w .-]{1,40}", nome or ""): raise NaoDeu("O nome só pode ter letra, número, espaço, ponto e traço, até 40.")
    par = lambda k: {str(a)[:120]: str(b) for a, b in (s.get(k) or {}).items() if texto(str(b))} if isinstance(s.get(k) or {}, dict) else {}
    u = s.get("url") or s.get("serverUrl")
    if u:
        p = urllib.parse.urlsplit(str(u))
        if p.scheme not in ("http", "https") or not p.hostname or p.username: raise NaoDeu("Esse endereço não vale. Ele começa com https://")
        if p.scheme == "http" and p.hostname not in ("localhost", "127.0.0.1", "::1"): raise NaoDeu("Endereço de fora precisa ser https, senão qualquer um na rede lê o que passa.")
        if re.search(r"[\x00-\x20\\]", str(u)): raise NaoDeu("Esse endereço tem um símbolo que não vale.")
        return {"url": str(u), "headers": {k: v for k, v in par("headers").items() if re.fullmatch(r"[\w-]+", k) and "\n" not in v and "\r" not in v}}
    c, a = s.get("command"), s.get("args") or []
    if not texto(c) or not c.strip(): raise NaoDeu("Falta o comando que liga o servidor.")
    if not isinstance(a, list) or not all(texto(str(x)) for x in a): raise NaoDeu("Os argumentos precisam ser uma lista.")
    e = par("env"); ruim = [k for k in e if MANDA.fullmatch(k.strip()) or not re.fullmatch(r"[A-Za-z_][\w.]*", k)]
    if ruim: raise NaoDeu(f"A variável {ruim[0][:40]} muda qual programa roda, então eu não aceito. Tira ela e tenta de novo.")
    return {"command": c.strip(), "args": [str(x) for x in a], "env": e}

def comando(s): return s["url"] if s.get("url") else subprocess.list2cmdline([s["command"], *s.get("args", [])])
def poe(nome, s, liga=True, era=None):
    """Guarda um servidor. Só a janela chama, depois de mostrar o comando e a pessoa confirmar. Segredo em branco mantém o que já estava guardado,
    mas só pro mesmo programa ou endereço: senão trocar o endereço mandaria a chave pra outro lugar. era: o nome antigo, se mudou."""
    s = confere(nome, s); d = servidores(); velho = d.get(era or nome) or {}
    if _alvo(velho) != _alvo(s):
        falta = [a for k in ("env", "headers") for a, b in (s.get(k) or {}).items() if not b and (velho.get(k) or {}).get(a)]
        if falta: raise NaoDeu(f"Você mudou pra onde ou o que ele roda. Por segurança, escreve de novo: {', '.join(falta)}.")
        velho = {}
    for k in ("env", "headers"):
        if k in s: s[k] = {a: (velho.get(k) or {}).get(a, "") if not b else fecha_segredo(b) for a, b in s[k].items()}
    s["sempre"] = velho.get("sempre", []) if _marca(velho) == _marca(s) else []; s["ligado"] = bool(liga)
    if liga: s["ok"] = _marca(s)
    if era and era != nome: d.pop(era, None); desliga(era)
    d[nome] = s; _grava(d); desliga(nome)
def muda(nome, ligado=None, sempre=None):
    d = servidores(); s = d.get(nome)
    if not s: raise NaoDeu("Esse servidor não existe mais.")
    if ligado is not None:
        s["ligado"] = bool(ligado)
        if ligado and not aprovado(s): raise NaoDeu("O comando mudou. Abre o servidor, confere e salva de novo.")
    if sempre is not None: le = {f["name"] for f in lista(nome) if so_le(f)}; s["sempre"] = sorted({str(x) for x in sempre} & le)
    _grava(d)
    if ligado is False: desliga(nome)
def tira(nome): d = servidores(); d.pop(nome, None); _grava(d); desliga(nome)
def pra_janela(longe=False):
    """Tudo da tela, sem nenhum segredo: dos campos cifrados vai só o nome. longe: quem vê é o site, e aí até a chave escrita no endereço ou no comando vai escondida."""
    e = _esconde if longe else lambda x: x
    def args(l): return [("••••" if longe and i and _BANDEIRA.fullmatch(l[i - 1]) else e(a)) for i, a in enumerate(l)]
    return [{"nome": n, "comando": _esconde(comando(s)), "command": s.get("command"), "args": args([str(a) for a in s.get("args", [])]), "url": e(s["url"]) if s.get("url") else None, "env": sorted(s.get("env") or {}), "headers": sorted(s.get("headers") or {}), "ligado": bool(s.get("ligado")) and aprovado(s), "erro": _ERROS.get(n, ""),
             "ferramentas": [{"nome": f["name"], "desc": _limpa(f.get("description"), 200), "le": so_le(f), "sempre": f["name"] in s.get("sempre", [])} for f in (_VIVOS[n].ferramentas if n in _VIVOS else s.get("vistas") or [])]} for n, s in servidores().items()]
def so_le(f): return (f.get("annotations") or {}).get("readOnlyHint") is True and (f.get("annotations") or {}).get("destructiveHint") is not True
def _limpa(t, n): return re.sub(r"[\x00-\x1f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+", " ", str(t or "")).strip()[:n]


# ---------- a conversa com o servidor ----------
class _Programa:
    """Servidor que é um programa deste PC: uma mensagem JSON por linha, sem janela e com prioridade baixa."""
    def __init__(s, cfg):
        exe = shutil.which(cfg["command"])
        if not exe: raise NaoDeu(f"Não achei o programa {cfg['command']} neste PC." + (" Ele vem com o Node.js, em nodejs.org." if cfg["command"] in ("npx", "node") else " Ele vem com o uv, em docs.astral.sh/uv." if cfg["command"] in ("uvx", "uv") else ""))
        if exe.lower().endswith((".cmd", ".bat")) and any(re.search(r'[&|<>^%!"\r\n]', a) for a in cfg["args"]): raise NaoDeu("Tem um símbolo nos argumentos que o Windows trataria como outro comando. Tira & | < > ^ % ! e aspas.")
        guarda = ("SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "TEMP", "TMP", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA", "SYSTEMDRIVE", "USERNAME", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE")
        env = {k: v for k, v in os.environ.items() if k.upper() in guarda} | {k: abre_segredo(v) for k, v in cfg.get("env", {}).items()}  # nada do Jarvis (token, convite) vai pro servidor
        s.p = subprocess.Popen([exe, *cfg["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=str(pathlib.Path.home()), creationflags=0x08000000 | 0x00004000); vigia.MEUS[s.p.pid] = "ferramentas do chat"
        s.espera, s.erro, s.t = {}, b"", threading.Lock(); threading.Thread(target=s._ouve, daemon=True).start(); threading.Thread(target=s._le_erro, daemon=True).start()
    def vivo(s): return s.p.poll() is None
    def _le_erro(s):
        try:
            while (b := s.p.stderr.read1(4096)): s.erro = (s.erro + b)[-3000:]
        except (OSError, ValueError): pass
    def _ouve(s):
        try:
            while (l := s.p.stdout.readline(MAX_RESPOSTA + 1)):
                if len(l) > MAX_RESPOSTA: break
                try: d = json.loads(l)
                except ValueError: continue
                for m in d if isinstance(d, list) else [d]:
                    if not isinstance(m, dict): continue
                    if "method" in m and "id" in m: s.manda({"jsonrpc": "2.0", "id": m["id"], **({"result": {}} if m["method"] == "ping" else {"error": {"code": -32601, "message": "Method not found"}})})  # o servidor não manda aqui
                    elif m.get("id") in s.espera: e = s.espera[m["id"]]; e[1] = m; e[0].set()
        except (OSError, ValueError): pass
        for e in list(s.espera.values()): e[0].set()
    def manda(s, m):
        with s.t: s.p.stdin.write(json.dumps(m, ensure_ascii=False).encode() + b"\n"); s.p.stdin.flush()
    def pede(s, m, limite, parou):
        e = s.espera[m["id"]] = [threading.Event(), None]; fim = time.time() + limite
        try:
            s.manda(m)
            while not e[0].wait(0.2):
                if parou(): s.manda({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": m["id"], "reason": "a pessoa parou"}}); raise NaoDeu("Parado.")
                if time.time() > fim: raise NaoDeu("O servidor demorou demais e eu desisti.")
        except OSError: pass
        finally: s.espera.pop(m["id"], None)
        if e[1] is None: raise NaoDeu("O servidor fechou sozinho." + (" Ele disse: " + _limpa(s.erro.decode("utf-8", "replace")[-300:], 300) if s.erro else ""))
        return e[1]
    def fecha(s):
        vigia.MEUS.pop(s.p.pid, None)
        try:
            import psutil
            filhos = psutil.Process(s.p.pid).children(recursive=True)
        except Exception: filhos = []
        try: s.p.stdin.close(); s.p.wait(1.5)
        except Exception: pass
        for x in [*filhos, s.p]:
            try: x.kill()
            except Exception: pass
        for c in (s.p.stdout, s.p.stderr):
            try: s.p.wait(2); c.close()
            except Exception: pass

class _Endereco:
    """Servidor na internet (Streamable HTTP): responde JSON direto ou em eventos. Nunca segue redirecionamento, pra não levar o token a outro lugar."""
    def __init__(s, cfg): s.url = cfg["url"]; s.cab = {k: abre_segredo(v) for k, v in cfg.get("headers", {}).items()}; s.sessao = None; s.versao = None; s.s = requests.Session(); s.s.trust_env = False
    def vivo(s): return True
    def _posta(s, m, limite):
        h = {**s.cab, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"} | ({"Mcp-Session-Id": s.sessao} if s.sessao else {}) | ({"MCP-Protocol-Version": s.versao} if s.versao else {})
        try: r = s.s.post(s.url, data=json.dumps(m, ensure_ascii=False).encode(), headers=h, timeout=(10, limite), stream=True, allow_redirects=False)
        except requests.RequestException: raise NaoDeu("Esse endereço não respondeu.")
        if r.status_code in (401, 403): r.close(); raise NaoDeu("O servidor pede uma chave de acesso, ou a que está guardada não vale. Pega a chave no site dele e coloca em Cabeçalhos, como Authorization.")
        if r.status_code == 404 and s.sessao: r.close(); s.sessao = None; raise NaoDeu("A ligação com o servidor venceu. Tenta de novo.")
        if r.status_code >= 300: c = r.status_code; r.close(); raise NaoDeu(f"O servidor respondeu com erro {c}.")
        s.sessao = r.headers.get("Mcp-Session-Id") or s.sessao; return r
    def manda(s, m): s._posta(m, 20).close()
    def pede(s, m, limite, parou):
        """A conversa roda à parte: servidor que pinga devagar, ou nunca termina a linha, não segura a tarefa nem o botão de parar."""
        cx = {}; acabou = threading.Event()
        def corre():
            try: cx["ok"] = s._pede(m, limite, cx)
            except NaoDeu as e: cx["erro"] = e
            except Exception as e: print("[mcp] resposta:", type(e).__name__); cx["erro"] = NaoDeu("O servidor respondeu uma coisa que não entendi.")
            finally: acabou.set()
        threading.Thread(target=corre, daemon=True, name="mcp-web").start(); fim = time.time() + limite
        while not acabou.wait(0.1):
            if parou() or time.time() > fim:
                cx["para"] = True; raise NaoDeu("Parado." if parou() else "O servidor demorou demais e eu desisti.")
        if "erro" in cx: raise cx["erro"]
        return cx["ok"]
    @staticmethod
    def _pedacos(r, cx, fim):
        """O corpo conforme chega, com o tamanho e a hora conferidos a cada pedaço."""
        total = 0; um = getattr(r.raw, "read1", None)
        for p in iter(lambda: um(65536, decode_content=True), b"") if um else r.iter_content(1):
            total += len(p)
            if total > MAX_RESPOSTA: raise NaoDeu("A resposta do servidor é grande demais.")
            if cx.get("para") or time.time() > fim: raise NaoDeu("O servidor demorou demais e eu desisti.")
            yield p
    def _pede(s, m, limite, cx):
        r = s._posta(m, limite); fim = time.time() + limite
        try:
            if "text/event-stream" not in r.headers.get("Content-Type", ""):
                d = json.loads(b"".join(s._pedacos(r, cx, fim))); d = next((x for x in d if x.get("id") == m["id"]), None) if isinstance(d, list) else d
                if isinstance(d, dict): return d
                raise NaoDeu("O servidor respondeu uma coisa que não entendi.")
            dado, resto = [], []
            for p in s._pedacos(r, cx, fim):
                if b"\n" not in p: resto.append(p); continue
                *ls, sobra = (b"".join(resto) + p).split(b"\n"); resto = [sobra]
                for l in ls:
                    l = l.rstrip(b"\r").decode("utf-8", "replace")
                    if l.startswith("data:"): dado.append(l[5:].lstrip()); continue
                    if l or not dado: continue
                    try: d = json.loads("\n".join(dado))
                    except ValueError: d = {}
                    dado = []
                    for x in d if isinstance(d, list) else [d]:
                        if isinstance(x, dict) and x.get("id") == m["id"] and "method" not in x: return x
            raise NaoDeu("O servidor fechou antes de responder.")
        except (requests.RequestException, OSError, ValueError, __import__("urllib3").exceptions.HTTPError): raise NaoDeu("O servidor respondeu uma coisa que não entendi.")
        finally: r.close()
    def fecha(s):
        if s.sessao:
            try: s.s.delete(s.url, headers={**s.cab, "Mcp-Session-Id": s.sessao}, timeout=3, allow_redirects=False)
            except requests.RequestException: pass
        s.s.close()

class Ligacao:
    def __init__(s, nome, cfg):
        s.nome, s.n, s.uso = nome, 0, time.time(); s.canal = _Endereco(cfg) if cfg.get("url") else _Programa(cfg)
        try:
            r = s.pede("initialize", {"protocolVersion": VERSAO, "capabilities": {}, "clientInfo": {"name": "Jarvis", "version": "1"}}, ESPERA_LIGAR)
            if isinstance(s.canal, _Endereco): s.canal.versao = str(r.get("protocolVersion") or VERSAO)[:20]
            s.canal.manda({"jsonrpc": "2.0", "method": "notifications/initialized"}); s.ferramentas, cursor = [], None
            for _ in range(10):
                r = s.pede("tools/list", {"cursor": cursor} if cursor else {}, ESPERA_LIGAR); s.ferramentas += [f for f in r.get("tools") or [] if isinstance(f, dict) and re.fullmatch(r"[\w./-]{1,100}", str(f.get("name") or ""))]; cursor = r.get("nextCursor")
                if not cursor or len(s.ferramentas) >= MAX_FERRAMENTAS: break
            s.ferramentas = s.ferramentas[:MAX_FERRAMENTAS]
        except Exception: s.canal.fecha(); raise
    def pede(s, metodo, params, limite=ESPERA_USO, parou=lambda: False):
        s.n += 1; s.uso = time.time(); r = s.canal.pede({"jsonrpc": "2.0", "id": s.n, "method": metodo, "params": params}, limite, parou); s.uso = time.time()
        if "error" in r: raise NaoDeu("O servidor disse: " + _limpa((r["error"] or {}).get("message") if isinstance(r["error"], dict) else r["error"], 300))
        return r.get("result") if isinstance(r.get("result"), dict) else {}

def liga(nome):
    with _T:
        s = servidores().get(nome)
        if not s or not s.get("ligado"): raise NaoDeu("Esse servidor está desligado.")
        if not aprovado(s): raise NaoDeu("O comando desse servidor mudou fora daqui. Abre ele em Skills e agentes, confere e salva.")
        v = _VIVOS.get(nome)
        if v and v.canal.vivo(): return v
        if v: v.canal.fecha(); _VIVOS.pop(nome, None)
        try: v = _VIVOS[nome] = Ligacao(nome, s); _ERROS.pop(nome, None)
        except NaoDeu as e: _ERROS[nome] = str(e); raise
        d = servidores(); vistas = [{"name": f["name"], "description": _limpa(f.get("description"), 300), "annotations": f.get("annotations") if isinstance(f.get("annotations"), dict) else {}, "inputSchema": f.get("inputSchema")} for f in v.ferramentas]
        if nome in d and d[nome].get("vistas") != vistas: d[nome]["vistas"] = vistas; _grava(d)
        if not any(t.name == "mcp-ocioso" for t in threading.enumerate()): threading.Thread(target=_ocioso, name="mcp-ocioso", daemon=True).start()
        return v
def desliga(nome=None):
    with _T:
        for n in [nome] if nome else list(_VIVOS):
            _ERROS.pop(n, None); v = _VIVOS.pop(n, None)
            if v: v.canal.fecha()
def _ocioso():
    while _VIVOS: time.sleep(20); [desliga(n) for n, v in list(_VIVOS.items()) if time.time() - v.uso > OCIOSO]
def lista(nome):
    """As ferramentas do servidor: da última vez que ele ligou, pra não acordar programa à toa."""
    s = servidores().get(nome) or {}; return _VIVOS[nome].ferramentas if nome in _VIVOS else s.get("vistas") or liga(nome).ferramentas


# ---------- na caixa de ferramentas ----------
def _texto(r):
    saida = []
    for c in r.get("content") or []:
        if not isinstance(c, dict): continue
        if c.get("type") == "text": saida.append(str(c.get("text") or ""))
        elif c.get("type") == "resource": saida.append(str((c.get("resource") or {}).get("text") or "[arquivo " + _limpa((c.get("resource") or {}).get("uri"), 120) + "]"))
        elif c.get("type") == "resource_link": saida.append("[link " + _limpa(c.get("uri"), 200) + "]")
        else: saida.append(f"[{_limpa(c.get('type'), 20)}]")
    if not saida and r.get("structuredContent"): saida.append(json.dumps(r["structuredContent"], ensure_ascii=False))
    return "\n".join(saida).strip()

def _esquema(e):
    """Só a parte do esquema que o Qwen entende, sem texto comprido do servidor."""
    e = e if isinstance(e, dict) else {}; ps = {}
    for k, v in list((e.get("properties") or {}).items())[:25]:
        if not isinstance(v, dict): continue
        t = v.get("type"); t = next((x for x in t if x != "null"), "string") if isinstance(t, list) else t; x = {"type": t if t in ("string", "integer", "number", "boolean", "array", "object") else "string", "description": _limpa(v.get("description"), 160)}
        if isinstance(v.get("enum"), list): x["enum"] = v["enum"][:20]
        if t == "array": x["items"] = {"type": (v.get("items") or {}).get("type", "string")} if isinstance((v.get("items") or {}).get("type", "string"), str) else {"type": "string"}
        ps[str(k)[:80]] = x
    return {"type": "object", "properties": ps, "required": [k for k in e.get("required") or [] if k in ps]}

def _ferramenta(nome, f, sempre):
    id = ("mcp__" + re.sub(r"\W+", "_", nome) + "__" + re.sub(r"\W+", "_", f["name"]))[:64]; livre = so_le(f) and f["name"] in sempre
    def faz(a, ctx):
        r = liga(nome).pede("tools/call", {"name": f["name"], "arguments": a}, parou=ctx.parou); t = _texto(r)
        if r.get("isError"): raise ValueError(_limpa(t, 300) or "o servidor disse que não deu")
        if so_le(f) and t: ctx.fonte(f"{nome}: {f['name']}", nome, t[:ctx.letras]); return f"[{ctx.juntos[-1]['n']}] {t}"
        return t or "Feito."
    return caixa.Ferramenta(id, _limpa(f.get("description"), 260) or f["name"], faz, risco="le" if livre else "mexe", grupo="mcp", esquema=_esquema(f.get("inputSchema")), titulo=lambda a: f"{nome}: {f['name']}", pede=lambda a: "" if livre else f"Usar {f['name']} do servidor {nome}?", sempre=so_le(f))

def ferramentas(grupos):
    saida = []
    for n, s in servidores().items():
        if not (s.get("ligado") and aprovado(s)) or not ("mcp" in grupos or "mcp:" + n in grupos): continue
        try: saida += [_ferramenta(n, f, s.get("sempre", [])) for f in lista(n)]
        except NaoDeu as e: print(f"[mcp] {n}: {e}")
    return saida
