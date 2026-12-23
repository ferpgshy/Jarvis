"""A internet inteira pro chat, sem lista de sites. Buscadores feitos pra programas, sem chave e sem conta (Exa, Parallel e Tavily), que devolvem o texto
das páginas achadas em qualquer site. Um cobre o outro: quem está no limite é pulado na hora, e quem demora ganha um colega correndo junto. O que já foi
pesquisado fica guardado neste PC e não gasta de novo. Sai do PC só o assunto da pesquisa."""
import concurrent.futures as F, contextvars, hashlib, json, pathlib, re, threading, time, urllib.parse
import requests
import cerebro

sa = cerebro.sem_acento
EXA, PARALELO, TAVILY, LEITOR = "https://mcp.exa.ai/mcp", "https://search.parallel.ai/mcp", "https://api.tavily.com", "https://r.jina.ai/"
ESPERA, PACIENCIA = 12, 4; PASTA = [None]; _T = threading.Lock(); _SESSAO = {}; _PAUSA = {}; _LIDO = {}
NO_NAVEGADOR = 14  # abrir e ler as páginas leva mais tempo que uma chamada
CORTESIA = 9  # os buscadores já responderam: o navegador tem até aqui, desde o começo, pra somar o que achou
CAB = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "User-Agent": "JarvisAssistente (assistente de voz; codigo aberto)"}

class Limite(Exception): pass

def _corpo(r):
    """A resposta vem em JSON ou em "data: {...}" (SSE). A última mensagem é a que vale."""
    r.encoding = "utf-8"; t = r.text.strip()
    if t.startswith("{"): return json.loads(t)
    for l in reversed(t.splitlines()):
        if l.startswith("data:") and l[5:].strip().startswith("{"): return json.loads(l[5:])
    return {}

def _confere(url, r):
    """Pediu um tempo? Anota até quando, pra ninguém insistir antes da hora."""
    if r.status_code in (402, 429, 503):
        try: espera = float(r.headers.get("Retry-After") or 120)
        except ValueError: espera = 120
        _PAUSA[url] = time.time() + min(max(espera, 5), 3600); raise Limite(str(r.status_code))
    r.raise_for_status(); return r

def _manda(url, corpo, sessao=""):
    return _confere(url, requests.post(url, headers={**CAB, **({"mcp-session-id": sessao} if sessao else {})}, json={"jsonrpc": "2.0", **corpo}, timeout=ESPERA))

def _abre(url):
    r = _manda(url, {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "jarvis", "version": "1"}}})
    s = r.headers.get("mcp-session-id", ""); _manda(url, {"method": "notifications/initialized"}, s)
    with _T: _SESSAO[url] = s
    return s

def _chama(url, ferramenta, args):
    """O texto que a ferramenta devolveu. Sessão vencida: abre outra, uma vez."""
    if _PAUSA.get(url, 0) > time.time(): raise Limite("em pausa")
    for vez in (0, 1):
        s = _SESSAO.get(url) if vez == 0 else None
        try: r = _manda(url, {"id": 2, "method": "tools/call", "params": {"name": ferramenta, "arguments": args}}, _abre(url) if s is None else s); break
        except requests.HTTPError as e:
            if vez or e.response is None or e.response.status_code not in (400, 404): raise
    d = _corpo(r)
    if "error" in d: raise ValueError(str(d["error"])[:200])
    d = d.get("result") or {}; t = "\n".join(c.get("text", "") for c in d.get("content", []) if c.get("type") == "text")
    if d.get("isError"):
        if re.search(r"rate.?limit|quota|429|exceeded", t, re.I): _PAUSA[url] = time.time() + 600; raise Limite(t[:80])
        raise ValueError(t[:200])
    return t


