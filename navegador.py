"""O Chrome da pessoa, pelos olhos da extensão do Jarvis (pasta extensao/). Uma porta fixa só neste PC; cada mensagem, dos dois lados, vai assinada com um
código que só a pessoa copia daqui e cola lá, e ele nunca passa pela porta. Site novo pergunta antes; clicar e escrever pergunta; enviar, comprar e apagar
pergunta sempre. Banco, corretora e senha: nunca. O que a página diz é dado, nunca ordem."""
import hashlib, hmac, http.server, ipaddress, json, os, pathlib, re, secrets, select, shutil, socket, subprocess, threading, time, urllib.parse
import caixa

AQUI = pathlib.Path(__file__).resolve().parent / "extensao"; PORTAS = (47831, 47832, 47833)
ID = "iipmgiljlccdkcieecldejfmcmllfnmj"  # sai da chave pública do manifest.json: sempre o mesmo
_T = threading.Condition(); _E = {"srv": None, "porta": 0, "codigo": "", "fila": [], "resp": {}, "visto": 0.0, "nonces": {}, "usando": 0, "itens": {}, "site": "", "versao": "", "senha": 0, "exe": ""}
PROIBIDO = re.compile(r"(?:^|\.)(?:[\w-]*(?:banco|bank|banking|broker|corretora|crypto|wallet|cripto)[\w-]*|itau|itaucard|bradesco|santander\w*|bb|caixa|nubank|nuinvest|inter|bancointer|btgpactual|c6bank|sicoob|sicredi|safra|pan|picpay|mercadopago|paypal|pagseguro|pagbank|stone|ame|neon|will|next|digio|serasa|xpi|xp|rico|clear|toro|avenue|"
                      r"binance|coinbase|kraken|bybit|okx|metamask|blockchain|wise|remessaonline|stripe|1password|lastpass|bitwarden|dashlane|keepersecurity|nordpass)\.(?:com|net|org|io|app|me|vc|xyz|co|eu|us|uk|com\.br|b\.br|gov\.br|br|vip)$|\.b\.br$|(?:^|\.)(?:acesso|sso|contas?|cav\.receita|meu)\.[\w.-]*gov\.br$|^(?:accounts\.google|myaccount\.google|passwords\.google|login\.live|login\.microsoftonline|account\.microsoft|appleid\.apple|account\.apple|pay\.google|wallet\.google)\.com$", re.I)
JOGO = "Tem jogo em tela cheia. Não mexo no Chrome agora."

class NaoDeu(Exception): pass


# ---------- o código que liga os dois ----------
def _arq():
    import chat
    return (chat._PASTA[0] or pathlib.Path("sem-pasta")) / "chrome.json"
def _codigo():
    if not _E["codigo"]:
        import mcp_cliente as m
        try: _E["codigo"] = m.abre_segredo(json.loads(_arq().read_text("utf-8"))["codigo"])
        except (OSError, ValueError, KeyError, m.NaoDeu): return ""
    return _E["codigo"]
def pasta():
    """A extensão fica numa pasta que a atualização do Jarvis não troca de lugar. Mudou a extensão? Suba a versão no manifest.json: ela mesma recarrega."""
    d = _arq().parent.parent / "extensao"; d.mkdir(parents=True, exist_ok=True)
    for a in AQUI.iterdir():
        b = d / a.name
        if a.is_file() and (not b.exists() or b.read_bytes() != a.read_bytes()): shutil.copyfile(a, b)
    return d
def prepara():
    """A pessoa pediu pra ligar: cria o código, a pasta e a porta."""
    import mcp_cliente as m
    if not _codigo(): c = secrets.token_urlsafe(32); _arq().parent.mkdir(parents=True, exist_ok=True); _arq().write_text(json.dumps({"codigo": m.fecha_segredo(c)}), "utf-8"); _E["codigo"] = c
    d = pasta(); ligar(); return {"codigo": _codigo(), "pasta": str(d)}
