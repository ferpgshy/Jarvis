"""Na CPU, a IA lê as instruções uma vez só e guarda o ponto; e a issue de lentidão diz onde o tempo foi. IA de mentira."""
import json, pathlib, sys, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import cerebro, vigia

CFG = {"cerebro": "local", "modelo_local": "qwen3.5:4b"}
class Resp:
    def __init__(s, d=None): s.d = d
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def raise_for_status(s): pass
    def json(s): return s.d
    def iter_lines(s): return [json.dumps({"message": {"content": "Eu iria de pizza."}, "done": True}).encode()]

class JaLeu(unittest.TestCase):
    def setUp(s): p = mock.patch.object(cerebro, "AVISA", [None]); p.start(); s.addCleanup(p.stop)  # na suíte inteira o jarvis.py já pôs o aviso de verdade
    def roda(s, pedido="me dá uma ideia de lanche", gpu=False, falha=False, wiki="Ouro: metal."):
        ped, ditos = [], []; cerebro.MEDIDA.clear()
        def post(url, **k):
            ped.append((url.rsplit("/", 1)[1], k["json"]))
            if url.endswith("generate"):
                if falha: raise cerebro.requests.ConnectionError()
                return Resp({"load_duration": 2.1e9, "prompt_eval_duration": 5e9})
            return Resp()
        with mock.patch("requests.post", post), mock.patch.object(cerebro, "usa_gpu", return_value=gpu), mock.patch.object(cerebro, "wiki", return_value=wiki): cerebro._conversa(pedido, CFG, ditos.append, lambda: True)
        return ped, ditos
    def test_ia_de_outro_formato_nao_le_antes(s):
        """O ponto guardado é no formato do Qwen: numa IA que monta as instruções de outro jeito, ler antes seria tempo jogado fora."""
        with mock.patch.dict(CFG, modelo_local="outra:12b"): p, _ = s.roda()
        s.assertEqual([x for x, _ in p], ["chat"])
    def test_le_antes_de_perguntar(s):
        p, d = s.roda(); s.assertEqual([x for x, _ in p], ["generate", "chat"]); g, c = p[0][1], p[1][1]
        s.assertTrue(g["raw"]); s.assertEqual(g["prompt"], "<|im_start|>system\n" + cerebro.CONVERSA_SIS.strip()); s.assertTrue(c["messages"][0]["content"].startswith(cerebro.CONVERSA_SIS.strip()))  # o começo tem que ser idêntico, senão não aproveita
        s.assertEqual({k: g["options"][k] for k in ("num_gpu", "num_thread", "num_ctx")}, {k: c["options"][k] for k in ("num_gpu", "num_thread", "num_ctx")})  # opção diferente faz o servidor recarregar tudo
        s.assertEqual(d, ["Eu iria de pizza."]); s.assertEqual(cerebro.medidas(), {"Carregar a IA": "2.1 s", "Ler as instruções": "5.0 s"}); s.assertEqual(cerebro.MEDIDA["onde"], "cpu")
    def test_fato_le_junto_com_a_wikipedia(s): p, _ = s.roda("o que é ouro?"); s.assertEqual([x for x, _ in p], ["generate", "chat"]); s.assertIn("wiki", cerebro.MEDIDA)
    def test_na_placa_nao_precisa(s): p, _ = s.roda(gpu=True); s.assertEqual([x for x, _ in p], ["chat"]); s.assertEqual(cerebro.MEDIDA["onde"], "gpu")
    def test_preparo_falhou_responde_igual(s): _, d = s.roda(falha=True); s.assertEqual(d, ["Eu iria de pizza."])
    def test_avisa_que_vai_carregar(s):
        ps = lambda *n: mock.patch("requests.get", return_value=Resp({"models": [{"name": x} for x in n]})); av = []
        with mock.patch.object(cerebro, "AVISA", [av.append]):
            with ps(): s.roda()
            with ps("qwen3.5:4b"): s.roda("o que é ouro?")
            with ps("outro"): s.roda(gpu=True)
        s.assertEqual(av, [False, True])  # não estava, já estava, e na placa não precisa avisar
    def test_aviso_quebrado_nao_atrapalha(s):
        with mock.patch.object(cerebro, "AVISA", [mock.Mock(side_effect=ValueError)]), mock.patch("requests.get", return_value=Resp({"models": []})): p, d = s.roda()
        s.assertEqual(d, ["Eu iria de pizza."]); s.assertEqual([x for x, _ in p], ["generate", "chat"])  # e a leitura adiantada continua
    def test_comando_tambem(s):
        ped = []
        def post(url, **k): ped.append(url.rsplit("/", 1)[1]); return Resp({"message": {"content": '{"acoes": [], "fala": "Oi."}'}})
        with mock.patch("requests.post", post), mock.patch.object(cerebro, "usa_gpu", return_value=False), mock.patch.object(cerebro, "_subir_ollama", return_value=True): r = cerebro.local("Pedido: x", 1, CFG)
        s.assertEqual((ped, r["fala"]), (["generate", "chat"], "Oi."))

class NaIssue(unittest.TestCase):
    def test_diz_onde_foi(s):
        l = []; v = vigia.Vigia(lambda *a, **k: l.append(k), str, lambda: {}); v.comeca(); v.pedido.soma("ia", 18); v.pedido.ini -= 20; v.respondeu("cpu", {"Ler as instruções": "9.0 s"})
        s.assertEqual(l[0]["numeros"]["Ler as instruções"], "9.0 s"); s.assertIn("no processador", l[0]["causa"])
    def test_sem_ia_nao_mostra(s):
        l = []; v = vigia.Vigia(lambda *a, **k: l.append(k), str, lambda: {}); v.comeca(); v.pedido.soma("voz", 18); v.pedido.ini -= 20; v.respondeu("cpu", {"Ler as instruções": "9.0 s"}); s.assertNotIn("Ler as instruções", l[0]["numeros"])

if __name__ == "__main__": unittest.main()
