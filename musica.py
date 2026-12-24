"""Pedidos de música em português falado (Spotify). Recebe texto já normalizado (comandos.norm) e devolve (acao, args) ou None.
Cobre: tocar (música, artista, álbum, playlist, gênero, clima da música, curtidas, mais desse artista, álbum dessa música),
retomar, pausar, próxima, anterior, voltar ao começo, avançar/voltar segundos, volume da música, aleatório, repetir, curtir, fila, o que está tocando."""
import re
f = re.fullmatch

ENFEITE = r"(?: (?:ai|ae|pra mim|para mim|pra gente|por favor|agora|ja|la|no spotify|do spotify|mano|cara|vai|rapidinho|pfv|pf))+$"
TOCAR = (r"(?:toc(?:a|ar|o|ae)|toque|reproduz(?:ir|a)?|da (?:um |o )?play(?: em| no| na)?|play|"
         r"(?:eu )?(?:quero|queria|vou) (?:ouvir|escutar)|(?:me )?deixa (?:eu )?(?:ouvir|escutar)|escut(?:a|ar)|ouv(?:e|ir|i))")
POR = r"(?:coloc(?:a|ar)|coloque|bot(?:a|ar|e)|po(?:e|r)|ponha|solt(?:a|ar|e)|mand(?:a|ar|e))"
GIRIA = r"(?:bot(?:a|ar|e)|po(?:e|r)|ponha|solt(?:a|ar|e)|mand(?:a|ar|e))"  # "bota um zeca pagodinho", "solta vai malandra": música mesmo sem dizer "música"
# "por que o céu é azul?" tocava uma música chamada "que o céu é azul": esse "por" não é o verbo pôr
NAO_E_POR = r"por ?(?:que|quanto|quantas?|quantos|qual|quais|quem|onde)\b|por (?:favor|mim|exemplo|enquanto|acaso|isso|isto|causa|ai|la|aqui|volta|fora|cima|baixo|ultimo|fim|sinal|conta|cento|voce|vc|ele|ela|nada|pouco|hoje|agora|que|meio|dentro|perto|sorte|azar|incrivel|mais que)\b"
NAO_MUSICA = (r"\b(?:tela|janela|monitor|resolucao|fundo|papel de parede|volume|timer|alarme|mudo|fila|aleatorio|repet\w*|mensagem|mensagens|email|e-mail|zap|whatsapp|audio|"
              r"pc|computador|arquivo|pasta|programa|jogo|site|link|foto|print|youtube|netflix|steam|discord|chrome|brave|navegador|valorant|lembrete|senha|recado|beijo|abraco)\b")  # verbos genéricos: só valem com cara de música
GENEROS = (r"rock|funk|pagode|sertanejo|samba|rap|trap|mpb|pop|eletronica|eletronico|lofi|lo fi|jazz|blues|gospel|forro|piseiro|reggae|metal|"
           r"classica|kpop|k pop|phonk|house|techno|axe|brega|arrocha|bossa nova|indie|emo|punk|hip hop|soul|country|reggaeton|drill|grunge|"
           r"pop rock|rock nacional|funk carioca|sertanejo universitario|modao|trilha sonora|anos 80|anos 90|anos 2000|flashback|natal|lo-fi")
HUMOR = (r"(?:pra|para|pro|de) (?:o )?(?:clima de )?(relaxar|dormir|estudar|treinar|malhar|academia|focar|concentrar|trabalhar|correr|festa|churrasco|viajar|viagem|dirigir|jogar|animar|chorar|curtir|cozinhar|dancar|meditar|ler|natal|a academia|a festa|\w+ar)"
         r"|(animad\w*|agitad\w*|calm\w*|trist\w*|romantic\w*|feliz|felizes|alegre|tranquil\w*|pesad\w*|leve|dancant\w*|motivacion\w*|relaxante|novo|nova|novas|legal pra dancar|pra cima|de boa)")
