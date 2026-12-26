"""Que tipo de pedido é? A regra (chat.tipo_do_pedido) decide o que é claro. No que ela não tem certeza, quem desempata é a IA, em meio segundo.
Antes, tudo que a regra não reconhecia virava pesquisa: "refine e melhore essas instruções", com um texto colado, saía procurando na internet as
palavras do texto. Medido em 26/12/2026 em 320 pedidos escritos por quem não viu as regras. Texto colado é material: o que manda é o que a pessoa pediu em volta dele."""
import re
from cerebro import sem_acento as sa

def limpa(t): return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sa(t))).strip()
GRANDE = 45  # palavras: daí pra cima a mensagem tem texto colado ou história junto, e as palavras soltas dela não dizem o que é o pedido
def tem_material(t): return len(t.split()) > GRANDE or t.strip().count("\n") >= 2 or bool(re.search(r"[\"“”«][^\"“”»]{60,}[\"“”»]|:\s*\S.{80,}", t, re.S))
def ordem(t):
    """O que a pessoa pediu, sem o que ela colou: a primeira e a última linha (ou frase), e as perguntas curtas do fim. Mensagem curta volta inteira."""
    t = t.strip()
    if not tem_material(t): return t
    ls = [l.strip() for l in re.sub(r"```.*?```|[\"“«][^\"“”»]{60,}[\"”»]", "\n", t, flags=re.S).splitlines() if l.strip()] or [t]
    def curta(l, fim):  # linha comprida: dela fica só a frase da ponta, ou o que vem antes dos dois pontos
        if len(l.split()) <= 25: return l
        if not fim and (m := re.match(r"[^:\n]{3,140}:", l)): return m.group()
        fs = re.split(r"(?<=[.!?…])\s+", l); f = fs[-1 if fim else 0]; return f if len(f.split()) <= 40 else " ".join(f.split()[-25:] if fim else f.split()[:25])
    a, b = curta(ls[0], False), curta(ls[-1], True); return a if a == b or len(ls) == 1 and a in b else a + "\n" + b

def pergunta(t):
    """De uma história comprida, o que se procura: a pergunta. Sem nenhuma, a última frase. Vai junto a primeira frase, que diz do que se trata."""
    fs = [f.strip() for f in re.split(r"(?<=[.!?…])\s+|\n+", t.strip()) if re.search(r"\w", f)]; qs = [f for f in fs if f.endswith("?")][-2:] or fs[-1:]
    r = " ".join([*([fs[0]] if fs and fs[0] not in qs else []), *qs]); return r if len(r) <= 420 else r[:160] + " " + r[-250:]

_GENTIL = r"(?:(?:oi|ola|opa|fala|pode|poderia|por favor|pfv?|pf|jarvis|mano|cara|agora|entao|mas|e|ta|ok|blz|boa|consegue|da pra|tem como|quero que|preciso que|queria que|voce|vc|me|ajuda|ajude|a|ai|so) )*"
_TROCA = re.compile(rf"^{_GENTIL}(?:refin\w*|aprimor\w*|aperfeico\w*|reescrev\w*|reformul\w*|parafras\w*|corrig\w*|corrij\w*|revis[ae]r?|lapid\w*|otimiz\w*|enxug\w*|encurt\w*|resum[aei]r?|simplific\w*|humaniz\w*|traduz\w*|melhor(?:a|e|ar)|arrum\w*|ajeit\w*|da uma (?:melhorada|refinada|revisada|ajeitada|arrumada|polida|enxugada))\b(?P<resto>.*)$")
_NELE = re.compile(r"^(?: (?:e|melhor\w*|organiz\w*|corrig\w*|refin\w*))*(?: (?:pra mim|por favor|pfv?|ai|tudo|bem|melhor))*$|\b(?:[dn]?iss?o|[dn]?isto|[dn]?ess[ea]s?|[dn]?est[ea]s?|aqui|abaixo|acima|a seguir)\b|\b(?:o|a|os|as|meu|minha|meus|minhas) (?:\w+ )?(?:textos?|e ?mails?|mensag\w+|prompts?|instruc\w+|paragrafos?|frases?|redac\w+|cartas?|artigos?|descric\w+|anuncios?|curriculos?|posts?|resumos?|relatorios?|respostas?|erros?|gramatica|portugues|ortografia|pontuacao)\b")
def mexe_nele(t):
    """"refina isso", "corrige os erros", na ponta de um texto colado: não tem dúvida, e economiza a pergunta pra IA."""
    ls = [limpa(l) for l in ordem(t).split("\n")]; ms = [m for l in ls if len(l.split()) <= 14 and (m := _TROCA.match(l))]
    return any(_NELE.search(m["resto"]) and not re.search(r"\b(?:codigos?|scripts?|func(?:ao|oes)|query|consultas?|formulas?|programas?)\b", m["resto"]) for m in ms)

