"""As rotas do Code na janela do chat: pasta, branch, escolhas, modelo, o que mudou, os arquivos e a página do lado. Quem trabalha é o codigo.py; a pasta é o pasta_code.py."""
import json, os, pathlib, subprocess
import arquivos, chat, codigo, modelos_ia, pasta_code as pasta, placa, previa_longe, previa_viva, recomenda
from chat_servidor import GETS, POSTS, Erro, de_longe, rota

def _erro(f):
    """O que a pasta não deixa vira recado pra pessoa, e não "deu ruim"."""
    def g(*a):
        try: return f(*a)
        except (pasta.Erro, modelos_ia.Erro) as e: t = str(e); raise Erro(t[:1].upper() + t[1:] + ("" if t.endswith((".", "?", "!")) else "."), 422)
        except OSError as e: raise Erro(f"O Windows não deixou: {e.strerror or type(e).__name__}.", 422)
    return g
def _conv(v):
    b, i, t = chat.acha(v); c = b.conversa(i)
    if not c or not c.get("pasta"): raise Erro("Essa sessão do Code não existe mais.", 404)
    return b, c, pasta.valida(c["pasta"])

# ---------- o que fica guardado: as pastas usadas e as últimas escolhas ----------
def _arq(): return chat._PASTA[0] / "code.json"
def _guardado():
    try: d = json.loads(_arq().read_text("utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError): return {}
def _guarda(**k):
    d = {**_guardado(), **k}; a = _arq(); a.parent.mkdir(parents=True, exist_ok=True); tmp = a.with_suffix(".tmp"); tmp.write_text(json.dumps(d, ensure_ascii=False), "utf-8"); os.replace(tmp, a)
def lembra(p): p = str(p); _guarda(recentes=[p] + [x for x in _guardado().get("recentes", []) if os.path.normcase(x) != os.path.normcase(p)][:11])
def padrao(): return codigo.arruma({**codigo.PADRAO, **(_guardado().get("padrao") or {})})
def _ficha(p):
    q = pathlib.Path(p); ok = q.is_dir(); return {"pasta": str(q), "nome": q.name or str(q), "onde": str(q.parent), "existe": ok}

def do_projeto(p):
    """O que a página do projeto mostra da pasta: onde fica, o Git, e as skills que combinam com o que ela usa."""
    f = _ficha(p["pasta"]); q = pathlib.Path(p["pasta"])
    if not f["existe"]: return {"code": {**f, "git": {"git": False}, "vazia": False}, "combinam": []}
    return {"code": {**f, "git": pasta.branches(q), "vazia": not any(True for _ in pasta.arquivos(q, 1))}, "combinam": recomenda.pro_projeto(recomenda.pilha(q), f["nome"], p["skills"]) if chat.CFG.get("chat_recomenda_skill", True) else []}

def prepara(d):
    """Uma sessão nova: a pasta e as escolhas que vieram da tela. -> (pasta, escolhas em JSON)"""
    p = _erro(pasta.valida)(d.get("pasta")); lembra(p); return str(p), json.dumps(codigo.arruma(d.get("code")))

def _vram():
    """GB da placa que a IA pode usar. No modo só processador, nenhum."""
    try: return 0 if placa.modo(chat.CFG) == "cpu" else placa.tamanho()
    except Exception: return 0

@rota(GETS, "code/tudo")
def _tudo(q): return {"forcas": codigo.FORCAS, "permissoes": codigo.PERMISSOES, "agil": codigo.AGIL, "ultra": codigo.ULTRA, "padrao": padrao(), "projetos": _projetos(), "recentes": [_ficha(x) for x in _guardado().get("recentes", [])[:12] if not chat.disco().acha_pasta(x)], "modelos": modelos_ia.pra_tela(chat.CFG, _vram())}
def _projetos():
    """Os projetos do Code, com o usado por último na frente."""
    b = chat.disco(); u = {}
    for c in b.conversas(): u[c["projeto"]] = max(u.get(c["projeto"], 0), c["mexida"])
    return sorted(({**_ficha(p["pasta"]), **{k: p[k] for k in ("id", "nome", "cor", "n")}, "usado": u.get(p["id"], p["criado"])} for p in b.projetos() if p["pasta"]), key=lambda x: -x["usado"])
@rota(POSTS, "code/projeto")
@_erro
def _projeto(d):
    """Escolheu a pasta: ela vira um projeto, ou abre o que já é dela."""
    p = pasta.valida(d.get("pasta")); lembra(p); return {"id": chat.disco().projeto_da_pasta(str(p))}
@rota(POSTS, "code/projeto/pasta")
@_erro
def _projeto_pasta(d):
    """A pasta mudou de lugar: o projeto continua o mesmo, com as sessões, as instruções e a memória."""
    b = chat.disco(); p = b.projeto(int(d["id"]))
    if not p or not p["pasta"]: raise Erro("Esse projeto não existe mais.", 404)
    q = pasta.valida(d.get("pasta")); dono = b.acha_pasta(str(q))
    if dono and dono["id"] != p["id"]: raise Erro(f"Essa pasta já é do projeto {dono['nome']}.", 422)
    if chat.ocupado(p["pasta"]): raise Erro("Espera ele terminar o que está fazendo nesta pasta.", 422)
    b.muda_projeto(p["id"], pasta=str(q)); lembra(q); return _ficha(q)
@rota(GETS, "code/pasta")
@_erro
def _pasta(q): p = pasta.valida(q.get("pasta")); return {**_ficha(p), "git": pasta.branches(p), "vazia": not any(True for _ in pasta.arquivos(p, 1))}
@rota(POSTS, "code/escolhe")
@_erro
def _escolhe(d):
    x = pasta.escolhe()
    if not x: return {"pasta": ""}
    p = pasta.valida(x); lembra(p); return {**_ficha(p), "git": pasta.branches(p), "vazia": not any(True for _ in pasta.arquivos(p, 1))}
@rota(GETS, "code/pastas")
@_erro
def _pastas(q):
    """As pastas deste PC, uma por uma, pra quem está no site escolher: a janela do Windows só abre aqui."""
    casa = pathlib.Path.home(); p = pathlib.Path(q.get("onde") or casa)
    if not p.is_absolute() or str(p).startswith("\\\\"): raise Erro("Essa pasta não existe.", 404)
    xs = sorted((x.name for x in os.scandir(p) if x.is_dir() and not x.name.startswith((".", "$")) and not x.stat(follow_symlinks=False).st_file_attributes & 6), key=str.lower)[:600]  # 6: escondida ou do Windows
    atalhos = [("Área de Trabalho", arquivos.pasta(arquivos.DESKTOP)), ("Documentos", arquivos.pasta(arquivos.DOCUMENTOS)), ("Downloads", arquivos.downloads()), *((f"Disco {d}", pathlib.Path(d + ":\\")) for d in "CDEFGH")]
    return {"onde": str(p), "nome": p.name or str(p), "acima": str(p.parent) if p.parent != p else "", "pastas": [{"nome": n, "pasta": str(p / n)} for n in xs], "atalhos": [{"nome": n, "pasta": str(x)} for n, x in atalhos if x and x.is_dir()]}
@rota(POSTS, "code/esquece")
def _esquece(d): _guarda(recentes=[x for x in _guardado().get("recentes", []) if x != d["pasta"]])
@rota(POSTS, "code/muda")
def _muda(d):
    """Uma escolha nova: vale pra esta sessão e vira a de partida das próximas. "Sem perguntar" nunca vira a de partida: cada sessão liga de novo."""
    cfg = codigo.arruma(d["code"]); _guarda(padrao={**cfg, "perm": padrao()["perm"] if cfg["perm"] == "livre" else cfg["perm"]})
    if d.get("id"): b, c, _ = _conv(d["id"]); b.muda_conversa(c["id"], code=json.dumps(cfg))
    return {"code": cfg}
@rota(POSTS, "code/branch")
@_erro
def _branch(d):
    p = _conv(d["id"])[2] if d.get("id") else pasta.valida(d.get("pasta"))
    if chat.ocupado(p): raise Erro("Espera ele terminar o que está fazendo nesta pasta antes de trocar de branch.")
    pasta.troca_branch(p, d["nome"], bool(d.get("nova"))); return {"git": pasta.branches(p)}

@rota(GETS, "code/mudancas")
@_erro
def _mudancas(q):
    b, c, p = _conv(q["id"]); ms = codigo.mudancas(b, c["id"], p)
    return {"mudancas": [{**m, "linhas": m["linhas"][:1500], "cortou": max(0, len(m["linhas"]) - 1500)} for m in ms[:200]], "git": pasta.branches(p), "rodando": pasta.rodando(c["id"])}
@rota(POSTS, "code/desfaz")
@_erro
def _desfaz(d):
    b, c, p = _conv(d["id"])
    if chat.ocupado(p): raise Erro("Espera ele terminar o que está fazendo nesta pasta antes de desfazer.")
    q = int(d["mensagem"]) if d.get("mensagem") else None; v, f = codigo.desfaz(b, c["id"], p, q, d.get("arq") or None); quais = []
    if not d.get("arq") and v:  # a resposta que mudou os arquivos passa a dizer "desfeito", mesmo depois de reabrir
        dona = None
        for m in b.mensagens(c["id"]):
            if m["papel"] == "eu": dona = m["id"]; continue
            x = m["extra"] if isinstance(m["extra"], dict) else json.loads(m["extra"] or "{}")
            if q in (None, dona) and (x.get("code") or {}).get("mudou"): x["code"]["desfeito"] = "parte" if f else "tudo"; b.muda_mensagem(m["id"], json.dumps(x, ensure_ascii=False)); quais.append(m["id"])
    return {"voltaram": v, "ficaram": f, "desfeitas": quais, "como": "parte" if f else "tudo"}
@rota(GETS, "code/arquivos")
@_erro
def _arquivos(q):
    b, c, p = _conv(q["id"]); xs = [pasta.curto(p, x) for x in pasta.arquivos(p, 3000)]; ps, fora = pasta.pastas(p)
    return {"arquivos": xs, "cortou": len(xs) >= 3000, "nome": p.name, "pastas": ps, "fechadas": fora, "mudou": {m["arq"]: {k: m[k] for k in ("como", "mais", "menos")} for m in codigo.mudancas(b, c["id"], p) if m["como"] != "apagado"}}
@rota(GETS, "code/arquivo")
@_erro
def _arquivo(q):
    _, c, p = _conv(q["id"]); a = pasta.dentro(p, q["nome"], True); t = pasta.le(a)[0]; ls = t.split("\n"); return {"nome": pasta.curto(p, a), "texto": "\n".join(ls[:4000])[:400_000], "linhas": len(ls), "cortou": len(ls) > 4000 or len(t) > 400_000}
@rota(POSTS, "code/previa")
@_erro
def _previa(d):
    """O endereço pra pôr do lado: uma página da pasta, ou um servidor deste PC (sempre por "localhost", que pro navegador é outro site e não enxerga o chat)."""
    _, c, p = _conv(d["id"]); n = str(d.get("nome") or "").strip()
    if n.lower().startswith(("http://", "https://")): return {"url": pasta.local(n), "nome": n}
    if not n:
        n = pasta.pagina(p)
        if not n: return {"url": "", "nome": ""}
    if previa_viva.nasce(p, n): return {"url": "", "nome": n, "vem": True}  # ele está escrevendo esta página agora, e ela ainda não existe na pasta
    return {"url": pasta.previa(p, n), "nome": n}
@rota(POSTS, "code/previa/ve")
@_erro
def _previa_ve(d): return previa_longe.ve(de_longe(), str(d["url"]), int(d.get("largura") or 1280), int(d.get("alto") or 800), d.get("nova") is True, str(d.get("tem") or "")[:40])
@rota(POSTS, "code/previa/toca")
@_erro
def _previa_toca(d): return previa_longe.toca(de_longe(), d)
@rota(POSTS, "code/para")
def _para(d): b, c, _ = _conv(d["id"]); pasta.para(d.get("tarefa"), None if d.get("tarefa") else c["id"]); return {"rodando": pasta.rodando(c["id"])}
@rota(POSTS, "code/abre")
@_erro
def _abre(d):
    """Mostra a pasta (ou um arquivo dela) no Explorador."""
    _, c, p = _conv(d["id"]); a = pasta.dentro(p, d["arq"], True) if d.get("arq") else None
    subprocess.Popen(["explorer.exe", "/select,", str(a)] if a else ["explorer.exe", str(p)])

@rota(POSTS, "code/modelo")
def _modelo(d, emite):
    if chat.ocupado(): raise Erro("Espera terminar a resposta que está saindo antes de trocar a IA.")
    parar = _BAIXA; parar[0] = False
    try: m = modelos_ia.usa(chat.CFG, str(d["modelo"]), emite, lambda: parar[0]); emite({"t": "limpa"}); sairam, gb = modelos_ia.limpa(chat.CFG); emite({"t": "fim", "modelo": m["id"], "nome": m["nome"], "sairam": sairam, "gb": gb})
    except modelos_ia.Erro as e: emite({"t": "erro", "x": str(e)})
    except (BrokenPipeError, ConnectionError): pass
_BAIXA = [False]
@rota(POSTS, "code/modelo/para")
def _modelo_para(d): _BAIXA[0] = True
