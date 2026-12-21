"""A IA não fica segurando RAM (21/12/2026: 3,5 GB parados com jogo aberto). Na RAM: só carrega quando precisa e sai em 2 min; jogo abriu, sai na hora."""
import datetime, os, sys, threading, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cerebro, placa

CFG = {"cerebro": "local", "modelo_local": "qwen3.5:4b", "minutos_ia_carregada": 30, "minutos_ia_na_ram": 2}
def daqui(seg, fuso=-3):
    t = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=fuso))) + datetime.timedelta(seconds=seg); x = t.isoformat(); return x[:19] + ".1234567" + x[-6:]  # o Ollama escreve com 7 casas

class Fica(unittest.TestCase):
    def test_quanto_tempo(s):
        for srv, usa, quer in ((True, True, "30m"), (True, False, "2m"), (False, True, "2m"), (None, True, "2m")):
            with mock.patch.object(cerebro, "_SRV_GPU", [srv]), mock.patch.object(placa, "usar", return_value=usa): s.assertEqual(cerebro.fica(CFG), quer, (srv, usa))
        with mock.patch.object(cerebro, "_SRV_GPU", [False]): s.assertEqual(cerebro.fica({}), "2m")  # config antiga, sem a chave nova

class Aquecer(unittest.TestCase):
    def roda(s, usa):
        ps = mock.Mock(); ps.json.return_value = {"models": []}; antes = set(threading.enumerate())
        with mock.patch.object(cerebro, "_SRV_GPU", [True]), mock.patch.object(placa, "usar", return_value=usa), mock.patch.object(cerebro, "_subir_ollama", return_value=True) as sobe, mock.patch("requests.get", return_value=ps), mock.patch("requests.post") as post:
            cerebro.aquecer(CFG); [t.join(3) for t in set(threading.enumerate()) - antes]
        return sobe, post
    def test_com_jogo_nao_carrega(s): sobe, post = s.roda(False); s.assertTrue(sobe.called); s.assertFalse(post.called)
    def test_placa_livre_continua_adiantando(s): _, post = s.roda(True); s.assertEqual(post.call_args.kwargs["json"]["keep_alive"], "30m")

class JogoAbriu(unittest.TestCase):
    def solta(s, *ms):
        ps = mock.Mock(); ps.json.return_value = {"models": list(ms)}
        with mock.patch("requests.get", return_value=ps), mock.patch("requests.post"): return cerebro.soltar_placa(CFG)
    def test_quem_sai(s):
        s.assertEqual(s.solta({"name": "a", "size_vram": 3e9, "expires_at": daqui(60)}), ["a"])  # na placa: sempre
        for f in (-3, 0, 5): s.assertEqual(s.solta({"name": "a", "size_vram": 0, "expires_at": daqui(1500, f)}), ["a"], f)  # na RAM por mais 25 min: sai
        s.assertEqual(s.solta({"name": "a", "size_vram": 0, "expires_at": daqui(118)}), [])  # acabou de responder durante o jogo: fica os 2 min dela
        for e in (None, "", "lixo", "0001-01-01T00:00:00Z"): s.assertEqual(s.solta({"name": "a", "size_vram": 0, "expires_at": e}), [], e)
if __name__ == "__main__": unittest.main()
