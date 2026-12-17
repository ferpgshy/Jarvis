"""Cotação de moedas por regra ("quanto tá o dólar?", "100 dólares em reais", "50 reais em euro"): sempre de uma fonte de verdade,
nunca da IA (ela respondia um valor de cabeça). Fontes grátis e sem chave: AwesomeAPI (na hora) e, se ela cair, a referência
diária do open.er-api.com. Sem internet, ele diz que não conseguiu ver: nunca chuta."""
import re, time

# código: (como se fala no texto já sem acento, singular, plural, artigo)
MOEDAS = {
    "CAD": (r"dolar(?:es)? canadenses?", "dólar canadense", "dólares canadenses", "O"),
    "AUD": (r"dolar(?:es)? australianos?", "dólar australiano", "dólares australianos", "O"),
    "USD": (r"dolar(?:es)?(?: americanos?)?", "dólar", "dólares", "O"),
    "EUR": (r"euros?", "euro", "euros", "O"),
    "GBP": (r"libras? esterlinas?|libras?", "libra", "libras", "A"),
    "ARS": (r"pesos? argentinos?", "peso argentino", "pesos argentinos", "O"),
    "JPY": (r"ienes?|yenes?|yens?", "iene", "ienes", "O"),
    "CHF": (r"francos? suicos?", "franco suíço", "francos suíços", "O"),
    "CNY": (r"yuans?|iuans?", "yuan", "yuans", "O"),
    "BTC": (r"bitcoins?|bit coins?", "bitcoin", "bitcoins", "O"),
    "ETH": (r"ethereums?|etherium", "ethereum", "ethereum", "O"),
}
CRIPTO = {"BTC", "ETH"}
# o que pode sobrar na frase além da moeda: qualquer outra palavra ("por que", "inventou", "ontem", "iphone") não é pedido de cotação
_ENCHE = set("quanto quantos qual que como ta esta tao estao o a os as e eh um uma do da de dos das valor preco cotacao cotado cotada valendo custa custam custando vale valem "
             "hoje agora dia em no na momento real reais brasil comercial turismo me fala diz ve mostra ai pra para mim jarvis por favor saber quero queria voce vc sabe mesmo nesse neste "
             "aqui ne entao subiu caiu baixou sao da dao converte converter convertido quantia equivale equivalem atual atualizado atualizada exato exata certo certa ei bom dia tarde noite".split())
_PERGUNTA = re.compile(r"\b(?:quant[oa]s?|valor|preco|cotac\w*|cotad\w|valendo|vale[mn]?|custa\w*|subiu|caiu|baixou|convert\w*|equival\w*|(?:a )?como (?:ta|esta))\b")
_POR_EXTENSO = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "quinze": 15, "vinte": 20,
                "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100, "duzentos": 200, "trezentos": 300,
                "quatrocentos": 400, "quinhentos": 500, "seiscentos": 600, "setecentos": 700, "oitocentos": 800, "novecentos": 900, "mil": 1000}
_NUM = r"(?:\d+(?:[.,]\d+)?(?: (?:mil|milhao|milhoes))?|(?:" + "|".join(_POR_EXTENSO) + r")(?: mil)?)"


def _n(s):
    """"2,50" / "cem" / "dois mil" / "5 mil" -> número."""
    ps = s.split(); v = float(ps[0].replace(",", ".")) if ps[0][0].isdigit() else float(_POR_EXTENSO[ps[0]])
    return v * {"mil": 1e3, "milhao": 1e6, "milhoes": 1e6}[ps[1]] if len(ps) > 1 else v


