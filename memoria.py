"""A memória do chat e do Code: perceber o que vale lembrar da pessoa, medir quanto isso importa e dizer por quê.
Uma regra barata decide se a mensagem fala da pessoa; só aí a IA separa os fatos, e cada fato é conferido com o que foi escrito: nada é inventado.
A nota vai de 1 a 5 e muda com o uso. O que importa é guardado sozinho (com Desfazer), o resto ele pergunta, e o passageiro ele deixa passar."""
import json, re
import fontes
from cerebro import sem_acento as sa

SEGREDO = re.compile(r"\b(?:senha|password|token|pin|cvv|cart[aã]o (?:de cr[eé]dito|n[uú]mero)|chave (?:pix|api|secreta)|cpf|rg|conta banc[aá]ria|ag[eê]ncia)\b|\d[\d .-]{9,}\d", re.I)
# saúde, fé, política, dinheiro e vida íntima: vale guardar se a pessoa quiser, mas nunca sozinho
DELICADO = re.compile(r"\b(?:doen\w*|cancer|hiv|diabet\w*|depress\w*|ansiedade|ansios\w*|autis\w*|tdah|remedio\w*|terapia|psic\w+|gravid\w*|abort\w*|cirurgia|igreja|religi\w*|catolic\w*|evangelic\w*|crente|espirit[ao]|umbanda|candomble|ate[iu]\w*|judeu|judia|muculman\w*|"
                      r"politic\w*|partido|vot[oae]\w*|esquerda|direita|gay|lesbica|bissexual|trans(?:exual|genero)?|sexo|sexual|namor\w+|divorci\w*|divid[ao]s?|salario|ganho \d+|process[ao] (?:judicial|na justica)|pres[ao]|policia|alcool\w*|drog\w+)\b")

# ---------- a mensagem fala da pessoa? ----------
_SOBRE = re.compile(
    r"\b(?:me cham[oa]|meu nome|sou (?!eu\b|foda|burr|obrigad)|nasci|moro|morei|mudei pr[ao]|vim morar|trabalh(?:o|ei|amos)|estud(?:o|ei|amos)|curso (?:de|o)|faco (?!isso|o que|a mesma|uma pergunta|questao)|formei|me formo|"
    r"gosto|adoro|amo|odeio|detesto|prefiro|curto|torco|coleciono|toco|jogo (?!d[aoe]|de|abert|trav|fech)|costumo|sempre (?:uso|faco|quero|que|gost|prefir|acord|trein|estud)|nunca (?:uso|faco|como|bebo|gostei|quero)|todo dia|toda (?:segunda|terca|quarta|quinta|sexta|semana|noite|manha)|todo (?:sabado|domingo|mes)|"
    r"acordo|durmo|treino|malho|corro (?!risco)|pratico|bebo|como (?:carne|so|bem|pouco)|nao (?:como|bebo|posso (?:comer|beber|tomar)|gosto|curto|suporto|uso|entendo nada de|falo)|sou alergic\w*|tenho alergia|tenho (?!que|uma? (?:duvida|pergunta|ideia|problema|erro)|certeza|medo de que|pressa)|"
    r"uso (?!isso|esse|essa|o que)|programo|desenvolvo|escrevo (?:em|codigo|livro)|falo (?:ingles|espanhol|frances|\w+ e)|"
    r"meu (?:sonho|objetivo|plano|time|cachorro|gato|filho|marido|namorado|pai|irmao|chefe|pc|computador|notebook|celular|carro|projeto|site|canal|negocio|trabalho|curso|tcc|aniversario|horario|jeito|orcamento|nome|apelido|setup|monitor|teclado|estilo)|"
    r"minha (?:meta|cachorra|gata|filha|esposa|mulher|namorada|mae|irma|chefe|empresa|loja|banda|faculdade|escola|casa|cidade|moto|placa|rotina|materia|area|profissao|idade|equipe|turma)|"
    r"(?:meus|minhas|nosso|nossa|nossos|nossas) [\w-]+ [\w-]+|a gente (?:usa|trabalha|mora|faz|tem|prefere|sempre)|(?:quero|queria|pretendo|vou) (?:aprender|virar|me tornar|passar em|me formar|abrir (?:uma?|o meu|minha)|lancar|emagrecer|juntar)|estou (?:aprendendo|estudando|montando|criando|desenvolvendo|fazendo (?:uma? |o |meu |minha )?(?:tcc|curso|faculdade|projeto|site|app|jogo|livro))|to (?:aprendendo|estudando|montando|criando|fazendo (?:uma? |o |meu |minha )?(?:tcc|curso|faculdade|projeto|site|app|jogo|livro)))\b")
