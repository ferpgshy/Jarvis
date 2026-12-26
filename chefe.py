"""O chat pai: a conversa que administra um projeto. Entende o pedido, divide em tarefas, dá cada uma pra um chat filho com o agente que combina,
acompanha ao vivo, passa pra um o que o outro fez, confere no fim e diz o que vale a pena fazer depois.
Nada aqui é promessa: a tarefa só fica pronta quando o chat que fez ela terminou de verdade, e o relato sai do que ele mudou, não do que a IA acha."""
import collections, json, pathlib, re, threading, time, unicodedata
import chat, codigo, fontes, palco, pasta_code as pasta, recomenda

raizes = fontes.raizes
def sa(t): return "".join(unicodedata.normalize("NFD", c)[0] for c in (t or "").replace("İ", "I").lower())  # sem acento, com a pontuação e do mesmo tamanho: o pedaço achado aqui é o mesmo pedaço do texto dela
MAX, VEZES = 6, 2  # tarefas por pedido; quantas vezes ele manda o filho continuar sozinho antes de chamar a pessoa
ABERTAS = ("espera", "parou", "erro", "voce")

# ---------- o que a pessoa quer dele ----------
_TRATO = re.compile(r"^(?:(?:e ai|eai|oi|ola|opa|fala ai|mano|cara|vei|velho|jarvis|ei|ow|po|entao|ai|agora|beleza|blz|ok|por favor|pf|pfv|me|ja|olha|escuta|chat pai|pai)\b[\s,.!:]*)+")
_RABO = re.compile(r"[\s,.!?]*(?:\b(?:ai|por favor|pf|pfv|mano|cara|vei|velho|jarvis|pra mim|blz|beleza|fazendo favor)\b[\s,.!?]*|,\s*(?:ta|ok|agora)\b[\s,.!?]*)*$")
def limpo(t): return _RABO.sub("", _TRATO.sub("", re.sub(r"\s+", " ", sa(t or "")).strip())).strip()

_SITUACAO = [re.compile(x) for x in (
    r"\b(?:status|situacao|andamento|progresso|balanco|relatorio|resumo)\b(?: (?:d[aeo]s?|geral|ate|das tarefas).*)?$",
    r"^(?:como|cm) (?:e que |que )?(?:ta|tao|esta|estao|anda|andam|vai|vao|foi|foram|ficou|ficaram|que ta)\b(?: (?:indo|andando|o andamento|as coisas|as tarefas|os chats|os filhos|o trampo|o trabalho|tudo|isso|a divisao|o projeto|ai|caminhando))*$",
    r"^(?:quanto|qto|o que|oque|q|quais?|quantas?)(?: (?:que|tempo|tarefas?|coisas?|e que|ainda|mais|partes?|chats?))* (?:falta|faltam|faltou|ta faltando|resta|restam|sobrou|ja (?:foi|foram|fez|fizeram|acabou|ta pronto|terminou)|foi feito|voces? (?:ja )?(?:fez|fizeram)|vc (?:ja )?fez|ta pronto|estao prontas|ficou pronto|ta (?:rolando|acontecendo|fazendo|rodando))\b(?: (?:fazer|ainda|feito|pronto|ate agora|pra (?:acabar|terminar)|prontas))*$",
    r"^(?:falta|ta faltando) (?:muito|mto|mt|quanto|alguma coisa|algo)(?: (?:coisa|pra (?:acabar|terminar)|ainda))*$",
    r"^(?:quem|qual chat|qual agente|que chat) (?:ta|esta|que ta|foi que)? ?(?:fazendo|trabalhando|cuidando|mexendo|fez|com)\b.{0,30}$",
    r"^(?:ja )?(?:acabou|acabaram|terminou|terminaram|ta pronto|ficou pronto|esta pronto|ta tudo pronto|deu certo|fizeram|concluiu)(?: (?:tudo|ja|as tarefas|ai|isso|de fazer))*$",
    r"^(?:cade|kd|onde (?:ta|esta|tao|estao)) (?:as tarefas|o resultado|os chats|os filhos|o relatorio|a lista|o andamento)$",
    r"^(?:atualiza|me atualiza|da um (?:resumo|update|status|panorama)|deixa a par|resume o que (?:foi|ja)\b.*|me conta como .{0,20}|novidades?|alguma novidade|em que pe (?:ta|esta|estamos|tamo)|a quantas anda|quantos? por ?cento|qual a porcentagem|e a porcentagem|ta (?:em|com) quanto|em quantos)$",
    r"^(?:mostra|lista|quero ver|ver|me mostra) (?:o andamento|o status|as tarefas|como (?:ta|esta)|a situacao|o progresso)$")]
_SEGUE = re.compile(r"^(?:(?:pode|podes|vai|bora|vamos|vamo|partiu|manda|toca|agora|entao|isso|sim|ok|beleza|aprovado|aprovo|perfeito|fechou|show)[\s,.!]+)*(?:comec(?:a|ar|e)|inici(?:a|ar|e)|execut(?:a|ar|e)|roda(?:r)?|rode|continu(?:a|ar|e)|segu(?:e|ir)|siga|prossig\w+|prosseg\w+|retom(?:a|ar|e)|termin(?:a|ar|e)|acab(?:a|ar|e)|faz(?:er)?|faca|dispar(?:a|ar|e)|distribui(?:r)?|manda ver|mete bronca|manda bala|toca|vai|bora|aprovado|aprovo|pode ir|toca(?:r)?|libera(?:r|do)?|dale|segue o plano|go|play|solta)\b(?: (?:o plano|o resto|o que falta|as (?:que faltam|outras|tarefas|proximas)|tudo|isso|de onde parou|ai|em frente|assim|desse jeito|a divisao|os chats|todas?|todos|com (?:o plano|isso)|que ta (?:bom|otimo|certo)|sim|agora))*$")
_NADA_AINDA = re.compile(r"\b(?:so|somente|apenas|antes|primeiro)\b[^.!?\n]{0,30}\b(?:plan\w*|divid\w*|divis\w*|list\w*|mostr\w*|me diz|organiz\w*)\b|\b(?:nao|n|nem|sem) (?:comec\w*|faz|fazer|faca|execut\w*|mex\w*|inici\w*|roda\w*|sai fazendo)\b[^.!?\n]{0,14}\b(?:ainda|nada|agora|por enquanto|antes)\b|\bcomo (?:voce|vc|tu)? ?(?:dividiria|divide|faria a divisao|organizaria|separaria|quebraria)\b|\b(?:antes de|ate eu) (?:comec\w*|faz\w*|mex\w*|execut\w*|aprov\w*|liber\w*|mandar)\b|\bme (?:mostra|manda|passa) antes\b|\b(?:so divide|divide so)\b")
_O_PLANO = re.compile(r"\b(?:mostr\w*|mand\w*|mont\w*|faz\w*|faca|da|quero ver|quero|cade|cri\w*|passa)\b (?:so |me |ai |pra mim |primeiro |antes )*(?:o |um |a |uma |como fica o |qual (?:e|seria) o )?(?:plano|planejamento|divisao|roteiro das tarefas)\b(?! (?:de|do|da)s? (?!fazer|trabalho|acao|tarefas|implement|refa|cri|execu|como|projeto|site))|^(?:planeja|planeje|planejar)\b")
_FAZ_MAIS = re.compile(r"^(?:refaz|refaca|refazer|comeca|comecar|inicia|para de|pare de|para [oa]s?|tira|tirar|poe|bota|deixa|usa|troca)\b")
_SUGERE = re.compile(r"\bo que (?:mais )?(?:voce |vc |tu )?(?:me )?(?:sugere|sugeriria|recomenda|recomendaria|indica|faria|acha (?:que (?:da|vale|falta|devo|devia|precisa)|bom)|proporia|ofereceria|faz sentido|vale a pena)\b|\b(?:da|tem|tem algo|tem alguma coisa) (?:pra|para) melhorar\b|\bo que (?:mais )?(?:da|poderia|posso|podemos|devo|devia|eu faco|a gente faz|fazer|falta|precisa|temos)(?: (?:pra|para|de|a|ser|fazer|mais|agora|depois|melhorar|melhorado|adicionar|criar|nesse|neste|no|projeto|site|aqui))+$|\b(?:proximos?|proximas?) (?:passos?|etapas?|tarefas?|coisas?)\b|\bpor onde (?:eu )?(?:comec\w*|continu\w*|sigo|vou|a gente)\b|^(?:me )?(?:da|de|manda|tem|quero|passa|solta) (?:umas? |alguma |algumas )?(?:ideias?|sugest(?:ao|oes)|dicas?)\b|^(?:sugestoes|sugestao|ideias|sugira|sugere|recomende|recomenda)(?: (?:algo|algum\w*|alguma coisa|melhorias|proximos passos|o que fazer).*)?$|\bme (?:sugere|sugira|recomenda|indica|oferece) (?:algo|algum\w*|alguma coisa|melhorias|o que)\b|^e (?:agora|depois|ai)$|^(?:o que|q) (?:mais|vem depois|vem agora|fazer agora)$")
_ONDE_T = r"(?:(?:tarefa|parte|item|etapa|passo|chat|agente|sessao|numero|n)\b\s*)"
_REFAZ = re.compile(r"^(?:(?:pode|manda|quero|preciso)\s+)?(?:refaz(?:er)?|refaca|(?:faz|faca|fazer|tenta|tente|tentar|roda|rode|manda|comeca) (?:de novo|outra vez|novamente|dnv)|repete|repita|recomeca|recomece|retenta)\b\s*(?P<x>.*)$|^(?P<y>.+?) (?:de novo|outra vez|dnv|novamente)$")
_TIRA = re.compile(r"^(?:(?:pode|quero)\s+)?(?:tir(?:a|ar|e)|remov(?:e|er|a)|cancel(?:a|ar|e)|exclu\w+|apag(?:a|ar|ue)|pul(?:a|ar|e)|esquec(?:e|er|a)|larg(?:a|ar|ue)|descart\w+|ignor(?:a|ar|e)|deixa (?:de lado|pra la)|(?:nao|n) (?:precisa|quero|faz|faca|precisamos|vou querer)(?: mais)?(?: (?:fazer|de))?)\b\s*(?P<x>.*?)(?: (?:da lista|do plano|das tarefas|nao precisa(?: mais)?))?$")
_PARA = re.compile(r"^(?:(?:pode|manda)\s+)?(?:par(?:a|ar|e|em)|paus(?:a|ar|e)|interromp\w+|segur(?:a|ar|e)|chega|stop|freia|congela)\b\s*(?P<x>.*)$")
_FALA = re.compile(r"^(?:(?:pode|quero que voce|vai la e)\s+)?(?:fal(?:a|ar|e)|di(?:z|ga|zer)|ped(?:e|ir)|peca|avis(?:a|ar|e)|mand(?:a|ar|e)|pass(?:a|ar|e)|cont(?:a|ar|e)|explic(?:a|ar)|respond(?:e|er|a)|orient(?:a|ar))\s+(?:la\s+)?(?:pro|pra|pros|pras|para o|para a|para|ao|a|com o|com a)\s+(?P<x>.{2,60}?)\s*(?:,|:|\bque\b|\bpra\b|\bpara\b|\bdizendo\b|\bfalando\b|\s(?=\w{2,}[aei]r\b))\s*(?P<m>.{2,})$")
_NO = re.compile(r"^(?:n[oa]s?|sobre [oa]|quanto a[o]?|em rela[cç]ao a[o]?|pr[oa]) (?P<x>.{2,50}?)\s*[,:]\s*(?P<m>.{3,})$")
_ORDEM = {"primeir": 1, "segund": 2, "terceir": 3, "quart": 4, "quint": 5, "sext": 6}
_NUM = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6}
_SOLTAS = {"tarefa", "parte", "item", "etapa", "passo", "chat", "agente", "sessao", "numero", "quem", "fez", "fazendo", "cuidou", "cuida", "tudo", "todos", "todas", "aquela", "aquele", "essa", "esse", "projet"}

