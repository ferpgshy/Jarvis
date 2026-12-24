"""O cartão ao vivo do chat e do Code: a lista de tarefas, os sites que ele está abrindo e o que ele está pensando.
Só entra aqui o que aconteceu de verdade: a tarefa marca quando acabou, o site aparece quando foi aberto, e o pensamento é o texto que a IA escreveu pensando."""
import time

MAX_PENSOU, MAX_SITES = 12_000, 24
ORDEM = ("ver", "partes", "fazer", "sintaxe", "testar", "conferir", "revisar", "olhar", "validar")  # as fases do Code, na ordem em que acontecem


class Trabalho:
    def __init__(s, emite=lambda d: None, extra=None):
        s.emite, s.d, s.t0, s.ult = emite, {"tarefas": [], "sites": [], "notas": [], "pensou": "", "s": 0}, time.time(), 0
        if extra is not None: extra["trabalho"] = s.d
    def _manda(s, k): s.d["s"] = round(time.time() - s.t0); s.emite({"t": "w", "k": k, "v": s.d[k]})
    def esperou(s, seg):
        """A pergunta ficou na tela esperando o clique: isso não é tempo de trabalho."""
        s.t0 += max(0, seg); s.emite({"t": "desde", "s": max(0, round(time.time() - s.t0))})
    def _acha(s, id): return next((t for t in s.d["tarefas"] if t["id"] == id), None)

    # ---------- tarefas ----------
    def lista(s, *tarefas):
        """(id, texto) na ordem em que vão acontecer."""
        s.d["tarefas"] = [{"id": i, "x": x[:200], "e": "espera", "d": ""} for i, x in tarefas]; s._manda("tarefas")
    def _lugar(s, id):
        """Fase do Code entra sempre na ordem em que acontece, e não onde deu."""
        return next((k for k, y in enumerate(s.d["tarefas"]) if y["id"] in ORDEM and ORDEM.index(y["id"]) > ORDEM.index(id)), len(s.d["tarefas"]))
    def poe(s, id, x):
        """Uma tarefa que ainda vai acontecer: aparece vazia, esperando a vez."""
        if not s._acha(id): s.d["tarefas"].insert(s._lugar(id), {"id": id, "x": x[:200], "e": "espera", "d": ""}); s._manda("tarefas")
    def itens(s, id, itens):
        """O que tem dentro de uma tarefa: as partes do pedido, ou os arquivos que ele planejou. [(texto, estado)]"""
        t = s._acha(id); v = [{"x": x[:200], "e": e} for x, e in itens]
        if t and t.get("i") != v: t["i"] = v; s._manda("tarefas")
    def agora(s): return next((t["id"] for t in s.d["tarefas"] if t["e"] == "fazendo"), "")
    def vai(s, id, x="", d="", depois=""):
        """Começa esta (e fecha a que estava fazendo). Se não estava na lista, entra depois de `depois`, ou de quem estava fazendo."""
        t = s._acha(id); fazendo = next((k for k, y in enumerate(s.d["tarefas"]) if y["e"] == "fazendo"), None)
        if fazendo is not None and s.d["tarefas"][fazendo] is not t: s.d["tarefas"][fazendo]["e"] = "feito"
        if not t:
            t = {"id": id, "x": x[:200], "e": "", "d": ""}
            if id in ORDEM: s.d["tarefas"].insert(s._lugar(id), t)
        if not s._acha(id):
            onde = next((k for k, y in enumerate(s.d["tarefas"]) if y["id"] == depois), fazendo); feitas = [k for k, y in enumerate(s.d["tarefas"]) if y["e"] not in ("espera", "")]
            s.d["tarefas"].insert((onde if onde is not None else feitas[-1] if feitas else len(s.d["tarefas"]) - 1) + 1, t)
        t.update(e="fazendo", **({"d": d[:300]} if d else {}), **({"x": x[:200]} if x else {})); s._manda("tarefas")
    def feito(s, id, d="", e="feito"):
        t = s._acha(id)
        if t and (t["e"] != e or (d and d != t["d"])): t.update(e=e, **({"d": d[:300]} if d else {})); s._manda("tarefas")
    def det(s, id, d):
        t = s._acha(id)
        if t and t["d"] != d: t["d"] = d[:300]; s._manda("tarefas")
    def fecha(s, inteiro=True):
        """Acabou: o que não aconteceu sai da lista (inteiro) ou fica marcado como parado."""
        s.d["s"] = round(time.time() - s.t0)
        if inteiro and "pct" in s.d: s.d["pct"] = 100
        for t in s.d["tarefas"]:
            if t["e"] == "fazendo": t["e"] = "feito" if inteiro else "parou"
        s.d["tarefas"] = [t for t in s.d["tarefas"] if t["e"] != "espera"] if inteiro else s.d["tarefas"]
        for x in s.d["sites"]:
            if x["e"] == "lendo": x["e"] = "nao"

    # ---------- quanto falta, e o arquivo saindo ----------
    def anda(s, p):
        """A porcentagem nunca volta, e só chega em 100 quando acabou."""
        p = max(s.d.get("pct") or 0, min(99, int(p)))
        if p != s.d.get("pct"): s.d["pct"] = p; s._manda("pct")
    def escreve(s, arq=None, modo="", pedacos=(), pag=""):
        """O arquivo que a IA está escrevendo agora. escreve(arq, modo) começa, pedacos soma [(lado, texto)], e escreve() tira da tela."""
        if pedacos: s.emite({"t": "w", "k": "escreve", "xs": [list(x) for x in pedacos]})
        else: s.emite({"t": "w", "k": "escreve", "v": {"arq": arq, "modo": modo, **({"pag": pag} if pag else {})} if arq is not None else None})  # pag: a página que mostra este arquivo

    def prints(s, v): s.d["prints"] = v; s._manda("prints")

    # ---------- sites ----------
    def site(s, estado, paginas):
        """estado: "lendo", "li" ou "nao". paginas: o que a pesquisa devolve ({titulo, site, url})."""
        mudou = False
        for p in paginas:
            u, nome = p.get("url") or "", p.get("site") or ""
            if not nome: continue
            v = next((x for x in s.d["sites"] if (u and x["url"] == u) or (not x["url"] or not u) and (x["site"], x["titulo"]) == (nome, p.get("titulo", "")[:120])), None)
            if v: mudou |= v["e"] != estado; v["e"] = estado; v["url"] = v["url"] or u
            elif len(s.d["sites"]) < MAX_SITES: s.d["sites"].append({"site": nome[:60], "titulo": p.get("titulo", "")[:120], "url": u, "e": estado}); mudou = True
        if mudou: s._manda("sites")

    # ---------- pensamento ----------
    def nota(s, x):
        """Uma linha do que ele entendeu ou decidiu."""
        x = " ".join(x.split())[:300]
        if x and x not in s.d["notas"]: s.d["notas"].append(x); s._manda("notas")
    def pensa(s, pedaco=""):
        if not pedaco or len(s.d["pensou"]) >= MAX_PENSOU: return
        s.d["pensou"] += pedaco; s.emite({"t": "w", "k": "pensa", "x": pedaco})
