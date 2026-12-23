"""De onde o chat tira o que afirma, e a conferência de cada frase antes de aparecer. Regra de fábrica do chat: nunca inventar, sempre pesquisar,
sempre mostrar a fonte. Sem lista de sites: a internet inteira (web.py), mais o que tem consulta direta e sem chave: Wikipédia, Wikidata (fatos em
ficha: capital, população, datas), Stack Overflow e MDN (programação). Sai do PC só o assunto da pergunta, nunca a memória nem os arquivos da pessoa."""
import concurrent.futures as F, datetime, difflib, html, re, threading, time, urllib.parse
import requests
import cerebro, web

UA = cerebro._UA_WIKI; ESPERA = 6
sa = cerebro.sem_acento


_VEZ = threading.BoundedSemaphore(3)  # no máximo 3 pedidos ao mesmo tempo: mais que isso a Wikipédia manda esperar (429)
_LIDO = {}  # página e ficha já lidas valem 1 h: pergunta seguida sobre o mesmo assunto não pede tudo de novo

_PAUSA = {}  # site -> até quando ele pediu pra esperar

def _pega(url, **p):
    chave = url + repr(sorted(p.items())); c = _LIDO.get(chave)
    if c and time.time() - c[0] < 3600: return c[1]
    casa = "wiki" if "wiki" in url.split("/")[2] else url.split("/")[2]
    if _PAUSA.get(casa, 0) > time.time(): raise requests.ConnectionError("em pausa")  # o site pediu um tempo: não insiste
    with _VEZ: r = requests.get(url, params=p, headers=UA, timeout=ESPERA)
    if r.status_code in (429, 503):
        try: espera = float(r.headers.get("Retry-After") or 2)
        except ValueError: espera = 10
        _PAUSA[casa] = max(_PAUSA.get(casa, 0), time.time() + min(max(espera, 1), 600))
    r.raise_for_status(); d = r.json(); _LIDO[chave] = (time.time(), d); [_LIDO.pop(k, None) for k in list(_LIDO)[:-80]]; return d


# ---------- buscar ----------
def _acha_paginas(q, lingua, n):
    d = _pega(f"https://{lingua}.wikipedia.org/w/api.php", action="query", list="search", srsearch=q[:280], srlimit=n, format="json", utf8=1)
    return [x["title"] for x in d.get("query", {}).get("search", []) if not re.search(r"\(desambigua|\(disambiguation", x["title"])]

# palavra que diz O QUE a pessoa quer saber, não SOBRE o quê: sozinha não vira página ("altura", "capital")
_ATRIBUTO = set("""altura tamanho peso idade populacao pessoas habitantes gente capital moeda idioma lingua area distancia velocidade presidente autor autora nome data dia mes ano anos vez vezes lugar pais cidade estado mundo
    significado historia origem motivo causa valor preco numero diferenca nivel temperatura profundidade comprimento largura duracao tempo filme livro serie jogo musica time maior menor melhor pior primeiro primeira ultimo ultima longo longa alto alta baixo curto curta rapido rapida quente frio fria antigo antiga velho velha falado falada populoso populosa profundo profunda titulo titulos vencedor campeao""".split())
_LIGA = set("de do da dos das e no na a o em".split())
_PERGUNTA = set("""que qual quais quem quando onde quanto quantos quanta quantas como porque por foi era sao eh ser ter tem teve existe existem fica ficam ficou mora moram vive vivem morreu nasceu morreram nasceram
    descobriu inventou criou escreveu dirigiu fundou pintou compos canta cantou ganhou venceu acabou comecou terminou aconteceu surgiu funciona significa mede pesa custa explica explique conta fala diz sabe saber quero queria me pra para um uma os as
    ele ela isso esse essa este esta voce hoje atual atualmente agora la ai entao pelo pela com sem mais menos muito chama feito feita lancou lancado lancada estreou saiu""".split())
_DELA = re.compile(r"\b(?:eu|meus?|minhas?|nossos?|nossas?|minha|comigo|a gente)\b")

def assuntos_da(pergunta):
    """Os pedaços da pergunta que podem ser título de página, do maior pro menor: "quantas pessoas moram em curitiba?" -> ["Curitiba"]. Pergunta que fala da própria pessoa não passa por aqui."""
    ps = re.findall(r"[\wÀ-ÿ'’-]+", pergunta)
    if len(ps) > 16 or _DELA.search(sa(pergunta)): return []
    copa = re.search(r"\bcopa(?: do mundo)?(?: da fifa| fifa)?(?: d[eao])? (19[3-9]\d|20\d\d)\b", sa(pergunta))
    if copa: return ["Copa do Mundo FIFA de " + copa.group(1)]  # ninguém fala o nome inteiro
    achou = []
    for n in range(min(6, len(ps)), 0, -1):
        for i in range(len(ps) - n + 1):
            g = ps[i:i + n]; s = [sa(w) for w in g]
            if s[0] in _LIGA | _PERGUNTA or s[-1] in _LIGA | _PERGUNTA or any(w in _PERGUNTA for w in s): continue
            if n == 1 and (s[0] in _ATRIBUTO or s[0].isdigit() or len(s[0]) < 2): continue
            achou.append((n - sum(w in _LIGA for w in s), s[0] not in _ATRIBUTO, i, g))
    achou.sort(key=lambda x: (-x[0], not x[1], -x[2])); return [" ".join(g) for _, _, _, g in achou][:12]