def qual(x, ts):
    """De que tarefa ela está falando: pelo número, pela ordem ou pelas palavras do nome. None se não dá pra saber."""
    x = sa(x); ts = [t for t in ts if t["estado"] != "tirada"]
    if not ts: return None
    m = re.search(r"(?:^|\b(?:tarefa|parte|item|etapa|passo|chat|numero|n|a|o|da|do)\s*#?\s*)(\d{1,2})\b(?!\s*(?:px|%|reais|h|horas?|min))", x)
    n = int(m.group(1)) if m else next((v for k, v in _ORDEM.items() if re.search(rf"\b{k}[ao]s?\b", x)), 0) or next((v for k, v in _NUM.items() if re.search(rf"\b(?:tarefa|parte|item|etapa|passo|chat|numero) {k}\b", x)), 0)
    if re.search(r"\bultim[ao]\b", x): return ts[-1]
    if n: return next((t for t in reversed(ts) if t["n"] == n), None)
    ps = {p for p in raizes(x) if p not in {s[:6] for s in _SOLTAS}}
    if not ps: return None
    def nota(t):
        tit = raizes(t["titulo"]) | raizes((t.get("quem") or {}).get("nome", "")); a = len(ps & tit); tudo = len(ps & (tit | raizes(t["pedido"]))); return (a if tudo * 2 >= len(ps) else 0, tudo if a else 0, t["id"])
    m = max(ts, key=nota); return m if nota(m)[0] else None

def entende(texto, ts=(), code=True):
    """O que ela quer do chat pai. -> (o quê, a tarefa, o recado). "novo" é pedido de trabalho; "papo", pergunta ou conversa."""
    t = limpo(texto); ts = list(ts); abertas = [x for x in ts if x["estado"] in ABERTAS]; vivas = [x for x in ts if x["estado"] == "fazendo"]; curto = len(t.split()) <= 14
    if not t: return ("segue", None, "") if abertas and re.search(r"\b(?:ok|blz|beleza|agora|entao)\b", sa(texto)) else ("papo", None, "")
    if curto and any(p.search(t) for p in _SITUACAO) and not (code and codigo._QUEBRADA.search(sa(texto))): return "situacao", None, ""
    if t == "e agora": return "sugere", None, ""
    if curto and (abertas or vivas) and (_SEGUE.match(t) or codigo.e_sim(texto) or codigo._CONTINUA.fullmatch(sa(texto))): return "segue", None, ""
    if curto and _SUGERE.search(t): return "sugere", None, ""
    if ts:
        for r, nome in ((_FALA, "fala"), (_NO, "fala")):
            m = r.match(t); a = m and qual(m.group("x"), ts)
            if a: return nome, a, _original(texto, m.group("m"))
        m = _REFAZ.match(t) if curto else None
        if m:
            x = (m.group("x") or m.group("y") or "").strip(); a = qual(x, ts)
            if a: return "refaz", a, ""
            if not x or re.fullmatch(r"(?:as? |os? )?(?:que (?:deu|deram|falhou|falharam|parou|pararam|faltou|faltaram)(?: errado| erro| ruim)?|tudo|todas?|todos|o que faltou|isso|erros?)", x): return "refaz", None, ""
        m = _TIRA.match(t) if curto else None
        if m and (a := qual(m.group("x"), [x for x in ts if x["estado"] in ABERTAS + ("fazendo",)])): return "tira", a, ""
        m = _PARA.match(t) if curto else None
        if m and (vivas or abertas):
            a = qual(m.group("x"), vivas) if m.group("x") else None
            if a or not m.group("x") or re.fullmatch(r"(?:tudo|todos?|todas?|ai|isso|os chats|as tarefas|geral|agora|por enquanto|um pouco)(?: .{0,12})?", m.group("x")): return "para", a, ""
    fazer = codigo.pede_fazer(texto) or code and bool(_FAZ_MAIS.match(t)) and len(t.split()) > 1 or not code and bool(_FAZ_CHAT.search(t)); plano = _NADA_AINDA.search(t) or code and _O_PLANO.search(t)
    if plano and (fazer or len(t.split()) > 6): return "plano", None, ""
    if plano and abertas: return "situacao", None, ""
    if fazer and not codigo.so_pergunta(texto): return "novo", None, ""
    return "papo", None, ""
_FAZ_CHAT = re.compile(r"\b(?:pesquis\w+|compar\w+|levant\w+|resum\w+|escrev\w+|mont\w+|organiz\w+|cri\w+|prepar\w+|planej\w+|list\w+|analis\w+|estud\w+|procur\w+|descobr\w+|junt\w+|traduz\w*|revis\w+|calcul\w+|quero|preciso)\b")
def _original(texto, pedaco):
    """O pedaço que a regra achou no texto sem acento, do jeito que a pessoa escreveu."""
    s = sa(texto); i = s.rfind(pedaco.strip()[:40]); return (texto[i:].strip() if i >= 0 and len(s) == len(texto) else pedaco.strip()).rstrip()

