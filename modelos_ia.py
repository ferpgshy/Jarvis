"""As IAs locais que o Jarvis usa: quais existem, qual está neste PC, e baixar com a porcentagem na tela. O launcher usa esta mesma lista. A que a pessoa deixou de usar sai do PC depois que a nova está pronta: aqui, se a troca foi no chat, e no launcher (LimparSobras) se foi nele."""
import json, os, pathlib, re, time
import requests
import caminhos, cerebro

# "gb": o que baixa. "mem": quanto ela ocupa na memória trabalhando. "chatml": as instruções dela têm o formato que o cerebro.prepara adianta na CPU.
# "notas": quanto ela acertou na mesma prova que todas fizeram (chat, Code e voz, na placa). O launcher lê esta lista quando é compilado.
MODELOS = [
    {"id": "qwen3.5:4b", "nome": "Rápida (4b)", "lema": "Leve, pra qualquer PC", "quem": "Qwen 3.5 de 4B", "feita": "Alibaba", "gb": 3.3, "mem": 4.2, "chatml": True, "notas": "Chat 26 de 30 · Code 6 de 8 · Voz 21 de 32 · 111 palavras por segundo", "ganha": "Leve e rápida. Boa pra PC sem placa de vídeo.", "perde": "Erra mais em pergunta difícil e em pedido grande no Code."},
    {"id": "qwen3.5:9b", "nome": "Inteligente (9b)", "lema": "Equilibrada em tudo", "quem": "Qwen 3.5 de 9B", "feita": "Alibaba", "gb": 6.6, "mem": 6.8, "chatml": True, "notas": "Chat 29 de 30 · Code 7 de 8 · Voz 27 de 32 · 70 palavras por segundo", "ganha": "Equilibrada: acerta bem mais que a 4b, e no chat quase tudo.", "perde": "Sem placa de vídeo, responde bem devagar."},
    {"id": "gemma4:12b", "nome": "Gemma 4 (12b)", "lema": "A mais certeira sem ser lenta", "quem": "Gemma 4 de 12B", "feita": "Google", "gb": 8.0, "mem": 9.1, "chatml": False, "notas": "Chat 28 de 30 · Code 8 de 8 · Voz 29 de 32 · 78 palavras por segundo", "ganha": "Acertou todo o Code, e na metade do tempo da Bonsai.", "perde": "Pesada: em placa menor que 12 GB, uma parte sai dela."},
    {"id": "ornith-1.5:9b", "nome": "Ornith 1.5 (9b)", "lema": "A que melhor entende a sua voz", "quem": "Ornith 1.5 de 9B", "feita": "Ornith AI", "gb": 6.6, "mem": 6.8, "chatml": False, "notas": "Chat 29 de 30 · Code 7 de 8 · Voz 30 de 32 · 74 palavras por segundo", "ganha": "A que mais acerta por voz, e muito boa no chat e no Code.", "perde": "No Code, o arquivo só aparece pronto: não dá pra ver escrever."},
    {"id": "bonsai-2:27b", "nome": "Bonsai 2 (27b)", "lema": "Acerta muito, sem pressa", "quem": "Bonsai 2 de 27B", "feita": "Prism ML, em cima do Qwen", "gb": 8.3, "mem": 9.1, "chatml": False, "notas": "Chat 29 de 30 · Code 8 de 8 · Voz 29 de 32 · 44 palavras por segundo", "ganha": "A maior da lista: 27B espremidos em 8 GB. Acertou todo o Code.", "perde": "A mais demorada: uns 15 segundos por resposta no chat."},
    {"id": "hf.co/mradermacher/Qwen3.5-4B-heretic-GGUF:Q4_K_M", "nome": "Sem trava (4b)", "lema": "Não recusa assunto, e é leve", "quem": "Qwen 3.5 de 4B sem trava", "feita": "coder3101, em cima do Qwen", "gb": 3.1, "mem": 4.0, "chatml": True, "notas": "Chat 24 de 30 · Code 7 de 8 · Voz 25 de 32 · 116 palavras por segundo", "ganha": "Não recusa pedido por causa do assunto, e é leve.", "perde": "Feita por terceiros, e erra mais que a 4b normal no chat."},
    {"id": "huihui_ai/qwen3.5-abliterated:9b", "nome": "Sem trava (9b)", "lema": "Não recusa assunto, melhor de conversa", "quem": "Qwen 3.5 de 9B sem trava", "feita": "huihui-ai, em cima do Qwen", "gb": 6.6, "mem": 6.8, "chatml": True, "notas": "Chat 26 de 30 · Code 5 de 8 · Voz 25 de 32 · 74 palavras por segundo", "ganha": "Não recusa pedido por causa do assunto e não dá sermão.", "perde": "Feita por terceiros, e erra mais que a 9b normal, até no Code."}]
