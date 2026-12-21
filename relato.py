"""Contar um problema ou dar uma ideia por voz: "Ei Jarvis, quero reclamar que a ilha sumiu". Ele lê de volta, pergunta se manda e
vira um relato pro criador do Jarvis (telemetria.relato). Só vai o que a pessoa falou e confirmou, com a versão do Jarvis e do Windows."""
import re

COISA = r"(?:problemas?|bugs?|bug|bugues?|erros?|reclamac(?:ao|oes)|sugest(?:ao|oes)|ideias?|feedback|defeitos?|falhas?|chamado|ticket|melhorias?|elogio)"
FAZ = r"(?:relat|report|registr|mand|envi|abr|cont|deix|faz|fac|dar|da|de|escrev|inform|notific|anot)\w*"
CRIADOR = r"(?:(?:o |a |ao |pro |pra |para o |para a )?(?:teu |seu |meu )?(?:criador|desenvolvedor|dev|dono|programador|cara que (?:te |)(?:fez|criou)(?: voce)?|equipe|pessoal|suporte)(?: d[oe] jarvis| dele)?)"
LIGA = r"(?:que|de que|dizendo que|falando que|avisando que|sobre|com|n[oa]|d[oa]|e que|porque|pra|para)"
_FORA = re.compile(r"\b(?:matematica|charada|piada|logica|historia|github|lista|notas?|discord|whatsapp|zap)\b")

def _resto(t, m):
    r = t[m.end():].strip(" ,.:"); r = re.sub(r"^(?:(?:pr[oa]|para [oa]|ao) (?:teu |seu )?(?:criador|desenvolvedor|dev|suporte|jarvis)(?: do jarvis)?\s*)", "", r)
    return re.sub(r"^(?:que|de que|dizendo que|falando que|avisando que|sobre|e que|porque|aqui|ai|:)\s+", "", r).strip()

def regra(t):
    """Texto já sem acento -> ("relato", {...}) ou None."""
    s = re.sub(r"\s+", " ", re.sub(r"[^\w\s%]", " ", t)).strip(); s = re.sub(r"^(?:(?:ei |ola |fala )?jarvis |(?:mano|cara|po|olha|entao|por favor) )+", "", s); s = re.sub(r"(?: (?:por favor|pfv|ai|aqui|agora|mano|cara|jarvis|rapidinho))+$", "", s) if not re.search(r"d[oe] jarvis$", s) else s
    s = re.sub(r"^(?:eu )?(?:quero|queria) que (?:voce|vc|tu) (?=\w)", "", s); s = re.sub(r"^(?:(?:eu )?(?:quero|queria|preciso|gostaria de|vou|tenho que|posso|da pra|tem como|deixa eu)|(?:voce |vc )?(?:pode|poderia|consegue)|como (?:eu )?(?:faco pra|posso))(?: te| me)? (?=\w)", "", s)
    if re.fullmatch(r"(?:(?:voce|vc|tu) (?:errou|entendeu errado|fez errado|nao entendeu(?: nada)?|nao fez nada|bugou)(?: de novo| tudo)?|nao (?:era|foi|e) (?:bem )?isso(?: que eu (?:pedi|falei|queria|disse))?|(?:isso|voce|vc|o jarvis) (?:ta|esta) (?:bugad[oa]|quebrad[oa]|com (?:bug|defeito|problema))|(?:que bug|bugou|deu bug|ta bugado|ta bugada)(?: aqui| de novo)?)", s):
        return ("relato", {"texto": "", "tipo": "errou"})
    m = re.match(rf"(?:avis|fal|diz|dig|cont|inform|mand|reclam|pec|ped)\w* (?:um recado |uma mensagem )?{CRIADOR}(?: (?:que|pra|para|dizendo que|falando que))?(?: |$)", s)
    if m and re.search(r"\b(?:criador|desenvolvedor|dev|programador|suporte|fez|criou|equipe|dono do jarvis)\b", m.group(0)): return ("relato", {"texto": _resto(s, m), "tipo": "problema"})
    m = re.match(rf"(?:{FAZ} |tenho |tem )(?:(?:um|uma|uns|umas|o|a|esse|essa|outro|outra) )?(?:novo |nova )?{COISA}\b", s)
    if m:
        if _FORA.search(s): return None
        r = _resto(s, m); tem = re.match(r"(?:tenho|tem|cont|da |de |faz|fac)", s)  # "tenho um problema no carro" não é do Jarvis
        if tem and r and not re.search(r"\bjarvis\b|\bvoce\b|\bilha\b|\blauncher\b", s): return None
        return ("relato", {"texto": r, "tipo": "sugestao" if re.search(r"\b(?:sugest|ideia|melhoria|elogio)", m.group(0)) else "problema"})
    m = re.match(r"(?:reclam|report|relat)(?:ar|a|e)\b(?: (?:que|do|da|de|sobre))?(?: |$)", s)
    if m and not _FORA.search(s): return ("relato", {"texto": _resto(s, m), "tipo": "problema"})
    return None

PERGUNTA = {"errou": "Foi mal. Me conta o que era pra acontecer, que eu mando pra corrigirem.", "sugestao": "Boa. Qual é a ideia?", "problema": "Me conta o que aconteceu."}
def executa(texto, tipo, perguntar, confirmar, manda):
    """perguntar/confirmar: por voz. manda(texto, tipo) -> True se chegou."""
    if not texto: texto = (perguntar(PERGUNTA.get(tipo, PERGUNTA["problema"])) or "").strip()
    n = re.sub(r"[^\w\s]", "", texto.lower()).strip()
    if len(n) < 4 or re.fullmatch(r"(?:nada|nao|deixa|esquece|cancela|nada nao|deixa pra la|para|tanto faz)(?: .{0,12})?", n): return "Beleza, não mandei nada."
    texto = texto[:1].upper() + texto[1:].rstrip(" .")
    if not confirmar(f"Entendi assim: {texto}. Mando pro criador do Jarvis?"): return "Beleza, não mandei nada."
    return "Mandei. Obrigado por contar, isso melhora o Jarvis pra todo mundo." if manda(texto, tipo) else "Não consegui mandar agora. Tenta de novo daqui a pouco, ou escreve no launcher, em Contar um problema."
