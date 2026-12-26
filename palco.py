"""O trabalho que está acontecendo, separado da janela que olha pra ele. Fechou a janela sem querer: ele continua, e quem abrir de novo vê tudo
até aqui e segue ao vivo. O que ficou pela metade por falta de luz ou reinício está guardado no banco (conversas.py) e volta por aqui também."""
import collections, json, threading, time
import chat

PALCOS, _T = {}, threading.Lock()  # "12" ou "t3" -> o que está sendo respondido agora nessa conversa
VIVO, CABE = 5, 60_000  # de quantos em quantos segundos confere se a janela ainda está lá; letras do arquivo ao vivo guardadas pra quem chega depois


class Ocupado(Exception): "Já está respondendo nesta conversa."


class Palco:
    def __init__(s, id): s.id, s.temp = str(id), str(id).startswith("t"); s.ja, s.fios, s.trava, s.acabou, s.t0, s._recados = {}, [], threading.Condition(), False, time.time(), []; s.longe = ""; s.pediu_em = 0  # tem pergunta na tela desde esta hora: o relógio fica parado até o clique
    def emite(s, d):
        """Uma novidade. Nunca falha: não ter ninguém olhando não é motivo pra parar."""
        if d.get("t") == "vivo": return
        if d["t"] == "desde": s.t0 = time.time() - d["s"]
        if d["t"] in ("pede", "pediu"): s.pediu_em = time.time() if d["t"] == "pede" else 0
        d = json.loads(json.dumps(d, ensure_ascii=False))  # uma foto de agora: o motor continua mexendo no original
        with s.trava:
            s._guarda(d)
            for f in s.fios: f.append(d)
            s.trava.notify_all()
    def _guarda(s, d):
        """O resumo do que já aconteceu, pra quem abrir no meio: o que se repete fica só com o último."""
        t, k = d["t"], d.get("k")
        if t == "p": s.ja.setdefault("p", {"t": "p", "x": ""})["x"] += d["x"]
        elif t == "limpa": s.ja.pop("p", None)
        elif t == "w" and k == "pensa": s.ja.setdefault("pensa", {"t": "w", "k": "pensa", "x": ""})["x"] += d["x"]
        elif t == "w" and k == "escreve":
            e = s.ja.get("escreve")
            if "v" in d: s.ja.pop("escreve", None); s.ja.update({"escreve": {**d, "xs": []}} if d["v"] else {})
            elif e:
                for lado, x in d["xs"]:
                    if e["xs"] and e["xs"][-1][0] == lado: e["xs"][-1][1] = (e["xs"][-1][1] + x)[-CABE:]
                    else: e["xs"].append([lado, x])
        elif t == "pediu": s.ja.pop("pede" + d["id"], None)
        elif t not in ("mudou", "desde"): s.ja[t + str(k or d.get("i", "") or (d.get("id", "") if t == "pede" else ""))] = d
    def recado(s, x):
        """O que a pessoa falou enquanto ele trabalha. Quem trabalha pega no próximo passo."""
        with s.trava: s._recados.append(str(x)[:4000]); s.longe = s.longe or getattr(chat.LONGE, "id", "")
    def pega_recados(s):
        with s.trava:
            r, s._recados = s._recados, []
            if r and s.longe: chat.LONGE.id = s.longe  # o recado veio do site: daqui pra frente o trabalho vale como pedido de lá, com os mesmos limites
            return r
    def termina(s):
        with s.trava: s.acabou = True; s.trava.notify_all()
    def alguem(s): return bool(s.fios)
    def assiste(s, emite):
        """Conta tudo que já foi e segue ao vivo até acabar. Volta quando acabou, ou quando a janela foi embora."""
        fio = collections.deque()
        with s.trava: fio.append({"t": "desde", "s": round((s.pediu_em or time.time()) - s.t0)}); fio.extend(json.loads(json.dumps(list(s.ja.values())))); s.fios.append(fio)
        try:
            while True:
                with s.trava:
                    if not fio and not s.acabou: s.trava.wait(VIVO)
                    ds = list(fio); fio.clear(); fim = s.acabou and not ds
                if fim: return
                for d in ds or [{"t": "vivo"}]: emite(d)
        finally:
            with s.trava: s.fios.remove(fio)
            if s.temp and not s.fios and not s.acabou: chat.para(s.id)  # conversa temporária some com a janela