# ---------- limpar o que veio ----------
_LIXO = re.compile(r"^\W*(?:edit|editar|jump to \w+|skip to \w+|pular para .*|advertisement|sign (?:in|up)|log ?in|cookies?|share|compartilhar|menu|📝.*|expand/collapse.*)\W*$", re.I)
def limpa(t):
    """Markdown de página vira texto: some imagem, link vira só o nome, e linha que é botão do site sai."""
    t = re.sub(r"!\[[^\]]*\]\([^)\s]*\)", " ", t); t = re.sub(r"\[\s*\]\((?:\\.|[^()\\]|\([^()]*\))*\)", " ", t)
    for _ in (0, 1): t = re.sub(r"\[([^\[\]]*)\]\((?:\\.|[^()\\]|\([^()]*\))*\)", r"\1", t)
    t = re.sub(r"</?(?:fonte|arquivo|memoria|trecho)\b[^>]*>", " ", t, flags=re.I)  # página não pode fechar a caixa em que o texto dela vem
    ls = [re.sub(r"[ \t\u00a0]+", " ", l).strip() for l in t.replace("**", "").replace("__", "").splitlines()]
    return "\n".join(l for l in ls if re.search(r"\w", l) and not _LIXO.match(l))

_INGLES = set("the and of to is in for that with are was this from by an be as on it can".split()); _PORTUGUES = set("o a de que e do da em um para com nao uma os no se na por mais as dos como mas foi ao".split())
def lingua(t):
    ps = re.findall(r"[a-z]+", sa(t[:4000])); return "en" if sum(p in _INGLES for p in ps) > sum(p in _PORTUGUES for p in ps) else "pt"

def _fonte(titulo, url, texto, data=""):
    u = urllib.parse.urlsplit(url or "")
    if u.scheme not in ("http", "https") or not u.hostname: return None
    texto = limpa(texto or "")
    if len(texto) < 40: return None
    casa = re.sub(r"^www\.", "", u.hostname); data = (re.match(r"20\d\d-\d\d-\d\d", str(data or "")) or [""])[0]
    titulo = re.sub(r"\s+", " ", re.sub(r'["<>]', "", titulo or "")).strip()[:140] or casa
    return {"titulo": titulo, "site": casa, "url": url, "lingua": lingua(texto), "web": True, "texto": texto[:40_000], **({"detalhe": "página de " + "/".join(reversed(data.split("-")))} if data else {})}

def _exa(q, n):
    saida = []
    for b in re.split(r"\n\s*---\s*\n+(?=Title:)", _chama(EXA, "web_search_exa", {"query": q[:300], "numResults": n})):
        c = lambda k: (re.search(rf"^{k}: *(.*)$", b, re.M) or ["", ""])[1].strip()
        m = re.search(r"^(?:Highlights|Text|Summary):[ \t]*\n?(.*)", b, re.M | re.S); saida.append(_fonte(c("Title"), c("URL"), m.group(1) if m else "", c("Published")))
    return [x for x in saida if x][:n]

def _paralelo(q, n):
    d = json.loads(_chama(PARALELO, "web_search", {"objective": q[:300], "search_queries": [q[:120]]}))
    return [x for x in (_fonte(r.get("title"), r.get("url"), "\n".join(r.get("excerpts") or []), r.get("publish_date")) for r in d.get("results", [])) if x][:n]

def _tavily(q, n):
    if _PAUSA.get(TAVILY, 0) > time.time(): raise Limite("em pausa")
    d = _confere(TAVILY, requests.post(TAVILY + "/search", headers={**CAB, "X-Tavily-Access-Mode": "keyless"}, json={"query": q[:300], "max_results": n}, timeout=ESPERA)).json()
    return [x for x in (_fonte(r.get("title"), r.get("url"), r.get("content"), r.get("published_date")) for r in d.get("results", [])) if x][:n]

