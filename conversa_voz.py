"""A conversa ao vivo: a pessoa vai falando e ele vai fazendo. O microfone fica aberto, cada fala vira um pedido, e o que chega no meio do trabalho se
organiza sozinho: correção entra no que está sendo feito, pedido novo vai pra lista, "antes disso" passa na frente, "para" para, "como tá?" é respondido na hora.
Quem decide o que é cada fala é a REGRA daqui, nunca a IA. O som (microfone e voz) vem do jarvis.py por fora, então isto roda nos testes sem fazer barulho."""
import re, threading, time
import caixa, chat, comandos, fontes

VOZ = ("\nA pessoa está conversando com você por voz, ao vivo, e vai OUVIR a resposta: responda como quem fala, em até 3 frases curtas, sem lista, tabela, link nem código, a não ser que ela peça. "
       "O que ela disse foi escrito por uma máquina que ouve: se uma palavra parece trocada por outra de som parecido, entenda pelo sentido.\n")

# ---------- o que cada fala quer ----------
_ANTES = r"(?:(?:ei|oi|o|ow|opa|jarvis|cara|mano|vei|velho|bicho|entao|bom|ah|ta|ta bom|beleza|blz|ok|okay|certo|olha|agora|ai|e ai|por favor|por gentileza|pode|ja|valeu|vai|mas|pode ser)\s+)*"
_DEPOIS = r"(?:\s+(?:jarvis|ai|agora|ja|por favor|por gentileza|mano|cara|vei|velho|bicho|pra mim|por hoje|por enquanto|por agora|entao|valeu|vlw|obrigad[oa]|ta|ta bom|ok|beleza|gente|viu|mesmo|hein|logo|um pouco|rapidinho|so))*"
def _re(x): return re.compile(_ANTES + "(?:" + x + ")" + _DEPOIS)
_PAPO = r"(?:a |o |essa |esse |esta |este |nossa |nosso |minha |meu )?(?:conversa|papo|bate ?papo|chamada|ligacao|call|modo (?:de )?(?:conversa|voz|bate ?papo)|microfone|mic|conversa ao vivo|ao vivo)(?: ao vivo| por voz| de voz)?"
TCHAU = _re(rf"(?:encerr|termin|finaliz|fech|deslig|par|acab|sai)\w*(?: (?:com|d[aeo]))? {_PAPO}|par\w* de (?:me )?(?:ouvir|escutar)|(?:nao )?(?:precisa|quero) (?:mais )?(?:que (?:voce|vc) )?(?:me )?(?:ouvir|ouca|escutar|escute) mais|nao me (?:ouve|escuta|ouca|escute) mais"
            r"|(?:tchau|xau|adeus|falou|flw|fui|ate (?:mais(?: tarde)?|logo|amanha|depois|ja|a proxima|breve))(?: (?:tchau|falou|fui|ate (?:mais|logo|amanha)))?|(?:era|e|foi) (?:so |somente )?isso(?: tudo)?(?: que eu (?:queria|precisava))?|so isso|por hoje (?:e so|chega|ta bom|deu)|chega por hoje|(?:acabou|acabamos|terminamos|deu|ja deu)(?: por hoje)"
            r"|(?:nao preciso|nao quero|nao precisa)(?: de)? mais nada|por enquanto (?:e so|so isso|ta bom)|(?:to|estou|vou) (?:indo|saindo|embora|nessa|sair|dormir|desligar)|depois (?:a gente|nos|eu)(?: te)? (?:conversa|continua|fala|volta|chamo|falo|volto)(?:mos)?(?: mais)?|(?:vamos|bora) (?:parar|encerrar|ficar) por aqui|(?:paramos|ficamos|fico|para) por aqui|(?:pode )?(?:descansa|descansar|dormir)")