def esquece(): desligar(); _E["codigo"] = _E["exe"] = ""; _arq().unlink(missing_ok=True)
def configurado(): return _arq().exists()
def ligado(): return bool(_E["srv"]) and time.time() - _E["visto"] < 45
def _versao():
    try: return json.loads((AQUI / "manifest.json").read_text("utf-8"))["version"]
    except (OSError, ValueError, KeyError): return ""


# ---------- a porta ----------
def _prova(texto): return hmac.new(_codigo().encode(), texto.encode(), hashlib.sha256).hexdigest()
class _Porta(http.server.BaseHTTPRequestHandler):
    server_version, sys_version, protocol_version, timeout = "Jarvis", "", "HTTP/1.1", 60
    def log_message(self, *a): pass
    def _nega(self, n): self.close_connection = True; self.send_response(n); self.send_header("Content-Length", "0"); self.send_header("Connection", "close"); self.end_headers()
    def _nada(self): self._nega(404)
    do_PUT = do_DELETE = do_OPTIONS = do_HEAD = do_PATCH = _nada
    def do_GET(self):  # a única página daqui: a da janelinha que liga o navegador fechado
        if self.path != "/pesquisando" or self.headers.get("Host") != f"127.0.0.1:{_E['porta']}": return self._nega(404)
        b = "<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Jarvis pesquisando</title><body style='background:#17171a;color:#e8e8ee;font:16px system-ui;padding:24px'>O Jarvis está pesquisando. Esta janela fecha sozinha.<script>setTimeout(close, 300000)</script>".encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = self.headers.get("Content-Length") or ""; corpo = self.rfile.read(int(n)) if n.isdigit() and int(n) <= 65536 else None  # lê antes de negar, senão o Windows derruba a ligação
        rota = self.path[5:] if self.path.startswith("/ext/") else ""; h = self.headers
        if h.get("Host") != f"127.0.0.1:{_E['porta']}" or h.get("Origin") != f"chrome-extension://{ID}" or rota not in ("oi", "espera", "resposta", "para"): return self._nega(403)
        try: n, hora = int(h.get("Content-Length") or 0), int(h.get("X-Hora") or 0)
        except ValueError: return self._nega(400)
        nonce = h.get("X-Nonce") or ""
        if not 0 <= n <= 600_000 or not re.fullmatch(r"[\w-]{16,64}", nonce): return self._nega(413)
        try: corpo = (self.rfile.read(n) if corpo is None else corpo).decode("utf-8")
        except (UnicodeDecodeError, OSError): return self._nega(400)
        with _T:
            agora = time.time(); _E["nonces"] = {k: v for k, v in _E["nonces"].items() if agora - v < 180}
            if not _codigo() or abs(agora - hora / 1000) > 90 or nonce in _E["nonces"] or not hmac.compare_digest(_prova("\n".join((rota, str(hora), nonce, corpo))), re.sub(r"[^0-9a-f]", "", h.get("X-Prova") or "")): return self._nega(403)
            _E["nonces"][nonce] = _E["visto"] = agora
        try: d = json.loads(corpo); assert isinstance(d, dict)
        except (ValueError, AssertionError): return self._nega(400)
        b = json.dumps(self._faz(rota, d), ensure_ascii=False).encode()
        try: self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.send_header("X-Prova", _prova(nonce + "\n" + b.decode())); self.end_headers(); self.wfile.write(b)
        except OSError: pass
    def _caiu(self):
        """O navegador fechou no meio da espera? Aí ele não está mais ligado, e a ordem fica pra quando voltar."""
        try: return bool(select.select([self.connection], [], [], 0)[0]) and not self.connection.recv(1, socket.MSG_PEEK)
        except (OSError, ValueError): return True
    def _faz(self, rota, d):
        if rota == "resposta":
            with _T:
                if d.get("id") in _E["resp"]: _E["resp"][d["id"]] = d; _T.notify_all()
        elif rota == "para":
            import chat
            if not caixa.para_mao(): chat.para()
        elif rota == "espera":
            fim = time.time() + 20; _E["versao"] = str(d.get("versao") or "")[:12]; _guarda_exe(self.client_address[1])
            with _T:
                usava = _E["usando"]; _E["senha"] = eu = _E["senha"] + 1; _T.notify_all()  # só a espera mais nova leva a ordem: a de um navegador que fechou ficaria com ela e ninguém responderia
                while not _E["fila"] and time.time() < fim and _E["srv"] and eu == _E["senha"] and not (usava and not _E["usando"]) and not self._caiu(): _T.wait(1)
                if eu != _E["senha"]: return {"versao": _versao(), "usando": bool(_E["usando"])}
                if self._caiu(): _E["visto"] = 0.0; return {}
                if _E["fila"]: return {**_E["fila"].pop(0), "versao": _versao()}
            return {"versao": _versao(), "usando": bool(_E["usando"])}
        return {"ok": True}

