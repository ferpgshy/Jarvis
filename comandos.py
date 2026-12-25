"""Texto falado -> lista de (acao, args). Só regra, zero token. None = manda pro cérebro."""
import re, unicodedata
import chat_jarvis, musica, relogio, resumo_dia, sensores, notas, transferencia, arquivos, organiza, diario, mensagem, spike, discord_local, verbos, relato, vigia

NUM = {"zero":0,"um":1,"uma":1,"dois":2,"duas":2,"tres":3,"quatro":4,"cinco":5,"seis":6,"sete":7,"oito":8,"nove":9,
       "dez":10,"onze":11,"doze":12,"treze":13,"catorze":14,"quatorze":14,"quinze":15,"dezesseis":16,"dezessete":17,"dezoito":18,"dezenove":19,"vinte":20,"trinta":30,"quarenta":40,"cinquenta":50,"sessenta":60,"setenta":70,
       "oitenta":80,"noventa":90,"cem":100,"meia":30}

# "nada" dito de qualquer jeito é pra ele ficar quieto. O ouvido às vezes põe uma palavra a mais ("pra nada", "você nada") e a IA respondia inventando assunto
NADA = (r"(?!(?:por|pra|para|o) que\b)(?:(?:dai|ai|eu|e|eh|ah|oh|hum|ta|to|tava|entao|mas|nao|era|foi|olha|po|opa|ih|ei|ops|mano|cara|vei|oi|jarvis|pra|para|por|de|ne|na verdade|verdade|disse|falei|falo|digo|falando|dizendo|pedi|pedindo|quero|queria|quis|preciso|"
        r"precisa|precisava|precisando|chamei|so|ja|que|isso|mais|agora|hoje|por enquanto)\s+){0,6}(?:nada|na da)(?:\s+(?:nao|nada|mesmo|demais|disso|ai|agora|hoje|por enquanto|ta|po|mano|cara|vei|velho|parceiro|jarvis|com voce|com vc|pra voce|pra vc|de voce)){0,4}|(?:(?:e|ah|jarvis)\s+)?(?:voce|vc) nada(?: nao)?")
NAO_E_COM_ELE = (r"(?:(?:eu|jarvis|mano|cara|ah|oi)\s+){0,2}nao (?:te chamei|(?:falei|disse|chamei|e|era|foi|(?:to|tava|estou|estava) falando) (?:nada )?(?:com |pra |para )?(?:voce|vc|contigo|ti|ninguem))(?: nao| jarvis| mano| cara){0,2}|"
                 r"(?:eu )?(?:to|tava|estou|estava) falando (?:sozinh[oa]|com (?:outr[oa](?: pessoa)?|alguem|el[ea]s?|(?:o |a )?(?:meu|minha|um|uma) \w+))")
# "cala a boca", "fica quieto", "ninguém te chamou", "por que você respondeu?": é pra ele parar, calado. A IA respondia, ou ele dizia "Não entendi. Fala de novo?"
_VC = r"(?:voce|vc|tu|ce|o jarvis)"
_ENFEITE_CALA = (r"(?:jarvis|mano|cara|vei|velho|po|poxa|porra|caralho|cacete|merda|droga|caramba|que (?:saco|inferno|merda|porra|droga|chato|coisa chata)|af+|ah|ai|ae|oh|o|e|ei|meu|meu deus(?: do ceu)?|pelo amor de deus|ja|logo|agora|de uma vez|por favor|pfv|"
                 r"um (?:pouco|pouquinho|minuto|instante|segundo)|vai|ta|ne|entao|mas|nossa|(?:seu |sua )?(?:chat[oa]|maluc[oa]|doid[oa]|robo|praga|idiota|burr[oa]|inferno|desgracad[oa])|serio|(?:eu )?(?:ja )?(?:falei|disse|mandei)(?: pra)?|(?:voce |vc )?(?:pode|quer|consegue|da pra)|quero que (?:voce|vc)|faz favor(?: de)?)")
CALA = re.compile(rf"(?:se |te )?cal(?:a|e|ar|em)(?:[ -](?:se|te))?|cal(?:a|e|ar|em) ?(?:(?:a|essa|esta|sua|tua) ){{0,2}}boca|calaboca|cala a bo[ck]|(?:(?:fica|fique|ficar|continua|to pedindo) )?(?:(?:bem|mais) )?(?:calad|quiet|caladinh|quietinh)[oa]|"
                  rf"(?:fica|fique|ficar) (?:n[ao] (?:sua|tua|seu canto|teu canto)|de (?:boa|bico (?:fechado|calado)|boca (?:fechada|calada))|em silencio)|(?:(?:faz|faca|fazer|quero|um) )?silencio|sh+|ps+(?:iu|i+)|xi+u*|"
                  rf"fech(?:a|e|ar) (?:(?:a|o|essa|esse|sua|seu|tua|teu) ){{0,2}}(?:boca|bico|matraca)|(?:bico|boca) (?:calad|fechad)[oa]|"
                  rf"(?:para|pare|parar|chega|ja chega|parou) (?:de|com) (?:me |se )?(?:fal(?:ar|acao)|respond(?:er|endo)|convers(?:ar|a|inha)|tagarel(?:ar|ice)|meter|intrometer|papo|dar palpite|ler|encher(?: o saco)?)(?: (?:sozinho|toda hora|sem eu (?:te )?(?:chamar|pedir)|comigo|demais|tanto|mais))?|"
                  rf"nao (?:fal[ae]|respond[ae]|se met[ae]|se intromet[ae]|(?:precis(?:a|ava)|era pra|e pra)(?: {_VC})?(?: ter)? (?:fal(?:ar|ado)|respond(?:er|ido)))(?: (?:mais|nada|mais nada|nao|comigo))?|"
                  rf"(?:(?:mas|e) )?(?:quem|ninguem)(?: (?:foi|e))?(?: que)? (?:te |lhe )?(?:cham(?:ou|a)|pergunt(?:ou|a)|falou com|(?:ta|tava|esta|estava) falando com|pediu)(?: (?:nada|{_VC}|(?:nada )?(?:pra|com) {_VC}|(?:a )?sua opiniao))?(?: aqui| nao)?|"
                  rf"(?:eu )?nao te (?:chamei|perguntei|pedi)(?: (?:nada|pra (?:falar|responder)|nao))?|(?:eu )?nao (?:pedi|quero) (?:(?:a )?sua opiniao|resposta)|(?:isso )?(?:nao )(?:e|era|foi) (?:com|pra|para) (?:{_VC}|ti|contigo)(?: nao)?|nao e da sua conta|"
                  rf"(?:por ?que|pq)(?: (?:foi|e))?(?: que)? (?:{_VC} )?(?:me |ja |se |ta |esta |tava |estava ){{0,2}}(?:respond(?:eu|endo|e)|fal(?:ou|ando)|met(?:eu|endo)|intromet(?:eu|endo)|acord(?:ou|ado)|ativ(?:ou|ado)|apareceu)(?: comigo)?"
                  rf"(?: (?:do nada|sozinho|a toa|agora|sem eu (?:te )?chamar|sem ninguem (?:te )?chamar|se (?:eu nao|ninguem) (?:te )?(?:chamei|chamou|falei com {_VC}|falou com {_VC}|perguntei|perguntou)(?: nada)?))?")
_SOBRE_A_FRASE = re.compile(r"\b(?:o que (?:significa|quer dizer|e)|quem (?:canta|disse|falou)|como (?:se )?(?:diz|fala|escreve)|traduz\w*|significado|qual (?:e )?a (?:musica|traducao))\b")
# o que pode vir junto: só reclamação dele ("por que ele respondeu?", "você é muito chato"). Qualquer outra coisa é pedido, e pedido não se joga fora
_RECLAMA = re.compile(r"(?=.*\b(?:respond\w*|fal(?:ei|ou|ando|o)|cham(?:ei|ou|ando)|acord\w+|aparec\w+|ouvi\w*|escut\w+|met\w+|voce|vc|tu|jarvis)\b)(?:e |mas |ai |entao |olha |nossa |caramba |porra |mano |cara )*(?:por ?que|pq|como assim|quem|ninguem|voce|vc|tu|(?:o |esse )?jarvis|ele|eu (?!quero|queria|preciso|pedi pra|gostaria)|nao (?:te|aguento|era|foi|e|to|tava|falei|chamei)|(?:to|tava|estou|estava) falando|ta)\b.*")
def _so_o_miolo(p):
    ant = None; p = todo = norm(p).strip()
    while p != ant:
        ant = p
        if CALA.fullmatch(p): return p
        p = re.sub(rf"^{_ENFEITE_CALA}(?:\s+|$)", "", p)
        if not CALA.fullmatch(p): p = re.sub(rf"(?:^|\s+){_ENFEITE_CALA}$", "", p)
    return p if not p or re.fullmatch(NAO_E_COM_ELE, p) else todo
def manda_calar(texto):
    """"cala a boca, Jarvis!", "por que ele respondeu? fica quieto", "não era com você, cala a boca" -> True.
    "toca Cala a Boca", "para de falar, abre o Discord", "ele falou: cala a boca" -> False."""
    if re.search(r"(?i)\b(?:falou|disse|gritou|falei|fala|diz|fale|diga|falar|dizer)\s*[:,\"“']", texto) and not re.search(r"(?i)\bjarvis\b[\s.,!?]*$", texto): return False
    ps = [x for x in (_so_o_miolo(p) for p in re.split(r"[.,;:!?…]+|\s+(?:e|entao|então)\s+(?=(?:cala|cale|fecha|fica|para de|pare de)\b)", texto)) if x]
    e = [bool(CALA.fullmatch(p) or re.fullmatch(NAO_E_COM_ELE, p)) for p in ps]
    if not any(e): return False
    if all(e): return True
    if not re.search(r"(?i)[.!?…]\s*\w+(?:\s+jarvis)?\W*$|jarvis\W*$", texto): e = [x and not re.fullmatch(r"(?:cal|quiet|silenc|sh|ps|xi)\w*", p) for x, p in zip(e, ps)]  # "saiu pela metade, calada": palavra solta no fim de uma frase não é ordem
    if not any(e): return False
    resto = [p for p, x in zip(ps, e) if not x]
    if any(_SOBRE_A_FRASE.search(p) or not _RECLAMA.fullmatch(p) for p in resto): return False
    return not any((r := um(p) or _outro_verbo(p)) and r[0] not in ("parar", "responder", "cancelar") for p in resto)  # junto veio um pedido de verdade: vale o pedido

# o nome dele no fim só está chamando: "abre o Spotify, Jarvis" abria "spotify jarvis", e "quem descobriu o Brasil, Jarvis?" virava "Não entendi"
_NOME_NO_FIM = re.compile(r"^(?P<a>.*[^\s,;.!?…-])(?P<p>[\s,;.!?…-]+)jarvis(?P<f>[\s,;.!?…]*)$", re.I | re.S)
_E_DELE = re.compile(r"(?:o|a|os|as|do|da|de|pro|pra|para|no|na|ao|com|sem|e|eh|sou|foi|ser|esse|este|aquele|ess[ea]|meu|seu|ou|que|quem|sobre|chamad[oa]|nome|pasta|arquivo|projeto|site|app|aplicativo|programa|jogo|personagem|filme|musica|som|rap|tema|playlist|canal|video|voz|assistente|amigo|palavra|"
                     r"ei|hey|oi|ola|opa|salve|fala|eai|iai|dia|tarde|noite|tchau|obrigad[oa]|valeu|(?:deslig|encerr|fech|desativ|finaliz|atualiz|instal|dorm|durm|descans|reinici|abr|mostr|escond|minimiz|maximiz|cham|toc|toqu|pesquis|procur|busc|digit|escrev|lig)(?:a|e|o|ar|er|ir|ue|uei|ou|em|am|ando|indo)?|mat(?:a|e|ar))")
