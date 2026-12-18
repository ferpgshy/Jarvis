"""O nome da pessoa (config "nome_usuario", o campo "Seu nome" no Início do launcher): o Jarvis chama pelo nome DE VEZ EM QUANDO.
Quem decide a vez é este código, não a IA (ela sozinha ou esquecia ou repetia o nome em toda frase): no máximo 1 resposta a cada
4, nunca em respostas seguidas e nunca duas vezes em 1 minuto e meio."""
import random, re, time

CHANCE, ENTRE, PAUSA = 0.3, 3, 90  # 30% das vezes, com pelo menos 3 respostas e 90 s desde a última
_CONTA = {"desde": ENTRE, "quando": 0.0}


def nome(cfg):
    """O nome limpo: só letras, espaço, hífen e apóstrofo, até 30 letras ("  fernando  " -> "Fernando")."""
    n = re.sub(r"[^\w\s'-]|\d|_", "", str((cfg or {}).get("nome_usuario") or "")).strip()
    n = re.sub(r"\s+", " ", n)[:30].strip()
    return " ".join(p[:1].upper() + p[1:] if p.islower() else p for p in n.split())


def vez(cfg):
    """Esta resposta chama pelo nome? Devolve o nome (e conta como usado) ou ""."""
    n = nome(cfg)
    if not n: return ""
    _CONTA["desde"] += 1
    if _CONTA["desde"] > ENTRE and time.time() - _CONTA["quando"] > PAUSA and random.random() < CHANCE:
        _CONTA["desde"] = 0; _CONTA["quando"] = time.time(); return n
    return ""


def na_frase(frase, n):
    """Põe o nome no primeiro respiro da frase: "Falou! Qualquer coisa" -> "Falou, Ana! Qualquer coisa"; "Indo dormir. Até mais." -> "... Até mais, Ana."."""
    if not n: return frase
    m = re.search(r"[!?.]", frase)
    if not m: return f"{frase}, {n}"
    if len(frase[:m.start()].split()) <= 1 or m.end() >= len(frase.rstrip()): return frase[:m.start()] + f", {n}" + frase[m.start():]  # "Falou, Ana!"
    fim = frase.rstrip(); return fim[:-1] + f", {n}" + fim[-1]  # "Indo dormir. Até mais, Ana."


def instrucao(cfg):
    """Pra IA: o que fazer com o nome nesta resposta."""
    n = vez(cfg)
    if n: return (f"A pessoa se chama {n}. Nesta resposta, use o nome dela UMA vez, de um jeito natural, como um amigo falaria, DENTRO de uma frase que já "
                  f"responde (de preferência no fim dela: \"..., {n}.\"). Nunca sozinho nem como saudação (nada de \"Oi, {n}\" ou \"E aí, {n}\").")
    if nome(cfg): return "Nesta resposta não use o nome da pessoa."
    return ""