def palavras_chave(pergunta):
    """Quando a IA não montou a pesquisa: só as palavras do assunto, nunca a frase inteira. Pergunta que fala da própria pessoa: sem os nomes dela, só o resto."""
    dela = bool(_DELA.search(sa(pergunta))); ps = [w for w in re.findall(r"[\wÀ-ÿ'’-]+", pergunta) if sa(w) not in _PERGUNTA | _LIGA and not _DELA.fullmatch(sa(w))]
    return " ".join(w for i, w in enumerate(ps) if not (dela and w[0].isupper()))[:120]

def _titulos_da(pergunta, n=2):
    """Quais desses pedaços são página de verdade na Wikipédia (uma consulta só). O pedaço que já está dentro de um maior não conta de novo,
    menos em "presidente do Brasil", "capital da Austrália": aí o dono (Brasil) também interessa."""
    jeitos = {}
    for a in assuntos_da(pergunta):
        for j in (a[0].upper() + a[1:], " ".join(w if sa(w) in _LIGA else w[0].upper() + w[1:] for w in a.split())): jeitos.setdefault(j, a)
    if not jeitos: return []
    d = _pega("https://pt.wikipedia.org/w/api.php", action="query", titles="|".join(list(jeitos)[:40]), redirects=1, prop="pageprops", ppprop="disambiguation", format="json", utf8=1).get("query", {})
    vai = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in d.get(k, [])}
    boas = {p["title"] for p in d.get("pages", {}).values() if "missing" not in p and "invalid" not in p and "disambiguation" not in (p.get("pageprops") or {})}; saida, usados = [], []
    for j, a in jeitos.items():
        t = vai.get(j, j); t = vai.get(t, t)
        if t in boas and t not in saida and not any(f" {sa(a)} " in f" {u} " and u.split()[0] not in _ATRIBUTO for u in usados): saida.append(t); usados.append(sa(a))
    return saida[:n]

def _pagina(titulo, lingua):
    d = _pega(f"https://{lingua}.wikipedia.org/w/api.php", action="query", prop="extracts|pageprops", ppprop="wikibase_item|disambiguation", titles=titulo, explaintext=1, exsectionformat="plain", redirects=1, format="json", utf8=1)
    for p in d.get("query", {}).get("pages", {}).values():
        pp = p.get("pageprops") or {}
        if p.get("extract") and "disambiguation" not in pp:
            return {"titulo": p["title"], "site": "Wikipédia" if lingua == "pt" else "Wikipédia em inglês", "url": f"https://{lingua}.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")),
                    "texto": p["extract"][:160_000], "lingua": lingua, "item": pp.get("wikibase_item")}

# as fichas do Wikidata que respondem pergunta de gente (o nome em português do que cada uma quer dizer)
FICHA = {"P31": "é", "P17": "país", "P36": "capital", "P1376": "capital de", "P30": "continente", "P37": "idioma oficial", "P38": "moeda", "P1082": "população", "P2046": "área", "P2044": "altitude", "P2048": "altura", "P2043": "comprimento",
         "P2049": "largura", "P4511": "profundidade", "P2067": "massa", "P2386": "diâmetro", "P35": "chefe de Estado atual", "P6": "chefe de governo atual", "P571": "fundação ou criação", "P576": "fim", "P580": "começo", "P582": "término", "P585": "data", "P569": "nascimento",
         "P19": "local de nascimento", "P570": "morte", "P20": "local da morte", "P509": "causa da morte", "P27": "país de cidadania", "P106": "ocupação", "P26": "cônjuge", "P40": "filhos", "P22": "pai", "P25": "mãe", "P50": "autor", "P57": "direção", "P58": "roteiro",
         "P161": "elenco", "P175": "intérprete", "P86": "compositor", "P170": "criador", "P61": "descoberto ou inventado por", "P112": "fundado por", "P169": "presidente executivo", "P159": "sede", "P1128": "funcionários", "P178": "desenvolvedora", "P123": "publicadora",
         "P400": "plataformas", "P577": "lançamento", "P495": "país de origem", "P136": "gênero", "P1346": "vencedor", "P1132": "participantes", "P276": "local", "P131": "fica em", "P1083": "capacidade", "P115": "estádio", "P286": "técnico atual", "P54": "time",
         "P118": "liga", "P246": "símbolo químico", "P1086": "número atômico", "P2101": "ponto de fusão", "P2102": "ponto de ebulição", "P2054": "densidade", "P2250": "expectativa de vida", "P1098": "falantes", "P166": "prêmios", "P1411": "indicações", "P69": "estudou em",
         "P39": "cargo", "P200": "rio desemboca em", "P403": "deságua em", "P974": "afluentes", "P610": "ponto mais alto", "P1101": "andares", "P84": "arquiteto", "P676": "letra de", "P264": "gravadora", "P1113": "episódios", "P2437": "temporadas", "P449": "canal original"}
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()

def _data(v):
    m = re.match(r"([+-])(\d+)-(\d\d)-(\d\d)", v["time"]); ano = int(m.group(2)); p = v.get("precision", 9); ac = " a.C." if m.group(1) == "-" else ""
    if p >= 11: return f"{int(m.group(4))} de {MESES[int(m.group(3)) - 1]} de {ano}{ac}"
    if p == 10: return f"{MESES[int(m.group(3)) - 1]} de {ano}{ac}"
    if p == 9: return f"{ano}{ac}"
    return f"século {(ano + 99) // 100}{ac}" if p == 7 else ""

