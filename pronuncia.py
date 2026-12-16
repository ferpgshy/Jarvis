"""Separa os trechos em inglês da fala ("Tocando Shape of You, de Ed Sheeran") pra eles saírem com a voz em inglês.
A voz brasileira nunca aprendeu os sons do inglês: medido pelo reconhecimento de voz, ela acerta 58% dos títulos em inglês e a voz inglesa, 90%."""
import re

# palavras curtas do inglês: só contam como inglês perto de outra palavra inglesa ("Eye of the Tiger"), nunca sozinhas
LIGACAO = {"of", "the", "an", "to", "in", "on", "at", "for", "and", "or", "my", "you", "your", "i", "it", "is", "be", "we", "us", "our", "he", "she",
           "his", "her", "they", "this", "that", "with", "from", "by", "up", "out", "all", "love", "like", "time", "life", "man", "boy", "girl",
           "baby", "one", "two", "only", "never", "ever", "more", "again", "away", "down", "over", "into", "not", "are", "was", "were", "can", "will", "just",
           "home", "free", "fire", "rain", "sun", "moon", "star", "stars", "heart", "dream", "dreams", "world", "night", "day", "days", "way", "back", "lose", "live"}
# palavras inglesas sem marca de escrita do inglês, mas que quase sempre aparecem em títulos e nomes
INGLES = {"spirit", "lights", "heaven", "teen", "legends", "league", "duty", "call", "hotel", "jean", "billie", "rhapsody", "bohemian", "strike", "counter",
          "sweet", "child", "mine", "eye", "tiger", "blinding", "shape", "smells", "stairway", "queen", "beatles", "metallica", "nirvana", "coldplay", "eminem",
          "drake", "rihanna", "beyonce", "imagine", "dragons", "believer", "thunder", "radioactive", "bad", "guy", "happier", "perfect", "dance", "monkey",
          "someone", "somebody", "nothing", "everything", "forever", "together", "people", "little", "summer", "winter", "fall", "angel", "angels", "blue",
          "red", "green", "black", "white", "gold", "golden", "money", "power", "hope", "lonely", "crazy", "happy", "sad", "remember", "believe", "feel",
          "feeling", "game", "games", "player", "online", "battle", "royale", "craft", "minecraft", "fortnite", "roblox", "steam", "store", "studio", "code",
          "visual", "office", "word", "excel", "teams", "zoom", "chrome", "edge", "firefox", "brave", "discord", "whatsapp", "telegram", "netflix", "prime",
          "video", "disney", "plus", "max", "twitter", "reddit", "linkedin", "pinterest", "instagram", "facebook", "tiktok", "medal", "riot", "client",
          "valorant", "overwatch", "apex", "warzone", "battlefield", "call", "duty", "counter", "strike", "league", "legends", "rocket", "fall", "guys"}
# soam melhor do jeito brasileiro (medido: a voz inglesa erra estas)
BRASILEIRO = {"youtube", "twitch", "spotify", "uber", "ifood", "google", "android", "iphone", "windows", "jarvis", "ok", "jhow", "mc"}
PT = re.compile(r"[ãõçáéíóúâêôàü]", re.I)
MARCA = re.compile(r"th|sh(?!$)|w|y|k|ck|ee|oo|ght|ou(?=[^a-z]|$)|[bdfgkptv]$|[^aeiou][dtk]s$|ng$|(?<!o)n$|ie$|^wh|^x", re.I)
POUCO = {"voo", "enjoo", "creem", "leem", "veem", "deem", "show", "shows", "wi", "fi", "web", "site", "app", "pc", "tv", "ok", "dj", "cd", "dvd"}

def ingles(p):
    """A palavra (sem pontuação) é inglês com certeza razoável? Palavras curtas de ligação não contam sozinhas."""
    w = p.lower()
    if not w or not w.isalpha() or PT.search(w) or w in BRASILEIRO or w in POUCO: return False
    return w in INGLES or (len(w) >= 3 and bool(MARCA.search(w)) and w not in LIGACAO)

def separa(texto):
    """[("pt"|"en", trecho)] na ordem da fala. Trechos em inglês: palavras inglesas + as de ligação entre/ao lado delas."""
    toks = re.findall(r"\S+", texto)
    if not toks: return []
    limpo = [re.sub(r"[^\w'-]", "", t).strip("'-") for t in toks]
    en = [ingles(w) and not re.search(r"\w[./\\]\w", t) for w, t in zip(limpo, toks)]  # arquivo e site (lista.txt) ficam com a voz brasileira
    comeco = [i == 0 or bool(re.search(r"[.!?:]$", toks[i - 1])) for i in range(len(toks))]
    # puxa as palavras de ligação ("of", "the", "you") que encostam num trecho inglês, sem atravessar pontuação forte
    mudou = True
    while mudou:
        mudou = False
        for i, w in enumerate(limpo):
            if en[i] or w.lower() not in LIGACAO: continue
            viz = [j for j in (i - 1, i + 1) if 0 <= j < len(toks) and en[j] and not re.search(r"[.!?:;]$", toks[min(i, j)])]
            if viz: en[i] = True; mudou = True
        for i, w in enumerate(limpo):  # nome com maiúscula colado num nome inglês vai junto ("Ed Sheeran", "Dryver Music"); não o começo da frase
            if en[i] or not w[:1].isupper() or comeco[i] or PT.search(w) or w.lower() in BRASILEIRO: continue
            viz = [j for j in (i - 1, i + 1) if 0 <= j < len(toks) and en[j] and limpo[j][:1].isupper() and not re.search(r"[,.!?:;]$", toks[min(i, j)])]
            if viz: en[i] = True; mudou = True
    # palavra de ligação sozinha não vira inglês; nome inglês de uma palavra só vira
    partes, atual, lado = [], [], None
    for t, e in zip(toks, en):
        l = "en" if e else "pt"
        if l != lado and atual: partes.append((lado, " ".join(atual))); atual = []
        lado = l; atual.append(t)
    if atual: partes.append((lado, " ".join(atual)))
    out = []
    for l, t in partes:  # o trecho inglês não leva a pontuação do fim (vírgula/ponto ficam pra pausa natural da voz brasileira)
        if l == "en":
            m = re.match(r"^(.*?)([,.!?;:]*)$", t); t, pont = m.group(1), m.group(2)
            out.append(("en", t))
            if pont: out.append(("pt", pont))
        else: out.append((l, t))
    return [(l, t) for l, t in out if t.strip()]

