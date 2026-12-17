"""'Qual música é essa?': ouve o PC primeiro e o microfone depois; só a impressão digital sai do PC."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, reconhecer as R

SOM = (np.sin(np.arange(R.SR * 9) * 0.05) * 0.2).astype(np.float32); QUIETO = np.zeros(R.SR * 9, np.float32)

class Reconhecer(unittest.TestCase):
    def test_prefere_o_som_do_pc(self):
        vistos = []
        r, onde = R.reconhecer(lambda s: SOM, pc=lambda s: SOM, achar=lambda a: vistos.append(1) or {"titulo": "X", "artista": "Y"})
        self.assertEqual((r["titulo"], onde, len(vistos)), ("X", "pc", 1))
    def test_pc_quieto_vai_pro_microfone(self):
        r, onde = R.reconhecer(lambda s: SOM, pc=lambda s: QUIETO, achar=lambda a: {"titulo": "X", "artista": ""})
        self.assertEqual(onde, "mic")
    def test_pc_nao_reconheceu_tenta_microfone(self):
        respostas = iter([None, {"titulo": "Z", "artista": ""}])
        r, onde = R.reconhecer(lambda s: SOM, pc=lambda s: SOM, achar=lambda a: next(respostas))
        self.assertEqual((r["titulo"], onde), ("Z", "mic"))
    def test_tudo_quieto(self):
        r, onde = R.reconhecer(lambda s: QUIETO, pc=lambda s: None, achar=lambda a: self.fail("não devia consultar"))
        self.assertEqual((r, onde), (None, None))
    def test_som_sem_match(self):
        r, onde = R.reconhecer(None, pc=lambda s: SOM, achar=lambda a: None)
        self.assertEqual((r, onde), (None, "pc"))
    def test_resposta_do_servico(self):
        if not R.disponivel(): self.skipTest("shazamio-core não instalado")
        class Resp:
            def __init__(s, j): s.j = j
            def raise_for_status(s): pass
            def json(s): return s.j
        enviado = {}
        def post(url, **k): enviado.update(k); return Resp({"matches": [{}], "track": {"title": "Música", "subtitle": "Artista", "images": {"coverart": "https://x/c.jpg"}}})
        r = R.identificar(SOM, post=post)
        self.assertEqual(r, {"titulo": "Música", "artista": "Artista", "capa_url": "https://x/c.jpg"})
        self.assertTrue(enviado["json"]["signature"]["uri"].startswith("data:audio/vnd.shazam.sig"))  # vai a impressão digital, não o áudio
        self.assertIsNone(R.identificar(SOM, post=lambda url, **k: Resp({"matches": []})))

if __name__ == "__main__": unittest.main()


class Frases(unittest.TestCase):
    def test_jeitos_de_perguntar(self):
        import comandos, caminhos
        cfg = caminhos.config()
        for f in ("qual música é essa", "que música é essa que tá tocando", "reconhece essa música", "identifica essa música", "dá um shazam", "que som é esse"):
            self.assertEqual([c[0] for c in comandos.interpretar(f, cfg["correcoes_de_fala"]) or []], ["tocando_agora"], f)