EDITORIAL = r"(?:a |o |as |os |meu |minha |meus )?(?:top 50(?: brasil| global| mundo)?|top brasil|top hits|descobertas da semana|radar de novidades|daily mix(?: \w+)?|mix diario(?: \w+)?|on repeat|repeat rewind|hits do momento|esquenta|novidades da semana|viral 50(?: brasil)?|this is \w+(?: \w+)?|esquenta sertanejo)"
VAGO = (r"|spotify|o spotify|musica|musicas|uma musica|umas musicas|alguma musica|qualquer musica|alguma coisa|qualquer coisa|algo|"
        r"um som|uns som|o som|um sonzinho|uma musiquinha|musica ai|um som ai|uma musica ai|de onde parou|a musica|as musicas|um pouco de musica|playlist|a playlist")
SER = r"(?:e|eh|ta|esta)"
ALEAT = (r"(?:(?:uma|umas|alguma|algumas|qualquer|um|uns|o|a) )?(?:(?:musicas?|som|sons|coisas?|faixas?|algo|sonzinho|musiquinha|cancao) )?"
         r"(?:aleatori[oa]s?|random|ao acaso|qualquer|surpresa|sorteada|que (?:voce|vc) (?:escolher|quiser))"
         r"(?: (?:das|dos|da|do|nas|nos|na|no) (?:minhas |meus |minha )?(?:curtidas|favoritas|favoritos|biblioteca|musicas))?")  # "toca uma música aleatória" (não a música chamada "Aleatória")
PROTEGIDOS = set()  # nomes vindos de correcoes_de_fala (comandos.interpretar preenche)
CURTIDAS = (r"(?:(?:as|a|o|minhas?|meus|umas|uma) )*(?:(?:musicas? |faixas? |playlist (?:de |das )?)?(?:curtidas|favoritas|favoritos|que eu curti|que eu curto|que eu gosto|que eu mais escuto|marcadas com gostei|que eu goste|que eu gosto)"
            r"|musicas|biblioteca|favoritas|favoritos|curtidas)")

def _limpa(t): return re.sub(ENFEITE, "", t).strip()

# o reconhecimento escreve o verbo de vários jeitos ("pare", "parar", "reinicie", "tocando", "volto", "coloque"): vira a forma de comando
VERBOS = {"toq": "toca", "coloq": "coloca", "toc": "toca", "paus": "pausa", "par": "para", "reinici": "reinicia", "recomec": "recomeca", "coloc": "coloca", "volt": "volta", "pul": "pula",
          "pass": "passa", "avanc": "avanca", "adiant": "adianta", "repet": "repete", "salv": "salva", "curt": "curte", "adicion": "adiciona",
          "despaus": "despausa", "continu": "continua", "retom": "retoma", "abaix": "abaixa", "aument": "aumenta", "diminu": "diminui", "mud": "muda",
          "troc": "troca", "embaralh": "embaralha", "ativ": "ativa", "desativ": "desativa", "lig": "liga", "deslig": "desliga", "tir": "tira",
          "bot": "bota", "solt": "solta", "mand": "manda", "deix": "deixa", "escut": "escuta", "descurt": "descurte", "comec": "comeca"}
FLEXAO = r"(?:a|ar|e|ue|o|ou|ando|as|am|em|amos|i|ir|ui|indo|ei)"
def _verbo(t):
    p = t.split(" ", 1); w = p[0]
    for raiz in sorted(VERBOS, key=len, reverse=True):
        if w.startswith(raiz) and re.fullmatch(FLEXAO, w[len(raiz):] or "a") and not (raiz == "par" and w[3:] not in ("a", "e", "ar", "ou", "o")) \
           and not (raiz in ("pass", "mud") and w[len(raiz):] in ("ou", "o", "amos")):
            return " ".join([VERBOS[raiz]] + p[1:])
    return t

def _numero(t):
    from comandos import numero
    return numero(t)