CALA = _re(r"cala(?: a)? boca|cale(?:-| )se|silencio|(?:fica |fique )?quieto|sh+|psiu|psi+|(?:para|pare|chega) de (?:falar|ler)|nao (?:precisa|precisava) (?:falar|ler|contar|dizer)(?: (?:tudo|o resto|mais))*|(?:ta bom )?(?:ja )?(?:entendi|saquei)(?: ja)?|pula(?: (?:isso|essa(?: parte)?|o resto))?|(?:espera|espere|pera|perai|calma|aguarda|segura|um (?:minuto|momento|instante|segundo)|so um (?:minuto|minutinho|momento|instante|segundo))(?: (?:ai|um (?:pouco|minuto|segundo|momento)))?")
_LARGA = r"(?:para|pare|parar|parou|cancela|cancele|cancelar|aborta|aborte|interrompe|interrompa|esquece|esqueca|larga|largue|desiste|desista|chega)"
PARA = _re(rf"{_LARGA}(?: (?:tudo|isso|com isso|disso|essa|esse|essa tarefa|esse pedido|o que (?:voce |vc )?(?:ta|esta) fazendo|de fazer(?: isso| tudo)?|de (?:mexer|trabalhar)|o trabalho|a tarefa|a resposta|o pedido))?(?: {_LARGA})?|deixa(?: isso)? (?:pra la|quieto|assim|de lado)|nao (?:faz|faca|faca mais|precisa)(?: mais)?(?: (?:isso|nada))?(?: mais)?|nao precisa(?: fazer)?(?: mais)?(?: isso)?")
TROCA = re.compile(rf"{_ANTES}{_LARGA}(?: (?:tudo|isso|com isso|essa|esse|ai|agora|o que (?:voce |vc )?(?:ta|esta) fazendo))? (?:e |que )(?!para\b)(.{{4,}})")
REPETE = _re(r"(?:repete|repita|repetir)(?: (?:isso|essa|a ultima|o que (?:voce |vc )?(?:disse|falou)|tudo))?(?: de novo)?|(?:fala|fale|diz|diga|conta|le|leia)(?: isso)? (?:de novo|novamente|outra vez|mais uma vez)|(?:de novo|outra vez|mais uma vez|novamente)|(?:eu )?nao (?:te )?(?:ouvi|escutei|peguei)(?: (?:nada|direito|bem|o final|o fim))?|o que (?:foi que )?(?:voce |vc |tu )?(?:disse|falou)|hein|como e(?: que e)?|que foi que voce disse")
_COISA = r"(?: (?:indo|andando|ficando|as coisas|isso|ai|tudo|o (?:site|projeto|trabalho|servico|codigo|pedido|negocio|andamento)|a (?:pagina|tarefa|coisa|lista|fila)))*"
COMO_TA = _re(rf"(?:e )?como (?:e que )?(?:ta|esta|tao|estao|vai|vao|anda|andam|ficou){_COISA}|(?:ja |voce ja |vc ja )?(?:acabou|terminou|ta pronto|esta pronto|ficou pronto|conseguiu|fez|deu certo)(?: (?:isso|ai|tudo|o que eu pedi))?|(?:ainda )?(?:falta|vai demorar|demora) muito|quanto(?: tempo)? (?:falta|vai demorar|demora)(?: (?:pra|para) (?:acabar|terminar))?|quanto tempo|(?:o )?que (?:e que )?(?:voce |vc |tu |ce )?(?:ta|esta) (?:fazendo|mexendo|arrumando)|(?:ta|esta) fazendo o que"
              r"|em que (?:pe|parte|ponto|passo) (?:ta|esta|estamos|voce (?:ta|esta))|(?:qual (?:e )?(?:o )?|me (?:da|de|fala|diz) (?:o |um )?)(?:status|andamento|progresso|situacao|resumo)(?: (?:disso|ai|do (?:trabalho|projeto|pedido)))?|(?:ta|esta) (?:em )?quantos por cento|quantos por cento|(?:o )?que (?:tem|ta|esta|falta|ficou|sobrou)(?: ai| ainda)?(?: (?:na (?:lista|fila)|pra fazer|fazer|pendente))?|(?:qual|quais|le|leia|mostra|fala)(?: (?:e|sao))? (?:a|as) (?:lista|fila|pendencias|tarefas)|(?:to|estou) esperando|e ai|cade|terminou ou nao"
              r"|(?:o )?que (?:e que |que )?(?:voce |vc |tu |ce )?(?:ta|esta) (?:fazendo|mexendo|arrumando|aprontando|trabalhando)(?: (?:n[oa]|com [oa]|d[oa]) (?:site|projeto|codigo|pagina|momento|arquivo)| nesse (?:momento|instante)| de (?:bom|util))?|(?:voce |vc |tu |ce )?(?:ta|esta) (?:fazendo|mexendo em|trabalhando em) (?:o )?que"
              r"|(?:o )?que (?:e que )?(?:voce |vc |tu |ce )?(?:ja )?(?:fez|mudou|arrumou|conseguiu|terminou)(?: ate (?:agora|aqui|o momento)| ja)|(?:o )?que (?:e que )?(?:voce |vc |tu |ce )?ja (?:fez|mudou|arrumou|conseguiu|terminou)|(?:em|no|n) ?que (?:e que )?(?:voce|vc|tu|ce) (?:ta|esta) (?:mexendo|trabalhando)|(?:em |n)?(?:qual|que) (?:arquivo|parte|passo|etapa) (?:e que )?(?:voce |vc |tu |ce )?(?:ta|esta)(?: (?:mexendo|fazendo|trabalhando))?"
              r"|(?:voce |vc |tu |ce )?(?:ainda )?(?:ta|esta) (?:fazendo|trabalhando|mexendo)(?: nisso)?(?: ainda)?|(?:voce |vc |tu )?(?:travou|(?:ta|esta) travado)|(?:mas )?por ?que (?:e que )?(?:ta|esta) demorando(?: (?:tanto|muito))?|(?:ta|esta) demorando(?: (?:muito|demais|tanto))?|(?:ainda )?(?:falta|vai demorar|demora) muito(?: tempo)?(?: (?:ainda|mais|(?:pra|para) (?:acabar|terminar)))*|quanto(?: tempo)? (?:ainda )?(?:falta|vai demorar|demora)(?: (?:ainda|mais))?|quanto tempo (?:mais|ainda)|quantos por cento (?:ta|esta|ja (?:foi|fez))")
# o que a pessoa fala antes de perguntar: "espera, o que você tá fazendo?" é pergunta, e virava correção do pedido
_ANTES_DE_PERGUNTAR = re.compile(r"^(?:(?:nao|nn|mas|tipo|escuta|pera|perai|espera|calma|po|poxa|ue|gente|e|jarvis|cara|mano|vei|entao|ta|ta bom|beleza|so|(?:me |so me )?(?:fala|diz|conta|explica|responde)(?: (?:ai|uma coisa|so|pra mim|isso))?|deixa eu (?:perguntar|ver|saber|entender)(?: uma coisa)?|(?:eu )?(?:so )?(?:queria|quero) (?:saber|entender)|uma (?:pergunta|duvida|coisa))\s+)+")
_PERGUNTANDO = re.compile(r"(?:o que|que|como|quant|em que|em qual|no que|n?qual|cade|por ?que)")
def _quer_saber(n, texto):
    if COMO_TA.fullmatch(n): return True
    x = _ANTES_DE_PERGUNTAR.sub("", n); return x != n and bool(COMO_TA.fullmatch(x)) and ("?" in texto or bool(_PERGUNTANDO.match(x)))
