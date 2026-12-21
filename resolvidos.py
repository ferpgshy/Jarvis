"""O que esta pessoa pediu, o Jarvis não entendeu, e agora entende: o launcher mostra no Início ("No seu PC: ... agora funciona").
Tudo aqui, no PC dela: lê o fim do jarvis.log e testa cada frase com as regras de hoje. Nada sai daqui."""
import json, re

FALHOU = ("[ignorei] pedaço de frase", "Jarvis: Não entendi", "Jarvis: Não peguei", "Jarvis: Não sei fazer isso")
DE_FORA = {"responder", "parar", "dormir", "mensagem", "relato", "tocar", "pesquisar", "nota", "digitar", "agente"}  # conversa solta ou pessoal demais pra mostrar na tela

def acha(log, interpretar, maximo=3):
    ls = [l.strip() for l in log.splitlines() if l.strip()]; r = []
    for i in range(len(ls) - 1, -1, -1):
        if not ls[i].startswith("Você: ") or not any(x.startswith(FALHOU) for x in ls[i + 1:i + 3]): continue
        f = ls[i][6:].strip(" .!?"); k = f.lower()
        if not 8 <= len(f) <= 60 or any(k == x.lower() for x in r): continue
        try: c = interpretar(f)
        except Exception: continue
        if c and all(a not in DE_FORA for a, _ in c): r.append(f)
        if len(r) >= maximo: break
    return r

def confere(dados, versao, interpretar):
    """Uma vez por versão. Devolve as frases (e deixa em dados/resolvidos.json pro launcher)."""
    arq = dados / "resolvidos.json"
    try: antes = json.loads(arq.read_text("utf-8"))
    except (OSError, ValueError): antes = {}
    if antes.get("versao") == versao: return antes.get("frases", [])
    try:
        with open(dados / "jarvis.log", "rb") as a: a.seek(0, 2); a.seek(max(0, a.tell() - 600_000)); log = a.read().decode("utf-8", "replace")
    except OSError: log = ""
    fs = acha(log, interpretar)
    try: arq.write_text(json.dumps({"versao": versao, "frases": fs}, ensure_ascii=False), "utf-8")
    except OSError: pass
    return fs
