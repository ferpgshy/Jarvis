"""A caixa de ferramentas dos agentes do chat. Tudo que um agente pode fazer passa por aqui: pesquisar, contar, ler arquivo, pedir ação ao Jarvis,
navegador, PC e servidores MCP. Cada ferramenta tem um risco: "le" roda direto; "mexe" para e pergunta pra pessoa, com o que vai ser feito escrito.
O que uma ferramenta devolve é dado, nunca ordem."""
import importlib.util, json, pathlib, re, threading, time, uuid
import conta, fontes, web

TIPO = {"texto": "string", "numero": "integer", "sim_nao": "boolean"}
FERRAMENTAS = {}  # nome -> Ferramenta de fábrica
GRUPOS = {"pesquisa": "Pesquisar com fonte", "conta": "Fazer conta", "arquivos": "Ler os arquivos do projeto", "jarvis": "Pedir ações ao Jarvis (lembrete, música, programas)", "salvar": "Salvar arquivo em Documentos",
          "navegador": "Usar o Chrome", "pc": "Mexer no PC", "mcp": "Servidores MCP"}
PEDIDOS = {}  # perguntas abertas esperando a pessoa: id -> {"ev", "r"}
ESPERA = 7200; ESPERA_BUSCA = 7200; MAX_DETALHE = 60_000  # a pessoa vê tudo que está liberando: nada de cortar no meio
INVISIVEL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff]")


class Ferramenta:
    def __init__(s, nome, desc, faz, campos=None, risco="le", grupo="", esquema=None, titulo=None, pede=None, pronta=None, sempre=True):
        """campos: {nome: (tipo, descrição)}, todos obrigatórios (com "?" no fim do nome: opcional). titulo(args) -> o passo escrito pra pessoa.
        pede(args) -> "" (não precisa perguntar) ou o texto da pergunta. sempre: a pergunta pode ser liberada pro resto da tarefa."""
        s.nome, s.desc, s.faz, s.risco, s.grupo, s._titulo, s._pede, s.pronta, s.sempre = nome, desc, faz, risco, grupo, titulo, pede, pronta or (lambda: ""), sempre
        s.esquema = esquema or {"type": "object", "properties": {k.rstrip("?"): {"type": TIPO[t], "description": d} for k, (t, d) in (campos or {}).items()}, "required": [k for k in (campos or {}) if not k.endswith("?")]}
    def pra_ia(s): return {"type": "function", "function": {"name": s.nome, "description": s.desc, "parameters": s.esquema}}
    def titulo(s, a): return (s._titulo(a) if s._titulo else s.nome)[:160]
    def pergunta(s, a): return s._pede(a) if s._pede else (s.titulo(a) + "?" if s.risco != "le" else "")

def poe(nome, desc, campos=None, **k):
    def f(fn): FERRAMENTAS[nome] = Ferramenta(nome, desc, fn, campos, **k); return fn
    return f

class Recusado(Exception): "A pessoa disse não no meio da ferramenta."
NAO_DEIXOU = "A pessoa não deixou fazer isso. Não tente de novo: siga sem isso ou termine."

class Ctx:
    """O que uma tarefa carrega: onde escrever, as fontes juntadas, o que a pessoa liberou e o que já foi feito."""
    def __init__(s, emite=lambda d: None, parou=lambda: False, pode=True, docs=None, letras=2600, acao=None, pedido=""):
        s.emite, s.parou, s.pode, s.docs, s.letras, s.acao, s.pedido = emite, parou, pode, docs or (lambda q: []), letras, acao, pedido
        s.juntos, s.liberadas, s.feitos, s.guarda = [], set(), [], {}; s.alguem, s.agiu, s.desiste, s.para = lambda: True, lambda: None, lambda: None, lambda: None; s.parado = lambda seg: None  # parado: quanto a pergunta ficou parada até o clique. para: o Parar só desta tarefa. agiu: vai mexer em alguma coisa (não repete sozinho depois de um reinício). desiste: ninguém respondeu: para a tarefa, guardando onde ela estava
    def fonte(s, titulo, site, trecho, url="", **mais):
        """Junta uma fonte numerada (a mesma página e o mesmo trecho não entram duas vezes) e devolve o número."""
        for j in s.juntos:
            if (j["titulo"], j.get("url")) == (titulo, url) and j["trecho"] == trecho: return j["n"]
        s.juntos.append({"n": len(s.juntos) + 1, "titulo": titulo[:160], "site": site, "url": url, "trecho": trecho, "lingua": "pt", **mais}); return len(s.juntos)

