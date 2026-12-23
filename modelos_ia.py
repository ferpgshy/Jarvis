"""As IAs locais que o Jarvis usa: quais existem, qual está neste PC, e baixar com a porcentagem na tela. O launcher tem a mesma lista (Nucleo.cs): quem apaga a antiga, depois que a nova fica pronta, é ele."""
import json, os, pathlib, re
import requests
import caminhos, cerebro

MODELOS = [
    {"id": "qwen3.5:4b", "nome": "Rápida (4b)", "gb": 3.3, "ganha": "Responde mais rápido e usa menos memória.", "perde": "Entende menos pedido complicado e erra mais em código."},
    {"id": "qwen3.5:9b", "nome": "Inteligente (9b)", "gb": 6.6, "ganha": "Entende melhor pedido complicado e escreve código melhor.", "perde": "Sem placa de vídeo, responde bem mais devagar."},
    {"id": "hf.co/mradermacher/Qwen3.5-4B-heretic-GGUF:Q4_K_M", "nome": "Sem trava (4b)", "gb": 3.1, "ganha": "Não recusa pedido por causa do assunto, responde rápido e usa menos memória.", "perde": "É feita por terceiros (coder3101) em cima do Qwen, entende menos pedido complicado e erra mais em código."},
    {"id": "huihui_ai/qwen3.5-abliterated:9b", "nome": "Sem trava (9b)", "gb": 6.6, "ganha": "Não recusa pedido por causa do assunto e não dá sermão.", "perde": "É feita por terceiros (huihui-ai) em cima do Qwen e, sem placa de vídeo, responde bem mais devagar."}]
# Uma sem trava só entra se cada parte for a que foi testada (os mesmos números do launcher)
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
def e_a_testada(m):
    """O Ollama confere cada parte com o número dela; aqui se confere se os números são os que foram testados."""
    if m not in TESTADAS: return True
    try: achou = set(re.findall(r"sha256:([0-9a-f]{64})", _lista_de_partes(m).read_text("utf-8")))
    except OSError: return False
    return TESTADAS[m] <= achou <= TESTADAS[m] | LISTAS

def usa(cfg, m, emite=lambda d: None, parou=lambda: False):
    """Troca a IA do Jarvis inteiro (voz, chat e Code). Se ainda não está no PC, baixa antes, contando {"t": "baixa", "pct", "feito", "total"}."""
    if m not in {x["id"] for x in MODELOS}: raise Erro("Não conheço essa IA.")
    if not tem(m):
        if not cerebro._subir_ollama(cfg): raise Erro("A IA local não está instalada. No launcher, vai em Conexões e instala.")
        partes, ult = {}, -1
        try:
            with requests.post(cerebro.OLLAMA + "/api/pull", json={"model": m, "stream": True}, stream=True, timeout=(10, 120)) as r:
                if r.status_code >= 400: raise Erro("O site das IAs não respondeu direito. Tenta de novo daqui a pouco.")
                for l in r.iter_lines():
                    if parou(): raise Erro("Parei de baixar. O que já veio fica guardado, e continua daí na próxima.")
                    if not l: continue
                    d = json.loads(l)
                    if d.get("error"): raise Erro("Não consegui baixar: " + str(d["error"])[:160])
                    if d.get("total"):
                        partes[d.get("digest")] = (d.get("completed") or 0, d["total"]); feito, total = sum(a for a, _ in partes.values()), max(sum(b for _, b in partes.values()), next(x["gb"] for x in MODELOS if x["id"] == m) * 1e9); p = min(99, int(feito * 100 / total))
                        if p != ult: ult = p; emite({"t": "baixa", "pct": p, "feito": round(feito / 1e9, 2), "total": round(total / 1e9, 2)})
        except requests.RequestException: raise Erro("A internet caiu no meio. O que já veio fica guardado: tenta de novo que continua daí.")
        if not tem(m): raise Erro("Baixou, mas a IA não apareceu. Tenta de novo.")
    if not e_a_testada(m): raise Erro("Essa IA mudou no site desde que foi testada, então não vou usar. Continuo com a de antes.")
    cfg["modelo_local"] = m; caminhos.salvar_config(modelo_local=m); return next(x for x in MODELOS if x["id"] == m)
