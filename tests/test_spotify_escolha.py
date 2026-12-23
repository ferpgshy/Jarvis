"""Escolha da faixa entre os resultados da busca (sem internet: resultados de mentira)."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spotify

def faixa(nome, artista, pop): return {"name": nome, "artists": [{"name": artista}], "popularity": pop, "uri": nome}

class Escolha(unittest.TestCase):
    def escolhe(self, busca, itens):
        velho = spotify._procura; spotify._procura = lambda cid, q, tipo: list(itens)
        try: return spotify._buscar("x", busca, "track")["uri"]
        finally: spotify._procura = velho
    def test_nao_pega_slowed_que_nao_foi_pedida(self):
        itens = [faixa("Revenge - Super Slowed", "Fulano", 40), faixa("Revenge", "Banda", 70), faixa("Calm Down", "Outra", 85)]
        self.assertEqual(self.escolhe("calm revenge", itens), "Revenge")
    def test_exato_prefere_original(self):
        itens = [faixa("Numb - Slowed + Reverb", "X", 50), faixa("Numb", "Linkin Park", 85)]
        self.assertEqual(self.escolhe("numb", itens), "Numb")
    def test_slowed_quando_pedida(self):
        itens = [faixa("Numb", "Linkin Park", 85), faixa("Numb - Slowed", "X", 50)]
        self.assertEqual(self.escolhe("numb slowed", itens), "Numb - Slowed")

class Abrir(unittest.TestCase):
    """O Spotify fechado: abre já no começo do pedido e não espera à toa (era a issue "a ação em si": 10 s)."""
    def setUp(self):
        self.abriu, self.t = [], [1000.0]; spotify._ABRIU[0] = 0.0; self.procs = []
        import psutil
        for p in (mock.patch.object(spotify.os, "startfile", lambda u: self.abriu.append((u, self.t[0])), create=True), mock.patch.object(spotify.time, "time", lambda: self.t[0]), mock.patch.object(spotify.time, "sleep", self.anda), mock.patch.object(psutil, "process_iter", lambda a: [mock.Mock(info={"name": n}) for n in self.procs])): p.start(); self.addCleanup(p.stop)
        self.addCleanup(spotify._ABRIU.__setitem__, 0, 0.0)
    def anda(self, s): self.t[0] += s
    def aparece(self, quando): return mock.patch.object(spotify, "_api", lambda *a, **k: mock.Mock(**{"json.return_value": {"devices": [{"id": "pc", "type": "Computer", "name": "x"}] if self.t[0] >= quando else []}}))
    def test_ja_aberto_nao_abre_de_novo(self):
        self.procs = ["Spotify.exe"]; spotify._acorda(); self.assertEqual(self.abriu, [])
        with self.aparece(0): self.assertEqual(spotify._dispositivo("c"), "pc")
        self.assertEqual((self.abriu, self.t[0]), ([], 1000.0))
    def test_abre_uma_vez_so_e_desconta_o_que_ja_passou(self):
        spotify._acorda(); self.anda(3)  # a busca levou 3 s; o Spotify leva 5 pra aparecer
        with self.aparece(1005): self.assertEqual(spotify._dispositivo("c"), "pc")
        self.assertEqual(self.abriu, [("spotify:", 1000.0)]); self.assertLess(self.t[0], 1005.5)
    def test_nao_apareceu_desiste(self):
        with self.aparece(9e9): self.assertIsNone(spotify._dispositivo("c"))
        self.assertEqual(len(self.abriu), 1); self.assertLess(self.t[0], 1021)

if __name__ == "__main__": unittest.main()