_MAO, _TM = [None], threading.Condition()  # a tarefa que está usando o navegador, o mouse e o teclado
def pega_mao(ctx):
    """Duas conversas não mexem no navegador nem no PC ao mesmo tempo: a segunda espera a primeira acabar. As conversas que só respondem seguem normais."""
    disse = False
    with _TM:
        while _MAO[0] is not ctx:
            if _MAO[0] is None:
                _MAO[0] = ctx; ctx.guarda["fim"] = [lambda: solta_mao(ctx)] + ctx.guarda.get("fim", []); return
            if ctx.parou(): raise Recusado
            if not disse: disse = True; ctx.emite({"t": "etapa", "x": "Esperando a outra conversa terminar de mexer no navegador ou no PC"})
            _TM.wait(0.2)
def solta_mao(ctx):
    with _TM:
        if _MAO[0] is ctx: _MAO[0] = None; _TM.notify_all()
def encerra(ctx):
    """A tarefa acabou, bem ou mal: solta o navegador, tira o aviso da tela e, por último, deixa outra conversa mexer. Um passo que falha não segura os outros."""
    for f in reversed(ctx.guarda.pop("fim", [])):
        try: f()
        except Exception as e: print("[chat] não consegui encerrar uma parte da tarefa:", type(e).__name__)
def para_mao():
    """O botão Parar da extensão: só a tarefa que está usando o navegador. -> tinha alguma?"""
    with _TM: c = _MAO[0]
    if c: c.para()
    return bool(c)

def pergunta(ctx, texto, detalhe="", chave="", libera=True):
    """Para a tarefa e espera o clique, mesmo com a janela fechada: ela abre de novo e a pergunta está lá. Em lugar sem botão, vale não. Passou de 2 horas, para tudo e dá pra continuar depois."""
    if chave and chave in ctx.liberadas: return True
    if not ctx.pode: return False
    detalhe = INVISIVEL.sub("[letra invisível]", detalhe); texto = INVISIVEL.sub("[letra invisível]", texto)
    if len(detalhe) > MAX_DETALHE: raise ValueError("isso é grande demais pra pessoa conferir antes de deixar; faz em partes menores")
    i = uuid.uuid4().hex; p = PEDIDOS[i] = {"ev": threading.Event(), "r": "nao"}; comeco = time.time()
    try:
        ctx.emite({"t": "pede", "id": i, "titulo": texto, "detalhe": detalhe, "libera": bool(chave) and libera}); fim = time.time() + ESPERA
        while not p["ev"].wait(0.3):
            if ctx.parou() or time.time() > fim: break
            if int(time.time() * 2) % 20 == 0: ctx.emite({"t": "vivo"})
        if not p["ev"].is_set() and not ctx.parou(): ctx.desiste()
    finally: PEDIDOS.pop(i, None); ctx.parado(time.time() - comeco)
    r = p["r"] if p["ev"].is_set() else "nao"
    ctx.emite({"t": "pediu", "id": i, "r": r})
    if r == "tarefa" and chave and libera: ctx.liberadas.add(chave)
    return r in ("sim", "tarefa")

def decide(i, r):
    p = PEDIDOS.get(str(i))
    if not p or r not in ("sim", "nao", "tarefa"): return False
    p["r"] = r; p["ev"].set(); return True