# ---------- quantas coisas tem no pedido ----------
_MARCA = re.compile(r"^\s*(?:[-*•–]|\d{1,2}\s*[.)\-:ºª°]|[a-h]\s*[)])\s+(?=\S)")
_VERBO = r"(?:cri[ae]r?|faz(?:er)?|faca|mud[ae]r?|troc(?:a|ar|que)|adicion[ae]r?|coloc(?:a|ar|que)|bot[ae]r?|poe|consert[ae]r?|corrig\w+|arrum[ae]r?|remov[ae]r?|tir[ae]r?|refator\w+|implement\w+|melhor[ae]r?|atualiz[ae]r?|escrev[ae]r?|mont[ae]r?|deix[ae]r?|aument[ae]r?|instal[ae]r?|traduz\w*|convert\w+|pesquis\w+|compar\w+|resum\w+|test[ae]r?|document\w+|integr\w+|conect\w+|lig[ae]r?|separ[ae]r?|organiz\w+|revis[ae]r?|levant[ae]r?|procur[ae]r?|calcul[ae]r?|prepar[ae]r?|public\w+)"
_CORTA = re.compile(r"\n+|;|[.!?]+(?=\s)|,?\s+(?:e |ai |dai |depois |entao |tambem |e depois |e tambem )+(?=" + _VERBO + r"\b)|,\s*(?=" + _VERBO + r"\b)")
_ENUM = re.compile(r",\s*(?:e\s+)?(?=(?:o|a|os|as|um|uma|uns|umas)\s)|\s+e\s+(?=(?:o|a|os|as|um|uma|uns|umas)\s)")
_PEDE = re.compile(r"\b(?:quero|queria|preciso|precisamos|precisava|falta|faltam|gostaria)\b"); _ENUM_DE = re.compile(r",\s*(?:e\s+)?(?=(?:d[oa]s?|de)\s)|\s+e\s+(?=(?:d[oa]s?|de um|de uma)\s)")
def partes(texto):
    """As coisas separadas que tem no pedido: a lista que ela escreveu, ou uma por verbo. É a conta por regra, sem IA."""
    ls = texto.split("\n"); itens = [_MARCA.sub("", l).strip() for l in ls if _MARCA.match(l)]
    if len(itens) >= 2: return [x for x in itens if len(x) > 2][:20]
    s = sa(texto); t = texto if len(s) == len(texto) else s; saida, i = [], 0
    for m in [*_CORTA.finditer(s), None]:
        x = t[i:m.start() if m else len(t)].strip(" ,.;\n"); i = m.end() if m else i
        if len(x) > 3: saida.append(x)
    faz = [x for x in saida if re.search(rf"\b{_VERBO}\b", sa(x)) or re.match(r"\W*(?:eu )?(?:quero|queria|preciso|precisamos|gostaria|falta|faltam) (?:de |d?[oa]s? |uma? |que )", sa(x))]
    if len(faz) >= 2: return faz[:20]
    x = faz[0] if faz else next((y for y in saida if _PEDE.search(sa(y))), ""); sx = sa(x); de = bool(re.search(r"\bprecis\w+ d", sx)); vs = [m for m in (_ENUM_DE if de else _ENUM).finditer(sx)]
    # "com o logo, o menu e o rodapé" são pedaços da mesma coisa; "carrinho com total e frete, a página de login e os testes" são três
    if len(vs) >= 2 and not re.search(r"\b(?:com|tendo|que tenha|contendo|onde|cujo)\s+(?:o|a|os|as|um|uma|uns|umas)\s|\b(?:que tenha|onde|cujo)\b|\b(?:quero|queria|preciso|precisava|gostaria) que\b", sx[:vs[0].start()]):  # "faz o carrinho, o checkout com pix, a página de login e os testes"
        ps, i = [], 0
        for m in [*vs, None]: ps.append(x[i:m.start() if m else len(x)].strip(" ,")); i = m.end() if m else i
        v = re.match(rf"\W*(?:\w+\W+){{0,4}}?({_VERBO})\b", sx); v = x[v.start(1):v.end(1)] if v else "Faz"; return [ps[0]] + [f"{v[:1].upper()}{v[1:]} {re.sub(r'(?i)^d(?=[oae])', '', p) if de else p}" for p in ps[1:] if len(p) > 2]
    return faz or saida[:1]
def vale_dividir(texto): return len(partes(texto)) >= 3 or len(texto) > 700

# ---------- quem faz ----------
_QUEM = {True: (("testes", r"\btestes?\b|\bcobertura\b"), ("seguranca", r"seguranc|vulnerab|xss|injec|csrf|\bhack"), ("escritor", r"\breadme\b|document|\btextos?\b|\bcopy\b|\bseo\b|traduz|descric"), ("consertos", r"\b(?:erros?|bugs?|quebr\w+|falh\w+|consert\w+|corrig\w+|travand\w+|nao (?:abre|funciona|carrega|salva))\b"),
                ("servidor", r"\bapi\b|back-?end|servidor|banco de dados|\bbanco\b|\bsql|rotas?\b|endpoint|webhook|autentic|\blogin\b.*\b(?:servidor|token|jwt|sess)|express|django|fastapi|prisma|migra"), ("designer", r"bonit|fei[oa]\b|design|visual|\bcor(?:es)?\b|paleta|tema escuro|modo escuro|dark|anima|responsiv|celular|tipografia|fontes?\b|identidade|logo\b"),
                ("telas", r"tela|pagina|bot(?:ao|oes)|menu|formulario|componente|\bsite\b|react|html|css|carrinho|checkout|header|rodape|footer|landing|filtro|busca|lista|card")),
         False: (("escritor", r"escrev|texto|e-?mail|\bpost\b|legenda|roteiro|carta|convite|artigo|redac|traduz|copy|descric"), ("estudos", r"explic|estud|ensin|aprend|prova|exercicio|resum"), ("pesquisador", r"pesquis|compar|levant|descobr|procur|dados|noticia|preco|melhor(?:es)?|quanto|quais|fontes?"))}
def agentes_de(b, p, code):
    """Quem pode trabalhar aqui: os que ela vinculou no projeto na frente, e o time que já vem pronto. {nome: agente}"""
    todos = {a["id"]: a for a in b.agentes()}; dela = [todos[i] for i in p.get("agentes") or [] if i in todos]; time_ = [a for a in todos.values() if a["chave"] in {k for k, _ in _QUEM[code]}]
    return {a["nome"]: a for a in reversed([*dela, *time_])}, [a["nome"] for a in dela]
def escolhe(texto, quem, dela, code):
    """O agente certo pela regra: um dela que combina pelo nome ou pelo que faz; senão, o do time. None: é o Jarvis mesmo."""
    s = sa(texto); r = raizes(texto); n = max(((len(r & raizes(quem[k]["nome"] + " " + quem[k]["descricao"])), k) for k in dela), default=(0, ""))
    if n[0] >= 2: return quem[n[1]]
    por = {a["chave"]: a for a in quem.values() if a["chave"]}; return next((por[k] for k, x in _QUEM[code] if k in por and re.search(x, s)), None)

# ---------- o plano ----------
_SIS = """Você é o chat pai de um projeto: administra outros chats, e cada um deles faz uma tarefa. Leia o pedido da pessoa e divida.
COMO DIVIDIR
- Cada tarefa é uma parte que um chat consegue fazer sozinho e que dá pra conferir quando fica pronta.
- O que mexe na mesma tela ou no mesmo arquivo fica junto, numa tarefa só. Nunca quebre uma coisa só em duas.
- Pedido de uma coisa só: devolva uma tarefa só. Não divida por dividir.
- Só o que a pessoa pediu. Não acrescente teste, documentação, pesquisa nem melhoria que ela não falou.
- Tudo o que ela pediu tem que estar em alguma tarefa, com os detalhes dela copiados iguais (nomes, números, cores, textos).
- Na ordem em que tem que acontecer: primeiro o que as outras vão usar. No máximo 6.
EM CADA TAREFA
- titulo: de duas a seis palavras, o nome do que vai ficar pronto. Exemplo: "Carrinho de compras".
- pedido: a ordem completa pro chat que vai fazer, de uma a quatro frases. Ele não vê esta conversa.
- quem: o agente da lista que mais combina com a tarefa.
- depois_de: os números das tarefas que precisam ficar prontas antes desta. Lista vazia se nenhuma.
- chat: o número de um chat que já existe, só se esta tarefa continua ou corrige o que ele fez. Senão, 0."""
def _formato(quem): return {"type": "object", "properties": {"tarefas": {"type": "array", "items": {"type": "object", "properties": {"titulo": {"type": "string"}, "pedido": {"type": "string"}, "quem": {"type": "string", "enum": [*quem, "Jarvis"]}, "depois_de": {"type": "array", "items": {"type": "integer"}}, "chat": {"type": "integer"}}, "required": ["titulo", "pedido", "quem", "depois_de", "chat"]}}}, "required": ["tarefas"]}
def _nome(t, n=60):
    t = re.sub(r"\s+", " ", re.sub(r"[*_#`\"“”]", "", str(t or ""))).strip(" .:-"); t = re.sub(r"(?i)^(?:tarefa|parte|etapa) \d+\s*[:.\-]\s*", "", t); return (t[:1].upper() + t[1:])[:n].rstrip(" ,.:") or "Tarefa"