_SO_NELE = re.compile(r"(?:(?:pode|agora|ja|vai|entao|ei|hey|ok) )*(?:(?:deslig|encerr|fech|desativ|finaliz|atualiz|reinici|abr|mostr|escond|minimiz|cham)\w*|oi|ola|ei|hey|opa|salve|fala|eai|e ai|tchau|(?:bom|boa) (?:dia|tarde|noite))")
def sem_nome(texto):
    """"abre o spotify, Jarvis!" -> "abre o spotify!". "desliga o Jarvis", "bom dia, Jarvis" e "abre a pasta Jarvis" ficam como estão."""
    m = _NOME_NO_FIM.match(texto or "")
    if not m: return texto
    a = norm(m.group("a")); ps = a.split()
    if not ps or resumo_dia.regra(norm(texto)) or _SO_NELE.fullmatch(a): return texto  # "voltei, Jarvis" e "desliga, Jarvis" são com ele mesmo
    if re.match(r"(?:digit|escrev)\w* (?!(?:(?:um|uma) \w+ )?(?:pro|pra|para)\b)", a): return texto  # "escreve bom dia, Jarvis": pode ser parte do texto
    if not m.group("p").strip() and (_E_DELE.fullmatch(ps[-1]) or len(ps) < 2 and not CALA.fullmatch(a)): return texto  # sem vírgula, "abre a pasta Jarvis" é o nome da pasta
    return m.group("a") + ("?" if "?" in m.group("f") else "")

def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", t)
    return re.sub(r"\s+", " ", re.sub(r"[^\w%\s.+#-]|\.(?=\s|$)", " ", t)).strip()

def numero(t):
    m = re.search(r"\d+", t)
    if m: return int(m.group())
    achados = [NUM[p] for p in t.split() if p in NUM]
    return sum(achados) if achados else None

MODOS_AR = (("vent", "FAN"), ("sec|desumid|dry|umidade", "AIR_DRY"), ("quent|aquec|calor|heat|esquent", "HEAT"), ("fri|gel|resfri|esfri|refriger|cool", "COOL"), ("auto", "AUTO"))

def _hora_do_dia(t):
    """"as 23", "as 7 da manha", "as 10 da noite", "as seis e meia", "as 23h30" -> minutos desde meia-noite."""
    m = re.search(r"\bas (\d{1,2}|[a-z]+)(?:\s*h(?:oras?)?)?(?:\s*(?:e\s*)?(?!d[ae]\b)(\d{1,2}|meia|[a-z]+))?(?:\s*(?:da|de)\s*(manha|tarde|noite|madrugada))?\b", t)
    if not m: return None
    h = numero(m.group(1)); mi = 30 if m.group(2) == "meia" else (numero(m.group(2)) if m.group(2) and m.group(2) not in ("da", "de") else 0) or 0
    if h is None or h > 23 or mi > 59: return None
    if m.group(3) in ("tarde", "noite") and h < 12: h += 12
    return h * 60 + mi

_SOBE, _DESCE = r"aument\w*|sob[ea]\w*|sub(?:a|ir|indo)|elev\w*|levant\w*|esquent\w*|aquec\w*", r"abaix\w*|baix(?:a|e|ar|ando)|diminu\w*|reduz\w*|desc[ea]\w*|esfri\w*|resfri\w*|gel[ae]r?|refresc\w*|refresqu\w*"
_QUENTE, _FRIO = r"quent\w*|morn\w*|calor", r"fri[oa]\w*|gelad\w*|fresc[oa]\w*|fresqu\w*"
_NEUTRO = r"deix\w*|coloc\w*|coloqu\w*|bot[ae]\w*|poe|por|ponh\w*|mud[ae]\w*|faz|faca|fazer|ajust\w*|regul\w*|troc\w*|troqu\w*"
_ENCHE_AR = (r"o|a|do|da|no|na|de|em|um|uma|pouco|pouquinho|tantinho|tiquinho|bocado|ainda|bem|bastante|so|favor|pra|pro|para|mim|gente|ai|agora|ja|quero|queria|quer|pode|poderia|consegue|da pra|voce|vc|esse|este|meu|nosso|jarvis|que|"
             r"fique|ficar|fica|temperatura|ar|condicionado|arcondicionado|graus?|ele|aqui|daqui|entao|ne|ta|e")
_VENTO = r"vento|ventilacao|velocidade|forca|ventilador|ventinho"
def ar_sobe_desce(t):
    """"aumente o ar-condicionado", "deixa o ar mais frio", "sobe dois graus", "aumenta o vento do ar" -> ("ar", {...}) ou None.
    Confere palavra por palavra: com qualquer uma que não seja disso ("aumenta o som do ar livre"), não é com o ar."""
    ps = re.sub(r"\s*-\s*", " ", t).split(); v = q = adj = 0; num = None; vento = neutro = forca = False
    if not ps or len(ps) > 14 or re.search(r"\b(?:no|pro|pra|para|em) (?:gel|resfri|esfri|esquent|aquec)\w*(?: |$)(?!.*\bar\b)", t): return None  # "o ar no gelar" é o modo
    for p in ps:
        if re.fullmatch(_SOBE, p): v = v or 1
        elif re.fullmatch(_DESCE, p): v = v or -1
        elif p == "mais": q = 1
        elif p == "menos": q = -1
        elif re.fullmatch(_QUENTE, p): adj = 1
        elif re.fullmatch(_FRIO, p): adj = -1
        elif re.fullmatch(r"fort\w*", p): forca, adj = True, 1
        elif re.fullmatch(r"frac[oa]\w*|fraqu\w*", p): forca, adj = True, -1
        elif re.fullmatch(_VENTO, p): vento = True
        elif re.fullmatch(_NEUTRO, p): neutro = True
        elif p not in ("um", "uma") and numero(p) is not None and num is None: num = numero(p)
        elif not re.fullmatch(_ENCHE_AR, p): return None
    grau = re.search(r"\bgraus?\b", t); no_ar = re.search(r"\b(?:ar|arcondicionado)\b", t)
    if not (no_ar or grau or (v and "temperatura" in ps)): return None
    if vento or forca:
        if re.search(r"^(?!baix)\S+ .*\bbaix\w*", t): return None  # "vento do ar baixo" é o nível, não "mais baixo"
        if not no_ar or not (v or (adj and (q or neutro or forca))) or num is not None: return None
        d = v or adj * (q or 1); return ("ar", {"cmd": "vento_mais" if d > 0 else "vento_menos"})
    if adj: d = v * adj if v and not re.search(r"\b(?:esquent|esfri|resfri|gel[ae]|aquec)", t) else adj * q if q else 0  # "aumenta o frio", "mais quente", "menos gelado"
    elif v: d = -v if q < 0 and re.search(r"\b(?:esquent|esfri|resfri|gel[ae]|aquec)", t) else v  # "esfria menos"
    else: d = q if grau else 0  # "mais dois graus no ar"
    if not d: return None
    if num is not None and num >= 10: return ("ar", {"cmd": "temp", "valor": num}) if num <= 35 and re.search(r"\b(?:em|pra|para|ate|a|no)\s+\S+(?:\s*graus?)?$", t) else None  # "aumenta o ar pra 25"
    if num is not None and (num < 1 or num != int(num)): return None
    return ("ar", {"cmd": "mais" if d > 0 else "menos", **({"valor": int(num)} if num and num > 1 else {})})

def verbo_base(t):
    """Primeira palavra no jeito que as regras usam: "aumente", "pode aumentar" -> "aumenta"; "suba" -> "sobe" ("suba o volume" abaixava)."""
    t = re.sub(r"^(?:(?:voce |vc )?(?:pode|poderia|consegue|da pra|tem como|quero|queria)(?: (?:voce|vc|que voce))? )(?=(?:aument|abaix|baix|diminu|sub|reduz|esquent|esfri|gel)\w*\b)", "", t)
    for rx, b in ((r"aument(?:e|em|ar|ando)", "aumenta"), (r"abaix(?:e|em|ar|ando)", "abaixa"), (r"diminu(?:a|am|ir|indo|e)", "diminui"), (r"sub(?:a|am|ir|indo)", "sobe"), (r"reduz(?:a|am|ir|indo)?", "diminui"), (r"esquent(?:e|ar)", "esquenta"), (r"esfri(?:e|ar)", "esfria"), (r"gel(?:e|ar)", "gela")):
        t = re.sub(rf"^{rx}\b", b, t)
    return t

def _ar(t, seg):
    """Comandos do ar que valem com qualquer verbo e ordem: basta a frase falar do ar (ou de algo que só o ar tem, como a aleta)."""
    fala_ar = re.search(r"\bar\s*-?\s*condicionado\b|\b(?:d|n|pr|pel)[oa] ar\b|\bo ar\b|^ar\b", t)
    so_do_ar = re.search(r"\b(?:swing|aleta|palheta|vento natural)\b", t)
    if not (fala_ar or so_do_ar) or re.search(r"\b(?:lembr|alarme|avis)", t): return None  # "me lembra de ligar o ar" é lembrete
    desl, lig = re.search(r"\bdeslig", t), re.search(r"\b(?:lig|acend)", t)
    # timers: "desliga o ar daqui a 2 horas", "liga o ar as 7 da manha", "cancela o timer do ar"
    if re.search(r"\b(?:cancel|tira|remov)\w*\b.*\b(?:timer|temporizador|programa\w*|agendamento)\b", t): return ("ar", {"cmd": "cancelar_timer"})
    hora = _hora_do_dia(t)
    if hora is not None and (desl or lig): return ("ar", {"cmd": "desligar_as" if desl else "ligar_as", "valor": hora})
    if seg and (desl or lig): return ("ar", {"cmd": "desligar_em" if desl else "ligar_em", "valor": seg})
    # aleta (swing) e luz do painel
    if re.search(r"\b(?:swing|aleta|palheta)", t):
        parar = re.search(r"\b(?:deslig|para|parar|pare|trav[ae]|travar|fix[ae]|fixar|tir[ae])\w*", t)
        return ("ar", {"cmd": "swing", "valor": not parar})
    if re.search(r"\b(?:luz|display|visor|painel|tela)\b", t) and fala_ar:
        return ("ar", {"cmd": "luz", "valor": "OFF" if re.search(r"\b(?:deslig|apag|tira)", t) else "ON"})
    # ventilação: "vento natural", "ventilacao no nivel 3", "vento alto"
    if re.search(r"\bvento natural\b", t): return ("ar", {"cmd": "vento_detalhe", "valor": "NATURE"})
    m = re.search(r"\b(?:vento|ventilacao|velocidade|forca)\b.*?\bnivel\s+(\d|[a-z]+)$", t)
    if m and numero(m.group(1)): return ("ar", {"cmd": "vento_nivel", "valor": numero(m.group(1))})
    # ventilação (sem "modo"): "ventilacao do ar no automatico", "vento do ar alto"
    if not re.search(r"\bmodo\b", t) and re.search(r"\b(?:vento|ventilacao|velocidade|forca)\b", t):
        m = re.search(r"\b(alt|maxim|medi|baix|minim|auto)\w*", t)
        if m: return ("ar", {"cmd": "vento", "valor": {"alt": "HIGH", "maxim": "HIGH", "medi": "MID", "baix": "LOW", "minim": "LOW", "auto": "AUTO"}[m.group(1)]})
    # modo: "muda o modo do ar para ventilador", "modo frio no ar", "ar no frio", "coloca o ar pra desumidificar"
    m = re.search(r"\b(?:no|pra|pro|para|em)\s+(?:o\s+)?(ventila\w*|seco|secar|desumidif\w*|quente|aquec\w*|frio|gelar|resfriar|refriger\w*|automatico)$", t)
    if re.search(r"\bmodo\b", t) or m:
        depois = re.split(r"\bmodo\b", t)[-1] if re.search(r"\bmodo\b", t) else m.group(1)
        for k, v in MODOS_AR:
            if re.search(rf"\b(?:{k})", depois): return ("ar", {"cmd": "modo", "valor": v})
    # temperatura com meio grau: "ar em 22 e meio", "22,5"
    m = re.search(r"\b(?:em|pra|para|a|no|na)\s+(\d{2}|[a-z]+(?:\s+e\s+[a-z]+)?)\s*(?:e mei[oa]|5|ponto cinco|virgula cinco)(?:\s*graus?)?\s*$", t)
    if m and numero(m.group(1)) is not None and 10 <= numero(m.group(1)) <= 35 and re.search(r"e mei|\d 5|cinco", t[m.start():]): return ("ar", {"cmd": "temp", "valor": numero(m.group(1)) + 0.5})
    return None