_MELHORA = re.compile(r"\b(?:refin|melhor|aprimor|aperfeico|otimiz|lapid|organiz|turbin|caprich|reescrev|reformul|arrum|ajeit)")
def melhora_instrucoes(t):
    """O texto colado é um prompt, umas regras ou umas instruções, e ela quer ele melhor?"""
    o = limpa(ordem(t)); m = limpa(t); return bool(_MELHORA.search(o)) and (bool(re.search(r"\b(?:instruc\w+|prompts?|regras?|comandos?|orientac\w+|diretrizes)\b", o)) or len(re.findall(r"\b(?:sempre|nunca|nao (?:invente|use|responda|faca|fale)|voce e (?:um|uma)|atue como|aja como|responda|pesquise|quero (?:uma|que)|se eu (?:pedir|perguntar)|verifique|confira)\b", m)) >= 2)
PRA_SEGUIR = ("\nO texto dela é um conjunto de instruções pra uma IA ou uma pessoa seguir. Devolva a versão pronta pra colar, bem melhor que a original: na primeira linha, o objetivo; depois as regras em tópicos curtos, uma ordem por tópico, começando pelo verbo; "
              "e, se ela deu um exemplo de resposta, um modelo do formato, com cada parte no seu tópico e o que preencher entre colchetes. Nenhuma ordem pode sumir nem mudar de força: \"sempre pesquise\" continua mandando pesquisar sempre, \"nunca\" continua nunca. "
              "Deixe claro o que estava vago só com o que ela já disse, sem criar regra nova. Antes de terminar, confira o original linha por linha: toda ordem dele precisa estar na sua versão.")

_PERGUNTA = re.compile(r"^(?:(?:jarvis|mano|cara|e|ei|oi|ola|mas|entao|ai|me diz|me fala|sabe|voce sabe|vc sabe|sabe me dizer|pode me dizer|queria saber|quero saber|gostaria de saber|preciso saber|tenho uma duvida) )*(?:quem|qual|quais|quando|onde|aonde|por ?que|pq|quant[oa]s?|o que|oq|de quem|em que|como|me explica|explica|explique|existe|pesquis\w+|procur\w+|busca|capital|precos?|receita|diferenca|significado|sinonimo|populacao|horario|cotacao|sintomas)\b")
_EM_MIM = re.compile(r"\b(?:meu|minha|meus|minhas|nosso|nossa|eu|comigo|to|tou|estou|sou|tenho|fui|hoje|ontem|voce|vc|te|sua?|seus?|iss?o|ess[ea]|est[ea]|aquel[ea]s?|aqui)\b")
_TECNICO = re.compile(r"\b(?:codigos?|scripts?|bat|python|java|javascript|js|typescript|php|c|html|css|sql|query|git|github|excel|sheets|planilha|formula|regex|powershell|terminal|api|json|funcao|loop|array|react|node|docker|linux|bot|programa)\b")
_COISA = re.compile(r"\b(?:e ?mail|mensagem|carta|lista|treino|plano|cronograma|cardapio|checklist|convite|bilhete|comunicado|curriculo|contrato|recado|aviso|rotina|planejamento|piada|poema|slogan|cantada|trocadilho)\b")
_SO_MEMORIA = re.compile(r"^(?:(?:jarvis|mano|cara|e|voce|vc|sabe|lembra) )*(?:(?:qual|quais|quem|quando|onde|quanto|que dia)\b(?: (?:e|eh|era|sao|foi|fica))?(?: [oa]s?)? (?:meu|minha|meus|minhas|nosso|nossa)\b|onde eu (?:moro|trabalho|estudo|nasci)|.*\bque eu (?:te )?(?:falei|disse|contei|pedi)|o que eu (?:gosto|falei|disse|contei|prefiro)|do que eu (?:gosto|falei))\b")
_CONTOU = re.compile(r"^(?:(?:agora|hoje|e|jarvis|mano|cara|olha|entao) )*(?:eu )?(?:me mudei|mudei|moro|trabalho|estudo|sou|gosto|detesto|odeio|adoro|amo|prefiro|tenho|torco|nasci|faco aniversario)\b(?!.*\b(?:me|quero|queria|preciso|qual|como|pode|da pra)\b)")
def claro(texto, tipo, hist=False):
    """A regra pode decidir sozinha? Só mensagem curta, e só quando a forma dela diz o que é."""
    if tipo in ("imagem", "arquivo"): return not tem_material(texto)
    if tem_material(texto): return tipo == "mexer" and mexe_nele(texto)
    p = limpa(texto); n = len(p.split())
    if tipo == "sobre_mim": return True
    if n > 18: return False
    if tipo == "fato": return bool(_PERGUNTA.match(p)) and not _EM_MIM.search(p) and not _TECNICO.search(p) and not (hist and n <= 4)
    if tipo == "pessoal": return n <= 9 and bool(_SO_MEMORIA.match(p))
    if tipo == "mexer": return mexe_nele(texto) or hist and not re.match(r"(?:(?:me|da|manda|conta|faz|quero|agora|mais) )*(?:outr[oa]s?|mais um)", p)  # "outra, mais engraçada" é uma nova
    if tipo == "papo": return not hist and n <= 8 and "?" not in texto and bool(_CONTOU.match(p))  # "eu moro em Curitiba": só contou, não pediu
    return not hist and tipo in ("criar", "codigo", "escrever") and n <= 12 and bool((_TECNICO if tipo == "codigo" else _COISA).search(p)) and not re.search(r"\b(?:iss?o|ess[ea]|est[ea]|aqui)\b", p)  # "papo" que não é cumprimento nem desabafo claro, a IA confere

