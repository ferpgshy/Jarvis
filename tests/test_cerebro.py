"""Testes do cerebro.py com IA falsa: não chama o Claude nem o Ollama e não gasta token."""
import json, pathlib, sys, unittest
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
    def test_no_segundo_passo_ele_conta_o_que_fez(self):
        vez, dito = [], []; r = [{"fala": "", "acoes": [("abrir", {"nome": "discord"})], "continuar": True, "nivel": 1}, {"fala": "Abri o Discord.", "acoes": [], "continuar": False, "nivel": 1}]
        with mock.patch.object(cerebro, "claude", lambda c, n, cfg: vez.append(1) or r[len(vez) - 1]): cerebro.pensar("abre o discord", 1, CFG, lambda a, g, quieto=False: "ok", dito.append)
        self.assertEqual(dito, ["Abri o Discord."])

    def test_falou_antes_de_fazer(self):
        """IA que escreve a fala primeiro: "Abri o Discord" espera a ação chegar, e só vira "não sei fazer" se ela não vier."""
        class R:
            def __init__(s, t): s.t = t
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def raise_for_status(s): pass
            def iter_lines(s): return [json.dumps({"message": {"content": c}, "done": i == len(s.t) - 1}).encode() for i, c in enumerate(s.t)]
        for texto, fez, disse in (('{"fala": "Abri o Discord.", "acoes": [{"acao": "abrir", "args": {"nome": "discord"}}]}', [("abrir", {"nome": "discord"})], ["Abri o Discord."]), ('{"fala": "Abri o Discord.", "acoes": []}', [], ["Isso eu ainda não sei fazer."])):
            feitas, ditos = [], []; cfg = {"cerebro": "local", "modelo_local": "qwen3.5:4b"}
            with mock.patch.object(cerebro, "_subir_ollama", lambda c=None: True), mock.patch.object(cerebro, "_rebaixar", lambda *a: None), mock.patch.object(cerebro, "prepara", lambda *a: None), mock.patch.object(cerebro, "_permitida", lambda *a: True), mock.patch.object(cerebro.requests, "post", lambda *a, **k: R(texto)):
                cerebro._pensar("abre o discord", 1, cfg, lambda a, g, quieto=False: feitas.append((a, g)) or "feito", ditos.append, lambda: True)
            self.assertEqual((feitas, ditos), (fez, disse))
    def test_disse_que_fez_sem_fazer(self):
        """Aconteceu na prova das IAs: "Bloquei o computador agora", sem ação nenhuma. O PC seguia aberto."""
        for f in ("Bloquei o computador agora.", "Bloqueei o computador.", "Pronto, computador bloqueado.", "Lembrete marcado pra daqui a vinte minutos.", "Pulei essa.", "Música pausada.", "Já fechei o Discord.", "Tirei um print da tela.",
                  "Modo aleatório ligado. Quer que eu escolha um jogo?", "Pronto! Abri o bloco de notas.", "Beleza. Marquei um lembrete.", "O ar-condicionado desligado.", "Volume ajustado.", "Pode deixar. Vou te avisar daqui a uma hora."):
            self.assertEqual(self.falas({"fala": f, "acoes": [], "continuar": False, "nivel": 1}), ["Isso eu ainda não sei fazer."], f)
        for f in ("O modo escuro deixa a tela mais confortável.", "O computador bloqueado pede a senha de novo.", "Foi Leonardo da Vinci.", "Tá ligado no que eu falei?", "Não sei qual foi o placar, então não vou inventar.", "A porta fica aberta à noite."):
            self.assertEqual(self.falas({"fala": f, "acoes": [], "continuar": False, "nivel": 1}), [f])

    def test_resposta_normal_passa(self):
        self.assertEqual(self.falas({"fala": "A capital da França é Paris.", "acoes": [], "continuar": False, "nivel": 1}), ["A capital da França é Paris."])

    def test_promessa_com_acao_passa(self):
        self.assertEqual(self.falas({"fala": "Vou abrir o Steam.", "acoes": [("abrir", {"nome": "steam"})], "continuar": False, "nivel": 1}), ["Vou abrir o Steam."])

class Nucleos(unittest.TestCase):
    def test_pc_no_limite_usa_menos(self):
        import cerebro
        for f, pc, n in ((4, 20, 6), (4, 95, 3), (6, 95, 4), (8, 95, 6), (16, 100, 6), (2, 100, 2)): self.assertEqual(cerebro.quantos(f, pc), n, (f, pc))
    def test_so_muda_com_a_ia_fora_da_memoria(self):
        import cerebro, psutil; from unittest import mock
        with mock.patch.object(cerebro, "_NUC", [6, 0.0]), mock.patch.object(psutil, "cpu_count", lambda logical=True: 4), mock.patch.object(psutil, "cpu_percent", lambda i=None: 97):
            with mock.patch.object(cerebro, "_carregada", lambda c: True): self.assertEqual(cerebro._nucleos({}), 6)
            cerebro._NUC[1] = 0.0
            with mock.patch.object(cerebro, "_carregada", lambda c: False): self.assertEqual(cerebro._nucleos({}), 3)
            with mock.patch.object(psutil, "cpu_percent", lambda i=None: 5): self.assertEqual(cerebro._nucleos({}), 3)  # acabou de ser usada: fica como está
            cerebro._NUC[1] = 0.0
            with mock.patch.object(psutil, "cpu_percent", lambda i=None: 5), mock.patch.object(cerebro, "_carregada", mock.Mock(side_effect=cerebro.requests.ConnectionError)): self.assertEqual(cerebro._nucleos({}), 6)

if __name__ == "__main__": unittest.main()