AQUI = _re(r"(?:voce |vc |ce )?(?:ta|esta) (?:ai|me ouvindo|me escutando|ouvindo|escutando|vivo|acordado|na escuta)|(?:me )?(?:ouviu|escutou|ta ouvindo|consegue me ouvir)|alo+|tem alguem ai|(?:oi|ola|fala|opa|e ai)(?: jarvis| ai| tudo bem| beleza| mano| cara)*")
OBRIGADO = _re(r"(?:muito |mt )?(?:obrigad[oa]|brigad[oa]|valeu|vlw|agradecid[oa]|thanks)(?: (?:demais|mesmo|mano|cara|pela (?:ajuda|forca)|por (?:tudo|isso)|de novo))*|tamo junto|e nois")
NADA = re.compile(r"(?:(?:hu+m+|u+hu+m|a+h+a+m|a+h+|e+h+|e|hm+|u+h+|o+h+|ahn|ta|ta bom|tabom|ok|okay|beleza|blz|certo|certinho|show|show de bola|massa|legal|top|perfeito|maravilha|otimo|boa|isso(?: ai| mesmo)?|joia|fechou|sei|aham|uhum|nossa|caramba|bacana|entendo|exato|exatamente|pois e|verdade|bom|ue|eita|opa|cara|mano|jarvis|tipo|entao|sim)\s*)+")
_TIRA = r"(?:tira|tire|remove|remova|apaga|apague|esquece|esqueca|cancela|cancele|pula|pule|exclui|exclua|risca|deleta)"
_POS = {"primeir": 0, "segund": 1, "terceir": 2, "quart": 3, "quint": 4, "ultim": -1}
LIMPA = _re(rf"(?:{_TIRA}|limpa|limpe|zera|zere|esvazia|esvazie) (?:tudo d)?(?:a|toda a|essa|minha)? ?(?:lista|fila)(?: toda| inteira)?|{_TIRA} (?:tudo|todos|todas)(?: (?:os pedidos|as tarefas|que (?:ta|esta|tao|estao)))? (?:da|na) (?:lista|fila)|{_TIRA} (?:o resto|os outros|as outras|os proximos)")
TIRA_N = _re(rf"{_TIRA} (?:o|a|esse|essa)? ?({'|'.join(_POS)})[oa](?: (?:item|pedido|tarefa|coisa))?(?: (?:da|que (?:ta|esta) na) (?:lista|fila))?")
TIRA_P = re.compile(rf"{_ANTES}{_TIRA} (?:(?:aquel[ea]|ess[ea]|[oa]|isso) )?(?:(?:pedido|tarefa|item|coisa|parte) )?(?:d[aeo] )?(.+?) d[ae] (?:lista|fila)")
_FRENTE = re.compile(rf"{_ANTES}(?:(?:mas )?antes (?:disso|de tudo|de mais nada|dess[ea]s?|de continuar|de terminar)|primeiro|urgente|e urgente|com urgencia|prioridade|na frente(?: de tudo)?|faz (?:isso |esse |essa )?(?:primeiro|antes))\b[ ,:]*")
_FRENTE_FIM = re.compile(r"\b(?:primeiro|antes de tudo|com urgencia|e urgente|faz isso primeiro|na frente)$")
_FIM = re.compile(rf"{_ANTES}(?:e )?(?:depois(?: d(?:isso|iss?o tudo|e (?:terminar|acabar)))?|por ultimo|no (?:fim|final)|em seguida|mais tarde|quando (?:voce |vc )?(?:terminar|acabar)(?: (?:isso|ai|tudo))?|assim que (?:terminar|acabar)|a proxima (?:coisa|tarefa)(?: e)?)\b")
CORRIGE = re.compile(rf"{_ANTES}(?:nao(?! (?:sei|lembro|conheco|consigo)\b)|na (?:verdade|real)|alias|espera|pera|perai|calma|melhor(?= (?:deix|faz|ser|assim|com|sem|coloc|usa|troc|mud|por|poe|bota|tir|fica|se|nao|em|um|uma)\w*)|pensando (?:bem|melhor)|mudei de ideia|em vez d|ao inves d|quis dizer|quero dizer|eu (?:quis|quero) dizer|digo|corrig|me enganei|errei|falei errado|(?:troca|muda|deixa|poe|bota|coloca|faz) (?:isso|esse|essa|ele|ela)\b|volta atras|so que|do jeito que)"
                     r"|.*\b(?:em vez d[aeo]|ao inves d[aeo]|no lugar d[aeo]|eu quis dizer|era pra ser|eu falei|eu disse|eu pedi|e nao)\b")
JUNTA = re.compile(r"(?:e|com|mas|tambem|ou|que|pra|para|porque|pq|sem|igual|tipo|alem disso|so que|de preferencia|por exemplo|no caso|inclusive|com isso|onde|quando|na cor|em cima|embaixo|do lado|ah e|ah|aproveita)\b")
_PENDE = re.compile(r"(?:^|\s)(?:e|com|de|do|da|dos|das|que|pra|para|pro|o|a|os|as|um|uma|no|na|nos|nas|em|mas|ou|tipo|por|porque|sem|se|quando|meu|minha|seu|sua|esse|essa|aquele|aquela|ao|cada|ate|entre|sobre|entao|assim|quero|queria|quero que|preciso|preciso que|faz|cria|coloca|poe|bota)$")
_NAO = _re(r"nao(?: nao)*(?: (?:deixa|obrigad[oa]|pode|deixo|autorizo|permito|quero|faz|faca|apaga|mexe|precisa|mesmo))*|melhor nao|nem pensar|de jeito nenhum|negativo|nega|negado|nem|para|cancela|deixa(?: quieto| pra la)?|claro que nao")