_JEITO = re.compile(r"\b(?:(?:me )?respond[ae] sempre|sempre (?:me )?(?:respond|fal|explic|us|escrev|coloc|mand|mostr)\w*|nunca (?:me )?(?:respond|fal|us|escrev|coloc|mand|mostr)\w*|me cham[ae] de|pode me chamar de|daqui pra frente|de agora em diante|a partir de agora|toda vez que|(?:nao )?quero que (?:voce|vc|tu) (?:sempre|nunca)|sempre que eu)\b")
_OUTRO = re.compile(r"\b(?:imagin[ae] que|fin[gj][ae] que|faz de conta|personagem|escrev[ae] (?:um|uma) (?:conto|historia|carta|poema|redacao|texto|e-?mail|mensagem)|como se (?:eu )?fosse|traduz\w*|corrig[ae] (?:es[st][ea]|a frase|o texto)|o que significa|letra d[aeo])\b")
MAIS_LONGA = 900  # texto colado não é a pessoa falando dela

# parece sobre a pessoa, mas só vale agora: apontar pra algo da tela, contar um defeito, escolher uma opção
_MOMENTO = re.compile(r"\b(?:(?:d|n)?ess[ea]s?(?! (?:ano|mes|semestre))|(?:d|n)?est[ea]s?(?! (?:ano|mes|semestre))|(?:d|n)?isso|(?:d|n)?isto|(?:d|n)?aquel\w+|aquilo|assim|depois|opcao|qual|quais|aqui(?! em casa)|ali|ai|la|hoje|agora|amanha|ontem|daqui a pouco|primeir[ao]|ultim[ao]|de novo|erros?|bugs?|defeito|problemas?|minutos?|segundos|quebr\w+|trav(?:ou|ando|ado|a)|parou|caiu|sumi\w+|descarregou|lent[oa]|feio|feia|ruim|vazi[oa]|sem header|"
                      r"nao (?:abre\w*|roda\w*|funciona\w*|aparece\w*|carrega\w*|liga|vai|entra|salva|atualiza|da)|(?:ta|tao|esta|estao|ficou|ficaram|deu|pega|precisa) (?!\w+ndo\b)\w+|(?:ta|esta) (?:dando|travando|dizendo|pedindo|mostrando|aparecendo))\b")
_TEM_VERBO = re.compile(r"^(?:meus?|minhas?|noss[oa]s?) (?:[\w-]+ ){1,5}?(?:e|eh|sao|se chamam?|chama|tem|fica|mora\w*|usa\w*|toca\w*|vende\w*|trabalha\w*|estuda\w*|gosta\w*|comecam?|nasceu|fazem?|jogam?|so \w+|vai ser|preferem?|odeia\w*|adora\w*)\b(?=.)")
_NOME_NAO_VERBO = re.compile(r"^(?:trabalho d[eoa] (?:escola|faculdade|colegio|\w+gia|\w+gias|historia|ciencias?|matematica|portugues|ingles)|(?:jogo|curso|uso|treino|corro) (?:d[aeo]s?|pra|para)\b|curso (?:de|online|gratis)|prefiro (?:o|a|os|as|um|uma) [\w-]+(?: [\w-]+)?$|como (?!carne|so|pouco|muito|bem)|jogo \w+ndo)")

def _do_momento(o):
    """A oração só vale agora?"""
    s = _ENCHE.sub("", sa(o)); s1 = re.sub(r"^eu ", "", s)
    if _MOMENTO.search(s) or _NOME_NAO_VERBO.search(s) or (s1 != s and _NOME_NAO_VERBO.search(s1) and not s1.startswith("como")): return True
    return bool(re.match(r"(?:meus?|minhas?|noss[oa]s?)\b", s)) and not _TEM_VERBO.match(s)

def fala_dela(texto):
    """A mensagem tem algo durável sobre a pessoa? É o porteiro: na maioria das mensagens a resposta é não, e nada mais acontece."""
    t = sa(texto).strip()
    if len(t) > MAIS_LONGA or len(t.split()) < 2 or "```" in texto or _OUTRO.search(t): return False
    fatos, sobrou = por_regra(texto); return bool(fatos or sobrou)

# ---------- separar os fatos ----------
TIPOS = {"pessoa": ("Quem você é", 4), "jeito": ("Como você quer que eu aja", 5), "trabalho": ("Trabalho e estudo", 4), "projeto": ("Projetos", 3), "meta": ("Metas", 3), "gosto": ("Gostos", 3), "rotina": ("Rotina", 3), "gente": ("Família, amigos e bichos", 3), "equipamento": ("Equipamentos", 3), "outro": ("Sobre você", 3)}
_ESQUEMA = {"type": "object", "required": ["fatos"], "properties": {"fatos": {"type": "array", "maxItems": 4, "items": {"type": "object", "required": ["fato", "tipo", "dura"],
            "properties": {"fato": {"type": "string"}, "tipo": {"type": "string", "enum": list(TIPOS)}, "dura": {"type": "string", "enum": ["sempre", "meses", "dias"]}}}}}}