def _numero_pt(x):
    x = float(x); i = f"{int(abs(x)):,}".replace(",", "."); d = f"{abs(x):.4f}".split(".")[1].rstrip("0")
    return ("-" if x < 0 else "") + i + ("," + d if d else "")

def _escolhe(cs):
    """Dos valores guardados, os que valem hoje: sem os aposentados, com preferência do Wikidata, sem data de fim; número muda com o tempo: o mais novo."""
    q = lambda c, p: (c.get("qualifiers", {}).get(p) or [{}])[0].get("datavalue", {}).get("value", {}).get("time", "")
    vivos = [c for c in cs if c.get("rank") != "deprecated" and c.get("mainsnak", {}).get("snaktype") == "value"]
    pref = [c for c in vivos if c.get("rank") == "preferred"] or [c for c in vivos if not q(c, "P582")] or vivos
    if pref and pref[0]["mainsnak"]["datavalue"]["type"] == "quantity": pref = sorted(pref, key=lambda c: q(c, "P585"), reverse=True)[:1]
    return pref, q

def ficha(item, titulo=""):
    """Os fatos do Wikidata sobre uma coisa, em texto: "capital: Camberra. população: 27.204.809 (em 2024).\""""
    e = _pega("https://www.wikidata.org/w/api.php", action="wbgetentities", ids=item, props="claims|labels", languages="pt-br|pt|en", format="json")["entities"][item]
    pend, linhas = set(), []
    for p, nome in FICHA.items():
        vs, q = _escolhe(e.get("claims", {}).get(p, []))
        for c in vs[:12]:
            v = c["mainsnak"]["datavalue"]; t, x = v["type"], v["value"]; quando = q(c, "P585")
            if t == "wikibase-entityid" and x.get("id") == "Q5": continue  # "é: ser humano" não diz nada, e virava "Tiradentes foi um ser humano"
            if t == "wikibase-entityid": pend.add(x["id"]); val = x["id"]
            elif t == "time": val = _data(x)
            elif t == "quantity":
                u = x.get("unit", "1").rsplit("/", 1)[-1]; val = _numero_pt(x["amount"])
                if u != "1": pend.add(u); val += " " + u
            elif t in ("string", "monolingualtext"): val = x if t == "string" else x["text"]
            else: continue
            if val: linhas.append((nome, val, f" (em {int(quando[1:5])})" if quando and t == "quantity" else ""))
    nomes = {}; pend = sorted(pend)
    for i in range(0, min(len(pend), 100), 50):
        for k, x in _pega("https://www.wikidata.org/w/api.php", action="wbgetentities", ids="|".join(pend[i:i + 50]), props="labels", languages="pt-br|pt|en", format="json").get("entities", {}).items():
            l = x.get("labels", {}); nomes[k] = next((l[g]["value"] for g in ("pt-br", "pt", "en") if g in l), "")
    junto = {}
    for nome, val, fim in linhas:
        val = re.sub(r"\bQ\d+\b", lambda m: nomes.get(m.group(), ""), val).strip()
        if val and val not in junto.setdefault(nome, []): junto[nome].append(val + fim)
    l = e.get("labels", {}); titulo = titulo or next((l[g]["value"] for g in ("pt-br", "pt", "en") if g in l), item)
    texto = "\n".join(f"{titulo}, {n}: {', '.join(v)}." for n, v in junto.items() if v)
    return {"titulo": titulo, "site": "Wikidata", "url": "https://www.wikidata.org/wiki/" + item, "texto": texto, "lingua": "pt", "ficha": True} if texto else None

def _sem_tags(h): return html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"</(?:p|li|pre|h\d)>", "\n", h)))
def _stack(q):
    d = _pega("https://api.stackexchange.com/2.3/search/advanced", q=q[:200], site="stackoverflow", pagesize=2, order="desc", sort="relevance", accepted="True", filter="withbody"); saida = []
    ids = {x["accepted_answer_id"]: x for x in d.get("items", []) if x.get("accepted_answer_id")}
    if ids:
        for a in _pega("https://api.stackexchange.com/2.3/answers/" + ";".join(map(str, ids)), site="stackoverflow", filter="withbody").get("items", []):
            x = ids.get(a["answer_id"])
            if x: saida.append({"titulo": html.unescape(x["title"]), "site": "Stack Overflow", "url": x["link"], "texto": _sem_tags(a["body"])[:20_000], "lingua": "en"})
    return saida
def _mdn(q):
    return [{"titulo": x["title"], "site": "MDN", "url": "https://developer.mozilla.org" + x["mdn_url"], "texto": x.get("summary", ""), "lingua": "pt"} for x in _pega("https://developer.mozilla.org/api/v1/search", q=q[:200], locale="pt-BR").get("documents", [])[:2]]

CODIGO = re.compile(r"\b(?:python|javascript|java|c#|c\+\+|typescript|sql|html|css|react|node|php|kotlin|rust|golang|powershell|bash|regex|api|json|git|docker|linux|codigo|programa\w*|funcao|script|biblioteca|framework)\b")
WEB = re.compile(r"\b(?:html|css|javascript|dom|fetch|flexbox|grid|navegador|svg|canvas)\b")
_CACHE = {}  # o mesmo assunto em 10 min não busca de novo