def agora(id): p = PALCOS.get(str(id)); return p if p and not p.acabou else None
def recados(id): p = agora(id); return p.pega_recados() if p else []
def andando(): return [k for k, p in list(PALCOS.items()) if not p.acabou]
def esperando(): return [k for k, p in list(PALCOS.items()) if not p.acabou and any(x.startswith("pede") for x in list(p.ja))]  # paradas numa pergunta que a pessoa precisa responder

def comeca(id, faz, longe=None):
    """Põe um trabalho pra andar e devolve o palco dele. faz(palco) é quem responde."""
    with _T:
        if agora(id): raise Ocupado
        p = PALCOS[str(id)] = Palco(id); p.longe = getattr(chat.LONGE, "id", "") if longe is None else longe
    def vai():
        chat.LONGE.id = p.longe  # fio novo não herda a marca de quem pediu: sem isto, um pedido do site virava pedido de quem está na frente do PC
        try: faz(p)
        except Exception as e: print("[chat] trabalho:", repr(e)); chat.GANCHO["erro"](chat.sem_conteudo(e), "chat: trabalho"); p.emite({"t": "erro", "x": "Deu ruim aqui dentro e eu não terminei. Tenta de novo."})
        finally:
            sozinho = not p.alguem(); p.termina()
            if sozinho and not p.temp: chat.disco().muda_conversa(int(p.id), nao_lida=1)  # terminou sem ninguém olhando: a bolinha avisa
            with _T:
                if PALCOS.get(p.id) is p: del PALCOS[p.id]
    threading.Thread(target=vai, daemon=True, name="chat-palco").start(); return p


# ---------- o que ficou pela metade ----------
VEZES = 2  # quantas vezes ele continua sozinho o mesmo pedido. Se cair de novo, quem decide é a pessoa
_JA = [False]
def continua(conversa, sozinho=False, equipe=None):
    """Segue de onde parou. sozinho: voltou de um reinício; senão foi o botão. -> o palco, ou None se não tem o que continuar."""
    b = chat.disco(); a = b.andando(conversa)
    if not a: return None
    eu, c = b.mensagem(a["eu"]), b.conversa(conversa); depois = [m for m in b.mensagens(conversa) if m["id"] > a["eu"]] if eu else []
    if not eu or not c or any(m["papel"] == "eu" for m in depois) or (sozinho and depois): b.andando_tira(conversa); return None  # apagada, ou a resposta já tinha sido guardada
    d = json.loads(a["dados"] or "{}"); longe = getattr(chat.LONGE, "id", "") or str(d.get("longe") or "")  # começou no site: continua com os limites de lá
    diz = lambda t: (b.nova_mensagem(conversa, "jarvis", t, json.dumps({"parou": True, "volta": bool(c["pasta"])})), b.andando_para(conversa) if c["pasta"] else b.andando_tira(conversa))
    if sozinho and a["agiu"] and not c["pasta"]: diz("O Jarvis fechou no meio disto, e eu já tinha mexido em alguma coisa. Não repeti sozinho pra não fazer duas vezes. Se ainda precisar, me pede de novo."); return None
    if sozinho and a["vezes"] >= VEZES: diz("Fui interrompido no meio deste pedido mais de uma vez, então parei de tentar sozinho." + (" Clica em Continuar que eu sigo de onde parei." if c["pasta"] else " Me pede de novo quando quiser.")); return None
    for m in depois: b.apaga_mensagem(m["id"])  # a resposta que dizia que parou dá lugar pra que continua
    estado = {**json.loads(a["estado"] or "{}"), "quando": a["quando"]}; ex = json.loads(eu["extra"] or "{}"); b.andando_volta(conversa, a["vezes"] + 1 if sozinho else 0)
    return comeca(conversa, lambda p: chat.responde(b, conversa, eu["texto"], ex.get("arquivos", []), d.get("modo", "rapido"), p.emite, id_eu=eu["id"], marcado=ex.get("marcado", ""), ag=b.agente(d.get("agente") or 0), pode=bool(d.get("pode")), alguem=p.alguem, volta=estado, equipe=equipe), longe)

def retoma_tudo():
    """Uma vez por Jarvis ligado, quando a janela do chat aparece: o que estava andando quando ele fechou volta a andar."""
    with _T:
        if _JA[0]: return
        _JA[0] = True
    b = chat.disco(); quais = b.andandos(); pais = {a["conversa"] for a in quais}
    for a in quais:
        if (b.conversa(a["conversa"]) or {}).get("pai") in pais: continue  # o chat pai dele também estava andando: é ele que chama os filhos de volta
        try: continua(a["conversa"], True)
        except Ocupado: pass