def _do_texto(x):
    """Um nome curto pra uma parte do pedido, quando não foi a IA que deu."""
    t = chat.titulo(x); s = sa(t); m = re.match(rf"\W*(?:\w+\W+){{0,2}}?{_VERBO}\s+(?:(?:o|a|os|as|um|uma|uns|umas|me|pra mim)\s+)*", s); y = t[m.end():] if m and len(s) == len(t) and len(t) - m.end() > 3 else t; return _nome(y.split(",")[0], 48)

def divide(texto, p, quem, dela, code, tem="", filhos=(), pergunta=None):
    """O pedido vira tarefas. Uma coisa só nem passa pela IA. -> [{titulo, pedido, quem (agente ou None), depois_de [posições], chat}]"""
    ps = partes(texto); cru = texto.strip(); por = {f["id"]: f for f in filhos}
    def uma(x, titulo=None): return {"titulo": titulo or _do_texto(x), "pedido": x, "quem": escolhe(x, quem, dela, code), "depois_de": [], "chat": _mesmo(x, filhos)}
    if len(ps) <= 1 and len(cru) <= 260: return [uma(cru)]
    nomes = [k for k in quem]; q = f"PROJETO: {p['nome']}\n" + (f"COMO AGIR AQUI: {p['regra'][:600]}\n" if p.get("regra") else "") + (tem + "\n" if tem else "") + "AGENTES: " + "; ".join(f"{k} ({quem[k]['descricao'][:90]})" for k in nomes) + "; Jarvis (qualquer outra coisa)\n" + ("CHATS QUE JÁ EXISTEM: " + "; ".join(f"{f['id']} = {f['nome']}" for f in filhos[:12]) + "\n" if filhos else "") + f"\nPEDIDO DA PESSOA:\n{cru[:6000]}"
    t = pergunta(_SIS, q, 1800, _formato(nomes)) if pergunta else ""; ts = []
    try: xs = json.loads(re.search(r"\{.*\}", t, re.S).group())["tarefas"]
    except (AttributeError, ValueError, KeyError, TypeError): xs = []
    for k, x in enumerate(x for x in xs if isinstance(x, dict) and str(x.get("pedido") or "").strip()):
        c = x.get("chat") if x.get("chat") in por and _parecido(str(x.get("titulo")) + " " + str(x.get("pedido")), por[x["chat"]]) else 0
        ts.append({"titulo": _nome(x.get("titulo")), "pedido": re.sub(r"[ \t]+", " ", str(x["pedido"])).strip()[:3000], "quem": quem.get(x.get("quem")) or escolhe(str(x.get("titulo")) + " " + str(x["pedido"]), quem, dela, code), "depois_de": sorted({d - 1 for d in x.get("depois_de") or [] if isinstance(d, int) and 0 < d <= k}), "chat": c})
    if not ts: ts = [uma(x) for x in (ps if len(ps) > 1 else [cru])]
    return _cobre(ts, ps, cru, uma)
_EM_TUDO = re.compile(r"\b(?:em tudo|em tod[oa]s?\b|pra tudo|pra tod[oa]s?|tod[oa]s? (?:as|os|elas|eles)\b|(?:site|app|projeto|loja) (?:todo|toda|inteir[oa])|sempre (?:em|com|us)|tudo (?:em|com|no) )")
def _cobre(ts, ps, cru, uma):
    """A IA pequena às vezes esquece uma parte, ou um detalhe. O que ela pediu e não está em tarefa nenhuma volta, com as palavras dela."""
    tudo = raizes(" ".join(t["titulo"] + " " + t["pedido"] for t in ts))
    for x in ps:
        r = raizes(x)
        if len(r) < 2 or len(r & tudo) / len(r) >= .34: continue
        dono = max(ts, key=lambda t: len(r & raizes(t["titulo"]))); tudo |= r
        if r & raizes(dono["titulo"]): dono["pedido"] += f"\nA pessoa escreveu assim: \"{x[:400]}\""  # é dela, mas veio pela metade
        else: ts.append(uma(x))
    for f in re.split(r"(?<=[.!?;])\s+|\n|,\s*(?=us|dei|sem)", cru):  # "usa verde em tudo" é recado pra cada chat, não pra um só
        if len(ts) > 1 and len(f) < 260 and _EM_TUDO.search(sa(f)):
            for t in ts:
                if sa(f).strip() not in sa(t["pedido"]): t["pedido"] += f"\nIsto vale pra tudo: \"{f.strip()}\""
    dito = sa(" ".join(t["pedido"] for t in ts))
    for d in dict.fromkeys([*codigo.exatos(cru), *re.findall(r"#[0-9a-fA-F]{3,8}\b|R\$ ?\d[\d.,]*|\b[\w./-]+\.(?:jsx?|tsx?|html?|css|py|json|md|png|jpe?g|svg|pdf|xlsx?)\b|https?://\S+", cru)]):
        if sa(d) in dito: continue
        fr = next((f.strip() for f in re.split(r"(?<=[.!?;])\s+|\n", cru) if d in f), ""); r = raizes(fr)
        if fr: t = max(ts, key=lambda t: len(r & raizes(t["titulo"] + " " + t["pedido"]))); t["pedido"] += f"\nA pessoa escreveu assim: \"{fr[:400]}\""; dito += " " + sa(fr)
    if len(ts) > MAX:  # o que passou do limite entra na tarefa mais parecida: nada se perde
        for t in ts[MAX:]: a = max(ts[:MAX], key=lambda y: len(raizes(y["titulo"] + " " + y["pedido"]) & raizes(t["titulo"] + " " + t["pedido"]))); a["pedido"] += "\nE também: " + t["pedido"]
        ts = ts[:MAX]
    for k, t in enumerate(ts): t["depois_de"] = [d for d in t["depois_de"] if d < k]
    return ts
def _parecido(texto, f): return len(raizes(texto) & (raizes(f["nome"]) | raizes(f.get("fez") or ""))) >= 1
def _mesmo(texto, filhos):
    """O chat que já cuida disso, se for claro: duas palavras do nome dele, ou o nome inteiro."""
    r = raizes(texto); ns = [(len(r & raizes(f["nome"])), f) for f in filhos]; n, f = max(ns, key=lambda x: (x[0], x[1]["id"]), default=(0, None)); return f["id"] if f and n and (n >= 2 or n == len(raizes(f["nome"]))) else 0

# ---------- o trabalho ----------
def ficha(b, t, vivo=None):
    a = b.agente(t["agente"]) if t["agente"] else None
    return {"id": t["id"], "n": t["n"], "titulo": t["titulo"], "e": t["estado"], "d": (vivo or {}).get("d") or t["resumo"], "pct": 100 if t["estado"] == "feito" else (vivo or {}).get("pct", 0), "filho": t["filho"], "s": round((time.time() - vivo["t0"]) if vivo else t["seg"]),
            "quem": {"nome": a["nome"], "cor": a["cor"], "avatar": a["avatar"], "chave": a["chave"]} if a else None, "mudou": json.loads(t["mudou"] or "[]"), "depende": [x["n"] for x in b.tarefas(t["chefe"]) if x["id"] in json.loads(t["depende"] or "[]")], "tipo": t["tipo"]}