def _resto(r, tira_ai=True):
    """O que vem depois de 'toca': decide tipo e busca."""
    r = r.strip(); dito = _limpa(r)  # o que veio depois de "toca", antes de tirar o "aí" ("toca Ai Calica": o "ai" é do nome)
    if tira_ai and not any(r.startswith(p) for p in PROTEGIDOS): r = re.sub(r"^(?:ai|ae|la)\s+", "", r)
    r = re.sub(r"^(?:pra (?:tocar|rodar|ouvir)|pra mim|pfv)\s+", "", r)
    r = _limpa(r)
    if f(ALEAT, r): return ("tocar", {"busca": "", "tipo": "aleatoria"})
    if f(VAGO, r): return ("tocar", {"busca": "", "tipo": "retomar"})
    if f(CURTIDAS, r):
        return ("tocar", {"busca": "", "tipo": "curtidas"})
    if f(r"(?:mais|outras?) (?:musicas? |coisas? |som |sons )?(?:desse|dessa|deste|desta|do mesmo|da mesma|disso|dele|dela)(?: (?:artista|banda|cantor|cantora|cara|mc|dj|grupo))?|mais disso|mais dele|mais dela|mais musicas (?:como|parecidas com) (?:essa|esta)|musicas parecidas(?: com essa)?", r):
        return ("tocar", {"busca": "", "tipo": "artista_atual"})
    if f(r"(?:o |esse |este )?(?:album|disco|cd)(?: inteiro)? (?:dessa|desta|desse|deste)(?: musica| faixa)?|esse (?:album|disco)(?: inteiro)?|o (?:album|disco) (?:inteiro|todo)(?: dessa| desta)?|(?:o )?(?:disco|album) inteiro dessa", r):
        return ("tocar", {"busca": "", "tipo": "album_atual"})
    m = f(r"(?:a |minha |uma |aquela |meu |o )*playlist (?:d[aeo]s? |chamada |que se chama )?(.+)", r)
    if m: return ("tocar", {"busca": m.group(1), "tipo": "playlist"})
    m = f(rf"(?:a |o )?(?:playlist )?({EDITORIAL})", r)
    if m: return ("tocar", {"busca": re.sub(r"^(?:a|o|as|os|meu|minha|meus) ", "", m.group(1)), "tipo": "playlist"})
    m = f(r"(?:o |um )?(?:album|disco|cd) (?:d[aeo]s? |chamado |que se chama )?(.+)", r)
    if m: return ("tocar", {"busca": m.group(1), "tipo": "album"})
    m = f(r"((?:uns |os |as )?sons? d[aeo]s? .+|musicas? natalinas?|musicas? de natal|musica classica|musica eletronica)", r)
    if m: return ("tocar", {"busca": re.sub(r"^(?:uns |os |as )", "", m.group(1)), "tipo": "playlist"})
    m = f(rf"(?:um |uma |algum |alguma |uns |umas )?(?:som |sons |musica |musicas |playlist |coisa )?(?:de |do |da |dos |das )?({GENEROS})(?: (?:ai|ae|bom|boa|top|da hora|pesado|antigo|antiga|das antigas|tranquilo|tranquila))?(?: (?:{HUMOR}))?", r)
    if m: return ("tocar", {"busca": m.group(1), "tipo": "playlist"})
    m = f(rf"(?:um |uma |algum |alguma |uns |umas |a |as |o |os )?(?:som|sons|musica|musicas|playlist|coisa|algo)(?: bem)? (?:{HUMOR})", r) or f(rf"algo(?: bem)? (?:{HUMOR})", r)
    if m: return ("tocar", {"busca": next(g for g in m.groups() if g), "tipo": "playlist"})
    m = f(r"(?:o |a )?(?:artista|banda|cantor|cantora|grupo|rapper|mc|dj) (.+)", r) or f(r"(?:as |umas |uma |algumas )?musicas d[aeo]s? (.+)|(?:alguma coisa|algo|alguma musica|uma musica|um som|uns sons?) d[aeo]s? (.+)", r)
    m = m or f(r"(?:as |os |o |a )?(?:melhores|maiores sucessos|sucessos|hits|classicos|top)(?: musicas| hits)? d[aeo]s? (.+)", r)
    m = m or f(r"(?:as )?mais (?:tocadas|ouvidas|famosas|conhecidas) d[aeo]s? (.+)|(?:um|uma) (?!musica|som|faixa|playlist|coisa|pouco)([a-z].+)", r)
    if m:
        q = m.group(1) if m.lastindex == 1 else (m.group(1) or m.group(2))
        return ("tocar", {"busca": ("mc " if r.startswith(("mc ", "o mc ", "a mc ")) else "dj " if r.startswith(("dj ", "o dj ")) else "") + q, "tipo": "artist"})
    q = re.sub(r"^(?:a |o |uma? |aquela |aquele |essa |esse )?(?:musica|som|faixa|cancao)(?: (?:chamada|que se chama))?\s+", "", r)
    q = re.sub(r"^(?:a |o )(?=\w)", "", q) if not re.match(r"^(?:a|o) (?:lot|night|end)\b", q) else q
    if not q.strip(): return ("tocar", {"busca": "", "tipo": "retomar"})
    if re.fullmatch(r"(?:ai|ae|a|o) " + re.escape(q.strip()), dito): return ("tocar", {"busca": q.strip(), "tipo": "track", "dito": dito})  # a busca também tenta assim
    return ("tocar", {"busca": q.strip(), "tipo": "track"})

