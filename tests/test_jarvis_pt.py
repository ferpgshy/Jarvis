"""Detector de "Jarvis" em português: dispara uma vez depois de N blocos seguidos acima do limite e dá 2 s de folga."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, ouvir

def falso(notas, limite=0.9, seguidas=2):
    w = object.__new__(ouvir.Wake); w.limite_pt, w.seguidas_pt = limite, seguidas
    w.pt = {"x": 1}; w.reset(); it = iter(notas); disparos = []
    w._pt = lambda: next(it)
    for i in range(len(notas)):
        w.nota_pt = w._pt(); w.espera = max(0, w.espera - 1); w.seguidas = w.seguidas + 1 if w.nota_pt >= w.limite_pt else 0
        if w.ouviu_pt(): disparos.append(i)
    return disparos

class JarvisPt(unittest.TestCase):
    def test_precisa_de_seguidas(self):
        self.assertEqual(falso([0.1, 0.95, 0.2, 0.95, 0.1]), [])
        self.assertEqual(falso([0.1, 0.95, 0.96, 0.2]), [2])
    def test_folga_depois_de_disparar(self):
        self.assertEqual(falso([0.95] * 30), [1, 26])
    def test_sem_arquivo_nao_dispara(self):
        w = object.__new__(ouvir.Wake); w.pt = None; w.limite_pt, w.seguidas_pt = 0.9, 2; w.reset(); w.seguidas = 9
        self.assertFalse(w.ouviu_pt())
    def test_pesos_no_pacote(self):
        p = ouvir.Wake.PT
        if not p.exists(): self.skipTest("jarvis_pt.npz ainda não está no projeto")
        d = np.load(p); self.assertEqual(d["W1"].shape[0], 16 * 96); self.assertEqual(d["mu"].shape, (16 * 96,))

if __name__ == "__main__": unittest.main()


class Confere(unittest.TestCase):
    def test_parece_jarvis(self):
        for t in ("Jarvis.", "Olá, Jarvis.", "Fala Jaravis", "garavis", "Djárvis", "jervis toca", "e aí, jarvis?"):
            self.assertTrue(ouvir.parece_jarvis(t), t)
        for t in ("já vi isso", "o jardim está bonito", "já é", "garagem", "travessa", ""):
            self.assertFalse(ouvir.parece_jarvis(t), t)
