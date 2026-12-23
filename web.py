"""A internet inteira pro chat, sem lista de sites. Dois buscadores feitos pra programas, sem chave e sem conta (Exa e Parallel), que devolvem o texto
das páginas achadas em qualquer site. Um cobre o outro: caiu ou esgotou o limite do dia, o segundo assume. Sai do PC só o assunto da pesquisa."""
import concurrent.futures as F, json, re, threading, time, urllib.parse
import requests
import cerebro

sa = cerebro.sem_acento
EXA, PARALELO = "https://mcp.exa.ai/mcp", "https://search.parallel.ai/mcp"
ESPERA = 12; _T = threading.Lock(); _SESSAO = {}; _PAUSA = {}; _LIDO = {}
CAB = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "User-Agent": "JarvisAssistente (assistente de voz; codigo aberto)"}

class Limite(Exception): pass

def _corpo(r):
    """A resposta vem em JSON ou em "data: {...}" (SSE). A última mensagem é a que vale."""
    r.encoding = "utf-8"; t = r.text.strip()
    if t.startswith("{"): return json.loads(t)
    for l in reversed(t.splitlines()):
        if l.startswith("data:") and l[5:].strip().startswith("{"): return json.loads(l[5:])
    return {}

def _manda(url, corpo, sessao=""):
    r = requests.post(url, headers={**CAB, **({"mcp-session-id": sessao} if sessao else {})}, json={"jsonrpc": "2.0", **corpo}, timeout=ESPERA)
    if r.status_code in (402, 429, 503):
        try: espera = float(r.headers.get("Retry-After") or 120)
        except ValueError: espera = 120
        _PAUSA[url] = time.time() + min(max(espera, 5), 3600); raise Limite(str(r.status_code))
    r.raise_for_status(); return r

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

def _tenta(f, *a):
    try: return f(*a)
    except Exception as e: print("[web]", f.__name__.strip("_"), type(e).__name__, str(e)[:80]); return None

def _um(q, n, ordem):
    """Um buscador; se ele não respondeu, o outro. None: nenhum respondeu."""
    chave = (q, n); c = _LIDO.get(chave)
    if c and time.time() - c[0] < 1800: return c[1]
    for f in ordem:
        r = _tenta(f, q, n)
        if r is not None:
            _LIDO[chave] = (time.time(), r); [_LIDO.pop(k, None) for k in list(_LIDO)[:-60]]; return r
    return None

def _casa(url): u = urllib.parse.urlsplit(url); return re.sub(r"^www\.", "", u.netloc) + urllib.parse.unquote(u.path).rstrip("/").lower()
def busca(consultas, n=6):
    """([páginas de qualquer site], deu pra consultar). Uma consulta em cada buscador, ao mesmo tempo; a mesma página achada nos dois entra uma vez, na frente."""
    qs = list(dict.fromkeys(q.strip() for q in consultas if q and q.strip()))[:4]
    if not qs: return [], True
    ordens = ((_exa, _paralelo), (_paralelo, _exa))
    with F.ThreadPoolExecutor(4) as ex: rs = [x.result() for x in [ex.submit(_um, q, n, ordens[i % 2]) for i, q in enumerate(qs)]]
    juntas = {}
    for r in rs:
        for i, p in enumerate(r or []):
            c = juntas.setdefault(_casa(p["url"]), [0.0, p]); c[0] += 1 / (i + 2)
            if len(p["texto"]) > len(c[1]["texto"]): c[1] = p
    return [p for _, p in sorted(juntas.values(), key=lambda c: -c[0])], any(r is not None for r in rs)

def no_limite():
    """Os dois buscadores pediram um tempo (o uso grátis tem limite)."""
    return all(_PAUSA.get(u, 0) > time.time() for u in (EXA, PARALELO))

def le(urls, letras=12_000):
    """O texto inteiro de páginas que a busca já achou (o buscador é que abre o site, não este PC). {url: texto}"""
    urls = [u for u in urls if u.startswith(("http://", "https://"))][:4]
    if not urls: return {}
    t = _tenta(_chama, EXA, "web_fetch_exa", {"urls": urls, "maxCharacters": letras})
    if t:
        achou = {}
        for b in re.split(r"\n\s*---\s*\n+(?=(?:Title|URL):)|\n(?=# [^\n]*\nURL: )", t):
            m = re.search(r"^URL: *(\S+)", b, re.M)
            if m: achou[_casa(m.group(1))] = limpa(b[m.end():])
        r = {u: achou[_casa(u)] for u in urls if len(achou.get(_casa(u), "")) > 40}
        if r: return r
    t = _tenta(_chama, PARALELO, "web_fetch", {"urls": urls})
    try: return {x["url"]: limpa("\n".join(x.get("excerpts") or []) or x.get("full_content") or "")[:letras] for x in json.loads(t or "{}").get("results", []) if x.get("url")}
    except ValueError: return {}