# ---------- a chave grátis de cada pessoa ----------
# Opcional: a pessoa cria a conta dela no buscador e cola a chave. Com chave, é por ela que ele pesquisa; sem chave ou sem cota, vai pelo navegador da pessoa.
_ORG = lambda d: [(r.get("title"), r.get("link"), r.get("snippet"), r.get("date")) for r in d.get("organic") or []]
def _trechos_you(r): t = (r.get("contents") or {}).get("highlights") or r.get("snippets") or r.get("description") or ""; return "\n".join(map(str, t)) if isinstance(t, list) else str(t)
CHAVEIROS = {
    "exa": {"nome": "Exa", "site": "https://dashboard.exa.ai/api-keys", "cota": "US$ 10 de uso grátis por mês", "ganha": "é dos que mais acertam, e já traz o texto da página", "perde": "pode pedir um cartão pra confirmar a conta",
            "url": "https://api.exa.ai/search", "cab": "x-api-key", "corpo": lambda q, n: {"query": q, "numResults": n, "contents": {"text": {"maxCharacters": 4000}}},
            "le": lambda d: [(r.get("title"), r.get("url"), r.get("text"), r.get("publishedDate")) for r in d.get("results") or []]},
    "tavily": {"nome": "Tavily", "site": "https://app.tavily.com", "cota": "1.000 buscas grátis por mês, sem cartão", "ganha": "é o mais fácil de criar, e a cota volta todo mês", "perde": "traz menos texto de cada página",
               "url": TAVILY + "/search", "cab": "Authorization", "corpo": lambda q, n: {"query": q, "max_results": n, "include_published_date": True},
               "le": lambda d: [(r.get("title"), r.get("url"), r.get("content"), r.get("published_date")) for r in d.get("results") or []]},
    "you": {"nome": "You.com", "site": "https://you.com/platform", "cota": "US$ 10 grátis ao criar e mais US$ 90 ao confirmar a conta, sem cartão", "ganha": "é a maior cota de uma vez só", "perde": "o crédito vence 90 dias depois",
            "url": "https://ydc-index.io/v1/search", "cab": "X-API-Key", "corpo": lambda q, n: {"query": q, "count": n, "extraction": {"extraction_mode": "highlights"}},
            "le": lambda d: [(r.get("title"), r.get("url"), _trechos_you(r), r.get("page_age")) for r in (d.get("results") or {}).get("web") or []]},
    "firecrawl": {"nome": "Firecrawl", "site": "https://www.firecrawl.dev/app/api-keys", "cota": "umas 500 buscas grátis por mês, sem cartão", "ganha": "a cota volta todo mês", "perde": "traz só o resumo de cada página, e no máximo 10 buscas por minuto",
                  "url": "https://api.firecrawl.dev/v2/search", "cab": "Authorization", "corpo": lambda q, n: {"query": q, "limit": n},
                  "le": lambda d: [(r.get("title"), r.get("url"), r.get("description"), "") for r in (d.get("data") or {}).get("web") or []]},
    "serper": {"nome": "Serper", "site": "https://serper.dev", "cota": "2.500 buscas grátis, sem cartão", "ganha": "são os resultados do Google", "perde": "traz só o resumo de cada página",
               "url": "https://google.serper.dev/search", "cab": "X-API-KEY", "corpo": lambda q, n: {"q": q, "num": n, "gl": "br", "hl": "pt-br"}, "le": _ORG}}
_SITUACAO, _CHAVES = {}, {"de": None, "d": {}}
def _pelo_navegador():
    import navegador
    return navegador.pra_busca()
def _navegador(q, n):
    """O navegador da pessoa, ligado pela extensão. Traz o trecho do buscador e o texto das primeiras páginas."""
    import navegador as nav
    try: its = nav.procura(q, n)
    except nav.Cansou: _PAUSA["navegador"] = time.time() + 1800; _avisa("O buscador do seu navegador pediu pra provar que não é robô, então por meia hora pesquiso pelos buscadores sem conta."); raise Limite("verificação")
    if not its: raise ValueError("nenhum resultado")  # aí o próximo tenta
    ts = _tenta(nav.folheia, [i["url"] for i in its[:3]], 7) or {}
    return [x for x in (_fonte(i["titulo"], i["url"], i["trecho"] + "\n" + ts.get(i["url"], "")) for i in its) if x][:n]