def pesquisa(pt, en="", assunto="", codigo=False, avisa=lambda t: None, pergunta="", na_web=(), guarda=True, viu=lambda e, ps: None):
    """O _pesquisa, e se a Wikipédia pedir um tempo curto: mostra quanto falta, espera e tenta mais uma vez."""
    saida, ok = _pesquisa(pt, en, assunto, codigo, avisa, pergunta, tuple(na_web), guarda, viu); falta = _PAUSA.get("wiki", 0) - time.time()
    if not 0 < falta <= 40 or any(f.get("web") for f in saida): return saida, ok  # a internet aberta já respondeu: não faz a pessoa esperar a Wikipédia
    while _PAUSA["wiki"] > time.time(): avisa(f"A Wikipédia pediu pra esperar {int(_PAUSA['wiki'] - time.time()) + 1} s"); time.sleep(min(1, max(0.05, _PAUSA["wiki"] - time.time())))
    return _pesquisa(pt, en, assunto, codigo, avisa, pergunta, tuple(na_web), guarda, viu)

def pesquisa_mais(pergunta, en="", ja=(), n=4, abertas=(), guarda=True, viu=lambda e, ps: None):
    """A segunda tentativa, só quando a primeira não respondeu: abre por inteiro as páginas mais promissoras da internet (a busca só trouxe pedaços delas)
    e procura as próprias palavras da pergunta no texto da Wikipédia, só em páginas que ainda não foram lidas."""
    def tenta(f, *a):
        try: return f(*a)
        except Exception as e: print("[fontes]", f.__name__.strip("_"), type(e).__name__); return None
    q = palavras_chave(pergunta); vistos = {(l, t) for l, t in ja}
    if not q: return []
    viu("lendo", abertas[:4])
    with F.ThreadPoolExecutor(6) as ex:
        t_le, t_web = ex.submit(tenta, web.le, [f["url"] for f in abertas[:4]]), ex.submit(tenta, web.busca, [pergunta if not _DELA.search(sa(pergunta)) else q], 6, guarda)
        a, b = ex.submit(tenta, _acha_paginas, q, "pt", 10), ex.submit(tenta, _acha_paginas, en, "en", 4) if en else None
        quer = [("pt", t) for t in a.result() or [] if ("pt", t) not in vistos][:n] + [("en", t) for t in (b.result() or [] if b else []) if ("en", t) not in vistos][:2]
        wiki = sem_recorte([p for p in (x.result() for x in [ex.submit(tenta, _pagina, t, l) for l, t in quer]) if p], pergunta + " " + en)
        inteiras = t_le.result() or {}; lidas = [{**f, "texto": inteiras[f["url"]]} for f in abertas if len(inteiras.get(f["url"], "")) > len(f["texto"])]; ja_url = {f["url"] for f in abertas}
        saida = lidas + [f for f in (t_web.result() or [[]])[0] if f["url"] not in ja_url][:6] + wiki; viu("li", abertas[:4]); viu("li", saida); return saida

RECORTE = re.compile(r"\b(?:femin\w+|women\w*|sub-?\d+|under-?\d+|junior\w*|juvenil|paralimp\w*|paralymp\w*|futsal|desambiguacao|disambiguation)\b")
def sem_recorte(pgs, pergunta):
    """Perguntou da Champions League, não da feminina nem da sub-20: a página do recorte só entra se a pessoa falou dele, ou se não tem outra."""
    q = set(RECORTE.findall(sa(pergunta))); boas = [p for p in pgs if set(RECORTE.findall(sa(p["titulo"]))) <= q]; return boas or pgs

def _pesquisa(pt, en, assunto, codigo, avisa, pergunta, na_web=(), guarda=True, viu=lambda e, ps: None):
    """Todas as fontes ao mesmo tempo. Devolve ([{titulo, site, url, texto, lingua}], deu_pra_consultar). Primeiro as páginas com o nome do que a pessoa perguntou,
    depois a relevância que cada site deu."""
    chave = (pt, en, assunto, codigo, pergunta, na_web); c = _CACHE.get(chave)
    if c and time.time() - c[0] < 600: viu("li", c[1]); return c[1], True
    caiu, saida = [0, 0], []
    def tenta(f, *a):
        caiu[1] += 1
        try: return f(*a)
        except Exception as e: caiu[0] += 1; print("[fontes]", f.__name__.strip("_"), type(e).__name__); return None
    with F.ThreadPoolExecutor(9) as ex:
        t_web = ex.submit(tenta, web.busca, na_web or (pt, en), 6, guarda)
        t_nome = ex.submit(tenta, _titulos_da, pergunta or pt)
        t_pt, t_en = ex.submit(tenta, _acha_paginas, pt, "pt", 4), ex.submit(tenta, _acha_paginas, en, "en", 1) if en else None
        t_as = ex.submit(tenta, _acha_paginas, assunto, "pt", 2) if assunto and sa(assunto) != sa(pt) else None
        t_cod = [ex.submit(tenta, _stack, en or pt)] + ([ex.submit(tenta, _mdn, en or pt)] if WEB.search(sa(pt + " " + en)) else []) if codigo else []
        titulos = list(dict.fromkeys((t_nome.result() or []) + (t_as.result() or [] if t_as else []) + (t_pt.result() or [])))[:4]
        if titulos: avisa("Lendo " + ", ".join(titulos[:3])); viu("lendo", [{"titulo": t, "site": "Wikipédia"} for t in titulos])
        pgs = [ex.submit(tenta, _pagina, t, "pt") for t in titulos] + [ex.submit(tenta, _pagina, t, "en") for t in (t_en.result() or [] if t_en else [])]
        pgs = sem_recorte([p for p in (x.result() for x in pgs) if p], " ".join((pergunta, pt, en)))
        viu("nao", [{"titulo": t, "site": "Wikipédia"} for t in titulos]); viu("li", pgs)
        itens = list(dict.fromkeys(p["item"] for p in pgs if p.get("item")))[:2]; nomes = {p["item"]: p["titulo"] for p in reversed(pgs) if p.get("item")}
        fichas = [f for f in (x.result() for x in [ex.submit(tenta, ficha, i, nomes[i]) for i in itens]) if f]
        achadas, web_ok = t_web.result() or ([], False)
        if achadas: avisa("Lendo " + ", ".join(list(dict.fromkeys(f["site"] for f in achadas))[:3]))
        achadas = [{**f, "ordem": i} for i, f in enumerate(x for x in achadas if not (pgs and "wikipedia.org" in x["site"]))][:10]
        viu("li", achadas); saida = fichas + achadas + pgs + [y for x in t_cod for y in (x.result() or [])]; viu("li", saida)
    if not web_ok: caiu[0] += 1
    ok = web_ok or caiu[0] < caiu[1]
    if saida and web_ok and _PAUSA.get("wiki", 0) < time.time(): _CACHE[chave] = (time.time(), saida); [_CACHE.pop(k) for k in list(_CACHE)[:-20]]
    return saida, ok


