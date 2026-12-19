"""Pesquisa escondida: "pesquisa quem foi Santos Dumont" lê a Wikipédia por trás, responde falando e mostra o cartão na ilha, sem abrir
o navegador. "Abre aí" abre a página depois. Pediu o Google, imagem, loja ou vídeo: abre o navegador, como sempre."""
import re, time, urllib.parse, webbrowser
import requests
import cerebro

ULTIMA = {"url": "", "quando": 0.0}
CARTAO = {}  # o cartão final da ilha
NO_NAVEGADOR = re.compile(r"\b(?:google|navegador|brave|chrome|edge|firefox|aba|guia|site|abr\w+|imagem|imagens|foto|fotos|video|videos|preco|precos|comprar|loja|barato|download|baixar|perto de mim|mapa|noticias?|hoje|agora|ontem|amanha)\b")
ABRE = re.compile(r"(?:(?:pode )?abr\w+|mostr\w+|quero ver|deixa eu ver|ver|bota|coloca|poe|joga)(?: (?:ai|la|isso|essa|esse|ela|ele|pra mim|para mim|pra eu ver|por favor|agora|a|o|essa|na|no|em|pagina|site|link|fonte|artigo|wikipedia|navegador|brave|chrome|tela|pesquisa|mais))*")
SIS = ("Responda a pergunta em português do Brasil, em até 45 palavras, texto corrido pra ser lido em voz alta, usando SÓ o texto abaixo (da Wikipédia), com as palavras dele. "
       "Se o texto não responde exatamente o que foi perguntado, ou fala de outra pessoa ou coisa, escreva só NAO. Nunca complete com o que você sabe.\n\n")

# a IA às vezes explica que o texto não responde em vez de escrever só NAO: isso também é "não achei"
NAO_ACHOU = re.compile(r"\bNAO\b|\bNÃO\b|^\W*n[aã]o\W*$|(?i:\b(?:o |no )?(?:texto|artigo|trecho)(?: \w+)? n[aã]o\b|n[aã]o (?:menciona|informa|cita|especifica|diz|consta|h[aá] (?:informa|men[cç]))|\btexto (?:fornecido|abaixo|acima)\b)")

def escondida(pedido):
    """Esse pedido de pesquisa dá pra responder por trás? (texto da fala já sem acento)"""
    return not NO_NAVEGADOR.search(pedido)

def paginas(q):
    """[{titulo, url, texto}] da Wikipédia em português que falam do assunto (o título bate com o que foi pedido)."""
    chave = {w for w in cerebro.sem_acento(q).split() if w not in cerebro._VAZIAS and len(w) > 2}
    if not chave: return []
    r = requests.get("https://pt.wikipedia.org/w/api.php", timeout=5, headers=cerebro._UA_WIKI, params={"action": "query", "generator": "search", "gsrsearch": " ".join(w for w in cerebro.sem_acento(q).split() if w in chave), "gsrlimit": 5,
                     "prop": "extracts", "exintro": 1, "explaintext": 1, "exchars": 1200, "format": "json", "utf8": 1})
    ps = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)); bate = lambda p: len(set(cerebro.sem_acento(p["title"]).split()) & chave)
    return [{"titulo": p["title"], "url": "https://pt.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")), "texto": p["extract"]} for p in sorted((p for p in ps if p.get("extract") and bate(p)), key=lambda p: (-bate(p) / len(cerebro.sem_acento(p["title"]).split()), p.get("index", 0)))][:3]

def responde(q, cfg, mostra=lambda **k: None):
    """A resposta tirada das páginas, ou "" se nada ali responde. mostra(**campos): atualiza o cartão da ilha."""
    ULTIMA.update(url="", quando=0.0); mostra(pergunta=q, fontes=[]); vistos = set()
    m = re.search(r".*\b(?:d[aeo]s?|n[ao]s?|sobre) (?:o |a |os |as )?(.+)$", q.lower())  # "a altura do everest": se a 1ª busca não responde, tenta só "everest"
    for busca in dict.fromkeys([q] + ([m.group(1)] if m and len(m.group(1)) > 3 else [])):
        try: ps = [p for p in paginas(busca) if p["titulo"] not in vistos]
        except Exception as e: print("[pesquisa]", type(e).__name__); return ""
        vistos |= {p["titulo"] for p in ps}
        if not ps: continue
        for i in range(len(ps) + 1): mostra(pergunta=q, fontes=[(p["titulo"][:38], j < i) for j, p in enumerate(ps)]); time.sleep(0.16)
        if cfg.get("cerebro") == "local": r = cerebro.pergunta_curta(SIS + "\n\n".join(f"{p['titulo']}: {p['texto']}" for p in ps)[:3800], q, cfg)
        else: r = " ".join(re.split(r"(?<=[.!?])\s+", re.sub(r"\s*\([^)]*\)", "", ps[0]["texto"]))[:2])
        if not r or NAO_ACHOU.search(r) or cerebro.NAO_SEI.search(r) or len(r.split()) < 3: continue
        ULTIMA.update(url=ps[0]["url"], quando=time.time()); CARTAO.clear(); CARTAO.update(pergunta=q, fontes=[(p["titulo"][:38], True) for p in ps], resposta=r); return r
    return ""

def abre_a_ultima(frase):
    """"abre aí", "mostra a página", "quero ver no navegador" até 90 s depois de uma resposta: abre a página dela. True se abriu."""
    if not ULTIMA["url"] or time.time() - ULTIMA["quando"] > 90: return False
    t = re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", cerebro.sem_acento(frase))).strip(); t = re.sub(r"^(?:jarvis|sim|isso|ta|entao|ok) ", "", t)
    if not ABRE.fullmatch(t): return False
    webbrowser.open(ULTIMA["url"]); ULTIMA["url"] = ""; return True