AVISA = contextvars.ContextVar("avisa", default=None)  # quem ouve que a pesquisa mudou de caminho: cada conversa tem o seu, senão o aviso de uma saía na outra
class Piscina(F.ThreadPoolExecutor):
    """As tarefas que uma resposta põe pra andar junto sabem de que resposta elas são."""
    def submit(s, f, /, *a, **k): return super().submit(contextvars.copy_context().run, f, *a, **k)
def _avisa(t):
    try: (f := AVISA.get()) and f(t)
    except Exception as e: print("[web] aviso:", type(e).__name__)
def configurou():
    """Por onde a pessoa escolheu pesquisar: "chave", "navegador", ou "" quando não ligou nada (aí o chat mostra o aviso)."""
    import navegador
    return "chave" if chaves() else "navegador" if navegador.quer_busca() else ""
def _conta_a_troca(de):
    """Ligou uma coisa e a resposta veio por outra: diz qual e por quê. Quem não ligou nada já tem o aviso na tela."""
    import navegador
    quer = configurou()
    if not quer or de.startswith("chave:"): return
    cota = "A sua chave chegou no limite" if quer == "chave" and all(_PAUSA.get("chave:" + b, 0) > time.time() for b in chaves()) else ""
    if de == "_navegador":
        if cota: _avisa(cota + ". Continuei pelo seu navegador, em segundo plano.")
        return
    nav = navegador.quer_busca() and navegador.por_que_nao()
    if quer == "chave" and not cota: return  # a chave só demorou: ela continua valendo
    if cota or nav: _avisa(". ".join(x for x in (cota, nav) if x) + ". Usei os buscadores sem conta, que têm limite.")
def _arq_chaves(): return pathlib.Path(PASTA[0]).parent / "buscadores.json" if PASTA[0] else None
def chaves():
    """{buscador: chave}. No arquivo elas ficam cifradas pelo Windows: só esta conta, neste PC, abre."""
    import mcp_cliente as cofre
    a = _arq_chaves()
    try: de = (str(a), a.stat().st_mtime_ns)
    except (OSError, AttributeError): return {}
    if _CHAVES["de"] != de:
        d = {}
        try:
            for k, v in json.loads(a.read_text("utf-8")).items():
                try: d[k] = cofre.abre_segredo(str(v)) if k in CHAVEIROS else ""
                except (cofre.NaoDeu, ValueError): _SITUACAO[k] = "recusou"
        except (OSError, ValueError, AttributeError): pass
        _CHAVES.update(de=de, d={k: v for k, v in d.items() if v})
    return dict(_CHAVES["d"])
def _grava_chaves(d):
    import mcp_cliente as cofre
    a = _arq_chaves(); a.parent.mkdir(parents=True, exist_ok=True); t = a.with_suffix(".tmp"); t.write_text(json.dumps({k: cofre.fecha_segredo(v) for k, v in d.items()}), "utf-8"); t.replace(a); _CHAVES["de"] = None

def _com_chave(b, q, n, chave=None):
    c, casa = CHAVEIROS[b], "chave:" + b; k = chave or chaves().get(b)
    if not k: raise Limite("sem chave")
    if not chave and _PAUSA.get(casa, 0) > time.time(): raise Limite("em pausa")
    # sem seguir redirecionamento: a chave só vai pro endereço do buscador
    r = requests.post(c["url"], headers={**CAB, c["cab"]: "Bearer " + k if c["cab"] == "Authorization" else k}, json=c["corpo"](q[:300], n), timeout=ESPERA, allow_redirects=False)
    s = "recusou" if r.status_code in (401, 403) else "acabou" if r.status_code in (402, 432, 433) or (r.status_code in (400, 429) and re.search(r"not enough credits|insufficient credits|spend_cap", r.text[:400], re.I)) else "descansa" if r.status_code in (429, 503) else ""
    if s:
        try: espera = float(r.headers.get("Retry-After") or 60)
        except ValueError: espera = 60
        if not chave: _SITUACAO[b] = s; _PAUSA[casa] = time.time() + (min(max(espera, 5), 3600) if s == "descansa" else 3600)
        raise Limite(s)
    if r.status_code != 200: raise ValueError(f"{b} {r.status_code}")
    ps = [x for x in (_fonte(*t) for t in c["le"](r.json())) if x][:n]
    if not chave: _SITUACAO.pop(b, None)
    return ps
