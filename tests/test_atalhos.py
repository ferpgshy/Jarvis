"""Atalhos de voz cadastrados no launcher."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comandos
AT = [{"frase": "clipa|clipe|salva o clipe", "teclas": "alt+f8"}, {"frase": "marca|marcador", "teclas": "f8"}, {"frase": "grava|começa a gravar", "teclas": "alt+f7"}]

class Atalhos(unittest.TestCase):
    def test_bate(self):
        for f, t in [("clipa", "alt+f8"), ("Ei Jarvis, clipa!", "alt+f8"), ("salva o clipe", "alt+f8"), ("clipa aí", "alt+f8"), ("Ei Jarvis, marca.", "f8"), ("começa a gravar", "alt+f7")]:
            self.assertEqual(comandos.atalho_de_voz(f, AT)[1]["teclas"], t, f)
    def test_nao_bate(self):
        for f in ["abre o discord", "marca uma reunião amanhã", "toca clip de rap", "grava um áudio pro meu pai"]:
            self.assertIsNone(comandos.atalho_de_voz(f, AT), f)
    def test_sem_atalhos(self): self.assertIsNone(comandos.atalho_de_voz("clipa", []))

if __name__ == "__main__": unittest.main()
