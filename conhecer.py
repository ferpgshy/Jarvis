"""As perguntas pra IA te conhecer: a base da memória. Cada resposta vira memória na hora, por regra e com as palavras da pessoa, sem IA no meio: nada é inventado.
Dá pra pular qualquer uma, parar no meio e responder de novo depois: a resposta nova toma o lugar da antiga."""
import json, re, time
import memoria
from cerebro import sem_acento as sa

LETRAS = 200  # por resposta escrita
ORIGEM = "Das perguntas pra te conhecer"
_o = lambda rotulo, sub="", vira="": {"rotulo": rotulo, "sub": sub, "vira": vira}

# tipo: texto (só escrever), uma (uma opção) ou varias. "vira" é o molde da memória; "tira" é o começo que a pessoa escreve por educação e não faz parte da resposta
PERGUNTAS = [
    {"id": "nome", "bloco": "Você", "p": "Como eu te chamo?", "pra": "Uso de vez em quando, aqui e por voz.", "tipo": "texto", "ex": "Seu nome ou apelido", "assunto": "pessoa", "vira": "Você se chama {}", "tira": r"(?:oi|ola)?[, ]*(?:eu )?(?:me chamo|(?:o )?meu nome e|sou (?:o |a )?|(?:pode )?me cham(?:a|e|ar) (?:de )?)\s*"},
    {"id": "cidade", "bloco": "Você", "p": "Em que cidade você mora?", "pra": "Pra falar de clima, preço, lugar e horário daí.", "tipo": "texto", "ex": "Cidade e estado", "assunto": "pessoa", "vira": "Você mora em {}", "tira": r"(?:eu )?(?:(?:moro|vivo|fico|resido) (?:aqui )?em|sou de|aqui em|em)\s+"},
    {"id": "ocupa", "bloco": "Você", "p": "O que você faz: trabalho, estudo ou os dois?", "pra": "Pra dar exemplo do seu mundo, e não um qualquer.", "tipo": "texto", "ex": "Ex.: enfermagem no turno da noite, e um curso de inglês", "assunto": "trabalho", "vira": "O seu trabalho ou estudo: {}"},
    {"id": "pc", "bloco": "Você", "p": "Posso guardar como é o seu PC?", "pra": "Pra responder se roda tal jogo ou programa sem te perguntar de novo.", "tipo": "uma", "ex": "Ex.: monitor de 27 polegadas, notebook do trabalho", "mais": "Quer juntar mais alguma coisa?", "assunto": "equipamento", "outra": "Os seus equipamentos: {}"},
    {"id": "nivel", "bloco": "Como eu respondo", "p": "Quanto você manja de computador?", "pra": "Muda o tanto que eu explico.", "tipo": "uma", "assunto": "jeito", "opcoes": [
        _o("Só o básico", "Explico cada passo, sem termo técnico", "Você sabe o básico de computador: explique cada passo, sem termo técnico"), _o("Me viro bem", "Explico o que é novo e pulo o óbvio", "Você se vira bem no computador: explique o que é novo e pule o óbvio"),
        _o("Manjo bastante", "Posso falar em termo técnico", "Você manja bastante de computador: pode usar termo técnico"), _o("Trabalho com isso", "Falo de igual pra igual", "Você trabalha com tecnologia: pode usar termo técnico e ir direto no detalhe")]},
    {"id": "tamanho", "bloco": "Como eu respondo", "p": "Como você gosta das respostas aqui no chat?", "pra": "Por voz eu continuo falando pouco.", "tipo": "uma", "assunto": "jeito", "opcoes": [
        _o("Completas", "A resposta e o porquê de cada coisa", "Você gosta de resposta completa, com o porquê de cada coisa"), _o("Direto ao ponto", "Poucas frases. Quer mais, você pede", "Você quer respostas curtas"),
        _o("Em tópicos", "Uma lista, fácil de bater o olho", "Você gosta de resposta em tópicos"), _o("Depende do assunto", "Eu decido em cada pergunta")]},
    {"id": "tom", "bloco": "Como eu respondo", "p": "E o meu jeito de falar com você?", "pra": "Vale aqui no chat e no Code.", "tipo": "uma", "assunto": "jeito", "opcoes": [
        _o("Como um amigo", "Informal, com gíria", "Você quer conversa informal, de amigo, com gíria"), _o("Simples e educado", "Sem gíria", "Você quer um tom simples e educado, sem gíria"),
        _o("Profissional", "Como num e-mail de trabalho", "Você quer um tom profissional"), _o("Com humor", "Uma graça aqui e ali", "Você quer bom humor nas respostas")]},
    {"id": "regras", "bloco": "Como eu respondo", "p": "O que eu devo fazer sempre?", "pra": "Marca quantas quiser. Eu sigo todas, em toda conversa.", "tipo": "varias", "ex": "Ex.: sempre em português simples", "mais": "Outra regra, com as suas palavras", "assunto": "jeito", "outra": "Você pediu: {}", "opcoes": [
        _o("Discordar quando eu estiver errado", "", "Você pediu: discorde de mim quando eu estiver errado"), _o("Perguntar quando faltar informação", "", "Você pediu: pergunte antes quando faltar informação"), _o("Dizer qual opção você escolheria", "", "Você pediu: quando tiver mais de uma opção, diga qual você escolheria"),
        _o("Dar um exemplo prático", "", "Você pediu: dê um exemplo prático"), _o("Explicar sigla e palavra em inglês", "", "Você pediu: explique as siglas e as palavras em inglês"), _o("Mostrar os dois lados", "Quando o assunto divide opinião", "Você pediu: mostre os dois lados quando o assunto dividir opinião")]},
    {"id": "uso", "bloco": "No que eu ajudo", "p": "Pra que você mais vai me usar?", "pra": "Marca quantas quiser.", "tipo": "varias", "ex": "Ex.: preparar aula de história", "mais": "Outra coisa", "assunto": "trabalho", "junta": "Você quer ajuda principalmente com {}", "opcoes": [
        _o(x) for x in ("Estudo", "Trabalho", "Programação", "Textos e e-mails", "Pesquisa e notícias", "Preços e compras", "Jogos", "Receitas e casa", "Viagem", "Organizar o dinheiro", "Ideias e criação", "Treino")]},
    {"id": "projeto", "bloco": "No que eu ajudo", "p": "Está tocando algum projeto agora?", "pra": "Pra eu já saber do que se trata quando você falar dele.", "tipo": "texto", "ex": "Ex.: um site pra vender bolo, um TCC sobre abelhas", "assunto": "projeto", "vira": "O seu projeto de agora: {}", "tira": r"(?:sim)[, ]+"},
    {"id": "meta", "bloco": "No que eu ajudo", "p": "O que você quer conseguir nos próximos meses?", "pra": "Pra puxar as respostas pro que importa pra você.", "tipo": "texto", "ex": "Ex.: passar numa prova, trocar de emprego, aprender violão", "assunto": "meta", "vira": "A sua meta: {}"},
    {"id": "gostos", "bloco": "Seu dia a dia", "p": "Do que você gosta?", "pra": "Pra acertar em indicação e no papo.", "tipo": "varias", "ex": "Ex.: o seu time, uma banda, um jogo, uma série", "mais": "Os favoritos, pelo nome", "assunto": "gosto", "junta": "Você gosta de {}", "outra": "Os seus favoritos: {}", "opcoes": [
        _o(x) for x in ("Jogos", "Filmes e séries", "Música", "Futebol", "Tecnologia", "Carros e motos", "Livros", "Cozinhar", "Academia", "Viajar", "Anime", "Arte e desenho")]},
    {"id": "rotina", "bloco": "Seu dia a dia", "p": "Como é a sua rotina?", "pra": "Pra sugerir horário e plano que cabem no seu dia.", "tipo": "texto", "ex": "Ex.: trabalho das 8h às 17h, treino à noite, durmo tarde", "assunto": "rotina", "vira": "A sua rotina: {}"},
    {"id": "gente", "bloco": "Seu dia a dia", "p": "Quem faz parte do seu dia?", "pra": "Família, amigos, bichos. Pra eu saber de quem você está falando.", "tipo": "texto", "ex": "Ex.: a Bia, minha irmã, e o Thor, o cachorro", "assunto": "gente", "vira": "As pessoas e os bichos da sua vida: {}"},
    {"id": "comida", "bloco": "Seu dia a dia", "p": "Tem comida que você não come?", "pra": "Pra receita e restaurante. Só responde se quiser.", "tipo": "varias", "ex": "Ex.: alergia a camarão, detesto coentro", "mais": "Alergia ou outra coisa", "assunto": "gosto", "outra": "Sobre comida, você contou: {}", "opcoes": [
        _o("Como de tudo", "", "Você come de tudo"), _o("Carne vermelha não", "", "Você não come carne vermelha"), _o("Nenhuma carne", "Nem frango, nem peixe", "Você não come carne nenhuma: nem de boi, nem de porco, nem frango, nem peixe"), _o("Nada de origem animal", "", "Você não come nada de origem animal"), _o("Sem lactose", "", "Você não come nada com lactose"), _o("Sem glúten", "", "Você não come nada com glúten")]},
]
_POR_ID = {q["id"]: q for q in PERGUNTAS}