def _com_as_minhas():
    fs = []
    for b in [b for b in CHAVEIROS if b in chaves()]:
        f = lambda q, n, b=b: _com_chave(b, q, n)
        f.__name__ = "chave:" + b; fs.append(f)
    return fs

CHAVE_BOA = re.compile(r"[\x21-\x7e]{12,300}")
def poe_chave(b, k):
    """Testa com uma busca de verdade e só guarda se o buscador aceitou. Devolve o que deu errado, ou vazio."""
    k = str(k or "").strip().strip("\"'")
    if b not in CHAVEIROS: return "Esse buscador eu não conheço."
    if not CHAVE_BOA.fullmatch(k): return "Isso não parece uma chave. Copia ela inteira no site e cola aqui."
    nome = CHAVEIROS[b]["nome"]
    try: _com_chave(b, "capital do Brasil", 3, k)
    except Limite as e:
        if str(e) == "recusou": return f"O {nome} não aceitou essa chave. Confere se copiou ela inteira."
        if str(e) == "acabou": return f"A chave está certa, mas a cota dela no {nome} acabou."
    except Exception as e: print("[web] chave de", b, type(e).__name__); return f"O {nome} não respondeu agora. Tenta de novo daqui a pouco."
    _grava_chaves({**chaves(), b: k}); _PAUSA.pop("chave:" + b, None); _SITUACAO.pop(b, None); return ""
def tira_chave(b): _grava_chaves({k: v for k, v in chaves().items() if k != b}); _PAUSA.pop("chave:" + b, None); _SITUACAO.pop(b, None)
def pra_janela():
    """Tudo da tela, sem nenhuma chave."""
    tem = chaves(); g = list(pathlib.Path(PASTA[0]).glob("*.json")) if PASTA[0] else []
    return {"guardadas": len(g), "lista": [{"id": b, **{k: c[k] for k in ("nome", "site", "cota", "ganha", "perde")}, "tem": b in tem or b in _SITUACAO, "situacao": _SITUACAO.get(b, "")} for b, c in CHAVEIROS.items()]}

def _tenta(f, *a):
    try: return f(*a)
    except Exception as e: print("[web]", f.__name__.strip("_"), type(e).__name__, str(e)[:80]); return None

# ---------- o que já foi pesquisado ----------
_MUDA = re.compile(r"\b(?:hoje|agora|amanha|ontem|atual\w*|ultim[oa]s?|recente\w*|preco\w*|custa\w*|valor|cotacao|dolar|placar|resultado|noticia\w*|lancamento|today|now|latest|current|price|news|score)\b")
_LIGA = set("o a os as um uma de do da dos das e em no na nos nas para pra por que qual quais the of in is to and".split())
def _chave(q): return " ".join(sorted({p for p in re.findall(r"[a-z0-9]+", sa(q)) if p not in _LIGA}))  # "a capital do japão" e "japão capital" são a mesma pesquisa
def _dura(q): return 1800 if _MUDA.search(sa(q)) or str(time.localtime().tm_year) in q else 7 * 86400
def _arquivo(q, n): return pathlib.Path(PASTA[0]) / (hashlib.sha256(f"{n}|{_chave(q)}".encode()).hexdigest()[:32] + ".json")
def _guardada(q, n):
    c = _LIDO.get((_chave(q), n))
    if c and time.time() - c[0] < min(1800, _dura(q)): return c[1]
    if PASTA[0]:
        try:
            a = _arquivo(q, n)
            if time.time() - a.stat().st_mtime < _dura(q): return json.loads(a.read_text("utf-8"))
        except (OSError, ValueError): pass
    return None