def arruma(f, args):
    """Os argumentos que a IA mandou, conferidos com o esquema: só os campos que existem, no tipo certo. Faltou obrigatório: erro que ela consegue ler."""
    if isinstance(args, str):
        try: args = json.loads(args or "{}")
        except ValueError: args = {}
    args = args if isinstance(args, dict) else {}; ps = f.esquema.get("properties") or {}; saida = {}
    for k, v in args.items():
        if k not in ps: continue
        t = (ps[k] or {}).get("type")
        if t == "integer":
            try: v = int(float(v))
            except (TypeError, ValueError): raise ValueError(f"{k} precisa ser número")
        elif t == "string" and not isinstance(v, str): v = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
        elif t == "boolean" and not isinstance(v, bool): v = str(v).lower() in ("true", "sim", "1")
        saida[k] = v
    falta = [k for k in f.esquema.get("required") or [] if k not in saida or saida[k] in (None, "")]
    if falta: raise ValueError("faltou informar: " + ", ".join(falta))
    return saida

def usa(f, args, ctx, titulo=""):
    """Roda uma ferramenta com a permissão certa. -> (deu certo, texto pra IA, "feito"|"recusado"|"erro")"""
    falta = f.pronta()
    if falta: return False, falta, "erro"
    try: args = arruma(f, args)
    except ValueError as e: return False, f"Erro: {e}.", "erro"
    q = f.pergunta(args)
    try: deixou = not q or pergunta(ctx, q, detalhe(args, q), f.nome if f.sempre else "", f.sempre)
    except ValueError as e: return False, f"Erro: {e}.", "erro"
    if not deixou:
        return False, NAO_DEIXOU if ctx.pode else "Isso precisa da permissão da pessoa, e aqui não dá pra pedir. Diga pra ela abrir a janela do chat.", "recusado"
    if ctx.parou(): return False, "parado", "erro"
    if f.risco != "le": ctx.agiu()
    try: r = f.faz(args, ctx)
    except Recusado: return False, NAO_DEIXOU, "recusado"
    except Exception as e: print(f"[agente] {f.nome}: {type(e).__name__}: {str(e)[:160]}"); return False, f"Erro: {str(e)[:300] or type(e).__name__}", "erro"
    if f.risco != "le": ctx.feitos.append(titulo or f.titulo(args))
    return True, str(r)[:max(ctx.letras, 400)], "feito"

def detalhe(a, ja=""):
    """Todos os argumentos, inteiros. Só não repete quando é um só e a pergunta já mostra ele."""
    if len(a) == 1 and str(next(iter(a.values()))) in ja: return ""
    return "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list, bool)) else v}" for k, v in a.items())


def _espera_buscador(q, ctx):
    """Todos os buscadores no limite: pesquisa grande espera o primeiro voltar e segue de onde parou. Tarefa pequena só espera se for coisa de 2 minutos."""
    falta = web.volta_em(); ja = getattr(ctx, "esperou", 0)
    if not falta or not ctx.pode or web._guardada(q, 6) is not None or falta > (ESPERA_BUSCA - ja if ctx.buscas > 3 else 120): return
    fim = time.time() + falta + 1; ctx.esperou = ja + falta; vivo = 0
    ctx.emite({"t": "etapa", "x": f"Os buscadores pediram um tempo. Continuo às {time.strftime('%H:%M', time.localtime(fim + 30))}, de onde parei"})
    while time.time() < fim and not ctx.parou():
        time.sleep(.2); vivo += 1
        if vivo % 50 == 0: ctx.emite({"t": "vivo"})  # janela fechada: o envio falha e a tarefa para