class Erro(Exception): pass

_PC = []
def meu_pc():
    """A placa, o processador e a RAM, lidos do Windows. "" se não der pra ler: aí a pergunta não oferece nada pronto."""
    if _PC: return _PC[0]
    partes = []
    try:
        import winreg, psutil
        L, melhor = winreg.HKEY_LOCAL_MACHINE, (0, "")
        with winreg.OpenKey(L, r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}") as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                try:
                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as d:
                        n = str(winreg.QueryValueEx(d, "DriverDesc")[0])
                        try: gb = int(winreg.QueryValueEx(d, "HardwareInformation.qwMemorySize")[0]) / 2 ** 30
                        except (OSError, TypeError, ValueError): gb = 0
                        if gb > melhor[0] or not melhor[1]: melhor = (gb, n)
                except OSError: continue
        if melhor[1]: partes.append("placa " + melhor[1] + (f" de {round(melhor[0])} GB" if melhor[0] >= 1 else ""))
        with winreg.OpenKey(L, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k: partes.append("processador " + re.sub(r"\s+", " ", re.sub(r"\((?:R|TM)\)|\bCPU\b|@.*|\b\d+-Core Processor\b|\bwith .*", " ", str(winreg.QueryValueEx(k, "ProcessorNameString")[0]))).strip())
        gb = psutil.virtual_memory().total / 2 ** 30; partes.append(f"{min((x for x in (2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64, 96, 128, 192, 256) if x >= gb - .1), default=round(gb))} GB de RAM")
    except Exception: pass
    _PC.append(", ".join(partes[:-1]) + " e " + partes[-1] if len(partes) > 1 else ""); return _PC[0]

def _opcoes(q):
    if q["id"] != "pc": return q.get("opcoes", [])
    m = meu_pc(); return [_o("Pode guardar", m[:1].upper() + m[1:], "O seu PC tem " + m), _o("Não precisa")] if m else []

def _limpo(q, texto):
    t = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\u200b-\u200f\u202a-\u202e\u2066-\u2069<>]", " ", str(texto or ""))).strip()[:LETRAS].strip(" .,;")
    if t and q.get("tira"):
        m = re.match(q["tira"], sa(t))
        if m and len(sa(t)) == len(t): t = t[m.end():].strip(" .,;") or t
    if memoria.SEGREDO.search(t): raise Erro("Isso parece senha, documento ou cartão. Não guardo esse tipo de coisa.")
    return t