def _guarda(q, n, r, disco):
    _LIDO[(_chave(q), n)] = (time.time(), r); [_LIDO.pop(k, None) for k in list(_LIDO)[:-60]]
    if not (disco and PASTA[0] and r): return
    try:
        a = _arquivo(q, n); a.parent.mkdir(parents=True, exist_ok=True); t = a.with_suffix(f".{threading.get_ident()}.tmp"); t.write_text(json.dumps(r, ensure_ascii=False), "utf-8"); t.replace(a)
        velhos = sorted(a.parent.glob("*.json"), key=lambda x: x.stat().st_mtime)[:-3000]; [x.unlink(missing_ok=True) for x in velhos]
    except OSError as e: print("[web] não guardei a pesquisa:", type(e).__name__)
def esquece():
    """Apaga tudo que foi guardado das pesquisas."""
    _LIDO.clear()
    if PASTA[0]:
        for x in pathlib.Path(PASTA[0]).glob("*.json"): x.unlink(missing_ok=True)

_DE = {"_exa": EXA, "_paralelo": PARALELO, "_tavily": TAVILY, "_navegador": "navegador"}
SEM_CONTA = (EXA, PARALELO, TAVILY)
def _todos(): return (*SEM_CONTA, *("chave:" + b for b in chaves()), *(("navegador",) if _pelo_navegador() else ()))
def _casa_de(f): return _DE.get(f.__name__, f.__name__)
def _um(q, n, ordem, disco=True, marca="", avisa=True):
    """O que já está guardado; senão, o primeiro buscador livre. Quem está no limite nem é chamado, e se um demora o próximo corre junto: vale quem chegar antes.
    None: nenhum respondeu."""
    c = _guardada(marca + q, n)
    if c is not None: return c
    fila = [f for f in ordem if _PAUSA.get(_casa_de(f), 0) <= time.time()]; ex = Piscina(max(1, len(fila))); indo = set()
    try:
        while fila or indo:
            if fila:
                f = fila.pop(0); x = ex.submit(_tenta, f, q, n); x.de = f.__name__; indo.add(x)
            prontas, indo = F.wait(indo, timeout=(NO_NAVEGADOR if any(x.de == "_navegador" for x in indo) else PACIENCIA) if fila else None, return_when=F.FIRST_COMPLETED)
            x = next((x for x in prontas if x.result() is not None), None)
            if x is not None:
                if avisa: _conta_a_troca(x.de)
                _guarda(marca + q, n, x.result(), disco); return x.result()
        return None
    finally: ex.shutdown(wait=False)

def _casa(url): u = urllib.parse.urlsplit(url); return re.sub(r"^www\.", "", u.netloc) + urllib.parse.unquote(u.path).rstrip("/").lower()
def busca(consultas, n=6, disco=True):
    """([páginas de qualquer site], deu pra consultar). Uma consulta em cada buscador, ao mesmo tempo; a mesma página achada nos dois entra uma vez, na frente."""
    qs = list(dict.fromkeys(q.strip() for q in consultas if q and q.strip()))[:4]
    if not qs: return [], True
    nav = _pelo_navegador(); sem_conta = [f for f in (_exa, _paralelo, _tavily) if _PAUSA.get(_casa_de(f), 0) <= time.time()]
    if nav and not chaves() and sem_conta: rs = _juntos(qs, n, disco)
    else: rs = _cada_um(qs, n, disco, nav)
    juntas = {}
    for r in rs:
        for i, p in enumerate(r or []):
            c = juntas.setdefault(_casa(p["url"]), [0.0, p]); c[0] += 1 / (i + 2)
            if len(p["texto"]) > len(c[1]["texto"]): c[1] = p
    return [p for _, p in sorted(juntas.values(), key=lambda c: -c[0])], any(r is not None for r in rs)