def _volume(t):
    """Volume da MÚSICA (slider do Spotify). Volume geral do PC continua no comandos.py."""
    if not re.search(r"\b(?:musica|spotify|som da musica)\b", t) or f(rf"{TOCAR} .*", t): return None
    if f(r"(?:baixa|baixar|baixe|faz o download d\w*) (?:essa|esta|a) musica", t): return None  # "baixa essa música" = download, não volume
    if re.search(r"\b(?:volume|som|alt[oa]|baix[oa]|aument\w*|abaix\w*|diminu\w*|sob[ea]\w*|desc[ea]\w*|reduz\w*|%|por cento|maximo|minimo|talo|altura)\b", t) is None: return None
    if re.search(r"\b(?:maximo|talo)\b", t): return ("volume", {"valor": 100, "app": "spotify"})
    if re.search(r"\bminimo\b", t): return ("volume", {"valor": 5, "app": "spotify"})
    sem_app = re.sub(r"\b(?:um pouco|um pouquinho|uma)\b", "", t); n = _numero(sem_app)
    d = -1 if re.search(r"abaix|\bbaix|diminu|reduz|desc[ea]|mais baix|abaixo", t) else 1 if re.search(r"aument|\bsob[ea]|mais alt|alto|alta", t) else 0
    forte = 25 if re.search(r"\b(?:bastante|muito|bem mais)\b", t) else 10
    if d and (n is None or not re.search(r"\b(?:pra|para|ate|no|a) \d", t)): return ("volume", {"delta": d * (n or forte), "app": "spotify"})
    if n is not None: return ("volume", {"valor": min(n, 100), "app": "spotify"})
    return None

ZERO = (r"(?:(?:comecando |tudo |na ordem |em ordem |de novo |outra vez )*(?:d[oe]|desde o|desde|la do|a partir do|pelo|no|pro) (?:zero|comeco|inicio)(?: ao fim| ate o fim| de novo| outra vez)?"
        r"|(?:a partir |comecando )?(?:d|pel)a primeira(?: musica| faixa)?|tudo de novo|de cabo a rabo)")