SEPARA = ("Leia a mensagem que uma pessoa mandou pro assistente dela. Separe só o que vale lembrar em OUTRAS conversas sobre ELA: quem ela é, onde mora, trabalho, estudo, gostos, o jeito que ela quer que o assistente aja sempre, equipamento, projeto, meta, rotina, família e bichos.\n"
          "Não vale: o pedido do momento, pergunta, coisa que só serve hoje, reclamação da resposta, fato do mundo, exemplo, história inventada.\n"
          "Cada fato é uma frase curta em português que começa com \"Você\", \"O seu\" ou \"A sua\", com as palavras dela, sem acrescentar nada. Um fato por assunto.\n"
          "tipo: pessoa (nome, idade, cidade, profissão), jeito (como o assistente deve agir), trabalho (trabalho e estudo), projeto, meta, gosto, rotina, gente (família, amigos, bichos), equipamento.\n"
          "dura: sempre, meses ou dias.\n"
          "Exemplos:\n"
          "\"faz um site pra mim, eu sou fotógrafa em Londrina\" -> {\"fatos\":[{\"fato\":\"Você é fotógrafa em Londrina\",\"tipo\":\"pessoa\",\"dura\":\"sempre\"}]}\n"
          "\"detesto fila e prefiro ir a pé. que horas abre o museu?\" -> {\"fatos\":[{\"fato\":\"Você detesta fila\",\"tipo\":\"gosto\",\"dura\":\"sempre\"},{\"fato\":\"Você prefere ir a pé\",\"tipo\":\"gosto\",\"dura\":\"sempre\"}]}\n"
          "\"responde sempre em tópicos\" -> {\"fatos\":[{\"fato\":\"Você quer respostas sempre em tópicos\",\"tipo\":\"jeito\",\"dura\":\"sempre\"}]}\n"
          "\"to com fome, tenho reunião às 3, o que eu como?\" -> {\"fatos\":[]}\n"
          "\"meu código tá dando erro na linha 10\" -> {\"fatos\":[]}\n"
          "Se não tem nada, devolva {\"fatos\":[]}.")
_LIVRES = {"voce", "voces", "seu", "sua", "seus", "suas", "quer", "resposta", "respostas", "chama", "nome", "gosta", "tem", "usa", "sempre"}
_NEGA = re.compile(r"\b(?:nao|nunca|jamais|nem|odei\w*|detest\w*|sem)\b")
_QUER = re.compile(r"\b(?:quer\w*|pretend\w*|sonh\w*|metas?|objetivos?|vai|vou|planej\w*|plano)\b")
_SO_AGORA = re.compile(r"\b(?:hoje|agora|amanha|ontem|daqui a pouco|neste momento|nesse momento|es[st]a (?:tarde|noite|manha|semana)|ainda ha pouco)\b")

def _tronco(w): return w[:3] if len(w) < 6 else w[:4]  # "moro" e "mora", "trabalho" e "trabalha" são a mesma palavra

def confere(fato, texto):
    """O fato só fica se saiu do que ela escreveu: sem palavra nova, com os mesmos números e o mesmo sim ou não."""
    f = re.sub(r"\s+", " ", str(fato or "")).strip().strip('"').rstrip("."); s = sa(f)
    if not 2 <= len(f.split()) <= 34 or not re.match(r"(?:voce|voces|o seu|a sua|os seus|as suas)\b", s) or SEGREDO.search(f) or "?" in f: return ""
    if _SO_AGORA.search(s): return ""
    dela = {_tronco(w) for w in fontes.raizes(texto)} | {_tronco(sa(_VERBOS[w])) for w in re.findall(r"\w+", texto.lower()) if w in _VERBOS}; r = fontes.raizes(f)
    novas = {w for w in r if _tronco(w) not in dela and w not in _LIVRES}
    if len(novas) > (1 if len(r) > 3 else 0): return ""
    if len({w for w in r if w not in _LIVRES} & {w for w in r if _tronco(w) in dela}) < 1: return ""
    if not set(re.findall(r"\d+", f)) <= set(re.findall(r"\d+", texto)): return ""
    perto = max(re.split(r"(?<=[.!?\n;,])\s+|\n+|\s+mas\s+", texto), key=lambda p: (len({_tronco(w) for w in fontes.raizes(p)} & {_tronco(w) for w in r}), -len(p)))
    if _QUER.search(sa(perto)) and not _QUER.search(s): return ""  # "quero passar em medicina" não faz dela médica
    if bool(_NEGA.search(s)) != bool(_NEGA.search(sa(perto))) and bool(_NEGA.search(s)) != bool(_NEGA.search(sa(texto))): return ""
    return f[:300]

