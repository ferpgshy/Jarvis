"""Roda primeiro (ordem alfabética): teste nenhum pode tocar som no PC. Em 19/12/2026 a ordem dos testes ligou o modo com voz e o
toque do timer tocou de verdade. Aqui o modo texto é ligado antes de tudo e a placa de som vira uma de mentira, que anota quem tentou."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.argv = ["jarvis.py", "--texto"]
TENTOU = []
try:
    import sounddevice
    sounddevice.play = lambda *a, **k: TENTOU.append("play"); sounddevice.wait = lambda *a, **k: None; sounddevice.stop = lambda *a, **k: None
except Exception: pass
import winsound
for n in ("Beep", "PlaySound", "MessageBeep"): setattr(winsound, n, lambda *a, **k: TENTOU.append("winsound"))


class Silencio(unittest.TestCase):
    def test_modo_texto(s): import jarvis; s.assertTrue(jarvis.TEXTO, "os testes têm que rodar no modo texto: senão tocam som no PC")
    @classmethod
    def tearDownClass(c): pass


if __name__ == "__main__": unittest.main()
