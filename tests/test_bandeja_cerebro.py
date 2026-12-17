"""Ícone da bandeja (texto ao passar o mouse) e o cérebro em "auto" (liga sozinho com a IA local instalada)."""
import json, pathlib, sys, tempfile, unittest
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
import bandeja, caminhos

class Bandeja(unittest.TestCase):
    def test_dica(s):
        s.assertEqual(bandeja.texto_dica("Jarvis 1.0.80", "ouvindo"), "Jarvis 1.0.80 · ouvindo")
        s.assertEqual(bandeja.texto_dica("Jarvis 1.0.80", ""), "Jarvis 1.0.80")
        s.assertLessEqual(len(bandeja.texto_dica("x" * 300, "y")), 127)  # o Windows corta em 127

class CerebroAuto(unittest.TestCase):
    def roda(s, instalada, meu=None):
        velho_ia, velho_arq = caminhos.ia_local_instalada, caminhos.CONFIG_USUARIO
        with tempfile.TemporaryDirectory() as d:
            arq = pathlib.Path(d) / "config.json"
            if meu is not None: arq.write_text(json.dumps(meu), "utf-8")
            caminhos.ia_local_instalada, caminhos.CONFIG_USUARIO = (lambda m: instalada), arq
            try: return caminhos.config()["cerebro"]
            finally: caminhos.ia_local_instalada, caminhos.CONFIG_USUARIO = velho_ia, velho_arq
    def test_padrao_liga_se_instalada(s):
        s.assertEqual(s.roda(True), "local"); s.assertEqual(s.roda(False), "nenhum")
    def test_quem_desligou_continua_desligado(s):
        s.assertEqual(s.roda(True, {"cerebro": "nenhum"}), "nenhum"); s.assertEqual(s.roda(True, {"cerebro": "claude"}), "claude")

if __name__ == "__main__": unittest.main()