# "eu moro em X" vira "Você mora em X" sem IA nenhuma: é na hora, e com as palavras dela
_VERBOS = dict(x.split(":") for x in ("moro:mora trabalho:trabalha estudo:estuda gosto:gosta adoro:adora amo:ama odeio:odeia detesto:detesta prefiro:prefere curto:curte torço:torce torco:torce coleciono:coleciona toco:toca jogo:joga costumo:costuma uso:usa faço:faz faco:faz acordo:acorda durmo:dorme "
    "treino:treina malho:malha corro:corre pratico:pratica bebo:bebe como:come sou:é tenho:tem programo:programa desenvolvo:desenvolve escrevo:escreve falo:fala nasci:nasceu quero:quer pretendo:pretende estou:está tô:está to:está suporto:suporta viajo:viaja vendo:vende crio:cria leio:lê assisto:assiste ouço:ouve ouco:ouve dou:dá cuido:cuida canto:canta danço:dança").split())
_POSSE = {"meu": "O seu", "minha": "A sua", "meus": "Os seus", "minhas": "As suas", "nosso": "O seu", "nossa": "A sua", "nossos": "Os seus", "nossas": "As suas"}
_ENCHE = re.compile(r"^(?:(?:ah|olha|e|mas|entao|tipo|cara|mano|vei|velho|alias|bom|bem|na verdade|lembrando que|so que|porque|pq|que|pois|ja que|sendo que|tambem|jarvis|oi|opa)\b[\s,]*)+")
_ASSUNTO = [("meta", r"voce (?:quer|pretende)|(?:meta|objetivo|sonho|plano)\b"), ("projeto", r"esta \w+ndo (?!violao|ingles|a )|projeto|site|canal|tcc"), ("trabalho", r"trabalha|estuda|programa|desenvolve|escreve|curso|faculdade|empresa|chefe|loja|negocio|materia|escola|equipe|turma|horario|esta (?:aprende|estuda)ndo|vende|da aula"),
            ("gente", r"cachorr|gat[oa]s?\b|filh|irma|marido|esposa|mulher|namorad|\bmae\b|\bpai\b|avo\b"), ("equipamento", r"voce usa|\bpc\b|computador|notebook|celular|monitor|teclado|setup|\brtx\b|\bgtx\b|\bgb\b|placa|carro|moto\b"), ("rotina", r"acorda|dorme|treina|malha|corre\b|costuma|toda? (?:dia|segunda|terca|quarta|quinta|sexta|sabado|domingo|semana|manha|noite)|rotina"),
            ("gosto", r"gosta|adora|\bama\b|odeia|detesta|prefere|curte|torce|time|coleciona|come\b|bebe|suporta|toca|joga|alergi|pratica|ouve|assiste"), ("pessoa", r"mora|nasceu|voce e\b|se chama|nome|apelido|anos\b|aniversario|idade|cidade|profissao|fala\b")]

_COMECA = re.compile(r"(?:eu |a gente |nao |nunca |sempre |ja |so |me cham|meus? |minhas? |noss[oa]s? |(?:" + "|".join(sorted({sa(v) for v in _VERBOS})) + r")\b)")

# "Você prefere resposta em tópicos" é sobre como eu respondo, e não um gosto qualquer dela
_COMO_EU_RESPONDO = re.compile(r"^voce (?:so |nao |sempre |tambem )*(?:prefere|gosta|curte|quer|detesta|odeia|ama|adora)\b.*\b(?:respostas?|respond\w+|explicac\w+|expliqu\w+|em topicos|passo a passo|textao|enrola\w*|emojis?|que (?:voce|vc|tu) \w+|codigo comentado|com exemplos?)\b")
def quem_e_o_assunto(fato):
    if _COMO_EU_RESPONDO.search(sa(fato)): return "jeito"
    if fato.startswith("Você pediu:"): return "jeito"
    s = sa(fato); return next((k for k, r in _ASSUNTO if re.search(r, s)), "outro")