# ---------- as de fábrica ----------
@poe("pesquisar", "Pesquisa na internet inteira e devolve pedaços das páginas achadas, com a fonte. Use uma pergunta curta e específica por vez.", {"pergunta": ("texto", "o que procurar, em português")}, grupo="pesquisa", titulo=lambda a: "Pesquisar: " + a.get("pergunta", ""))
def _pesquisar(a, ctx):
    q = a["pergunta"][:200]; ctx.buscas = getattr(ctx, "buscas", 0) + 1; _espera_buscador(q, ctx); fs, deu = fontes.pesquisa(q, "", "", bool(fontes.CODIGO.search(fontes.sa(q))), lambda t: ctx.emite({"t": "etapa", "x": t}), pergunta=q, viu=getattr(ctx, "viu", lambda e, ps: None), **({} if getattr(ctx, "no_disco", True) else {"guarda": False}))
    if not fs: return "Não achei nada sobre isso." if deu else "As fontes não responderam agora."
    js = [j for j in fontes.trechos(fs, q, letras=ctx.letras, crua=q, assunto=fs[0]["titulo"]) if j["trecho"].strip()]  # a primeira página é a que tem o nome do que foi perguntado: sem dizer isso, "Brasília" tomava o lugar de "Catedral de Brasília"
    if not js: return "Achei páginas, mas nenhuma fala disso."
    return "\n\n".join(f"[{ctx.fonte(j['titulo'], j['site'], j['trecho'], j['url'], lingua=j.get('lingua', 'pt'))}] {j['titulo']}\n{j['trecho']}" for j in js[:4])

@poe("calcular", "Faz uma conta exata. Use sempre que precisar de número calculado, nunca calcule de cabeça.", {"expressao": ("texto", 'a conta, ex.: "(1200*0.15)+30" ou "sqrt(144)"')}, grupo="conta", titulo=lambda a: "Calcular " + a.get("expressao", ""))
def _calcular(a, ctx): r = conta.resolve(a["expressao"]); ctx.fonte("Conta feita no PC", "Jarvis", f"{a['expressao']} = {r}", conta=True); return r

@poe("procurar_nos_arquivos", "Procura um assunto nos arquivos que a pessoa colocou neste projeto ou nesta conversa.", {"assunto": ("texto", "o que procurar nos arquivos")}, grupo="arquivos", titulo=lambda a: "Procurar nos arquivos: " + a.get("assunto", ""))
def _arquivos(a, ctx):
    js = ctx.docs(a["assunto"])
    if not js: return "Nenhum arquivo aqui fala disso."
    return "\n\n".join(f"[{ctx.fonte(j['titulo'], j['site'], j['trecho'][:ctx.letras], '', arquivo=j.get('arquivo'), detalhe=j.get('detalhe'))}] {j['titulo']}\n{j['trecho'][:ctx.letras // max(len(js), 1)]}" for j in js[:4])

def _pergunta_do_jarvis(a): return ""  # a pergunta sai lá dentro, já sabendo o que o Jarvis entendeu
LEVES = {"relogio", "nota", "tocar", "spotify", "midia", "tocando_agora", "volume", "clima", "cotacao", "hora", "data", "status_pc", "sensor", "responder"}  # "nesta tarefa" vale pra este tipo; abrir, fechar, pesquisar e o resto perguntam toda vez
@poe("pedir_ao_jarvis", "Pede uma ação ao Jarvis em português, uma por vez: lembrete, timer, abrir programa ou site, música, volume, clima, cotação. Ex.: \"me lembra amanhã às 9 de ligar pro banco\".", {"comando": ("texto", "o pedido, como a pessoa falaria")},
     risco="mexe", grupo="jarvis", titulo=lambda a: "Pedir ao Jarvis: " + a.get("comando", ""), pede=_pergunta_do_jarvis, sempre=False)