_E = lambda xs: ", ".join(xs[:-1]) + (" e " if len(xs) > 1 else "") + xs[-1]
def fatos(q, valor):
    """[memória] que a resposta vira. As opções têm a frase pronta; o que ela escreveu entra do jeito que ela escreveu."""
    ops = _opcoes(q); marcadas = [ops[i] for i in dict.fromkeys(valor["marcadas"]) if 0 <= i < len(ops)]; t = _limpo(q, valor["texto"])
    if q["tipo"] == "uma": marcadas = marcadas[:1]
    if q["tipo"] == "texto": return [q["vira"].format(t)] if t else []
    if q.get("junta"):
        nomes = [o["rotulo"][:1].lower() + o["rotulo"][1:] for o in marcadas] + ([t] if t and not q.get("outra") else [])
        return ([q["junta"].format(_E(nomes))] if nomes else []) + ([q["outra"].format(t)] if t and q.get("outra") else [])
    return [o["vira"] for o in marcadas if o["vira"]] + ([q["outra"].format(t)] if t and q.get("outra") else [])

def _valor(v):
    v = v if isinstance(v, dict) else {}
    return {"texto": str(v.get("texto") or "")[:LETRAS], "marcadas": [i for i in (v.get("marcadas") if isinstance(v.get("marcadas"), list) else []) if isinstance(i, int) and not isinstance(i, bool)][:20]}