# o que o ouvido troca (medido em 23/12/2026 passando as frases dos testes por ele)
_OUVIU = [(re.compile(a), b) for a, b in ((r"\b(?:d?j[ae]r?v[ie]s?|gervis|jarbas|charvis)\b", "jarvis"), (r"^((?:jarvis )?)(?:pa|par|paa|bara|parra)(?= (?:tudo|isso|de|com|ai|agora|ja)\b)", r"\1para"), (r"^fa(?= (?:de novo|outra vez))", "fala"), (r"\besvazi a\b", "esvazia a"),
          (r"^tiro (?=.* (?:lista|fila)$)", "tira o "), (r"\bporcento\b", "por cento"), (r"\bera para (?=ser\b)", "era pra "), (r"^calmo$", "calma"), (r"\bme en(?:g)?anei\b", "me enganei"), (r"\bconversar ao vivo\b", "conversa ao vivo"), (r"^ab[ao]ita$", "aborta"),
          (r"^\w{0,2}[ae]r?v[ei]s\b(?= )", "jarvis"), (r"^(oi|ei) \w{0,2}[ae]r?v[ei]s$", r"\1 jarvis"), (r"\bdesiga\b", "desliga"), (r"\bdeixe?a?(?= (?:isso )?para la\b)", "deixa"), (r"(?<=deixa )para la\b", "pra la"), (r"^para te$", "para"), (r"^(obrigad[oa]) car\w*$", r"\1 cara"),
          (r"^mude\b", "muda"), (r"^troque\b", "troca"), (r"^deixe\b", "deixa"), (r"^coloque\b", "coloca"), (r"^pule\b", "pula"), (r"^espere\b", "espera"), (r"^cancel[eo]\b", "cancela"), (r"^encerrar$", "encerra a conversa"), (r"^encerra$", "encerra a conversa"),
          (r"^(?:ja (?:fiz|vis?)|t?a ?vis|irvis) (?=par\b|para$|pode parar\b)", "jarvis "), (r"^jarvis par$", "jarvis para"), (r"^cancel\b", "cancela"), (r"^esvazi?a?r? a fila$", "esvazia a fila"), (r"^exazia\b", "esvazia"), (r"^l[ei][nm]pa a lista$", "limpa a lista"),
          (r"^falto muito$", "falta muito"), (r"^ugente\b", "urgente"), (r"^show de bolo$", "show de bola"), (r"^cheda\b", "chega"), (r"^(?:por )?enquanto e so$", "por enquanto e so"), (r"^por hoje so$", "por hoje e so"), (r"^larguem isso$", "larga isso"))]
def limpo(t):
    n = re.sub(r"\s+", " ", fontes.sa(str(t or ""))).strip()
    for a, b in _OUVIU: n = a.sub(b, n)
    return n
# nome de programador que o ouvido troca por palavra comum. Só no Code. Medido em 24/12/2026 falando as frases com duas vozes sintéticas: "shadcn" sai "chat CN", "chá de cena", "chad", "chat sim", e às vezes só "chat"
_CN = r"(?:c\.? ?n|cm|c ?em|cena|cien[ae]?|ciem|siena|sirene|si ?em|s\.? ?n|cem)"
_SHAD = re.compile(rf"\b(?:(?:chat|ch[aáàeé]|x[aáeé]d?i?) (?:de )?{_CN}|(?:chad|ched|shed|shad|xad|xed)[ei]?(?: (?:de )?(?:{_CN}|sim))?|chedcy(?: em)?|charcy|ch[eé]ciene?|c[eé]dicina|cheque de cien[ae]|cha[td]cn|ch[eé] de c(?=[.,!?]|$)|chat em(?=[.,!?]|$))(?!\w)(?:\s+(?:u ?i|iu ai)\b)?", re.I)
_CHAT = re.compile(r"(\b(?:us(?:a|e|ar|ou|ando|ei)|utiliz\w+|segu(?:e|ir|indo|iu)|instal\w+|parec\w+|convert\w+ (?:tudo |isso )?(?:para|pra|pro)|pass[ae]\w*(?: \S+){0,4}? (?:para|pra|pro)|(?:padr[aã]o|padr[oõ]es|componentes?|biblioteca|estilo|cara|jeito|tema|documenta[cç][aã]o|bot(?:[aã]o|[oõ]es)|cart(?:[aã]o|[oõ]es)) d|(?:tudo|todo|toda|inteir[oa]|100 ?%|cem por cento) (?:em|com|n))\s*(?:pro |o |no |do |com o |com |em )?)chat(?: sim)?\b", re.I)
_E_CHAT = re.compile(r"\b(?:mensag\w+|atend\w+|suporte|convers\w+|bate ?papo|online|whats\w*|clientes?|respond\w+|vendedor\w*|jarvis|(?:um|esse|este|nesse|neste|outro|novo|desse) chat|chat (?:ao vivo|do|da|de|com|pra|para|que|novo|aqui))\b")
_TECNICO = [(re.compile(a, re.I), b) for a, b in ((r"\bteu (?:wind|ind)\b|\b(?:tail|teil|tel) ?(?:wind|uind|ind)\b", "Tailwind"), (r"\bn\.? ?p(?:\.? ?m)?\.? (?:menstar|me install|mi install|instal|in ?stall)\b", "npm install"), (r"\b[HR]iet\b", "React"))]
def do_code(t, shad=False):
    """A fala, com os nomes técnicos consertados. shad: o projeto usa shadcn ou a pessoa já falou dele, então "usando o chat" é ele, a não ser que ela esteja falando de um chat de verdade."""
    t = _SHAD.sub("shadcn", t)
    for a, b in _TECNICO: t = a.sub(b, t)
    return _CHAT.sub(r"\1shadcn", t) if shad and not _E_CHAT.search(limpo(t)) else t
