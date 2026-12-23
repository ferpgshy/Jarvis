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
    def test_nota_repetida_nao_entra(self): self.t.nota("Vou  procurar"); self.t.nota("Vou procurar"); self.t.nota(" "); self.assertEqual(self.ex["trabalho"]["notas"], ["Vou procurar"])


if __name__ == "__main__": unittest.main()
