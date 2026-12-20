"""Pedidos de captura por voz: clipar, gravar, parar e marcar. Entende pelo sentido (verbo + o quê), não por frase decorada.
Só diz QUAL ação é; a tecla continua sendo a que a pessoa cadastrou no launcher. As trocas do reconhecimento ("clipe" vira "pipe",
"clipa isso" vira "que para isso") foram medidas com frases faladas e só valem em contexto que não deixa dúvida."""
import re

_CL = r"(?:clipes?|clips?|clipezinho|clipezao|clipada|clipagem|replay|replays|instant replay|highlights?|melhor momento|melhores momentos)"
_CLX = r"(?:clipes?|clips?|cliper|pipe|pipi|peep|peepe|peeper|pib|pnipe|pinpe|kipe|kip|keep|cripe|kitter)"  # como "clipe" sai escrito
_LANCE = r"(?:jogada|julgada|jogadinha|jogadona|play|lance|kill|kills|abate|round|rodada|cena|momento|gol|golaco|ace|clutch|parte|pedaco|bala|tiro|headshot|final|partida|treta|risada|susto|bug)"
_ESSE = r"(?:ess[ae]|est[ae]|aquel[ae]|[oa]|um|uma|minha|meu|dess[ae]|sua)"
_TEMPO = r"(?:(?:os |as |uns |esses )?(?:ultim[oa]s? )?(?:\w+ |\w+ e \w+ )?(?:segundos?|segundinhos?|minutos?|minutinhos?|min|seg))"
_ULT = r"(?:(?:os |as |o |a |esses )?ultim[oa]s?(?: \w+| \w+ e \w+)?(?: (?:segundos?|segundinhos?|minutos?|minutinhos?))?)"
_V_SALVA = r"(?:salv\w*|guard\w*|captur\w*|registr\w*|peg\w*|arquiv\w*|save|capture)"
_V_FAZ = r"(?:faz|faca|fazer|fa|tir\w*|cri\w*|ger\w*|da|de|dar|mand\w*|solt\w*|rend\w*|bot\w*|coloc\w*|mete|quero|queria|quer|preciso de|make|get)"
_CLIPA = r"(?:clip[ae]r?|clipou|clipem|clipava|clipando|clip|clipo|kipa|kipe|clipo)"
_FIM = re.compile(r"(?: (?:ai|ae|agora|ja|logo|rapido|rapidao|rapidinho|por favor|pfv|pf|mano|cara|vei|veio|velho|parceiro|irmao|bro|pra mim|para mim|pra gente|pra nos|pra eu ver depois|pra ver depois|pra depois|isso ai|isso aqui|aqui|la|urgente|correndo|please|now|de novo|outra vez|tambem|no medal|com o medal|pelo medal|na nvidia|no shadowplay|no xbox|no game bar|na steam|no steam|na amd|no radeon))+$")
_COMECO = re.compile(r"^(?:(?:ei|hey|ok|opa|fala|eae|e ai|ai|nossa|caraca|caralho|mano|cara|vei|boa|por favor|pfv|rapido|corre|agora|jarvis|entao|olha|tu|voce|vc|eu|me|ve se|da pra|tem como|consegue|pode|poderia|quero que|quero que voce|preciso que|preciso que voce|faz favor|faz o favor de|que|vai|bora|vamos|vamo) )+(?=\S)")

def _f(p, t): return re.fullmatch(p, t) is not None

def acao(texto, jogo=False):
    """"clipar", "gravar", "parar", "marcar" ou None. Recebe a frase já sem acento e em minúsculas.
    jogo: com jogo na tela, "salva isso" só pode ser o clipe."""
    bruto = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", texto)).strip()
    if not bruto or len(bruto.split()) > 14: return None
    if _f(r"(?:e )?(?:o )?que para isso(?: ai| agora)?|que me tem isso|que pinico|tipa d?isso|tipe isso(?: ai)?|kip(?:a|em) isso", bruto): return "clipar"  # "clipa isso"
    sem_fim = _FIM.sub("", bruto).strip()
    bruto = re.sub(r"^(salv[aeo]) se (?=a |o |aqui|\w+ $|\w+$)", r"\1 ", bruto)  # "salva-se a jogada"
    if jogo and _f(r"(?:salv|guard)\w* (?:isso|isto|essa|esse)(?: (?:ai|aqui|agora))*", bruto): return "clipar"
    for t in dict.fromkeys((bruto, sem_fim, _COMECO.sub("", bruto).strip(), _COMECO.sub("", sem_fim).strip())):
        r = _uma(t) if t else None
        if r: return r
    # "que jogada absurda, clipa isso", "não acredito, salva o clipe": o pedido veio no fim
    if len(bruto.split()) >= 3 and not re.match(r"(?:toc|abr|ouv|escut|pesquis|procur|assist|ver|bot|coloc|qual|quem|quando|como|onde|por que|o que|manda|digit|escrev|anot|lembr|me lembr)\w*\b", bruto):
        m = re.search(rf"(?:^| )({_CLIPA}(?: (?:isso|essa|esse|that|it))?|salva (?:o|esse) clipe)$", sem_fim)
        if m and not re.search(r"\bnao (?:precisa |quero |e pra )?(?:clip|salv)", bruto) and re.search(r"clip", m.group(1)) and not _f(r".*\b(?:um|uma|o|a|do|da|no|na|de|pro|esse|novo) clipe?", sem_fim.replace("salva o clipe", "")): return "clipar"
    return None