class Turno:
    """Um pedido da pessoa pro chat pai, do plano ao relato."""
    def __init__(s, banco, c, emite, r, pode, modo):
        s.b, s.c, s.emite, s.r, s.pode, s.modo = banco, c, emite, r, pode, modo; s.code = bool(c.get("pasta")); s.base = pathlib.Path(c["pasta"]) if s.code else None
        s.p = banco.projeto(c["projeto"]) or {"id": None, "nome": c["nome"], "regra": "", "skills": [], "agentes": []}; s.quem, s.dela = agentes_de(banco, s.p, s.code)
        s.vivos, s.fila, s.sinal, s.suja, s.ult, s.t0 = {}, collections.deque(), threading.Condition(), True, 0, time.time(); s.lote = None; s.falas = r["extra"].setdefault("falas", [])
    # ---------- o que está guardado ----------
    def todas(s): return s.b.tarefas(s.c["id"])
    def deste(s): return [t for t in s.todas() if t["lote"] == s.lote and t["estado"] != "tirada"]
    def filhos(s):
        fez = {}
        for t in s.todas():
            if t["filho"]: fez[t["filho"]] = (fez.get(t["filho"], "") + " " + t["titulo"] + " " + " ".join(json.loads(t["mudou"] or "[]")))[:600]
        return [{**f, "fez": fez.get(f["id"], "")} for f in s.b.filhos(s.c["id"])]
    def poe(s, ts, lote, depois=()):
        ids = []; n = max([t["n"] for t in s.todas() if t["lote"] == lote], default=0)
        for k, t in enumerate(ts):
            ids.append(s.b.nova_tarefa(s.c["id"], lote, n + k + 1, t["titulo"], t["pedido"], (t["quem"] or {}).get("id"), [ids[d] for d in t["depois_de"] if d < len(ids)] + list(depois), t.get("tipo", "faz"), t.get("chat") or None, getattr(chat.LONGE, "id", "")))
        return ids
    # ---------- a tela ----------
    def mostra(s, ja=False, parado=False):
        if not ja and (not s.suja or time.time() - s.ult < .4): return
        s.suja, s.ult = False, time.time(); v = [ficha(s.b, t, None if parado else s.vivos.get(t["id"])) for t in s.deste()]; s.r["extra"]["equipe"] = v; s.emite({"t": "w", "k": "equipe", "v": v})
    def etapa(s, x): s.emite({"t": "etapa", "x": x})
    def responde(s, x, y):
        """Ela falou com ele no meio do trabalho: a resposta aparece no cartão, sem parar ninguém."""
        s.falas.append({"x": x[:600], "r": y[:1500]}); s.emite({"t": "w", "k": "falas", "v": s.falas[-20:]})
    # ---------- andar ----------
    def contexto(s, t):
        """O que o chat filho precisa saber e a pessoa não vai repetir: de quem é cada parte, e o que já ficou pronto."""
        ts = s.deste(); outras = [x for x in ts if x["id"] != t["id"]]; pronto = [x for x in ts if x["estado"] == "feito" and x["id"] != t["id"]]; cru = (s.b.mensagem(t["lote"]) or {}).get("texto", "")
        if not outras and not pronto: return ""
        return ("\nVocê é um dos chats deste projeto. Quem dividiu o trabalho foi o chat pai, e a sua parte é só a tarefa da mensagem.\n" + (f"O pedido inteiro da pessoa, pra você entender o contexto (não é tudo seu):\n<pedido_inteiro>\n{cru[:1500]}\n</pedido_inteiro>\n" if cru and t["tipo"] == "faz" else "")
                + ("Isto é dos outros chats, não faça: " + "; ".join(x["titulo"] for x in outras if x["estado"] != "feito" and x["tipo"] == "faz") + ".\n" if any(x["estado"] != "feito" and x["tipo"] == "faz" for x in outras) else "")
                + ("Já ficou pronto, use em vez de refazer:\n" + "\n".join(f"- {x['titulo']}: {x['resumo'][:260]}" + (f" (arquivos: {', '.join(json.loads(x['mudou'])[:8])})" if json.loads(x["mudou"] or "[]") else "") for x in pronto[-6:]) + "\n" if pronto else ""))
    def _escreve(s, t): return s.code and (t["tipo"] == "confere" or codigo.pede_fazer(t["pedido"]))
    def _de_fora(s):
        """Outra sessão, que não é minha, mexendo na mesma pasta agora."""
        if not s.code: return ""
        meus = {str(s.c["id"]), *(str(v["filho"]) for v in s.vivos.values())}
        with chat._TA: return next((v.nome for v in chat.ANDANDO.values() if v.id not in meus and v.pasta and pathlib.Path(v.pasta) == s.base), "")
    def comeca(s):
        """Põe pra andar o que já pode. Na mesma pasta só um mexe por vez; quem só lê ou pesquisa anda junto."""
        ts = s.deste(); est = {t["id"]: t["estado"] for t in s.todas()}
        for t in ts:
            if t["estado"] != "espera": continue
            if any(est.get(d, "feito") not in ("feito", "tirada") for d in json.loads(t["depende"] or "[]")): continue
            if len(s.vivos) >= max(1, chat.cerebro.JUNTAS[0]): return
            if s._escreve(t):
                if any(v["escreve"] for v in s.vivos.values()): continue
                if fora := s._de_fora(): s.etapa(f"Esperando a sessão “{fora[:40]}” terminar de mexer na pasta"); continue
            s.solta(t)
    def solta(s, t, retoma=False):
        b = s.b; f = t["filho"] if t["filho"] and b.conversa(t["filho"]) else None
        if not f: f = b.nova_conversa(t["titulo"], s.c["projeto"], pasta=s.c["pasta"], code=s.c["code"]); b.poe_filho(f, s.c["id"]); b.muda_conversa(f, batizada=True)
        elif s.code: b.muda_conversa(f, code=s.c["code"])  # o esforço e a permissão são os do chat pai
        ag = b.agente(t["agente"]) if t["agente"] else None; b.agente_da_conversa(f, ag["id"] if ag else None); b.muda_conversa(f, arquivada=False); b.muda_tarefa(t["id"], filho=f, estado="fazendo", vezes=t["vezes"] + 1); v = s.vivos[t["id"]] = {"filho": f, "t0": time.time() - (t["seg"] if retoma else 0), "d": "Começando", "pct": 0, "escreve": s._escreve(t), "m": None, "p": None}; s.suja = True
        ctx = s.contexto(t); nome = t["titulo"]; s.ult = 0
        de_novo = {}  # parou antes de ter o que retomar: a mesma mensagem recomeça, em vez de aparecer duas vezes
        def faz(p): p.emite({"t": "conversa", "id": f}); chat.responde(b, f, de_novo.get("texto") or t["pedido"], [], s.modo, p.emite, id_eu=de_novo.get("id"), ag=ag, pode=s.pode, alguem=lambda: len(p.fios) > 1 or s.r["alguem"](), equipe=ctx)
        def ouve(d):
            k = d["t"]
            if k == "etapa": v["d"] = d["x"]
            elif k == "w" and d.get("k") == "pct": v["pct"] = d["v"] or 0
            elif k == "w" and d.get("k") == "escreve":
                s.emite(d)
                if not d.get("v"): return
                v["d"] = "Escrevendo " + (d["v"].get("arq") or "o arquivo")
            elif k == "passo" and (d.get("p") or {}).get("e") == "fazendo": v["d"] = d["p"]["x"]
            elif k in ("previa", "mudou") or k == "w" and d.get("k") == "monta": s.emite(d); return  # a página do lado do chat pai também anda ao vivo
            elif k == "pede": v["d"] = "Esperando você deixar"; s.emite({**d, "quem": nome})
            elif k == "pediu": s.emite(d); v["d"] = "Seguindo"
            elif k == "fim": v["m"] = d["m"]
            else: return
            s.suja = True
            with s.sinal: s.sinal.notify_all()
        longe = getattr(chat.LONGE, "id", "") or t["longe"]
        def acompanha():
            chat.LONGE.id = longe  # tarefa pedida no site: o filho tem os mesmos limites de quem pediu
            try:
                p = palco.agora(f)
                if not p and retoma: p = palco.continua(f, equipe=ctx)
                if not p and retoma and (m := b.mensagens(f)) and m[-1]["papel"] == "jarvis":
                    ex = json.loads(m[-1]["extra"] or "{}"); eu = next((x for x in reversed(m) if x["papel"] == "eu"), None)
                    if not eu or not (ex.get("parou") or ex.get("caiu")): v["m"] = {**m[-1], "extra": ex}; return
                    b.apaga_mensagem(m[-1]["id"]); de_novo.update(id=eu["id"], texto=eu["texto"])
                p = p or palco.comeca(f, faz); v["p"] = p; p.assiste(ouve)
            except palco.Ocupado: v["ocupado"] = True
            except Exception as e: print("[chat pai] acompanhar:", repr(e)); chat.GANCHO["erro"](chat.sem_conteudo(e), "chat pai")
            finally:
                with s.sinal: s.fila.append(t["id"]); s.sinal.notify_all()
        threading.Thread(target=acompanha, daemon=True, name="chat-pai").start()
    def acabou(s, id):
        """Um filho terminou: vê o que saiu de verdade e decide se segue, se manda continuar ou se chama a pessoa."""
        v = s.vivos.pop(id, None); t = s.b.tarefa(id); s.suja = True
        if not v or not t: return
        seg = round(time.time() - v["t0"]); m = v["m"]
        if v.get("ocupado"): s.b.muda_tarefa(id, estado="espera", vezes=t["vezes"] - 1); time.sleep(1); return  # a pessoa estava falando com esse chat: espera a vez
        e, resumo, mudou = resultado(m, s._escreve(t) and t["tipo"] == "faz")
        if t["estado"] == "tirada": s.b.muda_tarefa(id, seg=seg); return
        if e == "parou" and not s.parou() and not v.get("parei") and t["vezes"] < VEZES and s.b.andando(v["filho"]):
            s.b.muda_tarefa(id, seg=seg, resumo=resumo); s.solta(s.b.tarefa(id), True); return  # não terminou: manda seguir de onde parou, sem incomodar
        if v.get("parei") and e in ("parou", "erro"): e, resumo = "parou", "Parei porque você pediu"
        s.b.muda_tarefa(id, estado=e, resumo=resumo, mudou=json.dumps(sorted({*json.loads(t["mudou"] or "[]"), *mudou}), ensure_ascii=False), seg=seg)
    def parou(s): return chat.PARAR.is_set()
    def para_filhos(s, so=None):
        for id, v in list(s.vivos.items()):
            if so in (None, id): v["parei"] = True; chat.para(v["filho"])
    def _confere(s):
        """Mais de um chat mexeu no projeto: antes de dizer que está pronto, um deles abre tudo junto e testa."""
        ts = s.deste(); mex = [t for t in ts if t["tipo"] == "faz" and json.loads(t["mudou"] or "[]")]
        if not s.code or len(mex) < 2 or any(t["tipo"] == "confere" and t["criado"] > max(x["mexida"] for x in mex) - 1 for t in ts) or codigo.config(s.c)["perm"] == "plano" or codigo.config(s.c)["forca"] == "baixa": return False
        pag = pasta.pagina(s.base); que = "Valida o site: abre a página, tira print e confere se tudo funciona junto. Se algo quebrou, conserta." if pag else "Roda os testes e confere se o projeto continua funcionando. Se algo quebrou, conserta. Não muda mais nada."
        por = {a["chave"]: a for a in s.quem.values()}; f = next((x["filho"] for x in reversed(s.todas()) if x["tipo"] == "confere" and x["filho"]), None)
        s.poe([{"titulo": "Conferir tudo junto", "pedido": que, "quem": por.get("testes"), "depois_de": [], "tipo": "confere", "chat": f}], s.lote, [t["id"] for t in mex]); s.suja = True; return True
    def roda(s):
        """Até acabar, parar, ou sobrar só o que depende dela."""
        conferiu = False
        while True:
            while s.fila: s.acabou(s.fila.popleft())
            if s.parou():
                for id in s.vivos: s.b.muda_tarefa(id, estado="parou", resumo="Parei porque você pediu")
                s.r["extra"]["volta"] = True; fim = time.time() + 20
                try: s.mostra(True, True)
                finally:
                    while s.vivos and time.time() < fim:  # espera cada um guardar o que já tinha feito
                        s.para_filhos()
                        with s.sinal: s.sinal.wait(.2)
                        while s.fila: s.acabou(s.fila.popleft())
                raise chat.Parou
            for x in palco.recados(s.c["id"]): s.ouve(x)
            s.comeca()
            if not s.vivos and not s.fila:
                ts = s.deste()
                if any(t["estado"] == "espera" for t in ts) and s._de_fora():
                    s.mostra(); time.sleep(.5); continue
                if not conferiu and ts and all(t["estado"] == "feito" for t in ts) and s._confere(): conferiu = True; continue
                s.mostra(True); return
            s.mostra()
            with s.sinal:
                if not s.fila: s.sinal.wait(.25)
    # ---------- ela falou no meio ----------
    def ouve(s, x):
        a, t, m = entende(x, s.deste(), s.code)
        if a == "situacao": s.responde(x, situacao([ficha(s.b, y, s.vivos.get(y["id"])) for y in s.deste()])); return
        if a == "para" and t and t["id"] in s.vivos: s.para_filhos(t["id"]); s.responde(x, f"Parei a {t['n']}, {t['titulo']}. O resto segue."); return
        if a == "para": s.responde(x, "Parando tudo."); chat.PARAR.set(); return
        if a == "tira" and t: s.tira(t); s.responde(x, f"Tirei a {t['n']}, {t['titulo']}."); return
        if a == "refaz": s.responde(x, s.refaz(t)); return
        if a == "fala" and t: s.responde(x, s.passa(t, m)); return
        voce = [y for y in s.deste() if y["estado"] == "voce"]
        if len(voce) == 1 and a in ("papo", "novo", "segue"): s.responde(x, s.passa(voce[0], x)); return
        if a in ("novo", "plano"):
            ts = divide(x, s.p, s.quem, s.dela, s.code, "", s.filhos(), chat._curta); s.poe(ts, s.lote); s.suja = True
            s.responde(x, "Entrou na lista: " + "; ".join(t["titulo"] for t in ts) + "."); return
        if a == "segue": s.responde(x, "Já estou fazendo."); return
        if len(s.vivos) == 1: s.responde(x, s.passa(s.b.tarefa(next(iter(s.vivos))), x)); return
        s.responde(x, "Assim que terminar eu respondo isso. Se for sobre uma tarefa, me diz o número dela.")
    def tira(s, t): s.b.muda_tarefa(t["id"], estado="tirada"); s.para_filhos(t["id"]) if t["id"] in s.vivos else None; s.suja = True
    def refaz(s, t=None):
        ts = [t] if t else [x for x in s.deste() if x["estado"] in ("parou", "erro", "voce")]
        ts = [x for x in ts if x["id"] not in s.vivos]
        for x in ts: s.b.muda_tarefa(x["id"], estado="espera", vezes=0, resumo="")
        s.suja = True; return "Vou fazer de novo: " + "; ".join(x["titulo"] for x in ts) + "." if ts else "Essa já está sendo feita." if t else "Nenhuma parou nem deu errado."
    def passa(s, t, m):
        """Um recado dela pra um chat filho: entra no meio do que ele faz, ou vira o próximo pedido dele."""
        v = s.vivos.get(t["id"]); m = m.strip()
        if v and v["p"] and not v["p"].acabou and s.code: v["p"].recado(m); return f"Passei pro chat {t['titulo']}. Ele já usa isso no próximo passo."
        if t["estado"] == "espera" and not t["filho"]: s.b.muda_tarefa(t["id"], pedido=t["pedido"] + "\n" + m); return f"Anotei na tarefa {t['titulo']}, que ainda não começou."
        s.b.muda_tarefa(t["id"], pedido=m, estado="espera" if not v else t["estado"], vezes=0); s.suja = True
        if v: s.poe([{"titulo": t["titulo"] + " (ajuste)", "pedido": m, "quem": s.b.agente(t["agente"]) if t["agente"] else None, "depois_de": [], "chat": t["filho"]}], s.lote, [t["id"]]); return f"O chat {t['titulo']} faz isso assim que terminar o de agora."
        return f"Passei pro chat {t['titulo']}."

