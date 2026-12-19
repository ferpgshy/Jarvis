"""Meia-noite: o resumo do dia salva o dia que acabou e começa outro. A trava dele não era reentrante: quem virava o dia esperava
por si mesmo pra sempre, e todo pedido depois da meia-noite (e até o fechar) travava o Jarvis."""
import importlib, os, pathlib, sys, tempfile, threading, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import diario


class ViradaDoDia(unittest.TestCase):
    def _termina(self, f):
        t = threading.Thread(target=f, daemon=True); t.start(); t.join(3); return not t.is_alive()

    def test_nao_trava_na_meia_noite(self):
        pasta = pathlib.Path(tempfile.mkdtemp())
        for nome in ("pedido", "registro", "fechar"):
            d = importlib.reload(diario)  # trava nova, igual à do programa, a cada caso
            d.PASTA[0] = pasta; d.DIA.update({**d._novo("2026-12-17"), "pedidos": 7})
            f = {"pedido": d.pedido, "registro": lambda: d.registrar("spotify.exe", False, 15), "fechar": d.salvar}[nome]
            with self.subTest(nome), mock.patch.object(d, "_hoje", return_value="2026-12-18"):
                self.assertTrue(self._termina(f), f"{nome} travou na virada do dia")
        importlib.reload(diario)
        self.assertIn('"pedidos": 7', (pasta / "2026-12-17.json").read_text("utf-8"))  # o dia que acabou foi salvo


if __name__ == "__main__": unittest.main()