# ---------- números por extenso ----------
# O espeak lê algarismo compondo mal: "24" vira "vintchi-iquatro" (um "i" grudado e esticado). Por extenso sai limpo.
_UN = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze catorze quinze dezesseis dezessete dezoito dezenove".split()
_DEZ = "_ _ vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split()
_CEM = "_ cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split()

def _ate_mil(n):
    if n < 20: return _UN[n]
    if n < 100: return _DEZ[n // 10] + ("" if n % 10 == 0 else " e " + _UN[n % 10])
    if n == 100: return "cem"
    return _CEM[n // 100] + ("" if n % 100 == 0 else " e " + _ate_mil(n % 100))

def extenso(n):
    """Inteiro >= 0 por extenso em português do Brasil (até a casa dos bilhões)."""
    if n < 1000: return _ate_mil(n)
    partes = []
    for valor, sing, plur in ((10 ** 9, "um bilhão", "bilhões"), (10 ** 6, "um milhão", "milhões"), (1000, "mil", "mil")):
        q, n = divmod(n, valor)
        if q: partes.append(sing if q == 1 else f"{extenso(q)} {plur}")
    if n: partes.append(("e " if n < 100 or n % 100 == 0 else "") + _ate_mil(n))
    return " ".join(partes).replace("  ", " ")

def numeros_por_extenso(texto):
    """24 graus -> vinte e quatro graus; 27,5 -> vinte e sete vírgula cinco; 16% -> dezesseis por cento. Horas (20:45) e telefones ficam."""
    def troca(m):
        inteiro, dec, pct = m.group(1), m.group(2), m.group(3)
        s = extenso(int(inteiro.replace(".", "")))
        if dec: s += " vírgula " + " ".join(_UN[int(c)] for c in dec) if len(dec) > 2 or dec.startswith("0") else f" vírgula {extenso(int(dec))}"
        return s + (" por cento" if pct else "")
    return re.sub(r"(?<![\w:/.,-])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?\s*(%)?(?![\w:/]|[.,]\d)", troca, texto)  # versão (1.0.27), IP e hora ficam

# ---------- dicionário de pronúncia (voz em português) ----------
# Nomes em inglês que a voz brasileira lia com a sílaba forte errada ("Jar-VÍS", "lâun-CHÉR", "hi-Ó-tchi").
# Conferido pelos fonemas: cada grafia abaixo sai como um brasileiro fala. O que já saía certo (Spotify,
# YouTube, Windows, Discord, Valorant, login...) fica fora de propósito.
LEXICO = {"jarvis": "Djárvis", "launcher": "Lâuntcher", "riot": "Ráiot", "client": "Cláient", "cheat": "tchít", "claude": "Clód",
          "premium": "Prêmium", "headset": "Rédséti", "medal": "Médau", "gmail": "Djímêiu", "bluetooth": "Blutúfi",
          "league of legends": "Lígui óf Lédjends"}
SIGLAS = {"IA": "i á", "IAs": "i ás"}  # só em maiúscula: "ia" minúsculo é o verbo ir
_RE_LEX = re.compile(r"(?<![\w])(" + "|".join(sorted(map(re.escape, LEXICO), key=len, reverse=True)) + r")(?![\w])", re.I)
_RE_SIG = re.compile(r"(?<![\w])(" + "|".join(SIGLAS) + r")(?![\w])")

# O Kokoro lê alguns nomes diferente do Piper ("Spotify" saía "Spotchífi", "Code" "Códji", "Xbox" "Sbóks"). Conferido pelos fonemas dele.
LEXICO_KOKORO = {"spotify": "Spótifai", "code": "Côud", "xbox": "Équis bóx", "nvidia": "Ênvídia", "wi-fi": "Uái-fái", "excel": "Écsél", "launcher": "Láuncher"}
_RE_KOK = re.compile(r"(?<![\w])(" + "|".join(sorted(map(re.escape, LEXICO_KOKORO), key=len, reverse=True)) + r")(?![\w])", re.I)

def lexico(texto, motor="piper"):
    """Troca nomes estrangeiros pela grafia que a voz brasileira pronuncia certo."""
    if motor == "kokoro": texto = _RE_KOK.sub(lambda m: LEXICO_KOKORO[m.group(1).lower()], texto)
    texto = _RE_LEX.sub(lambda m: LEXICO[m.group(1).lower()], texto)
    return _RE_SIG.sub(lambda m: SIGLAS[m.group(1)], texto)