INICIA = r"(?:inici|comec|recomec|reinici|reset|reproduz|rod)\w*"
def do_zero(t):
    """"inicia do zero as músicas curtidas", "toca a playlist treino do começo", "recomeça as curtidas": a lista desde a 1ª música.
    Só vale pra lista (curtidas, playlist, álbum): "toca do zero" pode ser o nome de uma música."""
    s = _limpa(re.sub(r"^(?:mano|cara|jarvis|por favor) ", "", t)); s = re.sub(r"^(?:da|de|aperta|solta)(?: o| um)? play (?:n[ao]s?|em) ", "toca ", s)
    s = re.sub(r" e (?:toca|da play|coloca pra tocar)$", "", s) if re.match(r"reset|reinici|recomec", s) else s
    m = f(r"(?:volt\w*|vai|ir|vamos|retorn\w*) (?:(?:la )?(?:pr|para |a)o|ao) (?:zero|comeco|inicio) d[aeo]s? (.+)", s) or f(r"(?:volt\w*|reset\w*) (.+?) (?:pro|para o|ao|do) (?:zero|comeco|inicio)", s)
    if m: x, zero = "toca " + m.group(1), True
    else:
        x = re.sub(rf"\s+{ZERO}$", "", s)
        if x == s: x = re.sub(rf"^(\w+) {ZERO} (?=.)", r"\1 ", s)
        zero = x != s; m = f(rf"({INICIA}) (?:a tocar |tocando |tocar |com )?(.+)", x)
        if m: zero = zero or bool(re.match(r"recomec|reinici|reset", m.group(1))); x = "toca " + m.group(2)
        elif f(rf"(?:eu )?(?:quero|queria) (.+)", x): x = re.sub(r"^(?:eu )?(?:quero|queria) (?:ouvir |escutar |tocar )?", "toca ", x)
        elif not zero and x == t: return None
    r = entender(x) if not f(ZERO, x) else None
    if r and r[0] == "tocar" and (r[1]["tipo"] == "curtidas" or (zero and r[1]["tipo"] in ("playlist", "album"))): return ("tocar", {**r[1], "do_zero": True} if zero else r[1])
    return None