def resultado(m, fazia=False):
    """O que um chat filho entregou, pelo que ficou guardado: (estado, resumo, arquivos)."""
    if not m: return "erro", "Esse chat não respondeu", []
    x = m.get("extra") or {}; x = x if isinstance(x, dict) else json.loads(x or "{}"); cd = x.get("code") or {}; mudou = [y["arq"] for y in cd.get("mudou") or []]; t = m.get("texto") or ""; r = resumo(t)
    if x.get("erro"): return "erro", r or "Deu erro no meio", mudou
    if x.get("parou"): return "parou", r or "Parou no meio", mudou
    if cd.get("quebrou"): return "parou", str(cd["quebrou"])[:300], mudou
    if x.get("volta"): return "parou", r or "Parou antes de acabar", mudou
    if fazia and not mudou and not cd.get("rodou") and re.search(r"\?[\s*_)\"”]*$", t.strip()): return "voce", perguntou(t), mudou
    if fazia and not mudou and re.search(r"\*\*Não mudei nenhum arquivo\.\*\*", t): return "parou", r or "Terminou sem mudar nenhum arquivo", mudou
    if re.search(r"\*\*Os testes ainda falham\.\*\*|\*\*Ainda tem erro de sintaxe:", t): return "parou", r, mudou
    return "feito", r or "Pronto", mudou