# uma palavra solta que vale como pedido. Outra qualquer é som mal ouvido ("in", "elia"): vira aviso na tela, e não trabalho pra IA
_SOLTA = re.compile(r"(?:continu|segu|prosseg|refa|desfa|test|resolv|public|rod[ae]|arrum|corrij|corrig|consert|melhor|expli|resum|traduz|salv|abr[ae]|pesquis|procur|mostr|instal|commit|play|paus|aument|diminu|proxim|anterior|volt|avanc|finaliz|complet|termin|revis|valid|simplific|detalh|exemplo|ajuda|clima|hora|tempo)\w*")
def e_sim(t):
    import codigo
    return codigo.e_sim(t) or bool(_re(r"(?:sim(?: sim)*|pode(?: (?:sim|ir|fazer|mandar|seguir|apagar|rodar|baixar|deixar|mexer))*|(?:eu )?(?:deixo|autorizo|permito|confirmo|libero)(?: sim)?|autorizado|permitido|liberado|claro(?: que sim)?|com certeza|manda(?: ver| bala)?|vai(?: fundo| la)?|faz(?: isso)?|bora|segue|positivo|isso(?: ai| mesmo)?|uhum|aham)").fullmatch(limpo(t)))

def entende(texto, ocupado=False, pede=False, perguntei=False, fila=0):
    """Uma fala -> (o que é, o que vem junto). Pedido volta como ("pedido", {"x": o texto, "como": "novo"|"corrige"|"frente"|"fim"|"junta"})."""
    n = limpo(texto)
    if not n: return "nada", None
    ps = [p for p in re.split(r"(?<=[.!?…])\s+", texto.strip()) if limpo(p)]
    if 1 < len(ps) < 5:  # "Tchau. Era só isso.": cada frase sozinha é despedida, e juntas também
        ks = [entende(p, ocupado, pede, perguntei, fila)[0] for p in ps]; fortes = {k for k in ks if k not in ("nada", "obrigado")}
        if len(fortes) == 1 and not fortes & {"pedido", "troca", "tira", "duvida"}: return fortes.pop(), None
        if ocupado and ks[0] == "para" and ks[1:] == ["pedido"] * (len(ks) - 1) and entende(ps[1], True)[1]["como"] == "novo": return "troca", " ".join(ps[1:])
    if pede:
        if _NAO.fullmatch(n) or n in ("nau", "naum", "now"): return "nao", None
        if e_sim(texto) or n in ("zim", "sin", "cim", "tim"): return "sim", None  # é assim que o ouvido escreve um "sim" solto
    if m := TROCA.fullmatch(n):
        if ocupado: return "troca", _corta(texto, m.group(1))
    if fila and LIMPA.fullmatch(n): return "limpa", None
    if fila and (m := TIRA_N.fullmatch(n)): return "tira", _POS[m.group(1)]
    if fila and (m := TIRA_P.fullmatch(n)): return "tira", m.group(1)
    if TCHAU.fullmatch(n): return "tchau", None
    if CALA.fullmatch(n) or comandos.manda_calar(texto): return "cala", None  # "ninguém te chamou", "por que você respondeu? cala a boca, Jarvis" virava pedido pro Code
    if PARA.fullmatch(n): return "para", None
    if REPETE.fullmatch(n): return "repete", None
    if AQUI.fullmatch(n) and not (ocupado and COMO_TA.fullmatch(n)): return "aqui", None
    if (ocupado or fila) and _quer_saber(n, texto): return "como", None
    if OBRIGADO.fullmatch(n): return "obrigado", None
    if NADA.fullmatch(n) and not perguntei: return "nada", None
    if m := _FRENTE.match(n): return "pedido", {"x": _corta(texto, n[m.end():]) or texto, "como": "frente"}
    if _FRENTE_FIM.search(n): return "pedido", {"x": texto, "como": "frente"}
    if m := _FIM.match(n): return "pedido", {"x": _corta(texto, re.sub(r"^(?:e|voce|vc|ai|eu quero que|quero que)\s+", "", n[m.end():].strip())) or texto, "como": "fim"}
    vs = [v for v in re.split(r"[,;]\s+", texto.strip()) if limpo(v)]
    if 1 < len(vs) < 5:  # "tchau, era só isso", "chega, obrigado", "calma, espera": só vale se nenhum pedaço for um pedido
        ks = [entende(v, ocupado, pede, perguntei, fila)[0] for v in vs]; fortes = {k for k in ks if k not in ("nada", "obrigado")}
        if len(fortes) == 1 and not fortes & {"pedido", "troca", "tira", "duvida"}: return fortes.pop(), None
        if not fortes and not perguntei: return ("obrigado" if "obrigado" in ks else "nada"), None
    if ocupado and CORRIGE.match(n): return "pedido", {"x": texto, "como": "corrige"}
    if JUNTA.match(n): return "pedido", {"x": texto, "como": "junta"}
    if " " not in n and (pede or not perguntei) and "?" not in texto and not _SOLTA.fullmatch(n): return "duvida", None
    return "pedido", {"x": texto, "como": "novo"}

def _corta(texto, resto):
    """O fim do texto original (com acento e maiúscula) que corresponde ao resto já sem acento."""
    ps, q = texto.split(), len(limpo(resto).split())
    for i in range(len(ps)):
        if len(limpo(" ".join(ps[i:])).split()) <= q: r = " ".join(ps[i:]).strip(" ,.:;"); return r[:1].upper() + r[1:]
    return ""