def responde(banco, id, valor=None, pula=False):
    """Guarda uma resposta e devolve os números das memórias dela. Responder de novo troca as antigas; pular não apaga o que já foi respondido."""
    q = _POR_ID.get(id)
    if not q: raise Erro("Essa pergunta não existe.")
    antes = banco.respostas().get(id)
    if pula:
        if not antes: banco.responde(id, None, [])
        return antes["memorias"] if antes else []
    v = _valor(valor); novos = fatos(q, v)
    if not novos and not v["marcadas"]: raise Erro("Escolhe ou escreve alguma coisa, ou pula esta.")
    ms = {m["id"]: m for m in banco.memorias(None)}; minhas = [ms[i] for i in (antes or {}).get("memorias", []) if i in ms]; ids = []
    for m in minhas:
        if m["texto"] not in novos: banco.apaga_memoria(m["id"]); ms.pop(m["id"])
    for f in novos:
        f = f[:300]; tipo = q["assunto"]; igual = next((m for m in ms.values() if sa(m["texto"]) == sa(f)), None); velha = igual or memoria.mudou_de(f, list(ms.values()))
        if velha and not igual: banco.muda_memoria(velha["id"], texto=f)
        ids.append(velha["id"] if velha else banco.nova_memoria(f, None, ORIGEM, tipo, memoria.TIPOS[tipo][1]))
    banco.responde(id, v, ids); return ids

def nome(banco):
    """O nome que ela deu, já sem o "me chamo"."""
    v = (banco.respostas().get("nome") or {}).get("valor"); return _limpo(_POR_ID["nome"], v["texto"]) if v else ""

def depois(banco):
    """"Agora não": o aviso some por uma semana. Na segunda vez, some de vez, e as perguntas continuam em Memória."""
    a = banco.respostas().get("_aviso"); banco.responde("_aviso", {"vezes": ((a or {}).get("valor") or {}).get("vezes", 0) + 1}, [])

def estado(banco, ligada=True):
    r = banco.respostas(); a = r.get("_aviso"); feitas = sum(1 for q in PERGUNTAS if q["id"] in r)
    calado = bool(a) and (a["valor"]["vezes"] >= 2 or time.time() - a["quando"] < 7 * 86400)
    return {"total": len(PERGUNTAS), "feitas": feitas, "respondidas": sum(1 for q in PERGUNTAS if r.get(q["id"], {}).get("valor")), "aviso": bool(ligada) and feitas < len(PERGUNTAS) and not calado}

def pra_tela(banco, sabe=None):
    """As perguntas com o que já foi respondido. sabe: o que as Configurações já têm (nome e cidade), pra só confirmar."""
    r = banco.respostas(); sabe = sabe or {}
    return [{**{k: q.get(k) for k in ("id", "bloco", "p", "pra", "tipo", "ex", "mais")}, "opcoes": [{"rotulo": o["rotulo"], "sub": o["sub"]} for o in _opcoes(q)], "feita": q["id"] in r, "valor": (r.get(q["id"]) or {}).get("valor") or {"texto": str(sabe.get(q["id"]) or "")[:LETRAS], "marcadas": []}, "pulada": q["id"] in r and not r[q["id"]]["valor"]} for q in PERGUNTAS]