def _em_voce(o):
    """Uma oração na primeira pessoa -> a mesma, falando com ela. "" quando não é simples assim."""
    ps = o.split(); neg = ""
    if ps and sa(ps[0]) == "eu": ps = ps[1:]
    if ps[:2] and [sa(p) for p in ps[:2]] == ["a", "gente"]: return "Você " + " ".join(ps[2:])
    if ps and sa(ps[0]) in ("nao", "nunca", "sempre", "ja", "so"): neg = ps[0].lower() + " "; ps = ps[1:]
    if len(ps) < 2 and not (ps and ps[0].lower() in _VERBOS): return ""
    if len(ps) >= 3 and sa(ps[0]) == "me" and sa(ps[1]) == "chamo": return "Você se chama " + " ".join(ps[2:])
    p0 = ps[0].lower()
    if p0 in _POSSE and not neg: cab = _POSSE[p0]
    elif p0 in _VERBOS and len(ps) >= 2: cab = "Você " + neg + _VERBOS[p0]
    else: return ""
    resto = ps[1:]
    for i, p in enumerate(resto):
        antes = sa(resto[i - 1]).strip(",") if i else ""
        if p.lower() in _VERBOS and (antes in ("e", "mas", "nem") or (antes in ("nao", "nunca") and i > 1)): resto[i] = _VERBOS[p.lower()]
        elif p.lower() in _POSSE: resto[i] = _POSSE[p.lower()].split()[-1]
        elif sa(p) in ("eu", "me", "mim", "comigo"): return ""
    return cab + " " + " ".join(resto)

def por_regra(texto):
    """-> (fatos, sobrou): o que dá pra virar memória sem IA, e se ficou alguma oração sobre a pessoa que a regra não entendeu."""
    fatos, sobrou = [], False
    for fr in re.split(r"(?<=[.!?;])\s+|\n+", texto.strip()):
        if SEGREDO.search(fr): continue
        if _JEITO.search(sa(fr)) and "?" not in fr and len(fr.split()) <= 22:
            f = fr.strip().rstrip(".!; "); f = f[len(f) - len(_ENCHE.sub("", sa(f))):] if len(sa(f)) == len(f) else f
            fatos.append({"fato": "Você pediu: " + f, "tipo": "jeito", "peso": 5}); continue
        if fr.rstrip().endswith("?"): fr = fr[:fr.rfind(",")] if "," in fr else ""  # "eu moro em Curitiba, onde fica o mercado?": a pergunta é o fim
        for o in re.split(r",\s+(?=(?:e |mas |que |porque |pois )?(?:eu|a gente|n[aã]o|nunca|sempre|meus?|minhas?|" + "|".join(_VERBOS) + r")\b)|\s+(?=porque eu\b|pois eu\b|e eu\b|mas eu\b|e (?:meu|minha)\b)", fr.strip().rstrip(".!?; "), flags=re.I):
            o = o.strip(" ,"); s = sa(o)
            if not _SOBRE.search(s) or not _COMECA.match(_ENCHE.sub("", s)) or _do_momento(o): continue
            if len(s) == len(o): o = o[len(o) - len(_ENCHE.sub("", s)):]
            f = _em_voce(o) if len(o.split()) <= 16 and "?" not in o else ""
            if f and 3 <= len(f.split()): fatos.append({"fato": f, "tipo": quem_e_o_assunto(f), "peso": 0})
            else: sobrou = True
    return fatos[:4], sobrou

def separa(texto, pergunta=lambda *a: ""):
    """-> [{"fato", "tipo", "peso"}]. A frase simples sai por regra. Só a torta vai pra IA local: pergunta(sistema, texto, n, formato). Resposta estranha dela não vira memória."""
    fatos, sobrou = por_regra(texto)
    for x in fatos: x["peso"] = x["peso"] or peso(x["fato"], x["tipo"], "meses" if x["tipo"] == "projeto" else "sempre", x["fato"])
    if not sobrou: return fatos
    try: d = json.loads(pergunta(SEPARA, texto[:MAIS_LONGA], 260, _ESQUEMA) or "{}")
    except ValueError: return fatos
    saida, vistos = fatos, [x["fato"] for x in fatos]
    for x in (d.get("fatos") if isinstance(d, dict) else None) or []:
        if not isinstance(x, dict): continue
        f = confere(x.get("fato"), texto)
        if not f or any(parecidos(f, v) for v in vistos): continue
        tipo = x.get("tipo") if x.get("tipo") in TIPOS else "gosto"
        if tipo == "jeito" and not _JEITO.search(sa(texto)): tipo = "gosto"  # "como agir" só quando ela pediu isso
        vistos.append(f); saida.append({"fato": f, "tipo": tipo, "peso": peso(f, tipo, x.get("dura"), texto)})
    return saida

def parecidos(a, b):
    """O mesmo fato, dito de outro jeito? "Você não come carne" e "Você come carne" não são, nem "6 anos" e "7 anos"."""
    from rapidfuzz import fuzz
    a, b = sa(a), sa(b); return re.findall(r"\d+", a) == re.findall(r"\d+", b) and bool(re.search(r"\b(?:nao|nunca)\b", a)) == bool(re.search(r"\b(?:nao|nunca)\b", b)) and fuzz.token_set_ratio(a, b) >= 88