def regra(texto):
    """Pedido de cotação ou conversão -> ("cotacao", {...}); qualquer outra conversa sobre dinheiro -> None."""
    from comandos import norm
    t = norm(re.sub(r"(\d),(\d)", r"\1.\2", re.sub(r"(?i)(?:US\$|U\$)\s*([\d.,]+)", r"\1 dólares", texto)))  # a vírgula do número sobrevive ao norm como ponto
    t = re.sub(r"\br\$? (\d[\d.]*(?: mil)?)", r"\1 reais", t)
    if re.search(r"\b(?:por ?que|pq|porque|ontem|amanha|semana|mes|ano|pesquis\w*|google|abr\w+|toca\w*)\b", t): return None
    achou = None
    for cod, (fala, *_r) in MOEDAS.items():
        m = re.search(rf"\b(?:{fala})\b", t)
        if m: achou = (cod, fala, m); break
    if not achou: return None
    cod, fala, m = achou
    if cod == "GBP" and not re.search(r"esterlina|cotac|reais|real|valendo", t) and not re.search(r"\b(?:ta|esta) a libra\b", t): return None  # libra também é peso
    valor, inverso = None, False
    inv = re.search(rf"\b({_NUM}) (?:reais|real)\b(?=.*\b(?:{fala})\b)", t)          # "50 reais em dólar"
    dir_ = re.search(rf"\b({_NUM}) (?:{fala})\b", t)                                  # "100 dólares (em reais)"
    if inv: valor, inverso, resto = _n(inv.group(1)), True, t.replace(inv.group(0), " ", 1)
    elif dir_: valor, resto = _n(dir_.group(1)), t.replace(dir_.group(0), " ", 1)
    else: resto = t
    resto = re.sub(rf"\b(?:{fala})\b", " ", resto)
    if any(p not in _ENCHE for p in resto.split()): return None
    converte = valor is not None and (inverso or re.search(r"\b(?:reais|real)\b", resto))
    if not converte and not _PERGUNTA.search(t): return None
    if valor == 1 and not inverso: valor = None  # "quanto tá um dólar": é a cotação
    return ("cotacao", {"moeda": cod, "valor": valor, "inverso": inverso})


def _busca(cod):
    """(reais por unidade, variação % do dia ou None, idade em segundos, é referência diária?). Erro em todas as fontes -> exceção."""
    import requests
    try:
        d = requests.get(f"https://economia.awesomeapi.com.br/json/last/{cod}-BRL", timeout=6); d.raise_for_status(); d = d.json()[cod + "BRL"]
        v = float(d["bid"])
        if v > 0: return v, float(d["pctChange"]), max(0, time.time() - int(d["timestamp"])), False
    except Exception as e: print("[cotação] AwesomeAPI:", type(e).__name__)
    if cod in CRIPTO: raise RuntimeError("sem fonte")
    d = requests.get("https://open.er-api.com/v6/latest/" + cod, timeout=6); d.raise_for_status(); d = d.json()
    return float(d["rates"]["BRL"]), None, max(0, time.time() - int(d["time_last_update_unix"])), True


def dinheiro(v, um="real", varios="reais", cent=True):
    """5.6673 -> "5 reais e 67 centavos"; 261002 -> "261 mil reais"; 8457.79 -> "8458 reais"."""
    if v >= 1e6: return f"{v / 1e6:.2f}".rstrip("0").rstrip(".").replace(".", ",") + (" milhão de " if v < 2e6 else " milhões de ") + varios
    if v >= 10000: return f"{v / 1000:.0f} mil {varios}"
    if v >= 1000 or not cent: return f"{v:.0f} {varios}"
    c = round(v * 100); r, c = divmod(c, 100)
    ps = ([f"{r} {um if r == 1 else varios}"] if r else []) + ([f"{c} centavo" + ("s" if c != 1 else "")] if c else [])
    return " e ".join(ps) or "menos de 1 centavo"


def cotacao(moeda="USD", valor=None, inverso=False):
    moeda = str(moeda or "USD").upper()
    if moeda not in MOEDAS: return "Não consegui ver essa moeda."
    _f, um, varios, art = MOEDAS[moeda]
    try: v, var, idade, diaria = _busca(moeda)
    except Exception as e:
        print("[cotação]", type(e).__name__); return f"Não consegui ver a cotação d{art.lower()} {um} agora. Tenta de novo daqui a pouco."
    if valor:
        valor = float(valor)
        if inverso:
            q = valor / v
            if moeda in CRIPTO: return f"{dinheiro(valor)} dão {q:.6f}".rstrip("0").replace(".", ",") + f" {um}."
            return f"{dinheiro(valor)} dão {dinheiro(q, um, varios)}."
        qtd = f"{valor:.2f}".rstrip("0").rstrip(".").replace(".", ",")
        return f"{qtd} {varios if valor != 1 else um} dão {dinheiro(valor * v)}."
    if v < 0.1: f = f"100 {varios} valem {dinheiro(v * 100)}"                      # peso argentino, iene: por 100, senão dá "0 centavos"
    else: f = f"{art} {um} tá em {dinheiro(v)}"
    if diaria: return f + ", pela referência do dia."
    if idade > 3 * 3600 and moeda not in CRIPTO: return f + ", no último fechamento."  # noite, fim de semana e feriado: o mercado está parado
    if var is not None and abs(var) >= 0.05: f += f", {'subindo' if var > 0 else 'caindo'} {abs(var):.1f} por cento hoje".replace(".", ",")
    return f + "."