# Feita por terceiros só entra se cada parte for a que foi testada 
TESTADAS = {"huihui_ai/qwen3.5-abliterated:9b": {"62387fdc497bb2f700b9fc2cd81125d89d163c5dc12c14c7e15668fe1f40731f", "afb54ad43a39f947407f5cabc59856348d70e072baa5c62d436332157c151bcd", "b507b9c2f6ca642bffcd06665ea7c91f235fd32daeefdf875a0f938db05fb315",
                                                 "7339fa418c9ad3e8e12e74ad0fd26a9cc4be8703f9c110728a992b193be85cb2", "f6417cb1e26962991f8e875a93f3cb0f92bc9b4955e004881251ccbf934a19d2"},
            "hf.co/mradermacher/Qwen3.5-4B-heretic-GGUF:Q4_K_M": {"43ebd830d45f9071496bdeaa3007c133c30f9fb4744a03ef741e90992831d811", "c053dcec1473e31e361dd93e8cddcdc052b521d7d9f6086e4e6f38b657047b38", "e628b1824ca7c466087eede9a311109d3ac73cf3e66eec56210862714d32d3ee"}}
LISTAS = {"92a443adb124f5e805bbdee23fdb38fcd22a7bf00a1016b53f764e741369c600", "0fd32bc7087d5d054aace68b89f93818d9446e54750db6c7b67480f7c212de86"}  # a própria lista de partes de cada uma, que o Ollama novo anota junto

class Erro(Exception): pass

def _pasta(): return pathlib.Path(os.environ.get("OLLAMA_MODELS") or pathlib.Path.home() / ".ollama" / "models")
def _lista_de_partes(m): nome, _, tag = m.partition(":"); return _pasta() / "manifests" / caminhos.casa_do_modelo(nome) / (tag or "latest")
def tem(m): return _lista_de_partes(m).is_file()
def lista(cfg):
    atual = cfg.get("modelo_local") or MODELOS[0]["id"]; return [{**m, "tem": tem(m["id"]), "atual": m["id"] == atual} for m in MODELOS]
_FOLGA = 1.5  # GB da placa que o Windows e os programas abertos já ocupam: a mesma conta do launcher (IAs.NaPlaca)
_VEL = 110  # palavras por segundo que enchem a barra de rapidez
def medidas(m):
    """As notas da prova em 0 a 100, pra virar barra na tela."""
    n = [int(x) for x in re.findall(r"\d+", m["notas"])]; return {"chat": round(n[0] * 100 / n[1]), "code": round(n[2] * 100 / n[3]), "voz": round(n[4] * 100 / n[5]), "palavras": n[6], "rapidez": min(100, round(n[6] * 100 / _VEL))}
def recomendada(vram):
    """A que mais acerta no total e cabe inteira na placa, sem ser lenta. Sem placa (ou placa pequena), a leve."""
    cabem = [m for m in MODELOS if "trava" not in m["nome"] and m["mem"] + _FOLGA <= vram and medidas(m)["palavras"] >= 60]
    return max(cabem, key=lambda m: (lambda x: x["chat"] + x["code"] + x["voz"])(medidas(m)))["id"] if cabem else MODELOS[0]["id"]
def pra_tela(cfg, vram):
    r = recomendada(vram); return [{**m, "medidas": medidas(m), "recomendada": m["id"] == r, "cabe": "sem" if not vram else "sim" if m["mem"] + _FOLGA <= vram else "aperta"} for m in lista(cfg)]
def ficha(m):
    """A ficha da IA escolhida. Uma que a pessoa pôs à mão no config.json não está na lista: vale o que dá pra saber pelo nome."""
    return next((x for x in MODELOS if x["id"] == m), {"id": m, "nome": m, "quem": m, "mem": 6.5 if "9b" in m.lower() else 4.2, "chatml": "qwen" in m.lower()})
def e_a_testada(m):
    """O Ollama confere cada parte com o número dela; aqui se confere se os números são os que foram testados."""
    if m not in TESTADAS: return True
    try: achou = set(re.findall(r"sha256:([0-9a-f]{64})", _lista_de_partes(m).read_text("utf-8")))
    except OSError: return False
    return TESTADAS[m] <= achou <= TESTADAS[m] | LISTAS