# ---------- escolher os trechos ----------
_FRACAS = set(cerebro._VAZIAS) | set("qual quais quando onde quanto quantos quantas quem como porque foi era sao ser ter tem fica ficou diz fala explica explique conta sabe diferenca entre sobre mais menos muito hoje atual atualmente existe existem com pra por pelo pela dos das nos nas uma uns umas the and for with from what which who when where how was were are is has have in of by".split())
def raizes(t): return {w[:6] for w in re.findall(r"[a-z0-9]{3,}", sa(t)) if w not in _FRACAS}

_SUPER = {"mai": r"maior(?:es)?|mais (?:extens|long|compri|volumos|populos|alt|pesad)\w*|largest|biggest|longest|greatest", "men": r"menor(?:es)?|mais (?:curt|baix|leve)\w*|smallest|shortest|lightest",
          "long": r"mais (?:long|extens|compri)\w*|maior(?:es)?|longest", "exten": r"mais (?:long|extens|compri)\w*|maior(?:es)?|longest|largest", "alt": r"mais alt\w*|maior altitude|ponto culminante|highest|tallest", "quente": r"mais quente|hottest", "frio": r"mais fri\w*|coldest",
          "antig": r"mais antig\w*|mais velh\w*|oldest", "rapid": r"mais rapid\w*|fastest", "profund": r"mais profund\w*|deepest", "popul": r"mais populos\w*|most populous", "titul": r"maior(?:es)? (?:campe|vencedor)\w*|mais titulos|recordista|record for the most|most (?:titles|successful|victories|wins)"}
_QTD = r"(?:\d[\d.,]*|" + "|".join("um uma dois duas tres quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove vinte trinta quarenta cinquenta sessenta cem two three four five six seven eight nine ten eleven twelve".split()) + ")"
def _jeito_da_resposta(pergunta):
    """Como é a frase que responde esta pergunta: "quantos planetas" pede um número antes de "planetas"; "o maior osso" pede "maior" perto de "osso"; "quando" pede data. -> função(frase sem acento) -> pontos"""
    p = re.sub(r"[^\w\s-]", " ", sa(pergunta)); alvo = raizes(pergunta) - {"ano", "data", "maior", "menor", "primei"}; provas = []; certeira = None
    m = re.search(r"\bquant[oa]s (\w{3,})", p)
    if m:  # "oito planetas no Sistema Solar" ganha de "cinco planetas anões do Sistema Solar"
        provas.append(re.compile(rf"\b{_QTD} (?:\w+ ){{0,2}}{m.group(1)[:5]}")); certeira = re.compile(rf"\b{_QTD} {m.group(1)[:5]}\w*(?: (?:d[oae]s?|n[oa]s?|em|que|conhecid\w*|confirmad\w*|in|of|known)\b|\W*$|[.,:;)])")
    if re.search(r"\bquando\b|\bque (?:ano|dia|data|seculo)\b|\bqual (?:foi )?a data\b", p): provas.append(re.compile(r"\b(?:1\d{3}|20\d\d)\b|\bseculo\b"))
    m = re.search(r"\b(?:o|a|os|as|qual|com) (maior|menor)(?:es)? (\w{3,})|\b(\w{3,}) (?:\w+ )?(?:com )?mais (\w{4,})", p)
    if m:
        jeito, coisa = (m.group(1)[:3], m.group(2)) if m.group(1) else (next((k for k in _SUPER if m.group(4).startswith(k)), ""), m.group(3))
        com = bool(re.search(r"\bcom mais ", p)); s = _SUPER.get(jeito) or (rf"mais {m.group(4)[:5]}\w*" if m.group(4) else ""); s and provas.append(re.compile(rf"\b(?:{s})\b" if com else rf"\b(?:{s})\b[^.]{{0,60}}\b{coisa[:5]}|\b{coisa[:5]}\w*\b[^.]{{0,60}}\b(?:{s})\b|\b(?:largest|longest|smallest|tallest|highest|hottest|deepest|oldest)\b"))
    def pontos(t):
        melhor = 0
        for f in re.split(r"(?<=[.!?])\s+|\n", t):
            f = sa(f); perto = len(raizes(f) & alvo) / max(len(alvo), 1); melhor = max(melhor, 1.5 * perto + (2 + 3.5 * max(perto, 0.5) + (1 if certeira and certeira.search(f) else 0) + 0.5 * (1 - min(len(f), 300) / 300) if perto and len(f.split()) > 4 and provas and all(x.search(f) for x in provas) else 0))
        return melhor
    return pontos