def pra_falar(t, limite=330):
    """A resposta escrita, do jeito que dá pra ouvir: sem marca de texto, sem código nem tabela, e só o começo se for comprida."""
    tem = []
    if re.search(r"```", t): tem.append("código"); t = re.sub(r"```.*?(?:```|\Z)", "\n", t, flags=re.S)
    if re.search(r"(?m)^\s*\|.*\|\s*$", t): tem.append("tabela"); t = re.sub(r"(?m)^\s*\|.*$", "", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t); t = re.sub(r"\[([^\]]+)\]\((?:https?:|/)[^)]*\)", r"\1", t); t = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", t); t = re.sub(r"https?://(?:www\.)?([\w.-]+)\S*", r"\1", t)
    t = re.sub(r"`([^`]+)`", lambda m: re.split(r"[\\/]", m.group(1).strip("/\\"))[-1], t); t = re.sub(r"\b(?:[\w.-]+/)+([\w-]+\.\w{1,5})\b", r"\1", t)
    fs = []
    for l in t.split("\n"):
        l = re.sub(r"^\s*(?:#{1,6}\s+|[-*•]\s+|\d+[.)]\s+|>\s*)", "", l); l = re.sub(r"[*_~]{1,3}(?=\S)|(?<=\S)[*_~]{1,3}", "", l).strip()
        if l: fs += [x for x in re.split(r"(?<=[.!?…])\s+", l if re.search(r"[.!?…:]$", l) else l + ".") if x]
    saida, n = [], 0
    for f in fs:
        if saida and n + len(f) > limite: break
        saida.append(f if len(f) <= limite * 1.5 else f[:limite].rsplit(" ", 1)[0] + "."); n += len(f)
    r = " ".join(saida).replace(":.", ".").strip(); r = r[:-1] + "." if r.endswith(":") else r
    if len(saida) < len(fs): r += " O resto está na tela."
    elif tem: r = (r + " " if r else "") + ("A " if tem[0] == "tabela" and len(tem) == 1 else "O ") + " e a ".join(tem) + (" está na tela." if len(tem) == 1 else " estão na tela.")
    return r

def curto(x, n=7): ps = re.sub(r"\s+", " ", x).strip(" .!?").split(" "); return " ".join(ps[:n]) + ("…" if len(ps) > n else "")
def _tempo(s): return f"{s:.0f} segundos" if s < 90 else f"{s / 60:.0f} minutos"