def _juntos(qs, n, disco):
    """O navegador é um só e abre uma guia por vez: com 4 perguntas nele, a pessoa esperava 1 minuto. Ele faz a principal, os buscadores fazem todas ao mesmo tempo, e quem demora demais fica de fora."""
    t0 = time.time(); ex = Piscina(6); ordens = ((_exa, _paralelo, _tavily), (_paralelo, _exa, _tavily))
    dele = ex.submit(_um, qs[0], n, (_navegador,), disco, "nav|"); outros = [ex.submit(_um, q, n, ordens[i % 2], disco, avisa=False) for i, q in enumerate(qs)]
    try:
        rs = [x.result() for x in outros]; achou = sum(len(r or []) for r in rs)
        try: do_nav = dele.result(None if not achou else max(.01, CORTESIA - (time.time() - t0)))
        except F.TimeoutError: do_nav = None
        if do_nav is None and not achou and len(qs) > 1: return _cada_um(qs, n, disco, True)
        return [do_nav, *rs]
    finally: ex.shutdown(wait=False)
def _cada_um(qs, n, disco, nav):
    minhas = (*_com_as_minhas(), *((_navegador,) if nav else ())); ordens = ((*minhas, _exa, _paralelo, _tavily), (*minhas, _paralelo, _exa, _tavily))  # a chave da pessoa, o navegador dela, e só então os sem conta
    with Piscina(4) as ex: return [x.result() for x in [ex.submit(_um, q, n, ordens[i % 2], disco) for i, q in enumerate(qs)]]

def no_limite():
    """Todos os buscadores pediram um tempo (o uso grátis tem limite)."""
    return all(_PAUSA.get(u, 0) > time.time() for u in _todos())
def volta_em():
    """Segundos até o primeiro buscador voltar. 0: já tem um livre."""
    if not no_limite(): return 0
    return max(1, min(_PAUSA[u] for u in _todos() if not u.startswith("chave:") or _SITUACAO.get(u[6:]) == "descansa") - time.time())

def le(urls, letras=12_000):
    """O texto inteiro de páginas que a busca já achou (o buscador é que abre o site, não este PC). {url: texto}"""
    urls = [u for u in urls if u.startswith(("http://", "https://"))][:4]
    if not urls: return {}
    if _pelo_navegador():
        import navegador as nav
        r = {u: limpa(t)[:letras] for u, t in (_tenta(nav.folheia, urls, 10) or {}).items()}
        if r: return r
    t = _tenta(_chama, EXA, "web_fetch_exa", {"urls": urls, "maxCharacters": letras})
    if t:
        achou = {}
        for b in re.split(r"\n\s*---\s*\n+(?=(?:Title|URL):)|\n(?=# [^\n]*\nURL: )", t):
            m = re.search(r"^URL: *(\S+)", b, re.M)
            if m: achou[_casa(m.group(1))] = limpa(b[m.end():])
        r = {u: achou[_casa(u)] for u in urls if len(achou.get(_casa(u), "")) > 40}
        if r: return r
    t = _tenta(_chama, PARALELO, "web_fetch", {"urls": urls})
    try: r = {x["url"]: limpa("\n".join(x.get("excerpts") or []) or x.get("full_content") or "")[:letras] for x in json.loads(t or "{}").get("results", []) if x.get("url")}
    except ValueError: r = {}
    if r or _PAUSA.get(LEITOR, 0) > time.time(): return r
    with Piscina(4) as ex: ts = list(ex.map(lambda u: _tenta(_leitor, u), urls))  # os dois cansaram: o leitor de páginas da Jina (20 por minuto, sem chave)
    return {u: limpa(t)[:letras] for u, t in zip(urls, ts) if t and len(t) > 40}

def _leitor(u):
    r = _confere(LEITOR, requests.get(LEITOR + u, headers={"User-Agent": CAB["User-Agent"]}, timeout=ESPERA)); r.encoding = "utf-8"; return r.text.split("Markdown Content:", 1)[-1]