# Onde qualquer um escreve qualquer coisa, e onde muito texto é gerado sozinho ("Facebook answers"). Continua valendo como pista, só não ganha de quem é do assunto nem responde sozinho.
SOLTO = re.compile(r"(?:^|\.)(?:facebook|instagram|tiktok|twitter|x|threads|pinterest|quora|linkedin|bsky|tumblr|kwai|brainly|answers)\.(?:com|net|app|com\.br)$")
def peso_do_site(url, assunto=""):
    """-1: rede social ou resposta solta. 1: a casa do assunto (warframe.com pra Warframe), enciclopédia, wiki dele, governo ou universidade. 0: o resto. Não é lista de onde pesquisar: é quanto acreditar quando duas páginas discordam."""
    h = urllib.parse.urlsplit(url or "").hostname or ""; h = re.sub(r"^www\.", "", h.lower())
    if not h: return 0
    if SOLTO.search(h): return -1
    if re.search(r"(?:^|\.)(?:wikipedia|wikidata|britannica)\.org$|(?:^|\.)britannica\.com$|(?:^|\.)(?:gov|edu|jus|leg|mil)(?:\.[a-z]{2})?$|\.ac\.[a-z]{2}$", h): return 1
    nomes_ = {w for w in re.findall(r"[a-z0-9]{4,}", sa(assunto)) if w not in _FRACAS}; partes = set(re.findall(r"[a-z0-9]{4,}", h))
    return 1 if nomes_ & partes and (h.startswith(("wiki.", "support.", "help.")) or ".fandom.com" in h or h.split(".")[-2 if not h.endswith(".com.br") else -3] in nomes_) else 0

def trechos(fontes, pergunta, extra="", letras=9000, tamanho=700, crua="", assunto=""):
    """Os pedaços das fontes que têm a ver com a pergunta. A ficha vai inteira (é curta e certeira), o começo de cada página conta mais.
    crua: a pergunta como a pessoa escreveu; assunto: o título que a IA achou que é o certo. Os dois só ajudam a escolher."""
    import math
    jeito = _jeito_da_resposta(crua or pergunta)
    alvo = raizes(pergunta) | raizes(extra); cand = []; df = {}
    for i, f in enumerate(fontes):
        if f.get("ficha"): cand.append((i, -1, f["texto"][:2200])); continue
        if f.get("pedacos"): cand += [(i, o, t) for o, t in f["pedacos"]]; continue
        atual, k = "", 0
        for par in re.split(r"\n+", f["texto"]):
            for fr in ([par] if len(par) <= tamanho else re.split(r"(?<=[.!?])\s+", par)):
                if atual and len(atual) + len(fr) > tamanho: cand.append((i, k, atual)); atual, k = "", k + 1
                atual += (" " if atual else "") + fr.strip()
        if atual: cand.append((i, k, atual))
    rs = [raizes(t) for _, _, t in cand]; fe = [peso_do_site(f.get("url"), f"{crua} {pergunta} {extra} {assunto}") for f in fontes]
    for r in rs:
        for w in r & alvo: df[w] = df.get(w, 0) + 1
    n = max(len(cand), 1); peso = {w: math.log(1 + n / d) for w, d in df.items()}
    def nota(j):
        i, o, t = cand[j]; f = fontes[i]; titulo = raizes(f["titulo"]); s = sum(peso[w] for w in rs[j] & alvo) + 1.5 * len(titulo & alvo) / max(len(titulo), 1)
        if o != -1: s += jeito(t)
        if o == 0: s += 1.2
        if o == -1: s += 2.0 * len(titulo & alvo) / max(len(titulo), 1)
        if f.get("web"): return s + (-3.0 if fe[i] < 0 else 1.6 * fe[i]) + max(0.0, 2.4 - 0.35 * f.get("ordem", 9)) - (0.4 if f.get("lingua") == "en" else 0)  # o buscador já disse quais respondem melhor
        return s - 0.15 * i - (0.8 if f.get("lingua") == "en" else 0)
    saida, soma, por_fonte = [], 0, {}
    # o começo da página certa (e a ficha dela) entra sempre: é ali que mora a resposta curta ("...afundou em 15 de abril de 1912"), e frase solta do meio do texto ganhava a vaga
    bate = lambda i: max(len(raizes(fontes[i]["titulo"]) & raizes(x)) / max(len(raizes(fontes[i]["titulo"]) | (raizes(x) if x is assunto else set())), 1) * (1.05 if x is assunto else 1) for x in (pergunta, assunto))  # no empate, a página que a IA apontou ("Rio Amazonas") vem antes da palavra solta ("Rio")
    donos = {fontes[i]["titulo"] for i in sorted({i for i, _, _ in cand}, key=lambda i: (-bate(i), i)) if bate(i) >= 0.5}; donos = sorted(donos, key=lambda t_: min((-bate(i), i) for i, f in enumerate(fontes) if f["titulo"] == t_))[:2]
    certos = [j for t_ in donos for j, (i, o, _) in enumerate(cand) if o in (0, -1) and fontes[i]["titulo"] == t_]
    # e as duas frases que mais têm cara de resposta ("o clube com mais títulos", "oito planetas") também: elas usam poucas palavras da pergunta e perdiam na conta
    pt_ = {j: jeito(cand[j][2]) for j in range(len(cand)) if cand[j][1] != -1 and j not in certos}; certos += [j for j in sorted(pt_, key=lambda j: (-round(pt_[j], 1), -nota(j))) if pt_[j] >= 3.75][:2]
    for j in certos + [j for j in sorted(range(len(cand)), key=nota, reverse=True) if j not in certos]:
        i, o, t = cand[j]
        if not (rs[j] & alvo) and o not in (0, -1): continue
        if por_fonte.get(i, 0) >= 4 or soma + len(t) > letras: continue
        saida.append((i, o, t)); soma += len(t); por_fonte[i] = por_fonte.get(i, 0) + 1
    ordem = list(dict.fromkeys(i for i, _, _ in saida)); juntos = []
    for n_, i in enumerate(ordem, 1):
        partes = [t for k, o, t in sorted(x for x in saida if x[0] == i)]
        juntos.append({**{k: v for k, v in fontes[i].items() if k not in ("texto", "pedacos", "ordem")}, "n": n_, "trecho": "\n[...]\n".join(partes), "fe": fe[i]})
    return juntos

