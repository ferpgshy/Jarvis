"""O cartão ao vivo do chat e do Code: a lista de tarefas, os sites que ele está abrindo e o que ele está pensando.
Só entra aqui o que aconteceu de verdade: a tarefa marca quando acabou, o site aparece quando foi aberto, e o pensamento é o texto que a IA escreveu pensando."""
import time

MAX_PENSOU, MAX_SITES = 12_000, 24


class Trabalho:
    def __init__(s, emite=lambda d: None, extra=None):
        s.emite, s.d, s.t0, s.ult = emite, {"tarefas": [], "sites": [], "notas": [], "pensou": "", "s": 0}, time.time(), 0
        if extra is not None: extra["trabalho"] = s.d
    def _manda(s, k): s.d["s"] = round(time.time() - s.t0); s.emite({"t": "w", "k": k, "v": s.d[k]})
    def _acha(s, id): return next((t for t in s.d["tarefas"] if t["id"] == id), None)

    # ---------- tarefas ----------
    def lista(s, *tarefas):
        """(id, texto) na ordem em que vão acontecer."""
        s.d["tarefas"] = [{"id": i, "x": x[:200], "e": "espera", "d": ""} for i, x in tarefas]; s._manda("tarefas")
    def vai(s, id, x="", d="", depois=""):
        """Começa esta (e fecha a que estava fazendo). Se não estava na lista, entra depois de `depois`, ou de quem estava fazendo."""
        t = s._acha(id); fazendo = next((k for k, y in enumerate(s.d["tarefas"]) if y["e"] == "fazendo"), None)
        if fazendo is not None and s.d["tarefas"][fazendo] is not t: s.d["tarefas"][fazendo]["e"] = "feito"
        if not t:
            t = {"id": id, "x": x[:200], "e": "", "d": ""}; onde = next((k for k, y in enumerate(s.d["tarefas"]) if y["id"] == depois), fazendo); feitas = [k for k, y in enumerate(s.d["tarefas"]) if y["e"] not in ("espera", "")]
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
        for t in s.d["tarefas"]:
            if t["e"] == "fazendo": t["e"] = "feito" if inteiro else "parou"
        s.d["tarefas"] = [t for t in s.d["tarefas"] if t["e"] != "espera"] if inteiro else s.d["tarefas"]
        for x in s.d["sites"]:
            if x["e"] == "lendo": x["e"] = "nao"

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