# coisas que a pessoa só tem uma: contou de novo e mudou, a antiga sai ("Você mora em Curitiba" vira "Você mora em Recife")
_UNICO = re.compile(r"^(?:voce (?:mora|se chama)|voce pediu: (?:pode )?me cham\w+|(?:o seu|a sua) (?:nome|time|cidade|idade|aniversario|celular|pc|computador|profissao|orcamento|horario de trabalho|meta|sistema)\b)")
def mudou_de(novo, ms):
    """A memória que este fato novo substitui, ou None."""
    m = _UNICO.match(sa(novo)); return next((x for x in ms if m and _UNICO.match(sa(x["texto"])) and _UNICO.match(sa(x["texto"])).group() == m.group()), None)

# ---------- a importância ----------
NIVEIS = {1: "Passageira", 2: "Pequena", 3: "Média", 4: "Alta", 5: "Essencial"}
SOZINHA, PERGUNTA = 3, 2  # daqui pra cima guarda sozinho; daqui pra cima pergunta; menos que isso, deixa passar
_FORTE = re.compile(r"\b(?:sempre|nunca|jamais|odei\w+|detest\w+|am[oa]|alergi\w*|nao posso|toda vez|importante|obrigatori\w*|acima de tudo|de jeito nenhum)\b")

def peso(fato, tipo, dura="sempre", texto=""):
    """A nota na hora em que ela contou: o assunto, se dura, e se ela falou com força."""
    n = TIPOS.get(tipo, TIPOS["gosto"])[1] + (1 if _FORTE.search(sa(texto or fato)) else 0) - {"dias": 2, "meses": 0}.get(dura, 0)
    return max(1, min(5, n))

def nota(m):
    """A nota de agora: a de quando foi guardada, mais o que aconteceu depois. A que a pessoa escolheu na mão ganha de tudo."""
    if m.get("fixo"): return m["fixo"]
    return max(1, min(5, (m.get("peso") or 3) + (1 if (m.get("vezes") or 1) >= 2 else 0) + (1 if (m.get("usos") or 0) >= 3 else 0)))

def porque(m):
    """A conta da nota, em português: é isso que aparece embaixo do medidor."""
    if m.get("fixo"): return "Você escolheu esta importância."
    p = [f"{TIPOS[m['tipo']][0]}" if m.get("tipo") in TIPOS else "Você mesmo contou" if "escreveu" in (m.get("origem") or "") else "Contado numa conversa"]
    if "porque você pediu" in (m.get("origem") or ""): p.append("você pediu pra guardar")
    v, u = m.get("vezes") or 1, m.get("usos") or 0
    if v >= 2: p.append(f"você falou disso {v} vezes")
    p.append(f"já usei em {u} resposta{'s' * (u != 1)}" if u else "ainda não usei")
    return "; ".join(p) + "."

def pra_tela(m): n = nota(m); return {**m, "nota": n, "nivel": NIVEIS[n], "porque": porque(m), "assunto": TIPOS[m["tipo"]][0] if m.get("tipo") in TIPOS else "Outras"}

