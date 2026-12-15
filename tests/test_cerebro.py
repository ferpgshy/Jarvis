"""Testes do cerebro.py com IA falsa: não chama o Claude nem o Ollama e não gasta token."""
import pathlib, sys, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import cerebro

CFG = {"cerebro": "claude", "limite_chamadas_dia": 10**9}

class SpotifyNaoVaiPraIA(unittest.TestCase):
    def rodar(self, acao, resultado):
        conversas = []
        respostas = [{"fala": "", "acoes": [(acao, {"busca": "x", "tipo": "track"})], "continuar": True, "nivel": 1},
                     {"fala": "Pronto.", "acoes": [], "continuar": False, "nivel": 1}]
        def ia_falsa(conversa, nivel, cfg): conversas.append(conversa); return respostas[len(conversas) - 1]
        with mock.patch.object(cerebro, "claude", ia_falsa):
            cerebro.pensar("bota um som", 1, CFG, lambda a, g, quieto=False: resultado, lambda t: None)
        return conversas[1]

    def test_tocar_ok_nao_repassa_nome(self):
        c = self.rodar("tocar", "Tocando Eu Tenho a Senha, de João Gomes.")
        self.assertNotIn("Senha", c); self.assertNotIn("João", c); self.assertIn("tocar: feito", c)

    def test_tocando_agora_nao_repassa_nome(self):
        c = self.rodar("tocando_agora", "Dengo, de João Gomes.")
        self.assertNotIn("Dengo", c); self.assertIn("tocando_agora: feito", c)

    def test_falha_vira_aviso_generico(self):
        c = self.rodar("tocar", "Não achei musica secreta no Spotify.")
        self.assertNotIn("secreta", c); self.assertIn("tocar: não deu certo", c)

    def test_outras_acoes_continuam_iguais(self):
        c = self.rodar("status_pc", "Processador em 10 por cento.")
        self.assertIn("status_pc: Processador em 10 por cento.", c)

class SemPromessaVazia(unittest.TestCase):
    def falas(self, resposta):
        dito = []
        with mock.patch.object(cerebro, "claude", lambda c, n, cfg: resposta):
            cerebro.pensar("qual a previsão do tempo", 1, CFG, lambda a, g, quieto=False: "ok", dito.append)
        return dito

    def test_promessa_sem_acao_vira_aviso(self):
        self.assertEqual(self.falas({"fala": "Estou verificando o clima para você agora.", "acoes": [], "continuar": False, "nivel": 1}), ["Isso eu ainda não sei fazer."])
        self.assertEqual(self.falas({"fala": "Vou buscar suas músicas curtidas.", "acoes": [], "continuar": False, "nivel": 1}), ["Isso eu ainda não sei fazer."])

    def test_resposta_normal_passa(self):
        self.assertEqual(self.falas({"fala": "A capital da França é Paris.", "acoes": [], "continuar": False, "nivel": 1}), ["A capital da França é Paris."])

    def test_promessa_com_acao_passa(self):
        self.assertEqual(self.falas({"fala": "Vou abrir o Steam.", "acoes": [("abrir", {"nome": "steam"})], "continuar": False, "nivel": 1}), ["Vou abrir o Steam."])

if __name__ == "__main__": unittest.main()
