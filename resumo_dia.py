""""Bom dia, Jarvis": a saudação com o resumo do dia. Só dado de verdade (hora, clima, alarmes e lembretes, dólar, PC, o que você fez hoje).
O que não responder a tempo fica de fora: nada é inventado."""
import concurrent.futures, datetime, re, shutil, time

SAUDA = {"manha": "Bom dia", "tarde": "Boa tarde", "noite": "Boa noite"}
DE_NOVO = 3 * 3600  # s: saudou de novo no mesmo período, não repete tudo
_ULT = {"per": None, "quando": 0.0}

# ---------- o que a pessoa fala ----------
_OI = r"(?:bo[mn]\s?di+a+|boa tarde+|boa noit\w*|good (?:morning|afternoon|evening|night)|buenos dias|(?:o )?papai chegou|cheguei(?: em casa| aqui)?|(?:eu )?(?:ja )?(?:to|estou) (?:em casa|de volta)|voltei|acordei)"
_JUNTO = (r"(?:ei|hey|rei|e ai|eai|eae|e ae|iai|opa|oi|ola|fala|salve|jarvis|javes|jarves|entao|muito|um|meu|minha|mano|cara|vei|velho|parceiro|amigo|querido|consagrado|chefe|mestre|irmao|campeao|po|ne|tudo bem|tudo certo|beleza|blz|tranquilo|"
          r"pra voce(?: tambem)?|pra vc|como (?:voce |vc |tu )?(?:ta|vai|esta|foi a noite)|dormiu bem|de novo|acorda|acorde|hoje|ai|pra nos|pra gente|galera|a todos|por favor)")
_PEDE = (r"(?:me )?(?:da|de|faz|faca|manda|fala|falar|conta|conte|solta|quero|diz|diga|passa|toca|bota|quais(?: sao)?|qual(?: e)?)?\s*(?:me )?(?:o |a |aquela |aquele |um |uma |as |os )?(?:meu |minha )?(?:briefing|intro|introducao|resumo da manha|relatorio da manha|boletim|novidades (?:do dia|de hoje)|panorama do dia)(?: do dia| de hoje| famosa| da manha)?"
         r"|(?:me )?(?:atualiza|atualize|situa|deixa a par|poe a par)(?: (?:do dia|das coisas|ai|de tudo|sobre o dia|do meu dia))?|me atualiza"
         r"|(?:o )?que (?:e que )?(?:eu )?(?:tem|tenho|temos|a gente tem) (?:pra|para) hoje|como (?:ta|esta|vai ser|vai estar|ficou) (?:o )?meu dia(?: hoje)?|como (?:ta|esta) (?:o )?dia hoje|(?:o )?que (?:eu )?tenho hoje|fala (?:do|sobre o) meu dia")
def regra(t):
    """Frase normalizada -> ("bom_dia", {"tudo": bool}) ou None. Só a saudação sozinha: "bom dia, abre o Discord" abre o Discord."""
    t = " ".join(re.sub(r"[^\w\s]", " ", t).split())
    if re.fullmatch(rf"(?:{_JUNTO}\s+)*(?:{_PEDE})(?:\s+{_JUNTO})*", t): return ("bom_dia", {"tudo": True})
    if re.fullmatch(rf"(?:{_JUNTO}\s+)*{_OI}(?:\s+(?:{_OI}|{_JUNTO}))*", t) and not re.fullmatch(r"(?:ja )?(?:acordei|voltei|cheguei)", t): return ("bom_dia", {"tudo": False})
    return None