def para_ia(juntos): return "\n\n".join(f'<fonte n="{j["n"]}" titulo="{j["titulo"]}" site="{j["site"]}">\n{j["trecho"]}\n</fonte>' for j in juntos)


# ---------- conferir ----------
_ESCALA = {"mil": 1e3, "milhao": 1e6, "milhoes": 1e6, "million": 1e6, "bilhao": 1e9, "bilhoes": 1e9, "billion": 1e9, "trilhao": 1e12, "trilhoes": 1e12, "trillion": 1e12, "thousand": 1e3}
_NUM = re.compile(r"(?<![\w.,])(\d{1,3}(?:[.\u00a0\u202f ,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(?:\s*(mil|milh(?:ao|oes)|bilh(?:ao|oes)|trilh(?:ao|oes)|million|billion|trillion|thousand)\b)?", re.I)
def numeros(texto):
    """[(valores possíveis, tem escala)]: "8 848,86", "8.848,86" e "8,848.86" são o mesmo número; "27 milhões" vale 27000000."""
    t = "".join(c for c in __import__("unicodedata").normalize("NFD", texto) if not __import__("unicodedata").combining(c)); saida = []
    for m in _NUM.finditer(t):
        x, e = m.group(1), _ESCALA.get((m.group(2) or "").lower(), 1); vs = set()
        limpo = re.sub(r"[\u00a0\u202f ]", "", x)
        for milhar, dec in ((".", ","), (",", ".")):  # jeito brasileiro e jeito americano
            y = limpo.replace(milhar, "") if re.fullmatch(rf"\d{{1,3}}(?:\{milhar}\d{{3}})+(?:\{dec}\d+)?", limpo) else limpo
            try: vs.add(float(y.replace(dec, ".") if dec in y else y) * e)
            except ValueError: pass
        saida.append((vs, e > 1))
    return saida