def _uma(t):
    # ---- parar vem antes de gravar: "para de gravar" tem os dois verbos
    GRAV = r"(?:gravar|gravando|gravacao|gravacoes|filmar|filmando|filmagem|rec|recording|record)"
    if _f(rf"(?:(?:ja |pode |ja pode )*(?:par\w*|encerr\w*|termin\w*|finaliz\w*|acab\w*|chega|cort\w*|interromp\w*|conclu\w*|stop|end|finish|deslig\w*|desativ\w*|fech\w*|cancel\w*) (?:de |a |da |com a |minha |essa |the )?{GRAV}(?: (?:a tela|da tela|o jogo|do jogo|a partida|da partida|tudo|isso))?)", t): return "parar"
    if _f(r"(?:salv\w*|guard\w*) (?:a |essa |minha )?gravacao|(?:fim|final) d[ae] gravacao|des(?:vi\w*|enhe|lie|linga) (?:d?a )?gravacao|ja (?:gravou|gravei)(?: tudo)?(?: pode parar)?|(?:ta bom |ja deu |deu )(?:de )?gravar", t): return "parar"
    # ---- marcar
    ONDE = rf"(?:isso|isto|{_ESSE} (?:{_LANCE}|jobada|ponto|instante|hora|tempo|minuto|segundo|lugar)|aqui|ai|esse|essa|this|that|it|o tempo|o ponto|na timeline|na linha do tempo|na gravacao|no video)"
    if _f(rf"(?:marc[ae]|marcar|marquem?|marcou|bookmark|mark)(?: {ONDE})*", t): return "marcar"
    if _f(rf"(?:(?:coloc|coloqu|bot|poe|ponh|adicion|add|cri|faz|fac|deix|crav|insir|inser|salv|drop)\w* )?(?:(?:um|uma|o|a|esse|mais um|outro|novo) )?(?:marcador|marcadorzinho|marcacao|bookmark|marker|marquinha|cador)(?: {ONDE}| na jogada| nesse momento| nessa jogada| nessa parte)*", t): return "marcar"
    # ---- clipar
    ALVO = rf"(?:isso|isto|tudo(?: isso)?|essa|esse|that|this|it|ela|ele|{_ESSE} (?:\w+ )?{_LANCE}|{_ULT}|{_TEMPO}|o que (?:acabou de |acaba de )?(?:acontec\w*|rol\w*|eu fiz|fiz|ele fez|foi isso|passou)|(?:ess[ae]|isso) (?:ai|aqui)|que (?:foi )?(?:insano|foda|absurdo))"
    if _f(rf"{_CLIPA}(?: (?:pra|para) (?:mim|gente))?(?: {ALVO})*(?: {_LANCE})?", t): return "clipar"
    if _f(rf"(?:(?:{_V_SALVA}|{_V_FAZ}) )?(?:(?:mais |so |ai )?(?:um|uma|o|a|os|esse|essa|este|meu|minha|outro|outra|novo|nova|the|that|this|a) ){{0,2}}(?:nov[oa] |ultim[oa] |bel[oa] )?{_CL}(?: (?:d?isso|d?ess[ae](?: {_LANCE})?|d[ao] {_LANCE}|{_TEMPO}|de {_TEMPO}|{_ULT}|d[oae]s? {_ULT}|novo|nova))*", t):
        return None if _f(r"(?:clipes|clips|replays?|highlights?|melhor(?:es)? momentos?)|(?:mand|bot|coloc|solt)\w* .*|(?:quero|queria|quer) (?:o |a |os |um )?(?:clipes?|clips)|(?:um |o |esse |uma )?(?:play|lance)", t) and not _f(r"quero (?:um |esse )clipe(?: .*)?", t) else "clipar"
    if _f(rf"{_V_SALVA} (?:{_ESSE} (?:\w+ )?{_LANCE}|{_ULT}|{_TEMPO}|o que (?:acabou de |acaba de )?(?:acontec\w*|rol\w*|eu fiz|passou)|o video d[ae]ss[ae] {_LANCE})", t): return "clipar"
    if _f(r"captur\w* (?:isso|isto|n?isso|tudo|esse|essa|that)|capturem isso", t): return "clipar"
    if _f(rf"(?:b?rav[ao]|grav\w*|film\w*) (?:o )?que (?:acabou de |acaba de )?(?:acontec\w*|rol\w*|eu fiz|passou)|(?:grav\w*|film\w*) (?:{_ULT}|{_ESSE} (?:lance|jogada|kill|clutch|ace|gol|cena) (?:que )?(?:passou|passada|agora|de agora)?)", t): return "clipar"  # gravar o que JÁ aconteceu é clipe
    if _f(rf"(?:ess[ae]|isso|esta|ess[ae] {_LANCE}|ess[ae] ai|ela)(?: (?:ai|aqui|foi|ai foi))? (?:merec\w*|val\w*|pede|tem que virar|tem que ir pro|vira|vai pro|virou|da|deu)(?: (?:um|uma|o|ate|demais|muito))? (?:clipe|clip|cliper|cripe|clipada|replay|highlight)", t): return "clipar"
    if _f(rf"(?:nao )?(?:perde|perca|deixa passar|esquece|esqueca)(?: de)? (?:ess[ae]|o|clipar) ?(?:clipe|{_LANCE}|isso)?", t) and re.match(r"nao ", t) and re.search(rf"clip|{_LANCE}", t): return "clipar"
    # como o reconhecimento escreve "clipe": só com o verbo certo antes
    if _f(rf"(?:faz|faca|tir\w*|salv[aeo]|cri[ae]|nov[oa]|peg\w*|guard\w*|quero|mais|outro) (?:(?:um|o|esse|meu|outro) )?{_CLX}", t) and not _f(r"(?:quero|peg\w*|mais|outro|faz|cri[ae]) (?:(?:um|o|esse|meu|outro) )?(?:keep|kip|pipi|pib)", t): return "clipar"
    # ---- gravar
    O_QUE = r"(?:a tela|minha tela|tela|a partida|essa partida|esta partida|a proxima partida|minha gameplay|a gameplay|gameplay|o gameplay|meu gameplay|o jogo|meu jogo|esse jogo|jogo|tudo|o round|esse round|a live|minha jogatina|a jogatina|a sessao|screen|the game|my screen|gameplay|video da tela|um video da tela|um video do jogo|o video do jogo|a partida toda|a partida inteira|o jogo todo)"
    if _f(rf"(?:grava|grave|gravar|gravem|filma|filme|filmar|record|rec)(?: {O_QUE})?|(?:bravo|brava) (?:a partida|minha gameplay|o jogo|a tela)|trava a partida|grava minha (?:line|linha|game) (?:play|please)", t): return "gravar"
    if _f(rf"(?:comec\w*|comeca|inici\w*|inici|lig\w*|lida|ativ\w*|bot\w*|coloc\w*|coloqu\w*|poe|ponh\w*|volt\w*|deix\w*|abr\w*|faz|faca|fazer|retom\w*|start|begin|turn on|quero|pode)(?: (?:a|pra|para|uma|a fazer|the|minha|o modo|modo|nova))* {GRAV}(?: (?:{O_QUE}|d[aeo] {O_QUE[3:-1].replace('a tela|', 'tela|a tela|', 1)}|agora))?", t): return "gravar"
    if _f(r"(?:modo |nova |start )?(?:gravacao|recording)|(?:ja |vai |fica |segue )(?:gravando|filmando)", t): return "gravar"
    return None

CLASSE = (("clipar", r"clip|replay"), ("marcar", r"marc|bookmark"), ("gravar", r"grav|film|rec\b"))
NOME = {"clipar": "clipa", "gravar": "grava", "parar": "para de gravar", "marcar": "marca"}
def classe_do_atalho(frase):
    """Que ação um atalho cadastrado faz, pelo que a pessoa escreveu nele ("clipa|clipe|salva o clipe" = clipar)."""
    return next((a for a, p in CLASSE if re.search(p, frase)), None)