# ---------- o dia ----------
def periodo(h): return "manha" if 5 <= h < 12 else "tarde" if 12 <= h < 18 else "noite"
def feriado(d):
    """Feriado nacional, ou ""."""
    fixos = {(1, 1): "Ano-Novo", (4, 21): "Tiradentes", (5, 1): "Dia do Trabalho", (9, 7): "Independência", (10, 12): "Nossa Senhora Aparecida", (11, 2): "Finados", (11, 15): "Proclamação da República", (11, 20): "Consciência Negra", (12, 25): "Natal"}
    a = d.year; g = a % 19; c = a // 100; h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30; i = h - (h // 28) * (1 - (29 // (h + 1)) * ((21 - g) // 11)); j = (a + a // 4 + i + 2 - c + c // 4) % 7; l = i - j
    pascoa = datetime.date(a, 3 + (l + 40) // 44, l + 28 - 31 * ((3 + (l + 40) // 44) // 4))
    return fixos.get((d.month, d.day)) or {pascoa - datetime.timedelta(2): "Sexta-feira Santa", pascoa + datetime.timedelta(60): "Corpus Christi"}.get(d, "")
def agenda(avisos, agora, per, descreve):
    """Alarmes e lembretes até o fim de hoje (de noite: até o fim de amanhã)."""
    alem = per == "noite" and agora.hour >= 18
    fim = datetime.datetime.combine(agora.date() + datetime.timedelta(days=1 if alem else 0), datetime.time(23, 59, 59)).timestamp()
    l = sorted((a for a in avisos if a.get("tipo") in ("alarme", "lembrete") and a.get("pausa") is None and agora.timestamp() < a["fim"] <= fim), key=lambda a: a["fim"])
    if not l: return "Nenhum alarme nem lembrete marcado pra amanhã." if alem else "Você não marcou nenhum alarme nem lembrete pra hoje."
    itens = [descreve(a) for a in l[:4]]; resto = len(l) - 4
    return "Você tem " + ("; ".join(itens[:-1]) + f" e {itens[-1]}" if len(itens) > 1 else itens[0]) + (f", e mais {resto}" if resto > 0 else "") + "."
def pc(temps, livre_gb):
    placa, proc = temps; quente = [f"{n} em {v} graus" for n, v, lim in (("a placa de vídeo", placa, 83), ("o processador", proc, 88)) if v and v >= lim]
    if quente: return f"Fica de olho no PC: {' e '.join(quente)}."
    if livre_gb is not None and livre_gb < 15: return f"O disco do Windows está quase cheio: só {livre_gb} giga livres."
    f = [f"placa de vídeo em {placa} graus"] if placa else [f"processador em {proc} graus"] if proc else []
    if livre_gb is not None: f.append(f"{livre_gb} giga livres no disco")
    return f"O PC está tranquilo, com {' e '.join(f)}." if f else ""

def partes(cfg, fontes, tudo=False, agora=None, limite=6.0):
    """Gera (texto, {"icone", "grande"}) um por um. A saudação sai na hora; o resto é buscado junto, enquanto ela é falada.
    fontes: {"hora", "data", "nome", "clima", "icone_clima", "avisos", "descreve", "dolar", "temps", "diario"} (funções)."""
    agora = agora or datetime.datetime.now(); per = periodo(agora.hour); n = fontes["nome"](); oi = SAUDA[per] + (f", {n}" if n else "")
    repete = not tudo and _ULT["per"] == (agora.date(), per) and time.time() - _ULT["quando"] < DE_NOVO; _ULT.update(per=(agora.date(), per), quando=time.time())
    if repete: yield f"{SAUDA[per]} de novo{', ' + n if n else ''}. {fontes['hora']()} Se quiser ouvir tudo outra vez, fala: me atualiza.", {"icone": "sol" if per != "noite" else "lua"}; return
    ex = concurrent.futures.ThreadPoolExecutor(4); fim = time.time() + limite
    pega = {k: ex.submit(f) for k, f in {"clima": lambda: fontes["clima"]("amanha" if per == "noite" and agora.hour >= 18 else "hoje"), "dolar": fontes["dolar"] if per == "manha" else lambda: "", "temps": fontes["temps"], "livre": lambda: shutil.disk_usage("C:\\").free // 2 ** 30}.items()}
    def v(k, padrao=""):
        try: return pega[k].result(max(0.05, fim - time.time()))
        except Exception as e: print(f"[bom dia] {k} ficou de fora: {type(e).__name__}"); return padrao
    try:
        hoje = agora.date(); fer = feriado(hoje); am = feriado(hoje + datetime.timedelta(1))
        yield f"{oi}. {fontes['hora']()} Hoje é {fontes['data']()}" + (f" Feriado de {fer}." if fer else f" Amanhã é feriado: {am}." if am else ""), {"icone": "lua" if per == "noite" else "sol"}
        c = v("clima")
        if c and not c.startswith(("Não", "Deu erro")): yield c, fontes["icone_clima"](c)
        yield agenda(fontes["avisos"](), agora, per, fontes["descreve"]), {"icone": "relogio"}
        d = v("dolar")
        if d and not d.startswith(("Não", "Deu erro")): yield d, {"icone": "globo"}
        if per != "manha":
            h = fontes["diario"]()
            if h and "quase nada" not in h and "não tenho" not in h: yield h, {"icone": "relogio"}
        p = pc(v("temps", (None, None)) or (None, None), v("livre", None))
        if p: yield p, {"icone": "check" if "tranquilo" in p else "alerta"}
        yield {"manha": "Tudo pronto por aqui. É só pedir.", "tarde": "Tô por aqui, é só pedir.", "noite": "Se for dormir, fala vai dormir que eu descanso também."}[per], {"icone": "estrela" if per != "noite" else "lua"}
    finally: ex.shutdown(wait=False, cancel_futures=True)