_UNI = {p: i for i, p in enumerate("zero um dois tres quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split())} | {"uma": 1, "duas": 2, "catorze": 14}
_DEZ = {p: 10 * i for i, p in enumerate("vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(), 2)}
_CEM = {"cem": 100, "cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300, "trezentas": 300, "quatrocentos": 400, "quatrocentas": 400, "quinhentos": 500, "quinhentas": 500, "seiscentos": 600, "seiscentas": 600, "setecentos": 700, "setecentas": 700, "oitocentos": 800, "oitocentas": 800, "novecentos": 900, "novecentas": 900}
def por_extenso(texto):
    """"trinta e oito metros" -> [({38.0}, False)], no mesmo formato de numeros(). Vale pra conferir "38" com a fonte que escreveu por extenso, e o contrário."""
    saida, v, e, junta = [], None, 0, False
    for w in [*re.findall(r"[a-z]+|\d+|[.,;:]", sa(texto)), "."]:
        if w == "e" and v is not None: junta = True; continue
        x, ordem = (_CEM[w], 3) if w in _CEM else (_DEZ[w], 2) if w in _DEZ else (_UNI[w], 1) if w in _UNI else (None, 0)
        if x is not None and v is not None and junta and ordem < e: v += x; e = ordem; junta = False; continue
        if v is not None and w in _ESCALA: saida.append(({v * _ESCALA[w]}, True)); v = None; junta = False; continue
        if v is not None: saida.append(({float(v)}, False))
        v, e, junta = x, ordem, False
    return saida

def _tem_numero(vs, escala, fonte):
    for v in vs:
        for ws, _ in fonte:
            for w in ws:
                if abs(v - w) < 1e-9 or (v == int(v) and v >= 100 and abs(w - v) < 1 and w != int(w)): return True  # 8849 de 8848,86
                if escala and w and abs(v - w) / w <= 0.03: return True  # "27 milhões" de 27.204.809
    return False

_COMUM = set("a o as os um uma eu voce ele ela isso esse essa este esta nao sim em no na de do da por para com e mas se que quando onde ja tambem segundo durante depois antes hoje atualmente internet".split())
def nomes(frase):
    """Nomes próprios da frase (palavra com maiúscula fora do começo, e as siglas)."""
    limpa = re.sub(r"\[\d+\]|[*_`#>]", " ", frase); saida = []
    for m in re.finditer(r"[A-ZÀ-Ý][\wÀ-ÿ'’-]+", limpa):
        antes = limpa[:m.start()].rstrip(" \t")
        comeco = not antes or antes[-1] in ".!?:;•-–\n|\"“("
        if comeco and not m.group().isupper(): continue
        if sa(m.group()) not in _COMUM: saida.append(m.group())
    return saida

def confere(frase, juntos, livre=""):
    """A frase tem apoio? livre: o que a própria pessoa escreveu (nome e número dela podem ser repetidos). -> (ok, [n das fontes], motivo)"""
    citadas = [int(x) for x in re.findall(r"\[(\d+)\]", frase)]; validas = {j["n"]: j for j in juntos}; limpa = re.sub(r"\s*\[\d+\]", "", re.sub(r"^\s*(?:\d{1,2}[.)]|[-*•])\s+", "", frase))
    if any(n not in validas for n in citadas): citadas = [n for n in citadas if n in validas]
    r = raizes(limpa); pontos = {n: len(r & raizes(j["trecho"] + " " + j["titulo"])) / max(len(r), 1) for n, j in validas.items()}
    usa = citadas or sorted((n for n, p in pontos.items() if p >= 0.6), key=lambda n: -pontos[n])[:1]
    if not usa: return False, [], "sem fonte"
    def ve(quais):
        texto = " ".join(validas[n]["trecho"] + " " + validas[n]["titulo"] for n in quais) + " " + livre; ns = numeros(texto) + por_extenso(texto); t = sa(texto); en = any(validas[n].get("lingua") == "en" for n in quais)
        apoiados = [min(vs) for vs, e in numeros(limpa) if _tem_numero(vs, e, ns)]; apoiados = apoiados if len(apoiados) > 1 else []  # "30 m, mais 8 m do pedestal, dá 38 m": as duas parcelas estão na frase e na fonte. O juiz ainda confere
        for vs, e in numeros(limpa) + [x for x in por_extenso(limpa) if min(x[0]) > 10 and not en]:
            if not _tem_numero(vs, e, ns) and not any(abs(v - (a + s * b)) < 0.5 for v in vs for a in apoiados for b in apoiados if b and a != v for s in (1, -1)): return "número que não está na fonte"
        for m in MESES:
            if re.search(rf"\b{sa(m)}\b", sa(limpa)) and sa(m) not in t and not en: return "data que não está na fonte"
        palavras = {w[:5] for w in re.findall(r"[a-z0-9]{2,}", t)}
        faltam = [x for x in nomes(limpa) if any(p[:5] not in palavras for p in re.findall(r"[a-z0-9]{2,}", sa(x)))]
        if faltam and en:  # fonte em inglês: "Nilo" é "Nile", "Londres" é "London". Parecido passa, e a segunda conferência decide
            la = {sa(w) for n in quais for w in re.findall(r"[A-Z][\w'-]{2,}", validas[n]["trecho"] + " " + validas[n]["titulo"])}
            faltam = [x for x in faltam if not any(sa(x)[:2] == w[:2] and difflib.SequenceMatcher(None, sa(x), w).ratio() >= 0.6 for w in la)]
        if faltam and not (en and len(faltam) <= 1): return "nome que não está na fonte: " + ", ".join(faltam[:3])
        if not en and max(pontos.get(n, 0) for n in quais) < 0.4: return "a fonte não fala disso"
        return ""
    motivo = ve(usa)
    if not motivo: return True, usa, ""
    for n in sorted(validas, key=lambda n: -pontos[n]):  # citou a fonte errada, mas outra sustenta a frase inteira: conserta a citação
        if n not in usa and pontos[n] >= 0.5 and not ve([n]): return True, [n], ""
    return False, [], motivo
def quem_diz(frase, juntos, livre="", fora=(), quantas=3):
    """A IA escreveu e não disse de onde tirou, ou marcou a fonte errada: quais fontes têm todos os nomes e números da frase, a mais parecida primeiro.
    Serve pra fonte em inglês, que quase não divide palavra com a frase em português. Isto só indica: quem decide se a fonte diz isso mesmo é a segunda conferência."""
    limpa = re.sub(r"\s*\[\d+\]", "", frase).strip(); r = raizes(limpa)
    if not nomes(limpa) and not numeros(limpa): return []
    comum = lambda j: len(r & raizes(j["titulo"] + " " + j["trecho"]))
    bate = [(comum(j), j.get("fe", 0), -j["n"]) for j in juntos if j["n"] not in fora and comum(j) >= (2 if len(r) > 3 else 1) and confere(f"{limpa} [{j['n']}]", [j], livre)[0]]
    return [-n for _, _, n in sorted(bate, reverse=True)[:quantas]]
