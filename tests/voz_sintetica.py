"""Teste da cadeia inteira sem microfone: frase -> voz sintética (Piper, 3 vozes) -> Parakeet -> regra.
Mostra onde o reconhecimento de fala atrapalha. Demora uns minutos. Rodar na pasta do Jarvis:
    .venv\\Scripts\\python tests\\voz_sintetica.py            (todas as frases)
    .venv\\Scripts\\python tests\\voz_sintetica.py clima      (só grupos com esse nome)"""
import json, pathlib, sys, time
AQUI = pathlib.Path(__file__).resolve().parent; RAIZ = AQUI.parent; sys.path[:0] = [str(RAIZ), str(AQUI)]
import numpy as np
from frases import GRUPOS
from test_frases import bate
from comandos import interpretar
from ouvir import Ouvido
from piper_tts import PiperVoice, SynthesisConfig

import caminhos; CORR = caminhos.config()["correcoes_de_fala"]
VOZES = [p for p in sorted((caminhos.MODELOS / "voz").glob("pt_BR-*.onnx"))]
filtro = sys.argv[1] if len(sys.argv) > 1 else ""

def fala(voz, texto, ritmo):
    ch = list(voz.synthesize(texto, SynthesisConfig(length_scale=ritmo)))
    a = np.concatenate([c.audio_float_array for c in ch]); sr = ch[0].sample_rate
    a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / sr)), np.arange(len(a)), a).astype(np.float32)
    return a + np.random.default_rng(0).normal(0, 0.003, len(a)).astype(np.float32)  # um pouco de chiado de microfone

if __name__ == "__main__":
    ouvido = Ouvido(); ouvido.carregar(); vozes = [(p.stem.split("-")[1], PiperVoice.load(str(p))) for p in VOZES]
    total = ok = 0; falhas = []; t0 = time.time()
    for grupo, casos in GRUPOS.items():
        if filtro and filtro not in grupo: continue
        g_ok = g_tot = 0
        for frase, esperado in casos:
            acao, args = (esperado, None) if isinstance(esperado, list) else esperado if esperado else (None, None)
            for nome, voz in vozes:
                for ritmo in (1.0, 0.85):
                    texto = ouvido.texto(fala(voz, frase, ritmo)); r = interpretar(texto, CORR)
                    certo = bate(r, acao, args, tolerante=True); g_tot += 1; g_ok += certo
                    if not certo: falhas.append((grupo, frase, nome, ritmo, texto, r))
        total += g_tot; ok += g_ok; print(f"{grupo:32} {g_ok:4}/{g_tot:<4} {100 * g_ok / max(g_tot, 1):5.1f}%")
    print(f"\nTOTAL {ok}/{total} = {100 * ok / max(total, 1):.1f}%  ({time.time() - t0:.0f} s)")
    with open(RAIZ / "tests" / "voz_sintetica_falhas.txt", "w", encoding="utf-8") as f:
        for g, frase, nome, ritmo, texto, r in falhas: f.write(f"[{g}] {frase!r} | voz {nome} ritmo {ritmo} | ouviu {texto!r} -> {r}\n")
    print("falhas em tests/voz_sintetica_falhas.txt")