# ---------- a conversa ----------
class Viva:
    QUIETO, MEIO, NOVO = 300, 3.5, 9  # segundos: quieto demais, encerra; frase que parou no meio espera a continuação; pedido recém-começado ainda aceita complemento
    VOU = ("Beleza, já tô nisso.", "Deixa comigo.", "Vou fazer.", "Tá, fazendo.")
    def __init__(s, io, manda, para, agora_de, emite, conversa=None, code=False, relogio=time.time, shad=lambda c: False):
        """shad(conversa) -> o projeto dela usa shadcn? io: dono() -> tem a voz do dono gravada?, abre(), fecha(), ouve(espera, nivel, parou, entendendo) -> (parou(): True ou "leve", ver _parou) (texto, "outro" se não é a voz do dono), fala(texto, cala) -> True se falou tudo. manda(texto, conversa) -> (id, palco)."""
        s.io, s.manda, s.para_, s.agora_de, s.conversa, s.code, s.t, s.shad = io, manda, para, agora_de, conversa, code, relogio, shad
        s._emite, s.trava, s._fio = emite, threading.RLock(), threading.Lock(); s.fim, s.cala = threading.Event(), threading.Event()
        s.lista, s.falas, s.fazendo, s.pede, s.meio, s.meio_t = [], [], None, None, "", 0.0
        s.mudo, s.ultima, s.perguntei, s.passo, s.n, s.vou, s.saindo, s.motivo = False, "", False, "", 0, 0, None, ""; s.ouvi_em = s.nivel_em = s.t(); s.est = None

    # o que a tela vê
    def emite(s, d):
        try:
            with s._fio: s._emite(d)
        except (OSError, ValueError): s.fim.set()  # a janela fechou: ninguém mais está vendo que o microfone está aberto
    def estado(s, e, x=""):
        if (e, x) != s.est: s.est = (e, x); s.emite({"t": "viva", "e": e, "x": x})
    def mostra(s): s.emite({"t": "lista", "l": [{"id": i["id"], "x": i["x"], "e": i["e"], "mais": i["mais"]} for i in s.lista[-30:]]})
    def _nivel(s, v):
        if s.t() - s.nivel_em > 0.09: s.nivel_em = s.t(); s.emite({"t": "nivel", "v": round(min(1.0, float(v) * 9), 2)})

    def _parou(s):
        """True: para de ouvir já. "leve": tem o que dizer ou fazer, então para assim que a pessoa não estiver no meio de uma fala."""
        if s.fim.is_set() or s.mudo: return True
        return "leve" if s.falas or s.meio and s.t() - s.meio_t > s.MEIO or not s.fazendo and any(i["e"] == "fila" for i in s.lista) else False

    # falar
    def diz(s, x, tipo="fala"):
        if not x: return
        with s.trava:
            if tipo == "resposta": s.falas = [f for f in s.falas if f[1] != "aviso"]  # "já tô nisso" depois da resposta pronta não faz sentido
            s.falas.append((x, tipo))
    def _fala(s, x):
        s.cala.clear(); s.estado("falando", x); s.ultima = x; s.perguntei = x.rstrip().endswith("?"); tudo = s.io["fala"](x, lambda: s.cala.is_set() or s.fim.is_set()); s.ouvi_em = s.t()
        if not tudo:
            with s.trava: s.falas = [f for f in s.falas if f[1] == "pede"]  # interrompeu: o resto que ele ia dizer não interessa mais
        return tudo

    # a conversa inteira
    def roda(s):
        s.io["abre"](); s.emite({"t": "comecou", "dono": s.io["dono"]()}); s.mostra(); p = s.agora_de(s.conversa) if s.conversa else None
        if p: s._segue(p, s._item("O que já estava fazendo", "fazendo"))
        try:
            while not s.fim.is_set():
                s._anda_fila()
                with s.trava: x = s.falas.pop(0) if s.falas else None
                if x: s._fala(x[0]); continue
                if s.saindo: break
                if s.meio and s.t() - s.meio_t > s.MEIO: s._solta_meio()
                if s.mudo: s.estado("mudo"); s.fim.wait(0.25); s.emite({"t": "vivo"}); continue
                s.estado("ouvindo", s.meio); f, quem = s.io["ouve"](6, s._nivel, s._parou, lambda: s.estado("entendendo"))
                s.emite({"t": "vivo"})
                if f and quem == "outro": s.emite({"t": "nota", "x": "Ouvi outra voz e deixei passar."})
                elif f: s.disse(f)
                elif s.t() - s.ouvi_em > s.QUIETO and not s.fazendo: s.motivo = "Ficou quieto por 5 minutos, então parei de ouvir."; break
        finally:
            s.fim.set(); s.io["fecha"](); s.emite({"t": "acabou", "x": s.motivo})

    # o que fazer com cada fala
    def disse(s, f, digitou=False):
        with s.trava:
            s.ouvi_em = s.t(); f = f.strip()
            if s.code and not digitou: f = do_code(f, s._tem_shad())
            if s.meio: f = s.meio + " " + f[:1].lower() + f[1:]; s.meio = ""
            s.ouvi = f.strip(" .!"); s.emite({"t": "ouvi", "x": f}); fila = [i for i in s.lista if i["e"] == "fila"]; o, d = entende(f, bool(s.fazendo), bool(s.pede), s.perguntei, len(fila))
            if o == "pedido" and _PENDE.search(limpo(f)) and len(limpo(f).split()) > 1: s.meio, s.meio_t = f, s.t(); return  # parou no meio da frase: espera o resto
            if o == "duvida" and digitou: o, d = "pedido", {"x": f, "como": "novo"}
            if o not in ("nada", "duvida"): s.perguntei = False
            getattr(s, "_o_" + o)(d)
    def _tem_shad(s):
        try: return bool(s.shad(s.conversa))
        except Exception as e: print("[conversa] projeto:", type(e).__name__); return False
    def _solta_meio(s):
        with s.trava: f, s.meio = s.meio, ""; o, d = entende(f, bool(s.fazendo), False, True); s._o_pedido(d if o == "pedido" else {"x": f, "como": "novo"})
    def _o_nada(s, d): pass
    def _o_duvida(s, d):
        if s.pede: s.diz("Não entendi. Pode, ou não?", "pede"); return
        s.emite({"t": "nota", "x": f"Ouvi só \"{s.ouvi}\" e não entendi. Fala de novo?"})
    def _o_tchau(s, d): s.despede("Beleza, parei de ouvir." + (" O que está andando continua, e o resultado fica na conversa." if s.fazendo else ""))
    def despede(s, x): s.falas = [(x, "fala")]; s.saindo = True
    def _o_cala(s, d): s.cala.set(); s.falas = [f for f in s.falas if f[1] == "pede"]
    def _o_repete(s, d): s.diz(s.ultima or "Ainda não falei nada.")
    def _o_aqui(s, d): s.diz("Tô aqui, pode falar.")
    def _o_obrigado(s, d): s.diz("Por nada.")
    def _o_como(s, d):
        i, fila = s.fazendo, [x for x in s.lista if x["e"] == "fila"]
        if s.pede: s.diz("Tô esperando você responder: " + s.pede["titulo"], "pede"); return
        r = (f"Tô em: {s.passo}. " if s.passo else f"Tô fazendo: {curto(i['x'])}. ") + f"Faz {_tempo(s.t() - i['t'])}." if i else "Terminei tudo."
        s.diz(r + (f" Depois tem {len(fila)}: " + ", e ".join(curto(x["x"], 6).rstrip("…") for x in fila[:3]) + "." if fila else ""))
    def _o_sim(s, d): s._decide("sim", "Beleza.")
    def _o_nao(s, d): s._decide("nao", "Tá, não faço isso.")
    def _decide(s, r, x):
        p, s.pede = s.pede, None
        if p: s.falas = [f for f in s.falas if f[1] != "pede"]; caixa.decide(p["id"], r); s.diz(x, "aviso")
    def _o_para(s, d):
        s.cala.set(); i = s.fazendo; s.falas = []
        if i: s._larga(); s.diz("Parei." + (" Vou pra próxima da lista." if any(x["e"] == "fila" for x in s.lista) else ""))
        elif fila := [x for x in s.lista if x["e"] == "fila"]: fila[-1]["e"] = "tirado"; s.mostra(); s.diz("Tirei da lista.")
    def _larga(s):
        i = s.fazendo
        if i: i["e"] = "parado"; s.pede = None; s.para_(s.conversa); s.mostra()
    def _o_troca(s, d): s.cala.set(); s.falas = []; s._larga(); s._poe(d, 0); s.diz("Parei. Vou nessa.", "aviso")
    def _o_limpa(s, d):
        n = 0
        for i in s.lista:
            if i["e"] == "fila": i["e"] = "tirado"; n += 1
        s.mostra(); s.diz("Limpei a lista." if n else "A lista já está vazia.")
    def _o_tira(s, d):
        fila = [x for x in s.lista if x["e"] == "fila"]; i = None
        if isinstance(d, int): i = fila[d] if -len(fila) <= d < len(fila) else None
        else: q = fontes.raizes(d); i = max(fila, key=lambda x: len(q & fontes.raizes(x["x"])), default=None); i = i if i and q & fontes.raizes(i["x"]) else None
        if i: i["e"] = "tirado"; s.mostra(); s.diz(f"Tirei: {curto(i['x'], 6).rstrip('…')}.")
        else: s.diz("Não achei esse na lista.")
    def _o_pedido(s, d):
        x, como, i = d["x"], d["como"], s.fazendo; novo = bool(i) and s.t() - i["t"] < s.NOVO
        if i and (como == "corrige" or como == "junta" and novo):
            if s.code and (p := s.agora_de(s.conversa)): p.recado(x); i["mais"].append(x); s.mostra(); s.diz("Beleza, já entra nisso.", "aviso"); return
            tudo = i["x"] + ", " + x[:1].lower() + x[1:] if como == "junta" else x; s._larga(); s.cala.set(); s._poe(tudo, 0); return
        fila = [k for k, y in enumerate(s.lista) if y["e"] == "fila"]; s._poe(x, 0 if como == "frente" else None)
        if i: s.diz("Faço esse logo em seguida." if como == "frente" and fila else "Anotei. Faço assim que acabar o de agora." if not fila else f"Anotei. São {len(fila) + 1} na lista.", "aviso")
    def _item(s, x, e="fila"): s.n += 1; return {"id": s.n, "x": x, "e": e, "mais": [], "t": s.t()}
    def _poe(s, x, onde=None):
        i = s._item(x); fila = [k for k, y in enumerate(s.lista) if y["e"] == "fila"]; s.lista.insert(fila[0] if onde == 0 and fila else len(s.lista), i); s.mostra(); return i

    # fazer
    def _anda_fila(s):
        with s.trava:
            if s.fazendo or s.meio: return
            i = next((x for x in s.lista if x["e"] == "fila"), None)
            if not i or s.conversa and s.agora_de(s.conversa): return  # ainda fechando a de antes
            i.update(e="fazendo", t=s.t()); s.passo = ""
            try: s.conversa, p = s.manda(i["x"], s.conversa)
            except Exception as e:
                i["e"] = "erro"; s.mostra(); s.diz(str(e) if type(e).__name__ == "Erro" else "Deu ruim e eu não consegui começar esse."); return
            s.emite({"t": "pedido", "id": s.conversa, "x": i["x"]})
            if s.code and not any(f[1] == "resposta" for f in s.falas): s.diz(s.VOU[s.vou % len(s.VOU)], "aviso"); s.vou += 1
            s._segue(p, i)
    def _segue(s, p, i):
        if i not in s.lista: s.lista.append(i)
        s.fazendo = i; s.mostra(); threading.Thread(target=s._acompanha, args=(p, i), daemon=True, name="conversa-acompanha").start()
    def _acompanha(s, p, i):
        fim = [None]
        def ve(d):
            t = d["t"]
            if t == "etapa": s.passo = s.passo if s.passo and re.match(r"Pensando|Já vou", d["x"]) else d["x"]  # "Pensando no próximo passo" não diz nada pra quem pergunta
            elif t == "passo" and isinstance(d.get("p"), dict): s.passo = d["p"].get("x") or s.passo
            elif t == "pede": s.pede = {"id": d["id"], "titulo": d["titulo"]}; s.diz(pra_falar(d["titulo"], 200) + (" O detalhe está na tela." if d.get("detalhe") else "") + " Pode?", "pede")
            elif t == "pediu" and s.pede and s.pede["id"] == d["id"]: s.pede = None; s.falas = [f for f in s.falas if f[1] != "pede"]
            elif t == "fim": fim[0] = d["m"]
        try: p.assiste(ve)
        except Exception as e: print("[conversa] acompanhar:", type(e).__name__)
        with s.trava:
            m = fim[0] or {}; ex = m.get("extra") or {}; largado = i["e"] == "parado"; s.pede = None
            if not largado: i["e"] = "erro" if ex.get("erro") or not m else "parado" if ex.get("parou") else "feito"
            for x in reversed(p.pega_recados()): s._poe(x, 0)  # falou na última hora e não deu tempo de entrar: vira o próximo
            s.fazendo = None; s.passo = ""; s.mostra()
            if largado or ex.get("parou"): return
            prox = next((x for x in s.lista if x["e"] == "fila"), None); s.diz((pra_falar(m.get("texto") or "", 240 if s.code else 420) or "Pronto.") if m else "Deu ruim aqui dentro e eu não terminei esse.", "resposta")
            if prox: s.diz(f"Agora: {curto(prox['x']).rstrip('…')}.", "resposta")

    # os botões da tela
    def botao(s, o, d):
        with s.trava:
            if o == "fim": s.motivo = ""; s.cala.set(); s.fim.set()
            elif o == "mudo": s.mudo = bool(d.get("v")); s.ouvi_em = s.t()
            elif o == "cala": s._o_cala(None)
            elif o == "para": s._o_para(None)
            elif o == "diz": s.disse(str(d.get("x") or "")[:20_000], True)
            elif o in ("tira", "sobe"):
                i = next((x for x in s.lista if x["id"] == d.get("id") and x["e"] == "fila"), None)
                if i and o == "tira": i["e"] = "tirado"
                elif i: s.lista.remove(i); k = next((k for k, y in enumerate(s.lista) if y["e"] == "fila"), len(s.lista)); s.lista.insert(k, i)
                s.mostra()
            else: return False
            return True


AGORA, _T = [None], threading.Lock()
def comeca(v):
    """Uma conversa por vez: o microfone é um só. Começou outra, a de antes encerra."""
    with _T:
        a = AGORA[0]
        if a: a.motivo = "Você começou outra conversa ao vivo."; a.cala.set(); a.fim.set()
    fim = time.time() + 6
    while AGORA[0] is a and a and time.time() < fim: time.sleep(0.05)
    AGORA[0] = v
    try: v.roda()
    finally:
        if AGORA[0] is v: AGORA[0] = None