def _frases(t): return [y.strip() for y in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý\"“`*])|\n+", re.sub(r"```.*?```", " ", t, flags=re.S)) if y.strip()]
def _liso(x): return re.sub(r"\s+", " ", re.sub(r"\[\d+\]|\*\*|__|^#+\s*|^[-*•]\s+|`", "", x)).strip()
def resumo(t, n=280):
    """As primeiras frases do que ele contou, inteiras, sem marcação."""
    s = ""
    for f in _frases(t or ""):
        f = _liso(f)
        if not re.search(r"\w{3}", f) or f.endswith(":"): continue
        if s and len(s) + len(f) + 1 > n: break
        s = (s + " " + f).strip()
        if len(s) > 150: break
    return s[:n + 80]
def perguntou(t): return next((_liso(f) for f in reversed(_frases(t)) if "?" in f), "")[:300]

def situacao(fs):
    """Como está, contado dos fatos."""
    if not fs: return "Não tem nenhuma tarefa agora. Me conta o que você quer que eu divido."
    q = lambda *e: [f for f in fs if f["e"] in e]; feitas, agora, falta, trav = q("feito"), q("fazendo"), q("espera"), q("parou", "erro", "voce"); pct = porcento(fs)
    nome = lambda f: f"{f['n']}. {f['titulo']}"; ls = [f"**{pct}%.** " + (f"As {len(fs)} tarefas estão prontas." if len(feitas) == len(fs) > 1 else "Está pronto." if len(feitas) == len(fs) else f"{len(feitas)} de {len(fs)} {'pronta' if len(feitas) == 1 else 'prontas'}.")]
    if agora: ls.append("**Fazendo agora:** " + "; ".join(nome(f) + (f" ({f['d']}{', ' + str(f['pct']) + '%' if f['pct'] else ''})" if f["d"] else "") for f in agora) + ".")
    if falta: ls.append("**Na fila:** " + "; ".join(map(nome, falta)) + ".")
    for f in trav: ls.append(f"**{'Precisa de você' if f['e'] == 'voce' else 'Travou'}:** {nome(f)}. {f['d']}")
    if feitas and len(feitas) < len(fs): ls.append("**Prontas:** " + "; ".join(map(nome, feitas)) + ".")
    return "\n\n".join(ls)
def porcento(fs): return round(sum(100 if f["e"] == "feito" else min(99, f["pct"]) if f["e"] == "fazendo" else 0 for f in fs) / max(1, len(fs)))

# ---------- o que vale a pena fazer depois ----------
_SIS_SUGERE = """Você administra um projeto. Olhe o que existe nele e diga até 3 próximos passos que valem a pena AGORA, do mais importante pro menos.
Cada um tem que sair de algo que você viu abaixo: cite em "arquivo" o arquivo que mostra isso, com o nome igual ao da lista. Não invente arquivo, recurso nem problema. Não repita o que já foi feito. Se nada se destaca, devolva a lista vazia.
titulo: até 7 palavras, começando com um verbo no infinitivo. porque: uma frase curta com o motivo que você viu. pedido: a ordem completa pra quem vai fazer, em uma ou duas frases."""
_DIZ_QUEBRADO = re.compile(r"sintaxe|\bcortad|truncad|incomplet|\bquebrad|(?:nao|sem) fech|falt\w* (?:o |a )?(?:fech|chave|parentes)|imped\w+ (?:a|o) (?:execu|func|carreg)|\bnao (?:roda|funciona|carrega|compila)|\berros? (?:de|no|na)\b")
_F_SUGERE = {"type": "object", "properties": {"passos": {"type": "array", "items": {"type": "object", "properties": {"titulo": {"type": "string"}, "porque": {"type": "string"}, "pedido": {"type": "string"}, "arquivo": {"type": "string"}}, "required": ["titulo", "porque", "pedido", "arquivo"]}}}, "required": ["passos"]}
def ofertas(s, ia=True, n=3):
    """O que oferecer: primeiro o que é fato (parou, não tem teste, tem skill que serve), depois o que a IA viu nos arquivos. Cada uma com o motivo."""
    fs = []; ts = s.deste() if s.lote else []; todas = s.todas()
    for t in ts:
        if t["estado"] in ("parou", "erro"): fs.append({"x": f"Tentar de novo: {t['titulo']}", "porque": (t["resumo"] or "Parou antes de acabar")[:160], "manda": f"Refaz a tarefa {t['n']}"})
    if s.code:
        nomes = [pasta.curto(s.base, a) for a in pasta.arquivos(s.base, 3000)]; cods = [a for a in nomes if re.search(r"\.(?:jsx?|tsx?|py|go|php|rb|java|cs)$", a) and not re.search(r"(?:^|/)components/ui/|\.config\.|\.d\.ts$", a)]; pil = recomenda.pilha(s.base); usadas = set(s.p.get("skills") or []); pediu = " ".join(t["pedido"] for t in ts)
        for t in ts:
            r = recomenda.pra(t["pedido"], pil, usadas) if chat.CFG.get("chat_recomenda_skill", True) else None
            if r and not any((f.get("skill") or {}).get("id") == r["id"] for f in fs): fs.append({"x": f"Vincular a skill {r['titulo']}", "porque": f"Combina com “{t['titulo']}”. {r['faz']}"[:200], "skill": r}); break
        tem_teste = any(re.search(r"(?:^|/)(?:tests?|__tests__)/|(?:^|/)test_|_test\.|\.(?:test|spec)\.", a) for a in nomes)
        if len(cods) >= 3 and not tem_teste and not re.search(r"\btestes?\b", sa(pediu)): fs.append({"x": "Criar os testes que faltam", "porque": f"São {len(cods)} arquivos de código e nenhum teste.", "manda": "Cria testes automáticos pro que é mais importante neste projeto e roda eles."})
        if ia and len(fs) < n and nomes:
            le = [a for a in nomes if re.search(r"(?:^|/)(?:app|index|main|page|server|home)\.\w+$|(?:^|/)package\.json$|(?:^|/)readme", a.lower())][:5]; corpo = ""
            for a in le:
                try: y = pasta.le(s.base / a)[0]; corpo += f"\n<arquivo nome=\"{a}\">\n{y[:2600]}" + ("\n(o arquivo continua: mostrei só o começo, ele não está cortado)" if len(y) > 2600 else "") + "\n</arquivo>"
                except (OSError, pasta.Erro): pass
            q = f"PROJETO: {s.p['nome']}\n" + (f"COMO AGIR AQUI: {s.p['regra'][:400]}\n" if s.p.get("regra") else "") + "ARQUIVOS:\n" + "\n".join(nomes[:90]) + corpo + "\n\nJÁ FOI FEITO: " + ("; ".join(t["titulo"] for t in todas if t["estado"] == "feito") or "nada ainda")
            try: xs = json.loads(re.search(r"\{.*\}", chat._curta(_SIS_SUGERE, q[:15000], 700, _F_SUGERE), re.S).group())["passos"]
            except (AttributeError, ValueError, KeyError, TypeError): xs = []
            tem = {a.lower(): a for a in nomes}; ja = raizes(" ".join(t["titulo"] for t in todas))
            for x in xs:
                a = tem.get(str(x.get("arquivo") or "").strip().lower().lstrip("./"))
                if _DIZ_QUEBRADO.search(sa(str(x.get("titulo")) + " " + str(x.get("porque")))): continue  # defeito só vale medido, e quem mede é a conferência
                if a and str(x.get("pedido") or "").strip() and len(raizes(str(x["titulo"])) - ja) >= 1: fs.append({"x": _nome(x["titulo"], 70), "porque": _liso(str(x.get("porque")))[:200], "arq": a, "manda": str(x["pedido"]).strip()[:600]})
    return fs[:n]