def entender(t):
    pediu_spotify = bool(re.search(r"\bspotify\b", t))
    t = _limpa(_verbo(re.sub(r"(?<=[a-z])-(?=[a-z])", " ", t)))  # "toca-me", "deixa-no", "lo-fi"
    t = re.sub(r"(?<=\w) (?:me|te) (?=\w)", " ", t, count=1) if re.match(r"\w+ (?:me|te) ", t) else t
    t = re.sub(r"(?<!^)\bpara\b(?! de )", "pra", t); t = re.sub(r"\bpra o\b", "pro", t); t = re.sub(r"\bpra a\b", "pra", t)
    if not t or re.match(NAO_E_POR, t): return None
    m = re.search(r"^(?:(?:eu )?(?:quero|queria)(?: (?:ouvir|escutar|uma musica|musica|um som))?|bota|coloca|toca|poe|ouvir|escutar)\b.*?\b(?:uma |a |minha |aquela )?playlist (?:d[aeo]s? |chamada |que se chama )?(.+)$", t)
    if m and not re.search(r"\b(?:curtidas|favoritas)\b", m.group(1)): return ("tocar", {"busca": m.group(1).strip(), "tipo": "playlist"})
    # "trocar X" quase sempre é "tocar X" mal ouvido (o r a mais). "troca de música"/"troca essa" continua sendo próxima.
    m = f(r"troca (?!(?:de|a|o|essa|esse|isso|pra|pela|por)\b|musica|faixa|som\b)(.+)", t)
    if m: return _resto(m.group(1))
    # o que está tocando
    if re.search(r"(?:que|qual) (?:e )?(?:a )?(?:musica|som|faixa|cancao) (?:(?:voce|vc|tu) )?(?:ta|esta|tu ta|que (?:ta|esta)) (?:tocando|rolando|colocou|botou)|"
                 r"(?:o )?que (?:voce|vc|tu) (?:ta|esta) tocando|(?:que|qual) (?:musica|som) (?:voce|vc) (?:colocou|botou|pos)", t): return ("tocando_agora", {})  # "que música você tá tocando?"
    if re.search(r"\b(?:reconhec|identific|descobr|shazam)\w*\b.*\b(?:musica|som|cancao|faixa)\b|\bshazam\w*\b", t): return ("tocando_agora", {})  # "reconhece essa música", "dá um shazam"
    if re.search(rf"(?:que|qual) (?:e )?(?:a )?(?:musica|som|faixa|cancao) {SER} (?:essa|esse|esta|este)|qual {SER} (?:o nome d)?(?:essa|esta) musica|(?:o )?que {SER} tocando|o que (?:ta|esta) rolando|"
                 rf"quem (?:canta|ta cantando|e o cantor|e a cantora|e a banda|e o artista)|de quem {SER} (?:essa|esta|esse|isso)|que (?:banda|cantor|cantora|artista) {SER} (?:esse|essa|esta)|nome dessa musica|que musica (?:ta|esta) tocando|^(?:qual|que) (?:e )?(?:o )?(?:album|disco) (?:e|eh) (?:esse|este)", t):
        return ("tocando_agora", {})
    # avançar / voltar segundos (antes de "pula" e "volta")
    m = f(r"(avanc\w*|adianta\w*|pula\w*|passa\w*|vai|volt\w*|vota|retroced\w*|atras\w*|recu\w*)(?: mais)?(?: a| uns| um)? (\w+(?: e \w+)?) (segundos?|minutos?)(?: (?:pra frente|pra tras|na musica))?", t)
    if m and _numero(m.group(2)) is not None:
        s = _numero(m.group(2)) * (60 if m.group(3).startswith("min") else 1)
        return ("spotify", {"cmd": "pular_segundos", "busca": str(-s if re.match(r"volt|vota|retroc|atras|recu", m.group(1)) or "pra tras" in t else s)})
    # voltar ao começo
    if f(r"(?:volta\w*|reinici\w*|recomec\w*|comec\w*|toca|tocar|coloca|bota)(?: (?:a|essa|esta) (?:musica|faixa))?(?: (?:do|pro|ao|desde o|no) (?:comeco|inicio)| de novo| denovo| outra vez)(?: (?:essa|esta) musica)?|(?:do|desde o) (?:comeco|inicio)|reinicia a musica|recomeca a musica|de novo|toca de novo", t):
        return ("spotify", {"cmd": "inicio"})
    # pausar
    if f(r"(?:pausa|pause|pausar|pausa ai|da (?:um |uma )?(?:pause|pausa)|para|pare|parar|para de tocar|para tudo|segura|chega de musica|desliga a musica|corta a musica|stop|silencio na musica|pausar a musica|parar a musica)(?: (?:a|o|essa|esse|isso|esta|ai))?(?: (?:musica|som|spotify|playlist|faixa))?", t):
        return ("midia", {"cmd": "pausar"})
    # retomar
    if f(r"(?:continua\w*|continue|despaus\w*|retom\w*|volta a tocar|voltar a tocar|da (?:o )?play|play|pode tocar|pode continuar|solta (?:o som|a musica)(?: de novo)?|volta (?:o som|a musica) de onde parou|continua(?:r)? tocando)(?: (?:a|o))?(?: (?:musica|som|spotify|playlist))?(?: de onde parou)?", t):
        return ("tocar", {"busca": "", "tipo": "retomar"})
    # anterior (antes de "próxima": "volta a música")
    if f(r"(?:(?:volta|voltar|volte|coloca|bota|toca|tocar|poe) (?:pra |a |na |uma )?(?:musica |faixa )?(?:anterior|de antes|que tava antes|passada))|anterior|voltar|volta|(?:a )?(?:musica|faixa) anterior|volta (?:a )?(?:uma|a) (?:musica|faixa)|volta a musica|volta uma|previous|a de antes", t):
        return ("midia", {"cmd": "anterior"})
    # próxima
    if f(r"(?:proxima|proximo|pula|pular|pule|passa|passar|avanca|avancar|skip|next|troca|trocar|muda|mudar|outra|manda a proxima|toca a proxima|tocar a proxima|coloca a proxima)(?: (?:a|de|pra|essa|esse|isso|uma|a proxima|pra proxima))*(?: (?:musica|faixa|som|essa))?", t) \
       or re.fullmatch(r"nao gostei (?:dessa|desta|disso)(?: musica)?(?: (?:pula|passa|proxima))?", t):
        return ("midia", {"cmd": "proxima"})
    # música aleatória: uma das suas curtidas, sorteada, com o aleatório ligado
    if f(rf"(?:{TOCAR}|{POR}|quero ouvir|sorteia)(?: (?:ai|pra mim|ae))* {ALEAT}(?: (?:ai|pra mim|ae|no spotify|do spotify))*", t) or f(r"sorteia (?:uma )?musica(?: pra mim)?", t):
        return ("tocar", {"busca": "", "tipo": "aleatoria"})
    # tocar já no aleatório: "toca minhas curtidas em ordem aleatória"
    m = f(r"(.+?) (?:em ordem aleatoria|aleatoriamente|no aleatorio|em modo aleatorio|no modo aleatorio|embaralhad\w*)", t)
    if m:
        a = entender(m.group(1)) if not f(rf"{TOCAR}", m.group(1)) else ("tocar", {"busca": "", "tipo": "retomar"})
        if a and a[0] == "tocar": return ("multi", [a, ("spotify", {"cmd": "aleatorio"})])
    # aleatório
    if re.search(r"\b(?:deslig\w*|tir\w*|desativ\w*|sai\w*|sem)\b(?: (?:o|a|do|da|de))?(?: modo| ordem)? (?:aleatori[oa]|shuffle)\b|(?:toca|tocar) (?:em|na) ordem$|^na ordem$", t): return ("spotify", {"cmd": "sem_aleatorio"})
    if f(r"(?:(?:liga\w*|ativa\w*|coloca\w*|bota\w*|poe|deixa|toca)(?: (?:o|no|em))? )?(?:modo |a )?(?:ordem )?(?:aleatori[oa]|shuffle|embaralh\w*|mistur\w*)(?: (?:as musicas|tudo|a playlist|ai))?", t): return ("spotify", {"cmd": "aleatorio"})
    # repetir
    if f(r"para de repetir|(?:tira|desliga|desativa)(?: (?:o|a|do|da))? (?:repeticao|repeat|repetir)|nao repete mais|sem repetir|sem repeat|repet\w* desativad\w*|desativa(?:r)? (?:o )?repetir", t): return ("spotify", {"cmd": "sem_repetir"})
    if f(r"(?:repete|repetir|repita) (?:a|essa|esse|o|este|esta) (?:playlist|album|disco|lista)|(?:coloca|liga|bota|deixa) (?:pra )?repetir (?:a|o) (?:playlist|album)|repete tudo", t): return ("spotify", {"cmd": "repetir_tudo"})
    if f(r"(?:repete|repetir|repita)(?: (?:essa|esta|a|esse))?(?: (?:musica|faixa|som))?(?: (?:sem parar|em loop|direto))?|(?:coloca|liga|bota|deixa)(?: (?:no|em|pra|essa musica no|essa musica em))? (?:repeat|repetir|repetindo|loop)(?: (?:essa|a) musica)?|repet\w* ativad\w*|ativa(?:r)? (?:o )?repetir", t):
        return ("spotify", {"cmd": "repetir"})
    # curtir / descurtir
    if f(r"(?:descurt\w*|tira|remove|apaga)(?: (?:essa|esta|a))?(?: (?:musica|faixa))? (?:das|dos|da|do) (?:minhas )?(?:curtidas|favoritas|favoritos|biblioteca)|descurte(?: essa)?(?: musica)?", t):
        return ("spotify", {"cmd": "descurtir"})
    if f(r"(?:curt\w*|salv\w*|favorit\w*|adicion\w*|coloca|bota|poe|guarda)(?: (?:essa|esta|esse|isso|a))?(?: (?:musica|faixa|som))? (?:nas|em|nos|pras|na|no) (?:minhas |minha |meus )?(?:curtidas|favoritas|favoritos|biblioteca)|"
         r"(?:salv\w*|curt\w*) das (?:minhas )?curtidas|"
         r"(?:salv\w*|adicion\w*) (?:essa|esta|esse|isso)(?: (?:musica|faixa|som))? (?:as|aos|a) (?:minhas |meus )?(?:curtidas|favoritas|favoritos|biblioteca)|"
         r"(?:curte|curtir|curta|salva|salvar|salve|favorita) (?:essa|esta|esse|isso)(?: (?:musica|faixa|som))?|da (?:um )?(?:like|coracao)(?: n\w+)?(?: (?:musica|faixa))?|(?:eu )?(?:gostei|gosto) (?:dessa|desta|muito dessa|muito desta)(?: musica)?|gostei|(?:amei|curti) essa(?: musica)?|adicion\w* (?:essa|esta) musica (?:nos|aos|as|nas) (?:meus |minhas )?(?:favoritos|favoritas|curtidas)", t):
        return ("spotify", {"cmd": "curtir"})
    # fila
    m = f(rf"(?:{POR}|adiciona|add|acrescenta) (?:na fila (.+)|(.+?) na fila)(?: (?:pra )?depois)?", t) or f(rf"depois (?:dessa|desta|disso)(?: musica)? {TOCAR} (.+)", t) or f(rf"{TOCAR} (.+?) (?:depois dessa|depois desta|em seguida|logo depois|na sequencia)(?: musica)?", t)
    if m:
        q = next(g for g in m.groups() if g); a, g = _resto(q)
        return ("spotify", {"cmd": "fila", "busca": g["busca"]}) if g["tipo"] == "track" and g["busca"] else None
    # volume da música
    v = _volume(t)
    if v: return v
    # tocar
    m = f(rf"({TOCAR})(?: (.+))?", t)
    if m: return _resto(m.group(2) or "", tira_ai=not re.search(r"(?:em|no|na|ouvir|escutar)$", m.group(1)))
    m = f(rf"{POR}(?: (?:ai|pra tocar|pra mim))* (.+?)(?: pra tocar)?", t)
    if m and (pediu_spotify or re.search(rf"\b(?:musicas?|som|sons|playlist|album|disco|cd|artista|banda|curtidas|favoritas|spotify|{GENEROS})\b|{EDITORIAL}", m.group(1)) or "pra tocar" in t or f(rf"{GIRIA}(?: ai)? .+", t)) \
       and not re.search(NAO_MUSICA, m.group(1)):
        return _resto(m.group(1))
    if f(CURTIDAS, t): return ("tocar", {"busca": "", "tipo": "curtidas"})  # "minhas músicas curtidas", sem verbo
    # falou "Spotify" e nada acima entendeu: é música, nunca vai pra IA (lenta e chuta). Só não pega abrir/fechar/pesquisar/volume.
    if pediu_spotify and not re.search(r"\d+ ?(?:%|por cento)", t) and not re.match(r"(?:abr|fech|pesquis|procur|busc|googl|mat|forc|finaliz|minimiz|maximiz|instal|atualiz|reinici|deslig|inici|execut|volume|som\b)", t):
        resto = re.sub(r"^\w+(?:ar|er|ir|a|e|o|ou|ando)\b\s*(?=\S)", "", t) if len(t.split()) > 1 and not re.match(r"(?:a|o|as|os|um|uma)\b", t) else t
        return _resto(re.sub(r"^(?:pra|para) (?:rodar|tocar) ", "", resto))
    return None

# frases curtas conhecidas: quando o reconhecimento erra uma letra ("despasa", "molo aleatorio", "tia repeticao"), comandos.parecido() compara com estas
CANON = ["pausa", "pausa a musica", "para a musica", "despausa", "continua", "continua a musica", "volta a tocar", "da play", "proxima", "proxima musica", "pula",
         "pula essa", "passa essa", "troca de musica", "musica anterior", "volta uma musica", "anterior", "volta do comeco", "reinicia a musica", "toca de novo",
         "modo aleatorio", "liga o aleatorio", "ativa o aleatorio", "ativa a ordem aleatoria", "desativa a ordem aleatoria", "desliga a ordem aleatoria", "ativa o shuffle", "avanca", "embaralha", "desliga o aleatorio", "tira o aleatorio", "repete essa musica", "repete",
         "coloca no repeat", "tira o repeat", "tira a repeticao", "para de repetir", "repete a playlist", "curte essa musica", "salva essa musica", "da like nessa musica",
         "que musica e essa", "quem canta essa", "o que ta tocando", "toca minhas curtidas", "toca minhas musicas curtidas", "toca mais desse artista",
         "toca o album dessa musica", "abaixa a musica", "aumenta a musica", "toca spotify", "toca uma musica"]