SEMPRE_DO_JARVIS = [MODELOS[0]["id"], "qwen3.5:9b", "hf.co/mradermacher/Qwen3.5-4B-heretic-GGUF:Q4_K_M", "huihui_ai/qwen3.5-abliterated:9b"]  # as de antes da 2.7.1, que podem não estar anotadas em "modelos_baixados" (a mesma lista do launcher)
def limpa(cfg, espera=20):
    """Tira do PC as IAs do Jarvis que não são a escolhida. Quem apaga é o próprio Ollama, que já solta os arquivos grandes. Modelo que a pessoa baixou por conta própria fica.
    Devolve (nomes que saíram, GB liberados). O que não der pra apagar agora, o launcher apaga quando abrir."""
    atual = cfg.get("modelo_local") or MODELOS[0]["id"]; baixados = list(cfg.get("modelos_baixados") or [])
    velhas = [m for m in dict.fromkeys([*baixados, *SEMPRE_DO_JARVIS]) if m != atual and tem(m)]
    if not velhas or not tem(atual) or not cerebro._subir_ollama(cfg): return [], 0.0
    fala = lambda como, rota, **k: requests.request(como, cerebro.OLLAMA + rota, **{"timeout": 10, **k})
    try: pesos = {x["name"]: x.get("size") or 0 for x in fala("GET", "/api/tags").json().get("models", [])}
    except (requests.RequestException, ValueError): return [], 0.0
    nomes, gb = [], 0.0
    for m in velhas:
        try:
            carregada = lambda: any(x.get("name") == m for x in fala("GET", "/api/ps").json().get("models", [])); fim = time.time() + espera
            while carregada() and time.time() < fim: fala("POST", "/api/generate", json={"model": m, "keep_alive": 0}); time.sleep(0.5)  # na memória, o Windows não deixa apagar o arquivo
            if carregada(): continue  # ainda está respondendo por voz: não corta
            if fala("DELETE", "/api/delete", json={"model": m}, timeout=30).status_code < 300: nomes.append(ficha(m)["nome"]); gb += pesos.get(m, 0) / 1e9
        except (requests.RequestException, ValueError) as e: print("[ia] limpar:", type(e).__name__)
    if (ficam := [m for m in baixados if m == atual or tem(m)]) != baixados: cfg["modelos_baixados"] = ficam; caminhos.salvar_config(modelos_baixados=ficam)
    if nomes: print(f"[ia] saiu do PC: {', '.join(nomes)} ({gb:.1f} GB)")
    return nomes, round(gb, 1)

def usa(cfg, m, emite=lambda d: None, parou=lambda: False):
    """Troca a IA do Jarvis inteiro (voz, chat e Code). Se ainda não está no PC, baixa antes, contando {"t": "baixa", "pct", "feito", "total"}."""
    if m not in {x["id"] for x in MODELOS}: raise Erro("Não conheço essa IA.")
    if not tem(m):
        if not cerebro._subir_ollama(cfg): raise Erro("A IA local não está instalada. No launcher, vai em IA local e instala.")
        partes, ult = {}, -1
        try:
            with requests.post(cerebro.OLLAMA + "/api/pull", json={"model": m, "stream": True}, stream=True, timeout=(10, 120)) as r:
                if r.status_code >= 400: raise Erro("O site das IAs não respondeu direito. Tenta de novo daqui a pouco.")
                for l in r.iter_lines():
                    if parou(): raise Erro("Parei de baixar. O que já veio fica guardado, e continua daí na próxima.")
                    if not l: continue
                    d = json.loads(l)
                    if "newer version" in str(d.get("error")): raise Erro("O motor de IA (Ollama) deste PC é antigo pra essa IA. Escolhe ela no launcher, em IA local, que ele atualiza o motor.")
                    if d.get("error"): raise Erro("Não consegui baixar: " + str(d["error"])[:160])
                    if d.get("total"):
                        partes[d.get("digest")] = (d.get("completed") or 0, d["total"]); feito, total = sum(a for a, _ in partes.values()), max(sum(b for _, b in partes.values()), next(x["gb"] for x in MODELOS if x["id"] == m) * 1e9); p = min(99, int(feito * 100 / total))
                        if p != ult: ult = p; emite({"t": "baixa", "pct": p, "feito": round(feito / 1e9, 2), "total": round(total / 1e9, 2)})
        except requests.RequestException: raise Erro("A internet caiu no meio. O que já veio fica guardado: tenta de novo que continua daí.")
        if not tem(m): raise Erro("Baixou, mas a IA não apareceu. Tenta de novo.")
        if m not in (b := list(cfg.get("modelos_baixados") or [])): cfg["modelos_baixados"] = [*b, m]; caminhos.salvar_config(modelos_baixados=[*b, m])  # do Jarvis: pode apagar quando a pessoa trocar
    if not e_a_testada(m): raise Erro("Essa IA mudou no site desde que foi testada, então não vou usar. Continuo com a de antes.")
    cfg["modelo_local"] = m; caminhos.salvar_config(modelo_local=m); return next(x for x in MODELOS if x["id"] == m)