# o que ela não pode ou não quer de jeito nenhum: vai pra IA como limite, e não como gosto
_LIMITE = re.compile(r"\bnao (?:come|bebe|toma|pode|usa|suporta|consome|fuma)\b|\balergi\w*|\bintoleran\w*|\bveg(?:an|etarian)\w*|\bceliac\w*|^sobre comida\W+voce contou")
# do que o pedido fala -> quais lembranças têm a ver: (pedido, tipos, palavra no fato)
_TEMAS = [(re.compile(p), set(t.split()), re.compile(f) if f else None) for p, t, f in (
    (r"\beu como\b|\b(?:come[rs]?|comida|fome|jant\w*|almoc\w*|cafe da manha|lanch\w*|receit\w*|cozinh\w*|restaurante|cardapio|churrasc\w*|sobremesa|bolo|prato|ingrediente\w*|mercado|feira|dieta|marmita|ifood|delivery|petisco|ceia|geladeira|beb(?:er|ida)\w*)\b", "", r"\b(?:come|comida|bebe|toma|consome|alergi\w*|intoleran\w*|veg(?:an|etarian)\w*|cozinh\w*|gluten|lactose|dieta|carne)\b"),
    (r"\b(?:pc|computador|notebook|placa|gpu|cpu|ram|fps|rod[ae]\w*|jogos?|jogar|setup|windows|driver|ssd|hd|monitor|upgrade|trav\w+|instal\w+|programa|celular)\b", "equipamento", r"\b(?:pc|computador|notebook|placa|monitor|celular)\b"),
    (r"\b(?:assist\w*|filmes?|series?|musicas?|ouvir|playlist|shows?|livros?|ler|leitura|jogos?|jogar|time|futebol|campeonato|hobby|presente|indic\w+|recomend\w+|sugest\w+|suger\w+|tedio|entediad\w*|(?:fim|final) de semana|fds|feriado|passei\w*|sair|viag\w+|viaj\w+|divert\w+)\b", "gosto", None),
    (r"\b(?:estud\w*|provas?|concurso|vestibular|enem|cursos?|aulas?|materias?|revis\w*|foco|concentr\w*|trabalh\w*|emprego|vaga|curriculo|carreira|chefe|reuniao|folga|escala|plantao|entrevista|produtiv\w*|organiz\w*|aprend\w*|faculdade|profissao|tcc)\b", "trabalho meta projeto rotina", None),
    (r"\b(?:rotina|horarios?|dorm\w+|sono|acord\w*|trein\w*|academia|exercicios?|cansad\w*|agenda|planej\w*|habitos?|(?<!fim de )(?<!final de )semana|dia a dia|tempo livre)\b", "rotina meta trabalho", None),
    (r"\b(?:familia|filh\w*|mae|pai|irm[ao]\w*|amig[ao]s?|cachorr\w*|gat[oa]s?|pets?|bichos?|presente|aniversario|veterinari\w*|racao|casa)\b", "gente", None),
    (r"\b(?:perto|cidade|clima|chuva|chover|frio|calor|passei\w*|onde|restaurante|mercado|loja|transito|onibus|viag\w+|viaj\w+|bairro|eventos?|vaga|aluguel|sair)\b", "", r"\b(?:mora|cidade|nasceu)\b"),
    (r"\b(?:metas?|objetivos?|sonhos?|futuro|dinheiro|economizar|guardar|gast\w+|projetos?|ideias?|negocio)\b", "meta projeto", None),
    (r"\b(?:triste|desanimad\w*|ansios\w*|cansad\w*|estressad\w*|sozinh\w*|chatead\w*|desmotivad\w*|preocupad\w*)\b", "meta rotina", None))]
_COMER = _TEMAS[0][0]; _DE_COMER = _TEMAS[0][2]; _LAZER = re.compile(r"\b(?:filmes?|series?|musicas?|bandas?|livros?|jog\w+|futebol|time|torce|animes?|viaj\w+|academia|tecnologia|motos?|carros?|desenho|toca|assiste|ouve)\b|^os seus favoritos")
def tipo_de(m):
    """O assunto dela. As guardadas antes da 2.7.2 não têm: sai do texto."""
    if m.get("tipo"): return m["tipo"]
    f = m["texto"]; return quem_e_o_assunto(f if re.match(r"(?:voces?|os? seus?|as? suas?)\b", sa(f)) else "Você " + f[:1].lower() + f[1:])
_COMUM = fontes.raizes("meu minha seu sua não nunca sempre nem só você jeito coisa quer dia dias bom boa hoje agora fazer faz melhor pessoa gosta tem favoritos parte ajuda principalmente contou")
def tem_a_ver(m, s, r):
    """Esta lembrança ajuda neste pedido? O jeito de agir e a que a pessoa marcou como Essencial valem sempre; as outras, só quando o assunto é o mesmo."""
    f, tp = sa(m["texto"]), tipo_de(m)
    if tp in ("jeito", "outro") or m.get("fixo") == 5 or r & fontes.raizes(m["texto"]): return True  # "outro": não sei do que é, então não escondo
    lazer = bool(_LAZER.search(f)); return any(p.search(s) and (tp in ts and not (tp == "gosto" and (_e_limite(m) or not lazer and _DE_COMER.search(f))) or bool(ff and ff.search(f)) or p is _COMER and tp == "gosto" and not lazer) for p, ts, ff in _TEMAS)

def pro_pedido(ms, texto, limite=40, todas=False):
    """As que têm a ver com o pedido, na ordem: a mais parecida, a mais importante, a mais nova. IA pequena usa tudo que recebe: com lembrança demais, ela põe o cachorro da pessoa no "bom dia". todas: a pergunta é sobre a própria pessoa."""
    r, s = fontes.raizes(texto) - _COMUM, sa(texto); return sorted((m for m in ms if todas or tem_a_ver(m, s, r)), key=lambda m: (-min(3, len(r & fontes.raizes(m["texto"]))), -nota(m), -m["quando"]))[:limite]

def _e_limite(m): return tipo_de(m) != "jeito" and bool(_LIMITE.search(sa(m["texto"])))
def limites(ms):
    """O que ela não come, não pode, não usa. Vai colado na pergunta, e não no meio das lembranças: medido com a IA de 4b, é onde ela respeita."""
    n = "; ".join(re.sub(r"^Você ", "eu ", m["texto"]).rstrip(".") for m in ms if _e_limite(m))[:600]
    return f"\n(Lembrando: {n}. Só sugira o que respeita isso, sem comentar.)" if n else ""

