"""O cartão ao vivo do chat: a lista de tarefas, os sites e o que ele pensou. Tudo tem que ter acontecido de verdade."""
import copy, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trabalho import MAX_PENSOU, MAX_SITES, Trabalho


class TestaCartao(unittest.TestCase):
    def setUp(self): self.saiu = []; self.ex = {}; self.t = Trabalho(lambda d: self.saiu.append(copy.deepcopy(d)), self.ex)
    def estados(self): return [(x["id"], x["e"]) for x in self.ex["trabalho"]["tarefas"]]

    def test_uma_tarefa_por_vez_e_na_ordem(self):
        self.t.lista(("a", "Entender"), ("b", "Pesquisar"), ("c", "Escrever")); self.t.vai("a"); self.t.vai("b", d="varzia")
        self.assertEqual(self.estados(), [("a", "feito"), ("b", "fazendo"), ("c", "espera")]); self.assertEqual(self.ex["trabalho"]["tarefas"][1]["d"], "varzia")
        self.assertEqual([d["k"] for d in self.saiu], ["tarefas"] * 3)
    def test_tarefa_que_aparece_no_meio_entra_no_lugar_certo(self):
        self.t.lista(("a", "Entender"), ("b", "Pesquisar"), ("c", "Escrever")); self.t.vai("b"); self.t.vai("b2", "Abrir as páginas por inteiro")
        self.assertEqual(self.estados(), [("a", "espera"), ("b", "feito"), ("b2", "fazendo"), ("c", "espera")])
    def test_o_que_nao_aconteceu_nao_vira_feito(self):
        self.t.lista(("a", "Entender"), ("b", "Pesquisar")); self.t.vai("a"); self.t.fecha(); self.assertEqual(self.estados(), [("a", "feito")])
    def test_parou_no_meio(self):
        self.t.lista(("a", "Entender"), ("b", "Pesquisar")); self.t.vai("a"); self.t.site("lendo", [{"site": "x.com", "titulo": "X", "url": "https://x.com/"}]); self.t.fecha(False)
        self.assertEqual(self.estados(), [("a", "parou"), ("b", "espera")]); self.assertEqual(self.ex["trabalho"]["sites"][0]["e"], "nao")
    def test_site_uma_vez_so_e_sem_repetir_aviso(self):
        p = [{"site": "wiki.com", "titulo": "Marte", "url": "https://wiki.com/marte"}]; self.t.site("lendo", p); self.t.site("li", p); self.t.site("li", p)
        self.assertEqual(self.ex["trabalho"]["sites"], [{"site": "wiki.com", "titulo": "Marte", "url": "https://wiki.com/marte", "e": "li"}]); self.assertEqual(len(self.saiu), 2)
        self.t.site("li", [{"site": f"s{i}.com", "titulo": "", "url": f"https://s{i}.com/"} for i in range(60)]); self.assertEqual(len(self.ex["trabalho"]["sites"]), MAX_SITES)
    def test_pensamento_sai_aos_pedacos_e_tem_fim(self):
        self.t.pensa("um "); self.t.pensa("dois"); self.assertEqual([d["x"] for d in self.saiu], ["um ", "dois"]); self.assertEqual(self.ex["trabalho"]["pensou"], "um dois")
        for _ in range(9): self.t.pensa("x" * 4000)
        self.assertLess(len(self.ex["trabalho"]["pensou"]), MAX_PENSOU + 4001)
    def test_esperar_o_clique_nao_e_trabalho(self):
        """Achado em 24/12/2026: uma permissão esperando 23 minutos aparecia como "Trabalhou 24 min"."""
        import threading, time; from unittest import mock; import caixa
        agora = [1000.0]; ds = []
        with mock.patch.object(time, "time", lambda: agora[0]):
            t = Trabalho(ds.append, ex := {}); t.vai("a", "A"); agora[0] += 40
            agora[0] += 1380; t.esperou(1380.0); self.assertEqual(ds[-1], {"t": "desde", "s": 40}); agora[0] += 5; t.fecha(); self.assertEqual(ex["trabalho"]["s"], 45)
        import palco
        with mock.patch.object(time, "time", lambda: agora[0]):  # fechou a janela com a pergunta na tela e voltou depois: o relógio está onde parou
            p = palco.Palco("9"); agora[0] += 30; p.emite({"t": "pede", "id": "a", "titulo": "Rodar?"}); agora[0] += 900; p.acabou = True; visto = []; p.assiste(visto.append); self.assertEqual(visto[0], {"t": "desde", "s": 30}); self.assertEqual(visto[1]["t"], "pede")
            p.emite({"t": "desde", "s": 30}); p.emite({"t": "pediu", "id": "a", "r": "sim"}); agora[0] += 5; visto = []; p.assiste(visto.append); self.assertEqual(visto, [{"t": "desde", "s": 35}])
        foi = []; ctx = caixa.Ctx(lambda d: d["t"] == "pede" and threading.Timer(0.35, caixa.decide, (d["id"], "sim")).start()); ctx.parado = foi.append
        self.assertTrue(caixa.pergunta(ctx, "Rodar?")); self.assertEqual(len(foi), 1); self.assertGreater(foi[0], 0.25); self.assertLess(foi[0], 3)
    def test_nota_repetida_nao_entra(self): self.t.nota("Vou  procurar"); self.t.nota("Vou procurar"); self.t.nota(" "); self.assertEqual(self.ex["trabalho"]["notas"], ["Vou procurar"])

    def test_fases_do_code_sempre_na_ordem(self):
        self.t.lista(("fazer", "Fazer"), ("olhar", "Olhar")); self.t.vai("fazer"); self.t.vai("sintaxe", "Consertar erro de escrita"); self.t.poe("conferir", "Conferir"); self.t.poe("partes", "Entender"); self.t.poe("conferir", "De novo")
        self.assertEqual(self.estados(), [("partes", "espera"), ("fazer", "feito"), ("sintaxe", "fazendo"), ("conferir", "espera"), ("olhar", "espera")]); self.assertEqual(self.t.agora(), "sintaxe")
    def test_porcentagem_nunca_volta_e_so_acaba_no_fim(self):
        for p in (10, 40.9, 30, 100, 250): self.t.anda(p)
        self.assertEqual([d["v"] for d in self.saiu if d["k"] == "pct"], [10, 40, 99]); self.t.fecha(False); self.assertEqual(self.ex["trabalho"]["pct"], 99); self.t.fecha(); self.assertEqual(self.ex["trabalho"]["pct"], 100)
    def test_itens_dentro_da_tarefa(self):
        self.t.lista(("fazer", "Fazer")); self.t.itens("fazer", [("a.js", "fazendo"), ("b.js", "espera")]); n = len(self.saiu); self.t.itens("fazer", [("a.js", "fazendo"), ("b.js", "espera")]); self.t.itens("nada", [("x", "feito")])
        self.assertEqual(len(self.saiu), n); self.assertEqual(self.ex["trabalho"]["tarefas"][0]["i"][0], {"x": "a.js", "e": "fazendo"})
    def test_arquivo_ao_vivo_nao_fica_guardado(self):
        self.t.escreve("a.js", "novo"); self.t.escreve(pedacos=[("mais", "let a")]); self.t.escreve()
        self.assertEqual(self.saiu, [{"t": "w", "k": "escreve", "v": {"arq": "a.js", "modo": "novo"}}, {"t": "w", "k": "escreve", "xs": [["mais", "let a"]]}, {"t": "w", "k": "escreve", "v": None}]); self.assertNotIn("escreve", self.ex["trabalho"])


if __name__ == "__main__": unittest.main()