def _jarvis(a, ctx):
    import chat
    cs = chat.acao_pedida(a["comando"])
    if not cs or not ctx.acao: raise ValueError("o Jarvis não entendeu esse comando")
    saida = []
    for nome, args in cs:
        if nome in chat.SO_VOZ: raise ValueError(chat.SO_VOZ[nome])
        leve = nome in LEVES
        if not pergunta(ctx, f"Pedir ao Jarvis: {a['comando']}?", "" if len(cs) == 1 else f"Parte: {nome}", "jarvis:" + nome if leve else "", leve): raise Recusado
        x = ctx.acao(nome, args, False)
        if x.get("pergunta"):
            if not pergunta(ctx, x["pergunta"], a["comando"], "", False): raise Recusado
            x = ctx.acao(nome, args, True)
        saida.append(x.get("texto") or (x.get("cartao") or {}).get("detalhe") or "Feito.")
        if x.get("fonte"): ctx.fonte(x["fonte"]["titulo"], x["fonte"]["site"], x["fonte"]["trecho"], x["fonte"].get("url", ""))
    return " ".join(saida)

def _pasta(): return pathlib.Path.home() / "Documents" / "Jarvis"
def _documentos():
    """A pasta Documentos de verdade (o OneDrive muda ela de lugar)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders") as k: return pathlib.Path(winreg.QueryValueEx(k, "Personal")[0]) / "Jarvis"
    except OSError: return _pasta()
EXTENSOES = (".md", ".txt", ".csv", ".html", ".json", ".py", ".js", ".css", ".sql", ".srt")
@poe("salvar_arquivo", "Salva um texto num arquivo novo em Documentos\\Jarvis. Nunca troca um arquivo que já existe.", {"nome": ("texto", "nome com extensão, ex.: resumo.md"), "conteudo": ("texto", "o texto inteiro do arquivo")}, risco="mexe", grupo="salvar", titulo=lambda a: "Salvar o arquivo " + a.get("nome", ""), sempre=False)
def _salvar(a, ctx):
    n = re.sub(r"[\x00-\x1f\\/:*?\"<>|]", "_", a["nome"]).strip(" .")[-100:] or "texto.md"; p = pathlib.Path(n)
    if p.suffix.lower() not in EXTENSOES: p = pathlib.Path(n + ".md")
    if re.fullmatch(r"(?i)(?:con|prn|aux|nul|com\d|lpt\d)", p.stem): p = pathlib.Path("_" + p.name)
    d = _documentos(); d.mkdir(parents=True, exist_ok=True); alvo = d / p.name; k = 2
    while True:
        try:
            with open(alvo, "x", encoding="utf-8") as f: f.write(a["conteudo"])
            return f"Salvo em Documentos\\Jarvis\\{alvo.name}"
        except FileExistsError: alvo = d / f"{p.stem} ({k}){p.suffix}"; k += 1


# ---------- juntar as de fora ----------
MODULOS = {"navegador": "navegador", "pc": "copiloto", "mcp": "mcp_cliente"}
def tem(grupo): return grupo in GRUPOS and (grupo not in MODULOS or importlib.util.find_spec(MODULOS[grupo]) is not None)
def todas(grupos):
    """As ferramentas que este agente pode usar. As do navegador, do PC e de MCP só entram se o módulo delas estiver ligado."""
    saida = {n: f for n, f in FERRAMENTAS.items() if f.grupo in grupos}
    for g, mod in MODULOS.items():
        if tem(g) and (g in grupos or (g == "mcp" and any(x.startswith("mcp:") for x in grupos))): saida.update({f.nome: f for f in importlib.import_module(mod).ferramentas(grupos)})
    return saida

def escolhe(fs, pedido, quantas=14):
    """Muita ferramenta confunde modelo pequeno: ficam as de fábrica e as de fora que têm a ver com o pedido."""
    fora = [f for f in fs.values() if f.nome.startswith("mcp__")]; casa = [f for f in fs.values() if not f.nome.startswith("mcp__")]
    if len(fora) + len(casa) > quantas:
        r = fontes.raizes(pedido); fora.sort(key=lambda f: -len(r & fontes.raizes(f.nome.replace("_", " ") + " " + f.desc))); fora = fora[:max(quantas - len(casa), 4)]
    return {f.nome: f for f in casa + fora}