# ---------- a resposta ----------
def _tempo(s): return f"{s} s" if s < 60 else f"{s // 60} min" + (f" {s % 60} s" if s % 60 else "")
def relato(ts, seg, b, code=True):
    """O fim, contado do que cada chat entregou."""
    feitas = [t for t in ts if t["estado"] == "feito"]; fora = [t for t in ts if t["estado"] in ("parou", "erro")]; voce = [t for t in ts if t["estado"] == "voce"]; esp = [t for t in ts if t["estado"] == "espera"]; faz = [t for t in ts if t["tipo"] == "faz"]
    if len(ts) == 1 and feitas: return f"Pronto, em {_tempo(seg)}. {ts[0]['resumo']}"
    cab = f"**Pronto: as {len(faz)} tarefas acabaram** em {_tempo(seg)}" + (", e no fim eu conferi tudo junto." if len(faz) < len(ts) else ".") if len(feitas) == len(ts) else f"**{len(feitas)} de {len(ts)} {'ficou pronta' if len(feitas) == 1 else 'ficaram prontas'}** em {_tempo(seg)}."
    ls = [cab] + ["\n".join(f"- **{t['titulo']}:** {t['resumo']}" for t in feitas)] if feitas and code else [cab]  # no chat a entrega inteira vem logo embaixo
    if voce: ls.append("**Preciso de você:**\n" + "\n".join(f"- {t['titulo']}: {t['resumo']}" for t in voce) + "\n\nResponde aqui mesmo que eu passo pra ele e sigo.")
    if fora: ls.append("**Não terminou:**\n" + "\n".join(f"- {t['titulo']}: {t['resumo']}" for t in fora))
    if esp: ls.append("**Ficou esperando:** " + "; ".join(t["titulo"] for t in esp) + ". Depende do que não terminou.")
    return "\n\n".join(ls)
def junta(s, ts):
    """No projeto do chat, a entrega é o que cada um escreveu, inteiro, com as fontes numeradas de novo numa lista só."""
    fs, saida = [], []
    for t in ts:
        m = next((m for m in reversed(s.b.mensagens(t["filho"]) if t["filho"] else []) if m["papel"] == "jarvis"), None)
        if t["estado"] != "feito" or not m: saida.append(f"## {t['titulo']}\n\n**Não terminou.** {t['resumo']}"); continue
        x = json.loads(m["extra"] or "{}"); de = {}
        for f in x.get("fontes") or []: de[f["n"]] = len(fs) + 1; fs.append({**f, "n": len(fs) + 1})
        saida.append(f"## {t['titulo']}\n\n" + re.sub(r"\[(\d+)\]", lambda k: f"[{de[int(k.group(1))]}]" if int(k.group(1)) in de else "", m["texto"].strip()))
    if fs: s.r["extra"]["fontes"] = fs
    return "\n\n".join(saida)

def responde(banco, c, texto, arquivos, emite, id_eu, r, pode, modo="rapido"):
    """Uma mensagem no chat pai. -> False se é só pergunta ou conversa: aí quem responde é o chat de sempre, sabendo o que os filhos fizeram."""
    s = Turno(banco, c, emite, r, pode, modo); volta = r.get("volta"); ts = s.todas(); ult = max((t["lote"] for t in ts), default=None); s.lote = ult; ex = r["extra"]
    if volta and volta.get("lote"): s.lote = volta["lote"]; a, t, m = "segue", None, ""
    else: a, t, m = entende(texto, s.deste() if ult else [], s.code)
    voce = [x for x in s.deste() if x["estado"] == "voce"] if ult else []
    if len(voce) == 1 and a in ("novo", "papo", "segue") and not codigo._OUTRA_COISA.search(sa(texto)): a, t, m = "fala", voce[0], texto
    if a == "situacao": fs = [ficha(banco, x) for x in s.deste()] if ult else []; ex.update({"equipe": fs} if fs else {}); chat._diz(r, emite, situacao(fs)); return True
    so_plano = s.code and codigo.config(c)["perm"] == "plano"
    if a == "novo" and so_plano: a = "plano"
    if s.code:
        try: s.base = pasta.valida(c["pasta"])
        except pasta.Erro: chat._diz(r, emite, f"Não achei mais a pasta **{pathlib.PureWindowsPath(c['pasta']).name}**. Mostra onde ela está na página do projeto e me chama de novo."); return True
    if a == "tira" and t: s.tira(t); chat._diz(r, emite, f"Tirei “{t['titulo']}” da lista."); ex["equipe"] = [ficha(banco, x) for x in s.deste()]; return True
    if a == "para": chat._diz(r, emite, "Não tem nada andando agora."); return True
    if chat.CFG.get("cerebro") != "local" or not chat.cerebro._subir_ollama(chat.CFG): chat._diz(r, emite, "Eu divido o trabalho com a IA local, e ela não está instalada ou está desligada. No launcher, vai em **IA local**, instala e volta aqui."); return True
    if a == "sugere":
        s.etapa("Olhando o projeto"); o = ofertas(s); ex["ofertas"] = o
        chat._diz(r, emite, "Olhei o projeto. O que eu faria agora, nesta ordem:\n\n" + "\n".join(f"{k + 1}. **{x['x']}.** {x['porque']}" for k, x in enumerate(o)) + "\n\nClica em qualquer uma que eu ponho pra fazer." if o else "Olhei o projeto e não achei nada que valha a pena te oferecer agora. Me conta o que você quer."); return True
    if a == "papo":
        fs = [ficha(banco, x) for x in s.deste()] if ult else []; sabe = "\nVocê é o chat pai deste projeto: administra os outros chats. Nesta mensagem a pessoa só quer conversar ou saber algo: responda, sem mudar arquivo.\n" + ("O que os chats fizeram:\n" + "\n".join(f"- {f['titulo']}: {f['e']}. {f['d'][:200]}" for f in fs) + "\n" if fs else "")
        r["equipe"] = sabe; return False
    if a in ("segue", "refaz", "fala") and so_plano: chat._diz(r, emite, "Você me deixou em **Só planejar**, então ninguém mexe em nada. Troca a permissão aqui embaixo e me manda começar."); ex["equipe"] = [ficha(banco, x) for x in s.deste()]; return True
    novo = a in ("novo", "plano")
    if novo:
        s.etapa("Lendo o projeto e dividindo o trabalho"); s.lote = id_eu; tem = "ARQUIVOS DO PROJETO:\n" + pasta.arvore(s.base, None, 70)[:3500] if s.code else ""; docs = ""
        for i in arquivos:
            x = banco.arquivo(i)
            if x and x["tipo"] != "IMG": docs += f"\n\n<arquivo nome=\"{x['nome']}\">\n{x['texto'][:5000]}\n</arquivo>"
        banco.tira_lote(c["id"], id_eu); s.poe(divide(texto + docs if len(texto) > 3 else docs, s.p, s.quem, s.dela, s.code, tem, s.filhos(), chat._curta), id_eu)
    elif a == "refaz": s.refaz(t)
    elif a == "fala": s.passa(t, m)
    elif a == "segue":
        for x in s.deste():
            if x["estado"] in ("parou", "erro") and not volta: banco.muda_tarefa(x["id"], estado="espera", vezes=0)
    if not banco.tarefas(c["id"]): chat._diz(r, emite, "Não tem nada na fila. Me conta o que você quer que eu divido."); return True
    if banco.onde: banco.andando_guarda(c["id"], json.dumps({"lote": s.lote}))
    s.mostra(True); ts = s.deste()
    if a == "plano":
        n = len(ts); chat._diz(r, emite, (f"Eu dividiria em {n}, nesta ordem. " if n > 1 else "Isso é uma tarefa só. ") + "Nada começou ainda: diz **pode começar** ou clica em Começar. Pra mudar, fala comigo, tipo “tira a 2”."); ex["planopai"] = True; return True
    for x in ts:  # caiu a luz no meio: o que estava andando volta pro mesmo chat, de onde parou
        if x["estado"] == "fazendo" or volta and x["estado"] == "parou" and x["filho"]: s.solta(x, True)
    try: s.roda()
    finally:
        s.mostra(True)
        if any(x["estado"] in ("espera", "parou", "erro", "fazendo") for x in s.deste()): ex["volta"] = True
    ts = s.deste(); seg = round(time.time() - s.t0); t = relato(ts, seg, banco, s.code)
    if not s.code and len(ts) > 1: t += "\n\n" + junta(s, ts)
    elif not s.code and ts and ts[0]["estado"] == "feito": t = junta(s, ts).split("\n\n", 1)[-1]
    chat._diz(r, emite, t)
    s.etapa("Vendo o que vale a pena oferecer"); ex["ofertas"] = ofertas(s, all(x["estado"] == "feito" for x in ts) and len(ts) > 1); return True
