"""Pedidos de música que o reconhecimento estraga: "MC Teteu" vira "MC TT"/"MCT" (no Spotify ele é "Menor Teteu"),
"você tocou errado, eu quero X" e "que música você tá tocando?" são regra, não papo pra IA."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import comandos, spotify


class ArtistaDoFunk(unittest.TestCase):
    def test_mc_soletrado(self):
        for dito in ("mc tt", "mct", "mc tete", "mc teteu"): self.assertTrue(spotify._mesmo_artista(dito, "Menor Teteu"), dito)
    def test_nao_confunde(self):
        self.assertFalse(spotify._mesmo_artista("mct", "Tate McRae"))
        self.assertFalse(spotify._mesmo_artista("mc tt", "MC Tuto"))
    def test_nome_sem_espaco(self):
        self.assertGreaterEqual(spotify._mesmo_nome("jingobel", "jingle bell"), 80)

    def test_escolhe_a_original(self):
        """Busca "jingle bell de mct": fica com "Jingle Bell" do Menor Teteu, não com upload de letra no título nem Tate McRae."""
        letra = {"uri": "u1", "name": "Jingle Bell - Menor Teteu - Jingle bell, jingle bell Jingle, jingle bell Me apresento, sou Teteu", "artists": [{"name": "DJ X", "id": "x"}]}
        certa = {"uri": "u2", "name": "Jingle Bell", "artists": [{"name": "Menor Teteu", "id": "t"}]}
        rock = {"uri": "u3", "name": "Jingle Bell Rock", "artists": [{"name": "Bobby Helms", "id": "b"}]}
        velho = spotify._procura
        spotify._procura = lambda cid, q, tipo: [letra, certa, rock] if tipo == "track" and not q.startswith("track:") else []
        try: self.assertEqual(spotify._buscar("c", "jingle bell de mct", "track")["uri"], "u2")
        finally: spotify._procura = velho


class PedidosPorRegra(unittest.TestCase):
    def test_tocou_errado(self):
        self.assertEqual(comandos.interpretar("Você tocou errado. Eu quero jingle Bell de MCT."), [("tocar", {"busca": "jingle bell de mct", "tipo": "track"})])
        self.assertEqual(comandos.interpretar("não é essa, quero numb de linkin park")[0][0], "tocar")
    def test_que_musica_ta_tocando(self):
        for f in ("Que música você tá tocando?", "qual música tá tocando agora", "o que você tá tocando"):
            self.assertEqual(comandos.interpretar(f), [("tocando_agora", {})], f)


if __name__ == "__main__": unittest.main()
