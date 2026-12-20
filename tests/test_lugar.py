"""A cidade do clima se acha sozinha. Sem internet: as respostas são de mentira."""
import pathlib, sys, unittest
from unittest import mock
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
import acoes, jarvis, lugar

SP = {"city": "São Paulo", "latitude": "-23.5475", "longitude": "-46.6361"}

class Lugar(unittest.TestCase):
    def test_acha(s): s.assertEqual(lugar.onde(lambda u: SP), {"cidade": "São Paulo", "cidade_ponto": "-23.55,-46.64"})
    def test_segunda_fonte(s):
        def pega(u):
            if u == lugar.FONTES[0]: raise OSError("caiu")
            return {"success": True, "city": "Região Metropolitana de São Paulo", "latitude": -23.547505, "longitude": -46.6361097}
        s.assertEqual(lugar.onde(pega)["cidade"], "São Paulo")
    def test_resposta_ruim_nao_vale(s):
        for d in ({}, {"city": "", "latitude": 1, "longitude": 1}, {"city": "X"}, {"city": "X", "latitude": "nil", "longitude": "nil"}, {"city": "X", "latitude": 0, "longitude": 0}, {"success": False}, []):
            with s.subTest(d): s.assertEqual(lugar.onde(lambda u: d), {})
    def test_guarda_so_quando_muda(s):
        cfg, salvo = {"cidade": ""}, []; salva = lambda **k: salvo.append(k)
        s.assertTrue(lugar.atualiza(cfg, salva, lambda u: SP)); s.assertTrue(lugar.atualiza(cfg, salva, lambda u: SP)); s.assertEqual(len(salvo), 1); s.assertEqual(cfg["cidade"], "São Paulo")
        lugar.atualiza(cfg, salva, lambda u: {"city": "Curitiba", "latitude": -25.43, "longitude": -49.27}); s.assertEqual((len(salvo), cfg["cidade"]), (2, "Curitiba"))
    def test_sem_internet_fica_a_ultima(s):
        cfg = {"cidade": "Curitiba", "cidade_ponto": "-25.43,-49.27"}
        def caiu(u): raise OSError
        s.assertFalse(lugar.atualiza(cfg, lambda **k: s.fail("não era pra salvar"), caiu)); s.assertEqual(cfg["cidade"], "Curitiba")
    def test_nao_reinicia(s): s.assertTrue({"cidade", "cidade_ponto"} <= jarvis.SEM_REINICIO)

class ClimaUsaOLugar(unittest.TestCase):
    def pede(s, cfg, **k):
        h = [{"chanceofrain": "0"}]; dia = {"maxtempC": "30", "mintempC": "20", "hourly": h}
        r = mock.Mock(); r.json.return_value = {"weather": [dia, dia], "current_condition": [{"temp_C": "25", "weatherDesc": [{"value": "Sunny"}]}]}
        with mock.patch.dict(acoes.CFG, cfg), mock.patch("requests.get", return_value=r) as g: f = acoes.clima(**k)
        return g.call_args[0][0], f
    def test_ponto_na_busca_nome_na_fala(s):
        u, f = s.pede({"cidade": "São Paulo", "cidade_ponto": "-23.55,-46.64"}); s.assertIn("/-23.55,-46.64?", u); s.assertIn("em São Paulo faz 25", f); s.assertNotIn("-23", f)
    def test_cidade_falada_ganha(s):
        u, f = s.pede({"cidade": "São Paulo", "cidade_ponto": "-23.55,-46.64"}, cidade="recife"); s.assertIn("/recife?", u); s.assertIn("em recife", f)
    def test_ainda_sem_lugar(s):
        u, f = s.pede({"cidade": "", "cidade_ponto": ""}); s.assertIn("wttr.in/?", u); s.assertTrue(f.startswith("Agora faz"))

if __name__ == "__main__": unittest.main()