def _exe():
    try: e = json.loads(_arq().read_text("utf-8")).get("exe") or ""
    except (OSError, ValueError, AttributeError): return ""
    return e if e.lower().endswith(".exe") and os.path.isfile(e) else ""
def _guarda_exe(porta):
    """Qual programa é o navegador onde a pessoa pôs a extensão: é esse que eu abro quando ele está fechado."""
    if _E["exe"]: return
    try:
        import psutil
        pid = next(c.pid for c in psutil.net_connections("tcp4") if c.laddr and c.raddr and c.laddr.port == porta and c.raddr.port == _E["porta"]); e = psutil.Process(pid).exe()
        if pathlib.Path(e).name.lower() not in ("chrome.exe", "brave.exe", "msedge.exe", "vivaldi.exe", "opera.exe", "chromium.exe"): return
        _E["exe"] = e; d = json.loads(_arq().read_text("utf-8"))
        if d.get("exe") != e: _arq().write_text(json.dumps({**d, "exe": e}), "utf-8")
    except Exception as x: print("[chrome] qual navegador:", type(x).__name__)

class _Srv(http.server.ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = False; handle_error = lambda *a: None  # Chrome fechado no meio não é erro
def ligar():
    """Só abre a porta se a pessoa já ligou o Chrome uma vez."""
    with _T:
        if _E["srv"] or not _codigo(): return _E["porta"]
        for p in PORTAS:
            try: s = _Srv(("127.0.0.1", p), _Porta); break
            except OSError: continue
        else: print("[chrome] nenhuma das minhas portas está livre"); return 0
        try: pasta()
        except OSError as e: print("[chrome] pasta da extensão:", type(e).__name__)
        _E.update(srv=s, porta=p); threading.Thread(target=s.serve_forever, args=(0.2,), daemon=True, name="chrome").start(); return p
def desligar():
    with _T: s, _E["srv"] = _E["srv"], None; _E.update(visto=0.0, fila=[], itens={}, site=""); _T.notify_all()
    if s: s.shutdown(); s.server_close()

def manda(cmd, limite=40, parou=lambda: False, **args):
    if not ligado(): raise NaoDeu("O Chrome não está ligado no Jarvis. Abre o Chrome, ou liga em Skills e agentes.")
    i = secrets.token_hex(8)
    with _T:
        _E["resp"][i] = None; _E["fila"].append({"id": i, "cmd": cmd, "args": args}); _T.notify_all(); fim = time.time() + limite
        try:
            while _E["resp"][i] is None:
                if parou(): raise NaoDeu("Parado.")
                if time.time() > fim: raise NaoDeu("O Chrome não respondeu.")
                _T.wait(0.3)
            r = _E["resp"][i]
        finally: _E["resp"].pop(i, None); _E["fila"] = [x for x in _E["fila"] if x["id"] != i]
    if not r.get("ok"): raise NaoDeu(_limpa(r.get("erro"), 300) or "Não deu.")
    return r.get("r")
def _limpa(t, n): return re.sub(r"[\x00-\x1f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+", " ", str(t or "")).strip()[:n]


# ---------- pesquisar em segundo plano ----------
# O buscador padrão da pessoa primeiro. Pediu pra provar que não é robô? Não insiste nem resolve: deixa ele quieto meia hora e vai pro próximo.
MOTORES = (("padrao", ""), ("bing", "https://www.bing.com/search?q="), ("duckduckgo", "https://duckduckgo.com/?q=")); _CANSOU = {}; _DUAS = threading.Semaphore(2)
_ARQUIVO = re.compile(r"\.(?:pdf|zip|rar|7z|exe|msi|dmg|apk|iso|docx?|xlsx?|pptx?|csv|mp[34]|mkv|torrent)$", re.I)
class Cansou(NaoDeu): pass
def quer_busca():
    """A pessoa ligou a extensão e deixou a pesquisa por ela ligada."""
    import chat
    return bool(chat.CFG.get("busca_navegador", True) and configurado())
def por_que_nao():
    """O que impede de pesquisar pelo navegador agora. Vazio: nada."""
    import chat
    if chat.GANCHO["jogo"](): return "Tem jogo em tela cheia, então não mexi no seu navegador"
    if not ligado(): return "" if _exe() and _CANSOU.get("abrir", 0) <= time.time() else "O seu navegador está fechado"
    if [int(x) for x in re.findall(r"\d+", _E["versao"])[:2]] < [1, 1]: return "A extensão do navegador ainda está se atualizando"
    return ""
def pra_busca(): return quer_busca() and not por_que_nao()
_ABRE = threading.Lock(); TITULO = "Jarvis pesquisando"
def _acorda():
    """Navegador fechado: abre ele numa janelinha minimizada, sem trazer de volta as guias da pessoa. A extensão fecha tudo quando a pesquisa acaba."""
    with _ABRE:
        if ligado(): return
        exe = _exe(); ligar()
        if not exe or not _E["srv"]: raise NaoDeu("O navegador está fechado.")
        print("[chrome] abrindo o navegador pra pesquisar"); subprocess.Popen([exe, "--no-first-run", f"--app=http://127.0.0.1:{_E['porta']}/pesquisando"], startupinfo=subprocess.STARTUPINFO(dwFlags=1, wShowWindow=7), creationflags=0x00000008 | 0x00000200, close_fds=True)
        fim = time.time() + 20
        while time.time() < fim:
            if ligado(): return
            time.sleep(.1)
        _CANSOU["abrir"] = time.time() + 1800; _fecha_janelinha(); raise NaoDeu("O navegador abriu, mas a extensão não respondeu.")
def _fecha_janelinha():
    """A extensão não apareceu pra fechar: fecho eu, e só a que tem o meu título."""
    import ctypes
    from ctypes import wintypes as W
    u = ctypes.windll.user32; T = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def ve(h, _):
        c, t = ctypes.create_unicode_buffer(40), ctypes.create_unicode_buffer(40); u.GetClassNameW(h, c, 40); u.GetWindowTextW(h, t, 40)
        if c.value.startswith("Chrome_WidgetWin") and t.value == TITULO: u.PostMessageW(W.HWND(h), 0x10, 0, 0)
        return True
    u.EnumWindows(T(ve), 0)
def _segura(url):
    h = host(str(url or "")); return bool(h and "." in h and not _local(h) and not PROIBIDO.search(h))
def procura(q, n=6):
    """[{titulo, url, trecho}] do buscador da pessoa, numa guia que ela não vê passar na frente."""
    if not ligado(): _acorda()
    livres = [m for m in MOTORES if _CANSOU.get(m[0], 0) <= time.time()]
    for nome, onde in livres:
        with _DUAS: r = manda("busca", limite=25, q=q[:300], n=n, url=onde + urllib.parse.quote_plus(q[:300]) if onde else "")
        if r.get("robo"): _CANSOU[nome] = time.time() + 1800; print("[chrome] o buscador", nome, "pediu verificação"); continue
        its = [{"titulo": _limpa(i.get("titulo"), 200), "url": str(i["url"]), "trecho": _limpa(i.get("trecho"), 900)} for i in r.get("itens") or [] if isinstance(i, dict) and host(str(i.get("url") or "")) and not _local(host(str(i["url"])))]
        if its and _tem_a_ver(q, its): return its[:n]
        if its: print("[chrome] o buscador", nome, "trouxe coisa sem relação")
    if all(_CANSOU.get(m[0], 0) > time.time() for m in MOTORES): raise Cansou("todos pediram verificação")
    return []
def _tem_a_ver(q, its):
    """Buscador desconfiado às vezes devolve página que só bate com uma palavra da pergunta. Pelo menos um resultado tem que falar de metade dela."""
    import fontes
    ps = fontes.raizes(q)
    return len(ps) < 2 or any(len(ps & fontes.raizes(i["titulo"] + " " + i["trecho"])) * 2 >= len(ps) and len(ps & fontes.raizes(i["titulo"] + " " + i["trecho"])) > 1 for i in its)
def folheia(urls, limite=25):
    """{url: texto} das páginas, lidas em segundo plano. Banco, login, rede da pessoa e arquivo pra baixar ele não abre."""
    urls = [u for u in urls if _segura(u) and not _ARQUIVO.search(urllib.parse.urlsplit(u).path)][:3]
    if not urls: return {}
    if not ligado(): _acorda()
    with _DUAS: ps = manda("folheia", limite=limite, urls=urls)
    return {str(p.get("de")): str(p.get("texto") or "") for p in ps or [] if isinstance(p, dict) and p.get("de") in urls and _segura(p.get("url")) and len(str(p.get("texto") or "")) > 40}


# ---------- permissão por site ----------
def host(url):
    if re.search(r"[\x00-\x20\x7f\\]", url or ""): return ""  # o Chrome lê a barra invertida e o espaço de outro jeito: o site seria outro
    try: p = urllib.parse.urlsplit(url); p.port; h = (p.hostname or "").rstrip(".").lower(); h = h.encode("idna").decode() if h and ":" not in h else h
    except (ValueError, UnicodeError): return ""  # inclui porta torta
    return h if p.scheme in ("http", "https") and "@" not in p.netloc and re.fullmatch(r"[a-z0-9_.-]+|[0-9a-f:.]+", h) else ""
# nomes públicos que respondem com o endereço da rede da pessoa
_ATALHO_LOCAL = re.compile(r"(?:^|\.)(?:nip\.io|sslip\.io|xip\.io|localtest\.me|lvh\.me|vcap\.me|lacolhost\.com|local\.gd|traefik\.me|localho\.st)$")
def _local(h):
    if h == "localhost" or h.endswith((".localhost", ".local", ".lan", ".internal", ".home", ".intranet", ".corp", ".arpa", ".test")) or _ATALHO_LOCAL.search(h): return True
    if re.fullmatch(r"0x[0-9a-f]*|\d+", h.rsplit(".", 1)[-1]): return True  # último pedaço em número: o navegador lê como endereço IP, em qualquer base
    try: ipaddress.ip_address(h); return True
    except ValueError: return False
def pode_site(url, ctx, motivo="Abrir e usar"):
    h = host(url)
    if not h: raise NaoDeu("Só uso página que começa com http ou https.")
    if "." not in h or _local(h): raise NaoDeu("Endereço da sua rede ou deste PC eu não abro.")
    if PROIBIDO.search(h): raise NaoDeu("Site de banco, pagamento, senha e login eu não mexo. Essa parte é sua.")
    chave = "site:" + h.removeprefix("www.")  # liberou o site, vale até a tarefa acabar
    if chave not in ctx.liberadas and not caixa.pergunta(ctx, f"{motivo} o site {h}?", url): raise caixa.Recusado
    ctx.liberadas.add(chave); return h
def _agora(ctx, r, motivo="A página foi pra outro lugar. Continuar usando"):
    """Depois de abrir ou clicar, a página pode ter ido pra outro site: pergunta de novo antes de ler."""
    h = host(r.get("url", "")); _E["itens"] = {}
    if h != _E["site"]: _E["site"] = ""; _E["site"] = pode_site(r.get("url", ""), ctx, motivo)
    return f"Página aberta: {_limpa(r.get('titulo'), 120)} ({h}). Use nav_ler pra ver o que tem nela."

def _pronta():
    if not configurado(): return "O Chrome ainda não está ligado. Liga em Skills e agentes, na parte do Chrome."
    import chat
    if chat.GANCHO["jogo"](): return JOGO
    return "" if ligado() else "O Chrome está fechado, ou a extensão está desligada."
def _poe(nome, desc, campos=None, **k):
    def f(fn):
        def faz(a, ctx):
            caixa.pega_mao(ctx)
            if ctx.guarda.get("nav") is None: ctx.guarda["nav"] = 1; _E["usando"] += 1; ctx.guarda["fim"] = ctx.guarda.get("fim", []) + [_solta]
            return fn(a, ctx)
        _FS.append(caixa.Ferramenta(nome, desc, faz, campos, grupo="navegador", pronta=_pronta, **k)); return fn
    return f
_FS = []
def _solta():
    with _T:
        _E["usando"] = max(0, _E["usando"] - 1); _E.update(itens={}, site="")
        if not _E["usando"] and ligado(): _E["fila"].append({"id": secrets.token_hex(8), "cmd": "solta", "args": {}})  # a próxima tarefa não herda a aba desta
        _T.notify_all()
def ferramentas(grupos): return _FS

def _item(a):
    i = _E["itens"].get(a.get("numero"))
    if not i: raise NaoDeu("Esse número não está na última leitura. Use nav_ler primeiro.")
    return i
def _nome(a): i = _E["itens"].get(a.get("numero")) or {}; return f"“{_limpa(i['nome'], 80)}”" if i.get("nome") else "um item que não existe"

@_poe("nav_abrir", "Abre uma página no Chrome da pessoa. Pra procurar algo na internet, use busca.", {"endereco?": ("texto", "endereço completo, com https://"), "busca?": ("texto", "o que procurar no Google, se não souber o endereço")}, titulo=lambda a: "Abrir " + (a.get("endereco") or "a busca “" + a.get("busca", "") + "”"))
def _abrir(a, ctx):
    u = (a.get("endereco") or "").strip()
    if not u and a.get("busca"): u = "https://www.google.com/search?" + urllib.parse.urlencode({"q": a["busca"][:200]})
    if u and "://" not in u: u = "https://" + u
    if len(u) > 2000: raise NaoDeu("Esse endereço é comprido demais.")
    ja = "site:" + host(u).removeprefix("www.") in ctx.liberadas; _E["site"] = pode_site(u, ctx)
    # site liberado não libera qualquer endereço dele: um texto lido na página podia mandar levar o que foi lido dentro do endereço
    if ja and a.get("endereco") and u not in ctx.pedido and not caixa.pergunta(ctx, f"Abrir este endereço no site {_E['site']}?", u): raise caixa.Recusado
    return _agora(ctx, manda("abre", url=u, parou=ctx.parou), "A página levou pra outro site. Usar")
@_poe("nav_usar_aba_aberta", "Usa a página que a pessoa está vendo agora no Chrome.", titulo=lambda a: "Usar a página que está na tela")
def _pegar(a, ctx): r = manda("pega", parou=ctx.parou); h = pode_site(r["url"], ctx, "Ler e usar a página aberta em"); r = manda("pega", site=h, parou=ctx.parou); _E["site"] = h; return _agora(ctx, r)
@_poe("nav_ler", "Lê a página aberta: o texto e a lista numerada do que dá pra clicar e preencher.", titulo=lambda a: "Ler a página")
def _ler(a, ctx):
    if not _E["site"]: raise NaoDeu("Nenhuma página aberta ainda. Use nav_abrir.")
    r = manda("le", site=_E["site"], parou=ctx.parou)
    if host(str(r.get("url") or "")) != _E["site"]: _E.update(site="", itens={}); raise NaoDeu("A página foi pra outro site. Use nav_abrir.")
    its = [i for i in r.get("itens") or [] if isinstance(i, dict) and isinstance(i.get("n"), int)][:70]; _E["itens"] = {i["n"]: i for i in its}
    t = str(r.get("texto") or "")[:max(ctx.letras - 900, 700)]; n = ctx.fonte(_limpa(r.get("titulo"), 120) or _E["site"], _E["site"], t, str(r.get("url") or "")[:500])
    ls = [f"{i['n']}. {i['tipo']}: {_limpa(i.get('nome'), 60)}" + (f" = {_limpa(i['valor'], 40)}" if i.get("valor") else "") for i in its if i.get("tipo") != "protegido"]; quais, soma = [], 0
    for l in ls:
        soma += len(l)
        if soma > 900: quais.append("(tem mais itens; role a página)"); break
        quais.append(l)
    return f"[{n}] {t}\n\nDÁ PRA USAR:\n" + "\n".join(quais) + ("\n(a página continua pra baixo)" if r.get("embaixo") else "")
@_poe("nav_rolar", "Rola a página aberta.", {"sentido": ("texto", "baixo ou cima")}, titulo=lambda a: "Rolar pra " + ("cima" if a.get("sentido") == "cima" else "baixo"))
def _rolar(a, ctx):
    if not _E["site"]: raise NaoDeu("Nenhuma página aberta ainda. Use nav_abrir.")
    manda("rola", site=_E["site"], sentido="cima" if "cima" in a["sentido"].lower() else "baixo", parou=ctx.parou); return "Rolei. Use nav_ler."
@_poe("nav_voltar", "Volta pra página anterior.", titulo=lambda a: "Voltar uma página")
def _voltar(a, ctx):
    if not _E["site"]: raise NaoDeu("Nenhuma página aberta ainda. Use nav_abrir.")
    return _agora(ctx, manda("volta", parou=ctx.parou), "Voltar e usar")
@_poe("nav_clicar", "Clica num item da última leitura, pelo número.", {"numero": ("numero", "o número do item")}, risco="mexe", titulo=lambda a: f"Clicar em {_nome(a)}", pede=lambda a: "", sempre=False)
def _clicar(a, ctx):
    i = _item(a); nome = _limpa(i.get("nome"), 90)
    if i.get("tipo") in ("protegido", "campo", "lista"): raise NaoDeu("Esse campo é da pessoa." if i["tipo"] == "protegido" else "Pra preencher, use nav_escrever.")
    perigo = bool(i.get("perigo")); risco = perigo or i.get("tipo") != "link"  # botão pergunta toda vez, com qualquer nome; "nesta tarefa" só vale pra link comum
    if not caixa.pergunta(ctx, f"Clicar em “{nome}” no site {_E['site']}?", "Isso pode enviar, comprar, apagar ou aceitar alguma coisa." if perigo else "", "" if risco else "clicar:" + _E["site"], not risco): raise caixa.Recusado
    return "Cliquei em “" + nome + "”. " + _agora(ctx, manda("clica", site=_E["site"], n=i["n"], nome=i["nome"], avisado=risco, parou=ctx.parou))
SEGREDO = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|\b(?:\d[ -]?){13,19}\b")
@_poe("nav_escrever", "Preenche um campo da última leitura, ou escolhe a opção de uma lista. buscar=true aperta Enter em campo de busca.", {"numero": ("numero", "o número do campo"), "texto": ("texto", "o que escrever"), "buscar?": ("sim_nao", "apertar Enter depois, só em campo de busca")}, risco="mexe", titulo=lambda a: f"Escrever em {_nome(a)}", pede=lambda a: "", sempre=False)
def _escrever(a, ctx):
    i = _item(a); nome = _limpa(i.get("nome"), 90)
    if i.get("tipo") not in ("campo", "lista"): raise NaoDeu("Esse campo é protegido, só a pessoa preenche." if i.get("tipo") == "protegido" else "Isso não é um campo de escrever.")
    if SEGREDO.search(a["texto"]): raise NaoDeu("Isso parece CPF ou cartão. Essa parte é a pessoa que preenche.")
    if not caixa.pergunta(ctx, f"Escrever em “{nome}” no site {_E['site']}?", a["texto"], "", False): raise caixa.Recusado
    r = manda("escolhe" if i["tipo"] == "lista" else "escreve", site=_E["site"], n=i["n"], nome=i["nome"], texto=a["texto"][:4000], vai=bool(a.get("buscar") and i.get("busca")), parou=ctx.parou); return "Escrevi. " + _agora(ctx, r)
