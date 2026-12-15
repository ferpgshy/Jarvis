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
