"""Confere o corpo de frases (tests/frases.py) por texto. Rodar: .venv\\Scripts\\python -m unittest discover -s tests -v"""
import json, pathlib, sys, unittest
AQUI = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(AQUI.parent), str(AQUI)]
from comandos import interpretar, norm
from frases import GRUPOS
CORRECOES = json.loads((AQUI.parent / "config.json").read_text(encoding="utf-8"))["correcoes_de_fala"]

def bate(r, acao, args, tolerante=False):
    """r = saída do interpretar. Compara ação e só as chaves pedidas; busca/texto aceita diferença pequena se tolerante."""
    if acao is None: return r is None
    if isinstance(acao, list): return r == acao  # pedido que vira mais de uma ação
    if not r or len(r) != 1 or r[0][0] != acao: return False
    for k, v in (args or {}).items():
        g = r[0][1].get(k)
        if k in ("busca", "texto", "cidade") and tolerante:
            from rapidfuzz import fuzz
            if fuzz.ratio(norm(str(v)), norm(str(g or ""))) < 80: return False
        elif (norm(str(g)) if k in ("busca", "texto", "cidade") and g is not None else g) != (norm(str(v)) if k in ("busca", "texto", "cidade") else v): return False
    return True

class Frases(unittest.TestCase):
    def test_grupos(self):
        for grupo, casos in GRUPOS.items():
            for frase, esperado in casos:
                acao, args = (esperado, None) if isinstance(esperado, list) else esperado if esperado else (None, None)
                with self.subTest(grupo=grupo, frase=frase):
                    r = interpretar(frase, CORRECOES)
                    self.assertTrue(bate(r, acao, args), f"{frase!r} -> {r}")

if __name__ == "__main__": unittest.main()