SIS = ("Você recebe a MENSAGEM que uma pessoa mandou pra um assistente e diz que tipo de pedido é. Não responda a mensagem: só classifique. Olhe o que a PESSOA quer, não o que está dentro de um texto que ela colou. Tipos:\n"
       "mexer = ela tem um texto pronto (colado, ou a resposta anterior) e quer ele mudado: melhorar, refinar, corrigir, revisar, resumir, traduzir, encurtar, formatar. Também quando pergunta se está bom e pede pra arrumar.\n"
       "comentar = ela colou um texto ou dados e pergunta sobre eles: opinião, se está bom, o que falta, o que quer dizer, qual compensa.\n"
       "escrever = quer um texto, lista, plano, mensagem ou instrução novos, pra usar.\n"
       "criar = piada, história, poema, nomes, slogan, legenda.\n"
       "codigo = escrever, consertar ou explicar código, fórmula, consulta.\n"
       "pesquisar = pergunta ou assunto do mundo real, que se procura na internet: fato, preço, como fazer, tutorial, definição, comparação de produtos, resumo de um livro ou de um acontecimento.\n"
       "papo = conversa, desabafo, conselho de vida, conta algo dela sem pedir nada.\n"
       "pessoal = pergunta algo da vida dela que só a memória sabe.\n"
       "sobre_mim = pergunta sobre o próprio assistente, ou o que ele consegue fazer.\n"
       'Responda só em JSON: {"tipo": "..."}')
_DE = {"comentar": "comenta", "pesquisar": "fato"}; TIPOS = ["mexer", "comentar", "escrever", "criar", "codigo", "pesquisar", "papo", "pessoal", "sobre_mim"]
FORMATO = {"type": "object", "properties": {"tipo": {"type": "string", "enum": TIPOS}}, "required": ["tipo"]}
def desempata(texto, hist, pergunta):
    """A IA diz o tipo. pergunta(sistema, texto, quantas palavras, formato) é a do chat. "" se ela não respondeu: aí vale o que a regra achou."""
    t = texto if len(texto) <= 900 else texto[:450] + "\n[...]\n" + texto[-450:]
    r = pergunta(SIS, ("(Já existe uma conversa antes desta mensagem.)\n" if hist else "(É a primeira mensagem da conversa.)\n") + "MENSAGEM:\n<<<\n" + t + "\n>>>", 20, FORMATO)
    m = re.search(r'"tipo"\s*:\s*"(\w+)"', r or ""); x = m.group(1) if m else ""; return _DE.get(x, x) if x in TIPOS else ""
def sem_ia(texto, tipo, hist=False):
    """Sem a IA pra desempatar: com texto colado, pesquisar as palavras dele é sempre o pior palpite."""
    if mexe_nele(texto) and (hist or tem_material(texto)): return "mexer"
    return "comenta" if tem_material(texto) and tipo in ("fato", "papo", "pessoal", "codigo") and not re.search(r"\?\s*$|\bpesquis|\bprocur|\bbusc", ordem(texto).lower()) else tipo