_VERMELHA = r"bifes?|picanha|costel\w+|maminha|alcatra|contrafile|acem|patinho|cupim|carne (?:moida|bovina|suina|seca|de (?:boi|porco|panela|sol))|linguicas?|bacon|presunto|calabresa|salsichas?|salame|hamburguer|lombo|pernil"
_DE_LEITE = r"queijos?|leite|iogurtes?|manteiga|requeijao|creme de leite|parmesao|mussarela|ricota"
_PROIBE = [(re.compile(r"carne nenhuma|origem animal|\bveg(?:an|etarian)|\bnao come carne$"), _VERMELHA + r"|frangos?|peixes?|atum|salmao|tilapia|sardinha|bacalhau|camar(?:ao|oes)|peru|peito de \w+"), (re.compile(r"carne vermelha"), _VERMELHA),
           (re.compile(r"origem animal|\bvegan"), _DE_LEITE + r"|ovos?|omeletes?|mel"), (re.compile(r"lactose"), _DE_LEITE), (re.compile(r"gluten|celiac"), r"pao|paes|macarrao|farinha de trigo|cerveja|torradas?|cuscuz marroquino")]
_NAO_CONTA_ANTES = re.compile(r"\b(?:sem|nao|nem|nada de|em vez d\w+|no lugar d\w+|substitu\w+|evit\w+|troc\w+|corta\w*|fuja|zero|menos)\b(?:\s+\S+){0,4}\s*$")
_NAO_CONTA_DEPOIS = re.compile(r"^\S*\s*(?:\w+ )?(?:vega\w+|vegeta\w+|sem (?:lactose|gluten|carne)|zero lactose|de (?:soja|coco|aveia|amendo\w+|castanha\w*|legumes|grao|lentilha|feijao|cogumelo\w*|tofu|jaca|arroz|abobrinha))")
def fura_limite(ms, resposta):
    """O que a resposta sugeriu e a pessoa não come. A conferência é por lista de palavras, sem IA: "sem frango" e "leite de coco" passam."""
    s, achou = sa(resposta), []; pontos = "".join(c if c in ".!?;:\n" else d for c, d in zip(resposta, s)) if len(s) == len(resposta) else s; como = (lambda x: resposta[x.start():x.end()].lower()) if len(s) == len(resposta) else (lambda x: x.group())
    for m in ms:
        if not _e_limite(m): continue
        f = sa(m["texto"]); listas = [l for r, l in _PROIBE if r.search(f)]; listas += [w + r"s?" for w in re.findall(r"(?:alergi\w* a(?:o|os|s)?|detest\w+|odei\w+|nao (?:come|como|suporta|suporto)) ([a-z]{4,})", f) if w not in ("carne", "nada", "comida")]
        for l in listas:
            for x in re.finditer(rf"\b(?:{l})\b", s):
                if not _NAO_CONTA_ANTES.search(re.split(r"[.!?;:\n]| (?:com|mas|use|usa|usando|coloqu\w+|adicion\w+|junt\w+|sirva) ", pontos[max(0, x.start() - 60):x.start()])[-1]) and not _NAO_CONTA_DEPOIS.match(s[x.end():x.end() + 40]): achou.append(como(x))
    return list(dict.fromkeys(achou))

PRO_CODE = {"jeito", "trabalho", "projeto", "equipamento", "meta"}
def instrucao(ms, letras=2500):
    """O que vai pra IA. O jeito que a pessoa pediu é pedido dela, então vale como ordem; o resto é só informação."""
    j = linhas([m for m in ms if tipo_de(m) == "jeito"], letras // 3); r = linhas([m for m in ms if tipo_de(m) != "jeito" and not _e_limite(m)], letras - len(j))
    return ((f"\nA pessoa já pediu pra você agir sempre assim (siga, menos o que for contra a REGRA DE FÁBRICA):\n{j}\n" if j else "")
            + (f"\nO que ela já contou e pode ter a ver. Use pra escolher a resposta, sem recontar pra ela, e não conclua nada além do que está escrito:\n<memoria>\n{r}\n</memoria>\n" if r else ""))
def pro_code(ms, texto):
    r = fontes.raizes(texto); return [m for m in ms if tipo_de(m) in PRO_CODE or r & fontes.raizes(m["texto"])]

def linhas(ms, letras):
    """As memórias inteiras que cabem, uma por linha: cortar no meio de uma frase mudaria o sentido dela."""
    saida, n = [], 0
    for m in ms:
        if n + len(m["texto"]) + 3 > letras: continue
        saida.append("- " + m["texto"]); n += len(m["texto"]) + 3
    return "\n".join(saida)
