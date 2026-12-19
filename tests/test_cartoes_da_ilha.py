"""Cartões dos apps na ilha: o comando certo abre o cartão certo, e o cartão aberto só muda quando a música muda."""
import os, sys, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

sys.argv = ["jarvis.py", "--texto"]
import numpy as np
import discord_local, ilha_apps, jarvis as J, spotify

WIN = {"fonte": "spotify.exe", "titulo": "Nova", "artista": "Banda", "pos": 10.0, "fim": 200.0, "tocando": True, "sem_nome": False, "capa": None}
IT = {"type": "track", "name": "Nova", "artists": [{"name": "Banda"}], "duration_ms": 200000}


class Cartao(unittest.TestCase):
    def setUp(s):
        for a, n, v in ((J.acoes, "musica_info", lambda: dict(WIN)), (spotify, "capa", lambda e=1: None), (J.time, "sleep", lambda t: None)): p = mock.patch.object(a, n, v); p.start(); s.addCleanup(p.stop)
        p = mock.patch.dict(J.CFG, {"spotify_client_id": "x"}); p.start(); s.addCleanup(p.stop); p = mock.patch.dict(spotify.CAPA, {"item": dict(IT)}); p.start(); s.addCleanup(p.stop)
    def test_tocar_mostra_a_musica_do_pedido(s):
        t, d = J._cartao("tocar", {"tipo": "track"}, "Tocando Nova, de Banda.", "Velha"); s.assertEqual((t, d["titulo"], d["fim"], d["pos"]), ("som", "Nova", 200, 0))
    def test_curtidas_tem_coracao(s): s.assertTrue(J._cartao("tocar", {"tipo": "curtidas"}, "Suas curtidas, do começo.", None)[1]["curtiu"])
    def test_comandos_da_musica(s):
        s.assertFalse(J._cartao("midia", {"cmd": "pausar"}, "", "Nova")[1]["tocando"]); s.assertEqual(J._cartao("midia", {"cmd": "proxima"}, "", "Velha")[1]["titulo"], "Nova")
        s.assertEqual(J._cartao("volume", {"app": "spotify"}, "Spotify em 30.", None)[1]["vol"], 30); s.assertTrue(J._cartao("spotify", {"cmd": "curtir"}, "Curti Nova.", None)[1]["curtiu"])
    def test_o_que_nao_e_spotify_fica_como_era(s):
        s.assertIsNone(J._cartao("volume", {"app": None}, "Volume em 30.", None)); s.assertIsNone(J._cartao("tocar", {"tipo": "track"}, "Não achei isso no Spotify.", None))
        with mock.patch.object(J.acoes, "musica_info", lambda: {**WIN, "fonte": "brave"}): s.assertIsNone(J._cartao("midia", {"cmd": "pausar"}, "", None))
    def test_discord(s):
        with mock.patch.dict(discord_local.CARTAO, {"canal": "casa"}, clear=True): s.assertEqual(J._cartao("discord", {}, "Entrei na casa.", None), ("call", {"canal": "casa"}))
        with mock.patch.dict(discord_local.CARTAO, {}, clear=True): s.assertIsNone(J._cartao("discord", {}, "Não achei a call x.", None))


class AoVivo(unittest.TestCase):
    """info_som roda 1x por segundo com o cartão aberto."""
    def roda(s, d, **win):
        with mock.patch.object(J.acoes, "musica_info", lambda: {**WIN, **win}): return J.info_som(d)
    def test_nada_mudou(s): s.assertIsNone(s.roda({"titulo": "Nova", "tocando": True, "pos": 10, "fim": 200, "quando": time.time(), "aberto": 0}))
    def test_trocou_de_musica(s): s.assertEqual(s.roda({"titulo": "Antiga", "aberto": 0})["titulo"], "Nova")
    def test_windows_atrasado_nao_volta_pra_velha(s): s.assertIsNone(s.roda({"titulo": "Pedida", "antes": "Nova", "aberto": time.time()}))
    def test_pausou(s): s.assertFalse(s.roda({"titulo": "Nova", "tocando": True, "pos": 10, "fim": 200, "quando": time.time(), "aberto": 0}, tocando=False)["tocando"])


class NaoTrava(unittest.TestCase):
    def test_le_a_musica_mesmo_com_o_mixer_aberto_na_mesma_linha(s):
        """O cartão lê o volume do Spotify (COM) e a música na mesma linha de execução: isso travava pra sempre."""
        import comtypes, threading
        ok = []
        def roda():
            comtypes.CoInitialize()
            try: J.acoes.musica_info(); ok.append(1)
            finally: comtypes.CoUninitialize()
        t = threading.Thread(target=roda, daemon=True); t.start(); t.join(8); s.assertTrue(ok)
    def test_windows_mudo_tem_limite(s):
        import asyncio
        async def nunca(): await asyncio.sleep(60)
        with s.assertRaises(TimeoutError): J.acoes.midia_do_windows(nunca, 0.2)


class Cor(unittest.TestCase):
    def test_cor_da_capa_ignora_o_cinza(s):
        a = np.full((40, 40, 4), 0.5, np.float32); a[:8, :, :3] = (0.9, 0.1, 0.1); r, g, b = ilha_apps.cor_da_capa(a); s.assertGreater(r, 2 * g); s.assertGreater(r, 2 * b)


if __name__ == "__main__": unittest.main()
