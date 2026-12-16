"""Caminho do "Ei Jarvis" (mutar a call, avisos pra ilha e núcleo) sem microfone: pega erro como o da 1.0.39,
em que mutar a call chamava a si mesmo e o Jarvis caía a cada "Ei Jarvis"."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["JARVIS_DADOS"] = tempfile.mkdtemp(); sys.argv = ["jarvis.py", "--texto"]
import jarvis as J, acoes

class Caminho(unittest.TestCase):
    def test_muta_call(self):
        chamadas = []; velho = acoes.mudo_chamada; acoes.mudo_chamada = chamadas.append
        try: J.muta_call(True); J.muta_call(False)
        finally: acoes.mudo_chamada = velho
        self.assertEqual(chamadas, [True, False])
    def test_avisos_pra_ilha_e_nucleo(self):
        class Tela:
            def __init__(s): s.ev = []
            def __getattr__(s, n): return lambda *a, **k: s.ev.append(n)
        a, b = Tela(), Tela(); t = J._Telas(a, b)
        for ev in ("ouvindo", "nivel", "entendi", "resposta", "mudo", "ocioso"): getattr(t, ev)(0.1)
        self.assertEqual(a.ev, b.ev); self.assertEqual(len(a.ev), 6)
    def test_nucleo_recebe_tudo(self):
        from nucleo import Nucleo
        n = Nucleo(); t = J._Telas(n)
        t.ouvindo(); t.nivel(0.05); self.assertEqual(n.estado, "ouvindo"); t.entendi("x"); self.assertEqual(n.estado, "pensando")
        import numpy as np; n.fala(np.zeros(24000, np.float32), 24000); self.assertEqual(n.estado, "falando"); t.erro("x"); self.assertEqual(n.estado, "erro")

if __name__ == "__main__": unittest.main()