def segundos(t):
    if re.search(r"\bmeia hora\b", t): return 1800
    meia = bool(re.search(r"\be meia\b", t)); t = re.sub(r"\be meia\b", "", t)
    n = numero(t)
    if n is None: return None
    u = 3600 if "hora" in t else 1 if "segundo" in t else 60
    return n * u + (u // 2 if meia else 0)

ABRE = r"(?:abr\w*|inici(?:a|e|ar)|execut\w*|roda|rode|rodar|entra(?: n[oa])?|lig(?:a|ue|ar))"
TOCA = r"(?:toc(?:a|ar|o)|toque|(?:coloc\w+|bot[ae]|poe|ponha)(?: pra tocar)?(?: a musica)?)"
BUSCA = r"(?:pesquis\w*|procur\w*|busc\w*|googl\w*)"
PC = r"(?:(?:o |meu )*(?:pc|computador|maquina|windows|sistema))"
VERBO = rf"(?:{ABRE}|{TOCA}|{BUSCA}|fech\w+|paus\w+|aument\w+|abaix\w+|diminu\w+|minimiz\w+|maximiz\w+|deslig\w+|reinici\w+|bloque\w+|trav[ae]|tir[ae]|mut\w+|silenci\w+|pul[ae])"
APPS_SOM = r"spotify|discord|brave|navegador|chrome|firefox|edge|steam|whatsapp|vlc|youtube"
ARTIGO = r"^(?:o|a|os|as|um|uma|no|na|meu|minha|app|aplicativo|programa|jogo|site|pasta|do|da)\s+"

def limpa(t):
    ant = None
    while t != ant: ant, t = t, re.sub(ARTIGO, "", t.strip())
    return re.sub(r"\s+(?:por favor|(?:pra|para) (?:mim|nos|a gente)|ai|agora|mano|cara)$", "", t)

# Enrolação que NÃO muda o pedido (testado em milhares de variações: tests/test_naturalidade.py)
_ENR_COMECO = re.compile(r"^(?:(?:ei|hey|rei|e ai|eai|eae|e ae|iai|ok|oi|ola|fala|opa|salve|bom dia|boa tarde|boa noite)\s+)?(?:jarvis\s+)?(?:(?:por favor|pfv|pf|mano|cara|ei|e ai|faz o seguinte|faca o seguinte|o seguinte|seguinte|"
                         r"(?:voce|vc)\s+(?:pode|poderia|podia|consegue|conseguiria)|pode|poderia|podia|consegue|conseguiria|tem como|teria como|da pra|da para|"
                         r"sera que (?:voce |vc )?(?:pode|consegue)|(?:eu )?(?:quero|queria|preciso|gostaria) que (?:voce|vc)|me faz um favor|faz um favor|"
                         r"me (?:fala|falar|diz|dizer|conta|contar|informa|responde)(?= (?:que|qual|quais|quanto|quantos|quantas|como|quando|onde|se|o que)\b))\s+)*")
_ENR_FIM = re.compile(r"(?:\s+(?:por favor|por gentileza|pfv|pf|please|pls|plz|now|bro|man|that|this|(?:pra|para) (?:mim|gente|nos|a gente)|ai|ae|agora|ja|mano|cara|vei|rapidinho|rapido|valeu|obrigado|obrigada|brigado|tmj|ai mano|ai pra mim))+$")
_ENR_MEIO = re.compile(r"^(\w+) (?:(?:pra|para) (?:mim|gente|nos|a gente)|rapidinho|por favor|(?:ai|ae)(?: (?:pra|para) mim)?)\s+")
_MUSICA = re.compile(r"^(?:toc\w*|toque|coloc\w*|bot[ae]|poe|ponha)$")

# ---------- fala misturada (português + inglês) ----------
# Traduz o COMANDO, nunca o resto: "close spotify" -> "fecha spotify", mas "toca Shape of You" continua igual.
_EN_FRASE = [(r"\bwhat time is it\b", "que horas sao"), (r"\bwhat day is (?:it|today)\b", "que dia e hoje"), (r"\b(?:what'?s|whats) the weather\b|\bweather\b", "previsao do tempo"),
             (r"\bvolume up\b", "aumenta o volume"), (r"\bvolume down\b", "abaixa o volume"), (r"\bturn (?:on|up)\b", "liga"), (r"\bturn (?:off|down)\b", "desliga"),
             (r"\b(?:shut ?down|power off)\b", "desliga"), (r"\bremind me\b", "me lembra"), (r"\bfull screen\b", "tela cheia"),
             (r"\b(?:next|proxima|proximo) (?:music|musica|track|song|faixa|som)\b", "proxima musica"), (r"\b(?:previous|last|anterior) (?:music|track|song)\b", "musica anterior"),
             (r"\b(?:the )?(?:a ?c|air conditioner|air)\b(?= *$| (?:em|pra|para|no|na|de|do|a|ao|com)\b)", "ar"), (r"\bthe (?=ar\b)", "o ")]
_DA_UM = {"skip": "proxima", "play": "toca", "pause": "pausa", "pausa": "pausa", "stop": "pausa", "mute": "muta", "unmute": "desmuta", "print": "tira um print", "screenshot": "tira um print",
          "like": "curte essa musica", "lock": "bloqueia o pc", "search": "pesquisa", "google": "pesquisa", "shuffle": "modo aleatorio", "next": "proxima", "replay": "repete"}
_EN_VERBO = {"open": "abre", "launch": "abre", "start": "abre", "close": "fecha", "quit": "fecha", "exit": "fecha", "kill": "fecha", "play": "toca", "pause": "pausa", "stop": "pausa",
             "skip": "proxima", "next": "proxima", "previous": "anterior", "back": "volta", "mute": "muta", "unmute": "desmuta", "search": "pesquisa", "google": "pesquisa",
             "lock": "bloqueia", "restart": "reinicia", "reboot": "reinicia", "minimize": "minimiza", "maximize": "maximiza", "like": "curte", "shuffle": "modo aleatorio", "set": "coloca"}

def traduz_ingles(t):
    """'close spotify' -> 'fecha spotify', 'da um skip' -> 'proxima', 'volume up' -> 'aumenta o volume', 'liga o AC' -> 'liga o ar'."""
    for a, b in _EN_FRASE: t = re.sub(a, b, t)
    m = re.match(rf"^((?:(?:ei|eai|e ai|ola|fala|opa|jarvis)\s+)*)(?:da|de|dar|manda|faz|faca|bota)\s+(?:um|uma|o|a)\s+({'|'.join(_DA_UM)})\b(?:\s+(?:no|na|nessa|nesse|nisso|de|do|da|em)\b)?\s*(.*)$", t)
    if m and not (m.group(2) == "play" and m.group(3)): t = (m.group(1) + _DA_UM[m.group(2)] + " " + m.group(3)).strip()  # "dá um play em X" já tem regra (mantém o "ai" de "Ai Se Eu Te Pego")
    m = re.match(rf"^((?:(?:ei|eai|e ai|ola|fala|opa|jarvis)\s+)*)({'|'.join(_EN_VERBO)})\b\s*(.*)$", t)
    if m:
        resto = re.sub(r"^(?:the|a|an|my)\s+", "", m.group(3))
        verbo = _EN_VERBO[m.group(2)]
        if verbo == "bloqueia" and re.fullmatch(r"(?:(?:no|o|do|the)\s+)?(?:pc|computador|computer|tela|screen)?", resto): resto = "o pc"
        if verbo == "pausa" and re.fullmatch(r"(?:(?:no|o|a|na|the)\s+)?(?:play|music|musica|song)?", resto): resto = ""
        t = (m.group(1) + verbo + (" " + resto if resto else "")).strip()
    t = re.sub(r"^((?:\w+\s+)?)para o play\b", r"\1pausa", t)
    return t

def tira_enrolacao(t):
    """'você pode abrir pra mim o discord rapidinho, valeu' -> 'abrir o discord'. "toca aí X" fica: o "aí" pode ser do nome (Ai Calica)."""
    for _ in range(3):
        t = _ENR_COMECO.sub("", t).strip()
        m = _ENR_MEIO.match(t)
        if m and not (_MUSICA.match(m.group(1)) and re.match(r"^\w+ a[ie]\b", t)): t = m.group(1) + " " + t[m.end():]
        fim = _ENR_FIM.sub("", t).strip()
        if fim and (len(fim.split()) >= 2 or not _MUSICA.match(fim)): t = fim  # "pausa aí" -> "pausa"; "toca agora" fica (pode ser a música "Agora")
    return t.strip()

def _pede_reuniao(t):
    """"cria uma reunião", "me dá um link do meet", "quero fazer uma call rapidinho", "new meeting"... (não: "marca pra amanhã", "entra/sai/cancela a reunião", "abre o meet")."""
    t = tira_enrolacao(t)
    if re.search(r"\b(?:amanha|hoje|depois|as \d|dia \d|segunda|terca|quarta|quinta|sexta|sabado|domingo|semana|mes|agend\w*|marc\w*|cancel\w*|entr[ao]\w*|sai|sair|fech\w*|quando|qual|minha|tocar?|toque)\b", t): return False
    for _ in range(3):
        t = re.sub(r"\s+(?:e|pra|para)\s+(?:me\s+)?(?:copia|passa|manda|da|envia|coloca)\w*\s+(?:o\s+)?link(?:\s+(?:pra mim|ai))?$", "", t)
        t = re.sub(r"\s+(?:rapid[ao]|rapidinho|agora|ai|pra mim|para mim|ja|urgente|por favor)$", "", t).strip()
    t = re.sub(r"^(?:me|eu|a gente|nos)\s+", "", t)
    t = re.sub(r"^(?:quero|queria|preciso(?:\s+de)?|vamos|bora)\s+(?:fazer\s+|criar\s+|abrir\s+|comecar\s+|ter\s+|um[a]?\s+(?=link))?", "cria ", t)
    return re.fullmatch(r"(?:(?:cri|abr|fa[zc]|faz|inici|comec|ger|mont|bot|po[ei]|d[ae]|mand|envi|start|create|make|open|new)\w*\s+)?"
                        r"(?:um[a]?\s+|a\s+(?=meeting)|an?\s+)?(?:nov[ao]\s+|outr[ao]\s+|new\s+)?"
                        r"(?:reuniao|call|chamada de video|videochamada|sala|meet|meeting|link\s+(?:do|de|da|pra|pro|para)\s+(?:o\s+|a\s+|uma\s+)?(?:meet|reuniao|call))"
                        r"(?:\s+(?:nov[ao]|rapida))?(?:\s+(?:no|do|pelo|pro|de|on)\s+(?:google\s+)?meet)?", t) is not None and not re.fullmatch(r"(?:meet|reuniao|call|sala|meeting)", t)

DITADO = r"(?:(?:modo|abre o|liga o|comeca o|inicia o|ativa o|faz um|vamos fazer um) )?ditado|(?:escreve|escreva|escrever|digita|digite|digitar)(?: (?:o que eu (?:falar|disser|ditar)|tudo que eu (?:falar|disser)|enquanto eu falo|que eu vou falar))?|vou (?:te )?ditar(?: (?:um texto|uma mensagem|algo))?|(?:quero|vou) ditar"
CUMPRIMENTO = r"(?:ei|hey|rei|e ai|eai|eae|e ae|iai|ok|oi|ola|fala|opa|salve|bom dia|boa tarde|boa noite|ou so|so|jarvis|tudo bem|beleza|blz)"
def um(t):
    r = relogio.silencio(tira_enrolacao(t))  # alarme tocando: "ok", "valeu", "já acordei" desligam (não é cumprimento)
    if r: return r
    r = resumo_dia.regra(t)  # "bom dia, Jarvis": o resumo do dia
    if r: return r
    if re.fullmatch(rf"(?:{CUMPRIMENTO}\s*)+", t): return ("responder", {"texto": "Tô aqui. Pode pedir."})  # "Olá, Jarvis. Bom dia, Jarvis."
    t = verbo_base(ouviu_errado(t))
    r = ar_sobe_desce(t)
    if r: return r
    r = relato.regra(t)  # "quero contar um problema", "você errou": vira relato pro criador
    if r: return r
    r = discord_local.regra(t)  # antes da reunião: "desliga a call" criava um Meet
    if r: return r
    if _pede_reuniao(t): return ("reuniao", {})  # Meet novo + link copiado (marcar com data e hora é outra coisa: vai pra IA)
    if re.fullmatch(r"(?:desliga|apaga|desligar|apagar)\w* (?:o |a )?(?:monitor|tela|telas|monitores)(?: ai| pra mim)?", t):
        return ("responder", {"texto": "Desligar o monitor eu ainda não sei fazer."})  # a IA local trocava por "desligar o ar"
    if re.fullmatch(r"(?:sei la\s*)?(?:faz|faca|fazer|faça) (?:alguma coisa|qualquer coisa|algo)(?: ai)?|sei la", t):
        return ("responder", {"texto": "Me fala o que você quer que eu faça."})  # a IA abria o Google por conta própria
    t = tira_enrolacao(t)
    m = re.fullmatch(rf"(aument\w*|sob\w*|abaix\w*|diminu\w*|baix\w*)(?: (?:o |a )?(?:volume|som))?(?: d[oa] ({APPS_SOM}))?(?: (?:mais|mais um pouco|um pouco|um pouquinho|um pouco mais|mais ainda|ainda mais))?", t)
    if m: return ("volume", {"delta": 10 if re.match(r"aument|sob", m.group(1)) else -10, "app": m.group(2)})  # "aumenta o volume do spotify" antes TOCAVA a música "Volume"  # "aumenta mais" sem dizer o quê: regra, não IA (lenta)
    m = re.fullmatch(rf"(?:deix|coloc|bot|po[en]|mud|ajust)\w* (?:o |a )?(?:volume|som)? ?(?:d[oa] )?({APPS_SOM}) (?:em|no|na|pra|para|a) (\d+)(?: ?%| por cento)?", t)
    if m: return ("volume", {"valor": min(int(m.group(2)), 100), "app": m.group(1)})  # "deixa o spotify em 30" (antes tocava "Spotify em 30")
    f = re.fullmatch
    t = re.sub(r"^coloque(?:m)?\b", "coloca", t)
    t = re.sub(r"^(fech\w*|minimiz\w*|maximiz\w*) (?:tod[ao]s )?(?:as |os )?(?:janelas?|abas?) d[oa] ", r"\1 o ", t)  # "fecha todas as janelas do chrome" -> "fecha o chrome"  # "coloque" se escreve com q; só a 1ª palavra (não mexe no "coloquei" de um título)
    t = re.sub(r"\btime (?=de \w+ (?:segundos?|minutos?|horas?)\b)", "timer ", t)  # "coloque um time de 5 minutos"
    r = musica.do_zero(t)  # "inicia do zero as músicas curtidas": antes do "abrir" e da busca, que entendiam errado
    if r: return r
    r = relogio.regra(t)  # timer, alarme, lembrete, soneca, cronômetro
    if r: return r
    for mod in (chat_jarvis, spike, mensagem, sensores, notas, transferencia, organiza, arquivos, diario):  # mensagem, FPS/ping/temperatura, anotações, área de transferência, arquivos, resumo do dia
        r = mod.regra(t)
        if r: return r
    if f(DITADO, t): return ("ditado", {})
    tempo = re.search(r"\b(?:em|daqui(?: a)?)\s+(.+?(?:segundos?|minutos?|horas?)(?: e meia)?)(?=\s|$)", t)
    seg = segundos(tempo.group(1)) if tempo else None
    base = (t[:tempo.start()] + t[tempo.end():]).strip() if tempo else t
    # ar-condicionado (LG ThinQ)
    AR = r"(?:o\s+)?ar(?:\s*-?\s*condicionado)?"
    if re.search(r"\bnucleo\b|\brede neural\b|\besfera\b", t) and not re.search(r"\b(?:toca|tocar|pesquis|procur|google|youtube)\b", t):  # "mostra o núcleo", "fecha a esfera"
        return ("nucleo", {"abrir": not re.search(r"\b(?:fech|escond|tira|some|sai|desativ|deslig)\w*", t)})
    r = _ar(t, seg)
    if r: return r
    if f(rf"(?:liga|ligar|ligue|acende|acenda)\s+{AR}", t): return ("ar", {"cmd": "ligar"})
    if f(rf"(?:desliga|desligar|desligue|apaga|apague)\s+{AR}", t): return ("ar", {"cmd": "desligar"})
    TEMP_AR = rf"(?:a\s+)?temperatura\s+d[oa]\s+ar(?:\s*-?\s*condicionado)?"  # "a temperatura do ar-condicionado" (o reconhecimento escreve com hífen)
    if re.search(r"\bar\s*-?\s*condicionado\b|\btemperatura d[oa] ar\b|\bo ar\b", t):  # qualquer verbo: "deixar a temperatura do ar em 24", "quero o ar a 23 graus"
        m = re.search(r"\b(?:em|pra|para|a|no|na)\s+(\d+|[a-z]+(?:\s+e\s+[a-z]+)?)(?:\s*graus?)?\s*$", t); v = numero(m.group(1)) if m else None
        if v is not None and 10 <= v <= 35: return ("ar", {"cmd": "temp", "valor": v})
    m = f(rf"(?:(?:coloca|coloque|bota|poe|deixa|muda|mude|altera|altere|troca|troque|ajusta|ajuste|seta|configura|liga)\s+)?(?:{TEMP_AR}|{AR})\s+(?:em|pra|para|no|na|a)?\s*(.+?)(?:\s*graus?)?", t)
    if m and numero(m.group(1)) is not None and 10 <= numero(m.group(1)) <= 35: return ("ar", {"cmd": "temp", "valor": numero(m.group(1))})
    if f(rf"(?:aumenta|sobe|esquenta)\s+(?:a\s+temperatura\s+d)?{AR}(?:\s+um pouco)?|(?:aumenta|sobe)\s+{TEMP_AR}", t): return ("ar", {"cmd": "mais"})
    if f(rf"(?:abaixa|diminui|baixa|esfria|gela)\s+(?:mais\s+)?(?:a\s+temperatura\s+d)?{AR}(?:\s+(?:um pouco|mais))?|(?:abaixa|diminui|baixa)\s+{TEMP_AR}", t): return ("ar", {"cmd": "menos"})
    m = f(rf"(?:(?:coloca|coloque|bota|poe|deixa|muda|liga)\s+)?{AR}\s+(?:no|em|pra|para)\s+(?:o\s+)?(?:modo\s+)?(\w+)", t)
    if m:
        modo = next((v for k, v in (("fri|gel|resfri|esfri|cool", "COOL"), ("vent", "FAN"), ("sec|desumid|seco|dry", "AIR_DRY"), ("auto", "AUTO"), ("quent|aquec|calor|heat", "HEAT")) if re.match(k, m.group(1))), None)
        if modo: return ("ar", {"cmd": "modo", "valor": modo})
    m = re.search(rf"(?:vento|ventilacao|velocidade)\s+(?:d{AR}\s+)?(?:no|na|em|pra|para)?\s*(alt\w*|maxim\w*|medi\w*|baix\w*|minim\w*|automatic\w*|auto)$", t)
    if m and (re.search(r"\bar\b", t) or t.startswith(("vento", "ventilacao"))):
        return ("ar", {"cmd": "vento", "valor": next(v for k, v in (("alt|max", "HIGH"), ("medi", "MID"), ("baix|min", "LOW"), ("auto", "AUTO")) if re.match(k, m.group(1)))})
    if f(rf"(?:como (?:ta|esta)|qual (?:e |a )?(?:a )?temperatura d|ta ligado)\s*{AR}", t) or f(rf"{AR}\s+(?:ta|esta)\s+ligado", t) or _AR_LIGADO.search(t): return ("ar", {"cmd": "status"})
    # sistema
    if f(NADA, t) or f(NAO_E_COM_ELE, t): return ("parar", {})
    if f(r"esquece(?: isso| tudo| o que eu (?:falei|disse|pedi))?|deix[ae](?: (?:pra la|quieto|queto|baixo|isso|isso pra la|isso quieto|vai|ai|assim|assim mesmo))?|nao precisa(?: mais)?|para de falar|cala a boca|calado|fica quieto|silencio|chega|para com isso|"
         r"cancela (?:isso|tudo|o que (?:voce )?(?:ta|esta) fazendo)|para (?:o que (?:voce )?(?:ta|esta) fazendo|isso)|nao quero mais|ignora(?: isso)?|deixa pra la entao|esquece entao|"
         r"(?:nao )?(?:faz|faca|fazer) nada(?: nao)?|(?:nao )?(?:era|e|foi) com (?:voce|vc)|(?:nao )?(?:to |estou )?falando com (?:voce|vc)|nao te chamei|(?:foi )?(?:sem querer|engano)|"
         r"te chamei (?:sem querer|errado)|(?:pode )?voltar a dormir|volta a dormir|nao e nada|nada nao jarvis|(?:que |nao )?nao|nao quero que (?:voce|vc) (?:faca|faz|fazer) nada", t):
        return ("parar", {})  # para o que ele está fazendo (fala, IA); o "Ei Jarvis" que veio antes já cortou a fala
    if f(r"(?:nao |cancel\w*|abort\w*|deix\w* (?:pra la|quieto)).*", t) and (f(r"(?:cancela|cancelar|deixa pra la|aborta)", t) or re.search(r"deslig|reinic|timer|lembrete", t)): return ("cancelar", {})
    if f(rf"(?:deslig\w*) {PC}(?: todo)?", base): return ("desligar", {"segundos": seg})
    if f(rf"(?:reinici\w*|reboot|restart) {PC}", base): return ("reiniciar", {"segundos": seg})
    if f(rf"(?:bloque\w*|bloqu\w+|trav[ae]r?) (?:{PC}|a tela|tela)", t): return ("bloquear", {})
    if f(rf"(?:suspend\w*|hibern\w*|coloc\w+|bot\w+) {PC}(?: (?:pra|para) dormir| em suspensao)?", t) and not t.startswith(("coloc","bot")) or re.search(rf"{PC} (?:pra|para) dormir", t): return ("suspender", {})
    if re.search(r"(?:sair|sai|encerr\w+) (?:da (?:conta|sessao)|a sessao)|logoff|log off", t): return ("sair_da_conta", {})
    if re.search(r"(?:esvazi\w*|limp\w*) (?:a )?lixeira", t): return ("esvaziar_lixeira", {})
    if f(r"(?:atualiz\w*|instal\w* a atualizacao|faz a atualizacao)(?: (?:o |do |você |voce ))?(?:jarvis|voce|agora|ai)?", t): return ("atualizar_jarvis", {})
    # o próprio Jarvis vai dormir (encerra só ele, não o PC). "coloca o pc pra dormir" já foi pego acima como suspender.
    if f(r"(?:(?:vai|pode|hora de|ja pode|agora pode) )?(?:dormir|dorme|durma|descans\w*)(?: (?:jarvis|agora))?|"
         r"(?:se |pode se |vai se )(?:deslig\w*|encerr\w*|fech\w*|desativ\w*)|(?:deslig\w*|encerr\w*|fech\w*|desativ\w*|finaliz\w*) (?:voce|o jarvis|jarvis|o assistente)|"
         r"tchau(?: jarvis)?|(?:pode )?ir embora|sai do jarvis|modo dormir", t): return ("dormir", {})
    # perguntas rápidas
    if re.search(r"^(?:que|quantas) horas? (?:sao|e|eh)|^(?:me )?(?:fala|diz) as horas", t): return ("hora", {})
    if re.search(r"^que dia (?:e|eh) hoje|^qual (?:a|e a) data", t): return ("data", {})
    if re.search(r"^(?!.*\b(?:melhor|diminu|reduz|liber|otimiz)\w*\b).*(?:(?:temperatura|uso) d\w+ (?:gpu|placa|cpu|processador|ram|memoria|pc)|como (?:ta|esta) o pc|status do pc)", t) or quer_status(t): return ("status_pc", {})
    if re.search(r"quant[oa]s? .*(?:token|chamada|gast)", t): return ("gasto", {})
    if re.search(r"previs\w* do tempo|\bclima\b|guarda.?chuva|\bvent(?:o|ando|ar)\b|\bumidade\b|\bcasaco\b|(?:a )?(?:maxima|minima) (?:d[eo] |pra |para )?(?:hoje|amanha)|\b(?:vai|ta|esta|vai ter|pode) (?:chover|chovendo|chuva)|^chov\w*|\bchov(?:e|er|endo|eu)\b|\b(?:d[oe]|o|pro|pelo) tempo\b|(?:temperatura|quantos graus)(?! d\w* (?:gpu|placa|cpu|processador|pc))|"
                 r"\b(?:frio|calor|guarda.?chuva|umidade|garoa|tempestade|sol)\b.*\b(?:vai|ta|esta|faz|fazendo|hoje|amanha|la fora|precis\w*)\b|\b(?:vai|ta|esta) (?:fazer |fazendo )?(?:frio|calor|sol|so)\b(?=.*\b(?:hoje|amanha|agora|la fora)\b|$)|\b(?:ta|esta) (?:muito |um )?(?:frio|calor) (?:(?:aqui|la|ai) )?(?:em|n[oa] (?!quarto|sala|jogo|cozinha|escritorio|banheiro|pc\b|call))\b|vai (?:esquentar|esfriar|esf\w*ar)\b", t) \
       and not re.search(r"\bar\s*-?\s*condicionado\b|\btemperatura d[oa] ar\b|\b(?:quanto|qual o) tempo\b|\btempo (?:de|que|pra|para) (?:jogo|falta|leva|demora)|timer|lembr|\b(?:musicas?|playlist|som|sons)\b|^(?:toc|toque|coloc|bot|poe|quero ouvir|reproduz)", t):
        return ("clima", {"quando": dia_do_clima(t), "cidade": cidade_do_clima(t)})
    # YouTube: abrir o vídeo direto (antes da música, senão "toca X no youtube" vira Spotify)
    m = f(r"(toc\w*|toque|rod\w*|coloc\w*|bot\w*|poe|abr\w*|assist\w*|(?:eu )?quero (?:ver|assistir)|mostr\w*|pass\w*|reproduz\w*|play|da play|ve|ver)\b(.*?) ?\b(?:n[oa]|pelo) youtube\b(.*)", t)
    if m:  # junta o que vem antes e depois de "no youtube": "coloca um video pra mim no youtube sobre X", "roda no youtube X", "coloca o video X no youtube"
        antes = re.sub(r"^\s*(?:(?:ai|pra mim|para mim|pra gente|o|um|uns|a|uma|aquele|esse)\s+)*(?:(?:videos?|clipe)(?:\s+de\b)?)?\s*(?:sobre|chamado|que se chama)?\s*", "", re.sub(r"\b(?:pra mim|para mim|pra gente)\b", "", m.group(2)))
        depois = re.sub(r"^\s*(?:sobre|chamado|que se chama|com o titulo|o video|um video)\b\s*", "", m.group(3).strip())
        busca = re.sub(r"\bhashtag (\d+)", r"#\1", re.sub(r"\s+", " ", f"{antes} {depois}")).strip()
        if busca: return ("youtube", {"busca": busca})
    # "coloca um vídeo sobre X" sem dizer YouTube: vídeo é YouTube (e abre um vídeo, não a pesquisa)
    m = f(r"(?:toc\w*|toque|rod\w*|coloc\w*|bot\w*|poe|abr\w*|assist\w*|(?:eu )?quero (?:ver|assistir)|(?:me )?mostr\w*|pass\w*|reproduz\w*|ve|ver|acha|ache)"
          r"(?: (?:pra mim|para mim|ai|me))* (?:um|o|uns|aquele|esse) videos?(?: (?:pra mim|para mim|ai|ae))*(?: (?:sobre|de|do|da|dos|das|com|chamado|que se chama))? (.+)", t)
    if m:
        busca = re.sub(r"\bhashtag (\d+)", r"#\1", re.sub(r"^(?:o |a )(?=\w+ \w)", "", m.group(1)) if re.match(r"(?:sobre|de) ", t[m.start(1) - 6:m.start(1)] + " ") else m.group(1))
        return ("youtube", {"busca": busca.strip()})
    # música (Spotify): módulo próprio, ver musica.py
    if re.fullmatch(r"(?:quero |deixa eu )?(?:ouvir|escutar|ouve|escuta) (?:de novo|outra vez|mais uma vez)(?: essa(?: musica)?)?", t): return ("spotify", {"cmd": "inicio"})
    r = None if _pede_volume(t) else musica.entender(t)
    if r and r[0] == "tocar" and (x := vigia.suspeita(t, [r], norm)) and x[0] == "spotify" and vigia._COISA_DO_PC.search(norm(r[1]["busca"])): r = None  # "bota a ilha embaixo", "bota o teclado em inglês": melhor não entender do que tocar uma música qualquer
    if r: return r
    # volume
    if f(r"(?:(?:deixa |coloca |bota )?(?:o som |o volume )?mais (alto|baixo)|(?:ta|esta) (?:muito |meio )?(alto|baixo)(?: nao (?:to|estou) ouvindo)?|nao (?:to|estou) ouvindo)", t):
        return ("volume", {"delta": -10 if re.search(r"mais baixo|^(?:ta|esta) (?:muito |meio )?alto", t) else 10, "app": None})
    if re.search(r"\bvolume\b|\bsom\b|\bmut|desmut|\bmudo\b|silenci", t) or re.fullmatch(rf"(?:abaix|aument|diminu|sob[ea]|baix)\w* (?:o |a )?(?:{APPS_SOM})\b.*", t):
        m = re.search(r"(?:volume|som) d[oa] (?!pc|computador|som|sistema|windows)(.+?)(?: (?:em|pra|para|no|a) .*| \d+.*)?$", t)
        app = m.group(1).strip() if m else None
        if not app:  # "deixa o spotify em 10% de som": app citado em outro lugar da frase
            k = re.search(rf"\b({APPS_SOM})\b", t); app = k.group(1) if k else None
        n = numero(re.sub(r"\b(?:um pouco|um pouquinho|uma?)\b(?! (?:por cento|%))", "", re.sub(re.escape(app), " ", t) if app else t))
        if app and "spotify" in app: app = "spotify"  # "sondo spotify" (som do spotify mal ouvido)
        if re.search(r"desmut|tir\w+ (?:d?o )?mudo|volt\w+ (?:com )?o som|lig\w+ o som", t): return ("mudo", {"ligar": False})
        if re.search(r"\bmut|\bmudo\b|silenci|deslig\w+ o som|desativ\w* (?:o )?som|tir\w+ o som|corta o som", t): return ("mudo", {"ligar": True})
        if re.search(r"maximo|talo", t): return ("volume", {"valor": 100, "app": app})
        if re.search(r"\bmetade\b", t): return ("volume", {"valor": 50, "app": app})
        if re.search(r"minimo", t): return ("volume", {"valor": 5, "app": app})
        d = -1 if re.search(r"abaix|baix|diminu|reduz", t) else 1 if re.search(r"aument|sob[ea]|mais", t) else 0
        if d and not re.search(r"\b(?:pra|para|ate) ", t): return ("volume", {"delta": d * (n or 10), "app": app})  # "aumenta em 20" soma, "aumenta pra 20" fixa
        if n is not None: return ("volume", {"valor": min(n, 100), "app": app})
    # janelas e tela
    if f(r"minimiz\w* (?:tudo|todas?.*)|mostr\w* a area de trabalho", t): return ("janela", {"cmd": "minimizar_tudo"})
    if f(r"(?:restaur\w*|volt\w*) (?:as janelas|tudo)", t): return ("janela", {"cmd": "restaurar_tudo"})
    if f(r"(minimiz|maximiz)\w*(?: (?:a|essa|esta|isso))?(?: janela| tela)?", t): return ("janela", {"cmd": t[:6] == "minimi" and "minimizar" or "maximizar"})
    if f(r"fech\w* (?:a|essa|esta|isso|isso ai)(?: janela| programa)?(?: aqui)?", t): return ("janela", {"cmd": "fechar"})
    if re.search(r"\b(?:print|printa|screenshot|captura)\b", t) and len(t.split()) < 8: return ("print", {})
    # busca
    m = f(rf"{BUSCA} (?:(?:por|sobre|o video|video) )?(?:(?:n[oa]|em) (google|youtube|spotify|steam|github|mercado livre|amazon|wikipedia|brave|navegador|chrome|internet|web)(?: (?:por|sobre))? )?(.+?)(?: n[oa] (google|youtube|spotify|steam|github|mercado livre|amazon|wikipedia|internet|web|brave|navegador|chrome))?", t)
    if m:
        onde = m.group(1) or m.group(3) or "google"; texto = m.group(2); disse_onde = bool(m.group(1) or m.group(3))
        # enrolação no meio ("pesquisa PRA MIM NO GOOGLE quanto tá o dólar", "pesquisa AÍ ..."): sai da busca, e o lugar vale
        LUGAR = r"(?:n[oa]|em) (google|youtube|spotify|steam|github|mercado livre|amazon|wikipedia|brave|navegador|chrome|internet|web)"
        for _ in range(3):
            texto = re.sub(r"^(?:(?:pra|para) (?:mim|gente|nos|a gente)|ai|ae|la|rapidinho|rapido|por favor|o seguinte|isso)\s+", "", texto)
            l = re.match(rf"^{LUGAR}\s+(?:(?:por|sobre)\s+)?(.+)$", texto)
            if l: onde, texto, disse_onde = l.group(1), l.group(2), True
        texto = re.sub(r"\s+(?:(?:pra|para) mim|ai|ae|por favor)$", "", texto)
        # "pesquisa um vídeo pra mim no youtube por favor sobre carros": enrolação e "no youtube" no MEIO da frase também saem;
        # pedir VÍDEO sem dizer onde é YouTube (no google só se a pessoa disser)
        if re.search(r"\bn[oa] youtube\b", texto): onde, disse_onde = "youtube", True; texto = re.sub(r"\s*\bn[oa] youtube\b\s*", " ", texto)
        if (re.match(r"(?:(?:o|um|uns|algum|alguns)\s+)?videos?\b", texto) or re.search(r"\bvideos?\s*$", t[:m.start(2)])) and not disse_onde: onde = "youtube"  # "procura o vídeo da formatura": o "o vídeo" ficou antes do texto
        if onde == "youtube":
            texto = re.sub(r"\b(?:(?:pra|para) (?:mim|gente|nos|a gente)|por favor|ai|ae)\b|^\s*favor\b", " ", texto)
            texto = re.sub(r"^\s*(?:(?:o|um|uns|algum|alguns)\s+)?videos?\s*", "", re.sub(r"\s+", " ", texto).strip())
            texto = re.sub(r"^(?:(?:de|do|da|dos|das|sobre|com|chamado|que se chama)\s+)+", "", texto).strip() or texto
        onde = "google" if onde in ("brave", "navegador", "chrome", "internet", "web") else onde; texto = re.sub(r"\bhashtag (\d+)", r"#\1", texto)
        if onde == "youtube": texto = re.sub(r"^(?:o |um |uns )?videos? (?:de |do |da |sobre )?", "", texto)
        # a pergunta é o que sobra depois da enrolação: "me diz quanto custa X", "uma coisa pra mim sobre como faz Y"
        texto = re.sub(r"^(?:(?:jarvis|por favor|pra mim|ai|(?:e )?me (?:diz|fala|conta|explica|mostra)(?: ai)?|(?:eu )?(?:quero|queria|preciso) saber|(?:voce )?(?:sabe|pode|consegue) me (?:dizer|falar)|(?:uma?|alguma) (?:coisa|parada|negocio|informacao)(?: ai)?(?: pra mim)? (?:sobre|de)|como que(?= faz))\s+)+", lambda m: "como " if m.group(0).rstrip().endswith("como que") else "", texto).strip()
        if re.search(r"^(?:se|que|qual|como|no|na|em|de|do|da|pra|para|o|a)$|\b(?:da pra|tem como|e possivel|sobre|se|que|qual|quanto|como|no|na|do|da|de|pra|para|com|um|uma)$", texto): return ("responder", {"texto": "Só peguei um pedaço da pergunta. Fala ela inteira de novo?"})  # cortou no meio: melhor perguntar do que pesquisar "se dá pra"
        return ("pesquisar", {"onde": onde, "texto": texto})
    # digitar
    m = f(r"(?:digit\w+|escrev\w+) (.+)", t)
    if m and not re.search(r"^(?:um|uma) (?:email|texto|script|mensagem|codigo)", m.group(1)): return ("digitar", {"texto": m.group(1)})
    m = f(r"(?:apert\w+|pression\w+) (?:o |a )?(?:tecla |botao )?(.+)", t)
    if m: return ("tecla", {"combo": re.sub(r"\s*(?:\+| mais | e )\s*|\s+", "+", m.group(1))})
    # site direto
    m = f(r"(?:abr\w*|entr\w*|vai|acess\w*|coloc\w*)(?: (?:no|o|em|pro|para o|pra|um))? site (?:d[aeo]s? |chamado |que se chama )?(.+)", t) \
        or f(r"(?:abr\w*|entr\w*|acess\w*)(?: (?:no|o|a|em))? (.+?) (?:no navegador|no brave|no chrome|na internet)", t)
    if m and m.group(1) not in ("pc", "computador"): return ("site", {"nome": m.group(1)})
    # fechar / abrir
    m = f(r"(?:forc\w+ (?:o )?fech\w+(?: d[oa])?|mat[ae]r?|finaliz\w+) (.+)", t)
    if m: return ("fechar", {"nome": limpa(m.group(1)), "forcar": True})
    m = f(r"fech\w* (.+)", t)
    if m: return ("fechar", {"nome": limpa(m.group(1)), "forcar": False})
    m = f(rf"{ABRE} (.+)", t)
    if m and re.match(r"(?:que horas|que dia|quanto|quando|qual|quem|onde|como|por ?que)\b", m.group(1)): return ("pesquisar", {"onde": "google", "texto": m.group(1) if re.match(r"que horas .*\b(?:abr|fech)", m.group(1)) else t})  # "abre que horas fecha o mercado" é pergunta
    if m and len(m.group(1).split()) <= 7: return ("abrir", {"nome": limpa(m.group(1))})
    # volume com o verbo mal reconhecido: "a producao do spotify para 30%", "discord em 20 por cento"
    m = re.search(r"(?:\bd[oa] )?([a-z][\w.]*(?: [a-z][\w.]*)?) (?:pra|para|em|a|no) (\d+) ?(?:%|por cento)$", t)
    if m:
        app = limpa(m.group(1)); app = "spotify" if "spotify" in app else app
        return ("volume", {"valor": min(int(m.group(2)), 100), "app": None if re.fullmatch(r"pc|computador|volume|som|sistema|windows|tudo|geral", app) else app})
    return None

COMECO = r"toca|toque|tocar|troca|pausa|para|proxima|coloca|bota|abre|fecha|aumenta|abaixa|volta|pula|que|qual|pesquisa|desliga|liga|repete|curte|continua|minimiza|tira|quanto|como|vai|me"
def tira_wake(texto):
    """Tira do começo o pedaço do "Ei Jarvis" que veio junto ("ja viz pausa", "servisa abre o discord", "estoca ta machucando").
    Procura nas 3 primeiras palavras o começo de um comando (inteiro ou grudado no fim de outra palavra) e corta o que vem antes."""
    t = norm(texto); p = t.split()
    for i, w in enumerate(p[:3]):
        if re.fullmatch(COMECO, w): return " ".join(p[i:])
        m = re.fullmatch(rf"\w+?(toca|toque|pausa|abre|fecha|bota|coloca|aumenta|abaixa|pula|proxima)", w)
        if m and len(w) - len(m.group(1)) >= 2: return " ".join([m.group(1)] + p[i + 1:])
    return re.sub(r"^(?:(?:e|ei|hey|rei|o|a|ai|e ai) )?(?:jarvis|jar\w*|\w*vis\w?|servis\w?|ja viz|ja vi|ja vis|diz|fiz|vis)\b ?", "", t).strip()

# frase inteira parecida com um comando conhecido, pra quando o reconhecimento come uma sílaba
CANON = ["reinicia o computador", "reinicia o pc", "desliga o computador", "desliga o pc", "bloqueia o pc", "bloqueia o computador", "cancela o desligamento", "pausa a musica", "proxima musica", "musica anterior",
         "tira um print da tela", "que horas sao", "minimiza tudo", "aumenta o volume", "abaixa o volume", "muta o som", "como ta o pc", "que musica e essa"]
def parecido(t):
    from rapidfuzz import fuzz, process
    m = process.extractOne(t, CANON, scorer=fuzz.ratio, score_cutoff=78) or (process.extractOne(t, musica.CANON, scorer=fuzz.ratio, score_cutoff=75) if len(t.split()) <= 5 and not re.match(r"baix", t) else None)  # "baixa essa música" é download
    nega = lambda x: bool(re.search(r"\b(?:des\w+|tir\w*|sem|nao|para de)\b", x))
    if m and nega(t) != nega(m[0]): return None  # nunca troca "desliga" por "liga" (ou o contrário) por semelhança
    return um(m[0]) if m else None

# "pede pro Claude ...", "IA, faz ...", "faz com o Codex ...": a IA configurada EXECUTA a tarefa no PC (com confirmação por voz).
_IA = r"(?P<ia>claude|cl[aá]udio|clou?d[ei]?|codex|c[oó]dex|codecs|gemini|g[eê]mini|jeminai|copilot|co-?pilot|a\s+ia|ia|a\s+intelig[eê]ncia(?:\s+artificial)?|o\s+agente|agente)"
_AGENTE = [re.compile(r, re.I) for r in (
    rf"^(?:pede|pe[çc]a|pedir|manda|mande|fala|fale|diga|diz)\s+(?:pr[oa]|para\s+(?:o|a)|pro|ao|[àa]|o)?\s*{_IA}\b[,:]?\s+(?:que\s+|pra\s+|para\s+)?(?P<t>.{{3,}})",
    rf"^(?:o\s+|a\s+)?{_IA}\b[,:]?\s+(?P<t>(?:faz|fa[çc]a|fazer|executa|resolve|cria|crie|organiza|limpa|v[eê]|descobre)\b.{{3,}})",
    rf"^(?P<v>faz|fa[çc]a|resolve|executa)\s+(?:isso\s+)?(?:com|usando|pelo|pela|no|na)\s+(?:o\s+|a\s+)?{_IA}\b[,:]?\s+(?P<t>.{{3,}})")]
NOMES_IA = {"cla": "claude", "clo": "claude", "cod": "codex", "cód": "codex", "gem": "gemini", "gêm": "gemini", "jem": "gemini", "cop": "copilot", "co-": "copilot"}
def agente(texto):
    """("agente", {"tarefa", "ia"}) se o pedido é pra IA executar algo; ia vazia = a configurada. Tira o "Ei Jarvis" antes."""
    t = re.sub(r"(?i)^\s*(?:(?:ei|hey|ok)\s+)?(?:jarvis[,.!]?\s+)?(?:por favor[,]?\s+)?", "", texto.strip())
    for r in _AGENTE:
        m = r.match(t)
        if m:
            nome = re.sub(r"(?i)^(?:o|a)\s+", "", m.group("ia")).lower()
            ia = next((v for k, v in NOMES_IA.items() if nome.startswith(k)), "")
            tarefa = ((m.group("v") + " ") if "v" in m.groupdict() and m.group("v") else "") + m.group("t").strip(" ,.")
            return ("agente", {"tarefa": tarefa, "ia": ia})
    return None

def atalho_de_voz(texto, atalhos, jogo=False):
    """("atalho", {...}) se a frase é um atalho cadastrado no launcher. Frase pode ter variações separadas por | ("clipa|clipe|salva o clipe")."""
    from rapidfuzz import fuzz
    t = re.sub(r"^(?:(?:ei|hey|ok)\s+)?jarvis\s+", "", norm(sem_nome(texto))).strip(" .,!?")
    # enrolação no fim e no começo não conta: "clipe isso", "clipa ai", "salva o clipe agora", "faz um clipe", "da uma clipada"
    fim = r"(?:\s+(?:isso|isto|ai|ae|agora|ja|logo|rapido|pra mim|para mim|por favor|mano|cara|ai mano|isso ai|isso aqui|aqui|that|this|now|please|bro))+$"
    sem_fim = re.sub(fim, "", t)
    sem_comeco = re.sub(r"^(?:(?:faz|faca|fazer|da|de|dar|tira|tire|salva|salve|grava|grave)\s+(?:um|uma|o|a)\s+|(?:um|uma|mais um|mais uma|outro|outra)\s+)", "", sem_fim)
    sem_novo = re.sub(r"^(?:nov[oa]|outr[oa])\s+|\s+(?:nov[oa]|de novo)$", "", sem_comeco)  # "novo clipe", "clipa de novo"
    variantes = list(dict.fromkeys([t, sem_fim, sem_comeco, sem_novo]))
    for a in atalhos or []:
        for f in str(a.get("frase", "")).split("|"):
            f = norm(f).strip()
            if f and any(v == f or (len(f) >= 4 and "felipe" not in v and fuzz.ratio(v, f) >= 88) for v in variantes):
                if a.get("clipe"): return ("atalho", {"teclas": a["teclas"], "nome": f, "clipe": "parar" if re.match(r"(?:par|encerr|termin)", f) else a["clipe"]})
                return ("atalho", {"teclas": a.get("teclas", ""), "nome": f})
    if not atalhos: return None
    import clipe  # as dezenas de outros jeitos de pedir: "salva essa jogada", "faz um clipe dos últimos 30 segundos", "encerra a gravação"
    acao = clipe.acao(t, jogo)
    if not acao: return None
    alvo = "gravar" if acao == "parar" else acao  # nos apps de captura, a mesma tecla começa e para
    a = next((a for a in atalhos if a.get("teclas") and clipe.classe_do_atalho(norm(str(a.get("frase", "")))) == alvo), None)
    return ("atalho", {"teclas": a["teclas"], "nome": clipe.NOME[acao], **({"clipe": acao} if a.get("clipe") else {})}) if a else None

_CONVERSA = r"(?:mas|e|ele|ela|eles|elas|a gente|nos|tipo|entao|ai|pois|porque|pq|sei la|nossa|caramba|caraca|cara|mano|kkk+|ha(?:ha)+|rs+|ne|ta|tá|vai|vamo|bora|aquele|aquela|isso|esse|essa|eu (?!quero|queria|preciso|gostaria))\b"
# "meu ar-condicionado está ligado?", "vê se o ar do quarto tá desligado", "deixei o ar ligado?": é pergunta pro ar, não pra IA
_ARC = r"ar(?:\s*-?\s*condicionado)?(?:\s+(?:d[aeo]\s+|la\s+(?:d[aeo]|em)\s+)?(?:quarto|sala|casa|escritorio|cozinha|lg|aqui))?"
_AR_LIGADO = re.compile(rf"(?:^|(?<!livre )(?<!no )(?<!ao ))\b{_ARC}\s+(?:ja\s+|ainda\s+)?(?:ta|esta|tava|ficou|continua|segue)\s+(?:ja\s+|ainda\s+)?(?:(?:ligad|desligad)o(?:\s+ou\s+(?:nao|desligado|ligado))?|funcionando)(?:\s+(?:ai|agora|ainda|mesmo|ne|jarvis|por favor|no momento|la em casa))*$|"
                        rf"\b(?:ta|esta|ficou|continua)\s+(?:ligado|desligado)\s+(?:o|meu)\s+{_ARC}$|\b(?:deixei|esqueci|larguei)\s+(?:o|meu)\s+{_ARC}\s+ligado$")
def fragmento(texto):
    """Pedaço curto sem pedido nem pergunta ("meu Deus.", "seis vezes.", "Fiz. Cal"): não vale chamar a IA (ela inventava assunto)."""
    t = norm(texto)
    if texto.strip().endswith("?") or len(t.split()) > 3 or re.search(r"\b(?:obrigad\w*|valeu|vlw|nada|deixa|esquece|ok|beleza|blz|tchau|falou|show|fechou|top)\b", t): return False
    return not re.match(r"(?:oi|ola|e ai|eai|bom dia|boa tarde|boa noite|tudo bem|tudo certo|beleza|salve|fala|me|conta|faz|cria|explica|ajuda|quem|qual|quanto|como|onde|quando|por que|o que|que)\b", t)

def parece_pedido(texto):
    """Sem regra nenhuma, isto ainda é um pedido pro Jarvis? "Mas é um nome americano, né?" (conversa com outra pessoa) não é: não chama a IA."""
    t = norm(texto)
    if not t or len(t.split()) <= 1 and not texto.strip().endswith("?"): return False
    if texto.strip().endswith("?") and not re.match(r"(?:mas|ele|ela|eles|elas|a gente)\b", t): return True  # pergunta (mesmo com "né?") é pra ele
    if re.match(r"(?:o que|que|qual|quais|quanto|quantos|quantas|como|quando|onde|quem|por que|pq que|sera|voce|vc|me|explica|pesquisa|procura|faz|faca|cria|escreve|traduz|calcula|resume|abre|toca|manda|pede)\b", tira_enrolacao(t)): return True
    if re.match(_CONVERSA, t) and not texto.strip().endswith("?"): return False
    if re.search(r"\b(?:o|esse|este|do|no|pro|com o) jarvis\b", t) or re.search(r"\b(?:ne|né)$", t): return False  # falando DELE com alguém ("o Jarvis é bom, né")
    return True

CAMPOS_FALADOS = ("nome", "texto", "busca", "cidade")  # o que pode voltar na resposta falada ("Abrindo área de trabalho")
def _com_acento(trecho, original, manter=False):
    """O trecho veio do texto normalizado (sem acento); devolve as mesmas palavras como a pessoa falou, com acento (minúsculas).
    Sem achar a sequência igual (ex.: passou por correção de fala), fica como está."""
    alvo = trecho.split()
    if not alvo: return trecho
    pals = [p for p in re.findall(r"[^\s,.;:!?]+(?:\.[^\s,.;:!?]+)*", original) if norm(p)]
    normed = [norm(p) for p in pals]
    for i in range(len(normed) - len(alvo) + 1):
        if normed[i:i + len(alvo)] == alvo: j = " ".join(pals[i:i + len(alvo)]); return j if manter else j.lower()
    return trecho

def _recomecou(texto, correcoes):
    """"Toca uma música pra mim. Toca minhas músicas curtidas.": a pessoa completou o próprio pedido, vale o último. Antes as duas frases viravam
    uma busca só e tocava uma música chamada "Minhas músicas curtidas"."""
    ps = [p.strip() for p in re.split(r"[.!?;]+\s+", texto) if p.strip(" .!?;,")]
    if not 2 <= len(ps) <= 4: return None
    rs = [_interpretar(p, correcoes) for p in ps]
    if all(r and len(r) == 1 and r[0][0] == "tocar" for r in (rs[0], rs[-1])) and all(not r or r[0][0] == "tocar" for r in rs[1:-1]): return rs[-1]
    if all(rs) and rs[0] == [("tocar", {"busca": "", "tipo": "retomar"})]: return [x for r in rs for x in r]  # "Toca uma música. Abre o Discord.": são dois pedidos
    return None

def _outro_verbo(p):
    """"desconecte", "pode desconectar", "quero que você desconecte": tenta de novo com "desconecta"."""
    b = verbos.base(p); return um(b) if b else None

# ---------- clima: a cidade pode vir em qualquer lugar da frase ----------
_SEMANA = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
_DIA_FALADO = re.compile(rf"\b(?:na|no|pra|para|pro|de|do|da|ate|ness[ea]|nest[ea]|ess[ea]|est[ea]|proxim[oa]|e)\s+(?:proxim[oa]\s+)?({'|'.join(_SEMANA)})(?:\s*-?\s*feira)?\b(?! d[aeo]s? (?!manha|tarde|noite))")
def dia_do_clima(t):
    """"hoje", "amanha", "depois" (de amanhã) ou o dia da semana ("sexta")."""
    if re.search(r"\bdepois de amanha\b", t): return "depois"
    if "amanha" in t: return "amanha"
    m = _DIA_FALADO.search(t); return m.group(1) if m else "hoje"

_LIGA = r"(?:em|no|na|nos|nas|pra|para|pro|de|do|da)"
# palavra que com certeza não faz parte do nome da cidade: o nome acaba antes dela ("em curitiba | como ta o clima")
_ACABA = (r"(?:qual|quais|como|que|quant\w+|quando|sera|vai|vao|vou|ta|to|tao|esta|estou|tava|estava|tem|e|eh|ou|se|faz|fazendo|fica|pode|precis\w+|quer\w*|me|eu|a gente|a (?:tarde|noite)|"
          r"clima|tempo|previs\w+|temperatura|maxima|minima|chuva|chov\w+|frio|calor|sol|vento|ventando|umidade|graus|hoje|amanha|agora|depois|ness[ea]|nest[ea]|ess[ea]|est[ea]|semana|fim de semana|"
          r"em|no|na|nos|nas|pra|para|pro|la|ali|aqui|ai|por favor|jarvis|mano|cara|ne|hein|entao|tambem|de (?:manha|tarde|noite|madrugada|novo)|(?:o|a) (?:clima|tempo|previs\w+|temperatura))")
_TRECHO = re.compile(rf"\b{_LIGA}\s+((?:(?!{_ACABA}\b)[a-z][a-z'-]*(?:\s+|$))+)")
_SOLTA = re.compile(rf"(?:^|\b(?:o|a)\s+)(?:clima|previsao do tempo|temperatura)\s+(?!{_LIGA}\b)((?:(?!{_ACABA}\b)[a-z][a-z'-]*(?:\s+|$))+)$")  # "clima curitiba"
_MINHA = re.compile(r"^(?:(?:a|o|as|os)\s+)?(?:(?:minha|meu|nossa|nosso)\s+(?:area|regiao|cidade|bairro|rua|casa|zona|lado|estado|praia|pais|predio|apartamento|sitio|terra)|(?:cidade|municipio)\s+d[eoa]|cidade|regiao\s+d[eoa])\b\s*")
_NAO_CIDADE = re.compile(r"(?:(?:um|uma|uns|umas|hora|horario|meio|inicio|comeco) .*|tempo|mim|voce|vc|nos|gente|ca|casa|fora|ar|guarda|guarda-chuva|casaco|blusa|jaqueta|dia|dias|noite|tarde|manha|madrugada|praia|rua|centro|trabalho|servico|escola|faculdade|academia|parque|estrada|"
                         r"pc|computador|tela|google|internet|momento|geral|final|fim|mes|ano|verao|inverno|outono|primavera|natal agora|previsao|janela|carro|moto|bike|lugar|mundo|resto|proxim[oa]s?|hora|horas|mais|menos|"
                         r"verdade|novo|repente|vez|certeza|atual|bom|boa|ruim|feio|bonito|seco|umido|louco|doido|maluco|estranho|minha|meu|nossa|nosso|semana|" + "|".join(_SEMANA) + r")(?:\s+(?:feira|que vem|todo|toda|inteir[oa]|atual|mesmo))?")
_VERBO_NO_FIM = re.compile(r"(?!gaspar\b|itamar\b)\w{2,}(?:ar|er|ir)\b")
def cidade_do_clima(t):
    """A cidade que a pessoa falou, em qualquer lugar da frase; "" = a cidade dela. Nunca devolve pedaço do pedido
    ("na minha área, vila das flores. qual o clima?" procurava a cidade "minha area vila das flores qual o clima")."""
    achou = ""; m = _SOLTA.search(t)
    for x in [*_TRECHO.finditer(t), *([m] if m else [])]:
        c = _MINHA.sub("", x.group(1).strip()).strip()
        if not c or _NAO_CIDADE.fullmatch(c) or _VERBO_NO_FIM.match(c) or len(c.split()) > 6: continue
        achou = c  # fala de duas: vale a última
    return achou

# "como é que tá a memória do pc", "quanto de ram tá usando": é medir, e não perguntar pra IA, que inventava um número.
# Vale quando a frase inteira é feita destas palavras: uma peça do PC e um jeito de perguntar como ela está. "quanto de memória o valorant usa" tem palavra de fora, e passa.
_PECA = set("memoria ram cpu cepeu processador processadores gpu gepeu placa pc pece computador maquina notebook note".split())
_COMO_ESTA = set("uso usando usada usado usadas usa consumo consumindo gastando gasta ocupada ocupado ocupando livre sobrando sobra sobrou cheia cheio lotada lotado status estado situacao pesado pesada carregado carregada sobrecarregado sobrecarregada carga porcentagem cento porcento saude folga folgado folgada".split())
_SOLTAS = set("jarvis mano cara vei velho por favor porfavor ai aqui agora hoje me fala fale diz diga mostra mostre ve ver veja olha olhe confere checa da de do das dos o a os as no na em e eh que meu minha esse essa este esta nesse nessa desse dessa deste desta pra para mim nos eu como qual quais quanto quanta quantos quantas ta tao estao esta anda andando vai indo sendo ser ficando hein viu to estou tem tenho ainda ja muito um uma pouco bem tudo so rapidinho sobre video grafica por com tipo assim ne entao sera que nele nela disso isso quero saber queria pode poderia consegue dizer falar atual momento neste".split())
def quer_status(t):
    ps = re.findall(r"[a-z0-9%]+", t); s = set(ps)
    if not ps or len(ps) > 16 or not s & _PECA or s - _PECA - _COMO_ESTA - _SOLTAS - {"%"}: return False
    return bool(s & (_COMO_ESTA | {"%"})) or bool(re.search(r"\bcomo (?:e que |eh que |que )?(?:ta|tao|esta|estao|anda|andam|vai|ficou)\b", t))

def interpretar(texto, correcoes=None):
    if manda_calar(texto): return [("parar", {})]
    texto = sem_nome(texto)
    texto = re.sub(r"(?i)\b(?:chat|bate.?papo) r[aá]pido\b", "chatinho", texto)  # aqui "rápido" é o nome da janelinha, não pressa
    r = _recomecou(texto, correcoes) or _interpretar(texto, correcoes)
    if r is None:
        b = verbos.base(norm(texto)); r = _interpretar(b, correcoes) if b else None  # "pode desligar o computador às 23h"
    if not r: return r
    for a, args in r:
        for k in CAMPOS_FALADOS:  # anotação e mensagem guardam do jeito que você falou (João, Jarvis); o resto vai em minúsculas
            if isinstance(args.get(k), str) and args[k]: args[k] = _com_acento(args[k], texto, manter=a in ("nota", "mensagem", "relato", "chat"))
        if a == "mensagem" and args.get("texto") and re.search(re.escape(args["texto"].rstrip("?")) + r"\W+agora\W*$", texto, re.I): args["texto"] += " agora"  # "vou sair agora": a limpeza da enrolação comia o "agora" do recado
    return r

def _pede_volume(t):
    """"coloca o som em 30", "bota o volume do windows no máximo", "coloca a voz do Léo em 80%": o som é a coisa pedida, não uma música."""
    return re.match(rf"(?:(?:voce |vc )?(?:pode|poderia|consegue|quero que voce|queria que voce) )?(?:coloc|coloqu|bot|poe|ponh|deix)\w* (?:(?:o |a |todo o )?(?:volume|altura)\b|(?:o |todo o )?som (?:d[oa] )?(?:windows|pc|computador|sistema|{APPS_SOM})\b|(?:o |todo o )?som (?:em|no|na|pra|para|ate|a|mais|bem)\b.*(?:\d|maximo|minimo|metade|talo|alto|baixo)|(?:o )?som \d|a voz(?: ai| la)? d[oae] )", t) is not None

def _sons(t):
    """"deixe os sons no windows 100%" = o som do Windows. "toca sons da natureza" continua sendo música."""
    if re.search(r"\bsons\b", t) and (re.search(r"\b(?:windows|pc|computador|sistema)\b", t) or re.search(r"\bsons (?:em |no |na |pra |para )?(?:\d|maximo|minimo|metade|talo)", t) or re.match(r"(?:abaix|aument|diminu|sob[ea]|baix|mut|desmut|silenci)\w* (?:todos )?(?:os )?sons\b", t)):
        t = re.sub(r"\b(?:todos )?(?:(os) )?sons\b", lambda m: "o som" if m.group(1) else "som", t); t = re.sub(r"\bsom n[oa] (windows|pc|computador|sistema)\b", r"som do \1", t)  # "deixe os sons no windows 100%"
    return t

def ouviu_errado(t):
    """Trocas que o reconhecimento faz de verdade nos comandos (medidas com frases faladas). Só em contexto que não deixa dúvida."""
    t = re.sub(r"\b(?:cutilhas?|curtilhas?|cortidas|cutidas|curtias)\b", "curtidas", t)
    if re.fullmatch(r"(?:\w+ ){1,3}zero (?:as |nas |minhas |as minhas )?(?:musicas )?curtidas", t) and not re.match(r"(?:toc|coloc|bot|poe)", t): return "inicia do zero minhas curtidas"  # "Em cedo zero as músicas curtidas"
    t = re.sub(r"^(coloque|coloquem|coloca|toca|toque)(?: me)? (?:nas|nem as) (?=(?:musicas )?curtidas (?:d[oae]|desde) )", r"\1 minhas ", t)
    t = re.sub(r"^esquisa (?=\w)", "pesquisa ", t)
    return re.sub(r"\b(deslig\w*|reinici\w*) o p sem (?=\w+ (?:horas?|minutos?|segundos?)\b)", r"\1 o pc em ", t)

def _interpretar(texto, correcoes=None):
    ag = agente(texto)
    if ag: return [ag]
    import cambio, conta
    r = cambio.regra(texto)  # "quanto tá o dólar?", "100 dólares em reais": cotação de verdade, nunca a IA
    if r: return [r]
    r = conta.calcula(texto)  # "quanto é 32 vezes 1 milhão", "seno de 30": na hora, sem IA
    if r: return [("responder", {"texto": r})]
    t = norm(texto)
    for a, b in (correcoes or {}).items(): t = re.sub(rf"\b{re.escape(norm(a))}\b", norm(b), t)
    t = _sons(traduz_ingles(t))
    # "você tocou errado, eu quero jingle bell de mc teteu", "não é essa, quero X": é um pedido de música, não papo pra IA
    m = re.match(r"(?:(?:voce|vc|tu)\s+)?(?:(?:tocou|botou|colocou|pos)\s+(?:errad[oa]|a errada|a musica errada|outra(?: musica)?)|nao (?:e|era) (?:essa|esta|isso)|errou)"
                 r"[\s,.!]*(?:(?:nao (?:e|era) (?:essa|esta))[\s,.!]*)?(?:(?:eu\s+)?(?:quero|queria|pedi)|era)\s+(?:a |o |pra tocar )?(.+)$", t)
    if m: t = "toca " + m.group(1)
    vol = None  # "toca X com 15% de altura / no volume 30": o número é volume, não parte do nome da música
    m = re.search(r"(?:,?\s+(?:com|no|em|e|a|de)\s+(?:o |a )?(?:volume|som|altura)?\s*(?:em|no|de|a|pra)?\s*(\d{1,3})\s*(?:%|por cento)(?:\s+de\s+(?:volume|altura|som))?"
                  r"|,?\s+(?:com|no|em|e)\s+(?:o |a )?(?:volume|som|altura)\s+(?:em |no |de |a |pra )?(\d{1,3})(?:\s*%|\s+por cento)?)\s*$", t)
    if m and not _pede_volume(t) and re.match(r"(?:(?:voce |vc )?(?:pode|poderia|consegue|quero que voce|queria que voce) )?(?:toc|toqu|coloc|bot|poe|ponha|quero ouvir|play|reproduz)", t):
        vol = min(int(m.group(1) or m.group(2)), 100); t = t[:m.start()].strip()
    musica.PROTEGIDOS = {norm(b) for b in (correcoes or {}).values()}
    if not t or sum(c.isascii() and c.isalnum() for c in t) < 2: return []
    partes = re.split(rf"\s+(?:e|depois|e depois|e ai)\s+(?={VERBO}(?:\s|$))", t)
    if len(partes) == 2:  # "abre o youtube e pesquisa X" vira uma busca só
        a, b = um(partes[0]), um(partes[1])
        if a and b and a[0] == "tocar" and b == ("tocar", {"busca": "", "tipo": "retomar"}): return [a]  # "reseta as curtidas e toca": é um pedido só
        if a and b and a[0] == "pesquisar" and b[0] in ("abrir", "site") and norm(b[1].get("nome", "")) in ("site", "o site", "", "ele", "o primeiro", "primeiro", "primeiro resultado", "o link", "link", "primeiro link"):
            return [("site", {"nome": a[1]["texto"]})]
        if a and b and a[0] == "abrir":
            if b[0] == "pesquisar" and a[1]["nome"] in ("youtube", "google", "steam", "github", "spotify"): b[1]["onde"] = a[1]["nome"]; return [b]
            if b[0] == "tocar" and a[1]["nome"] == "spotify": return [b]
            if b[0] == "tocar" and a[1]["nome"] == "youtube": return [("youtube", {"busca": b[1]["busca"]})]
    r = [um(p) or _outro_verbo(p) or parecido(p) for p in partes]
    cru = re.search(r"(?i)\b(?:digit|escrev)\w+\s+(.+)", texto)
    if len(r) == 1 and r[0] and r[0][0] == "digitar" and cru: r[0][1]["texto"] = cru.group(1).strip()
    if not all(r): return None
    r = [x for a in r for x in (a[1] if a[0] == "multi" else [a])]  # "multi": um pedido que vira duas ações
    if vol is not None and any(a == "tocar" for a, _ in r): r.append(("volume", {"valor": vol, "app": "spotify"}))  # depois do play: o Spotify já está aberto no mixer
    return r

PESADO = r"analis|compar|planej|\bcodigo|script|program\w* um|detalhad|estrateg|organiz|refator|depur|debug|por que .* (?:nao|erro)|passo a passo|pesquisa completa|relatorio"
MAXIMO = r"pensa (?:bem|muito)|capricha|no maximo|modo (?:alto|turbo|maximo|pesado)|esforco (?:alto|maximo)"
def nivel(texto):
    """1 = leve, 2 = médio, 3 = pesado. O modelo leve ainda pode pedir pra subir."""
    t = norm(texto)
    if re.search(MAXIMO, t): return 3
    if re.search(r"rapidinho|modo (?:leve|economico|baixo)", t): return 1
    pesos = len(re.findall(PESADO, t)); return 3 if pesos >= 2 and len(t.split()) > 25 else 2 if pesos or len(t.split()) > 35 else 1
