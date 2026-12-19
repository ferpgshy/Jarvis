""""Inicia do zero as músicas curtidas": a lista desde a 1ª, em ordem (antes abria um site ou tocava a playlist de outra pessoa)."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import comandos, spotify

ZERO = [("tocar", {"busca": "", "tipo": "curtidas", "do_zero": True})]


class Frases(unittest.TestCase):
    def test_curtidas_do_zero(s):
        for f in ("Inicie minhas músicas curtidas do início.", "Toque minhas músicas curtidas do início.", "inicia do zero as músicas curtidas", "toca minhas curtidas do zero", "começa minhas músicas curtidas do começo",
                  "toca minhas músicas curtidas desde o início", "reinicia minhas curtidas", "recomeça as músicas curtidas", "toca as curtidas de novo do começo", "coloca minhas curtidas da primeira", "Jarvis, toca do zero minhas músicas curtidas"):
            s.assertEqual(comandos.interpretar(f), ZERO, f)
    def test_playlist_e_album(s):
        s.assertEqual(comandos.interpretar("toca a playlist treino do começo"), [("tocar", {"busca": "treino", "tipo": "playlist", "do_zero": True})])
    def test_sem_do_zero_continua(s):
        s.assertEqual(comandos.interpretar("inicia minhas músicas curtidas"), [("tocar", {"busca": "", "tipo": "curtidas"})])
        s.assertEqual(comandos.interpretar("toca minhas músicas curtidas"), [("tocar", {"busca": "", "tipo": "curtidas"})])
    def test_nao_rouba_o_resto(s):
        for f, a in {"reinicia a música": "spotify", "toca do começo": "spotify", "reinicia o pc": "reiniciar", "inicia o discord": "abrir", "toca começo do fim": "tocar", "inicia um timer de 5 minutos": "relogio"}.items():
            r = comandos.interpretar(f); s.assertEqual(r[0][0], a, f); s.assertNotIn("do_zero", r[0][1], f)


class Toca(unittest.TestCase):
    def _roda(s, do_zero, recusa=False):
        pedidos = []
        def api(cid, metodo, caminho, **kw):
            pedidos.append((metodo, caminho, kw.get("params"), kw.get("json"))); r = mock.Mock(ok=True, status_code=200, content=b"x")
            if caminho == "/me/player/play" and recusa and (kw["json"] or {}).get("offset"): r.ok, r.status_code = False, 404
            r.json.return_value = {"/me": {"id": "eu"}, "/me/tracks": {"items": [{"track": {"uri": "spotify:track:1", "name": "A"}}]}}.get(caminho, {"item": {"uri": "spotify:track:9", "name": "B"}}); return r
        with mock.patch.object(spotify, "_api", api), mock.patch.object(spotify, "_dispositivo", return_value="pc"), mock.patch.object(spotify, "_baixa_capa") as capa, mock.patch.object(spotify, "SEM_PREMIUM", False), mock.patch.object(spotify.time, "sleep"):
            return spotify.tocar("", "curtidas", "cid", None, do_zero), pedidos, capa
    def test_comeca_da_primeira_sem_aleatorio(s):
        fala, p, capa = s._roda(True); s.assertEqual(fala, "Suas curtidas, do começo."); capa.assert_called_once()
        nomes = [x[1] for x in p]; s.assertLess(nomes.index("/me/player/shuffle"), nomes.index("/me/player/play"))
        s.assertEqual(next(x for x in p if x[1].endswith("shuffle"))[2]["state"], "false")
        s.assertEqual(next(x for x in p if x[1].endswith("play"))[3], {"context_uri": "spotify:user:eu:collection", "offset": {"uri": "spotify:track:1"}, "position_ms": 0})
    def test_se_o_spotify_recusar_o_ponto(s): s.assertEqual(s._roda(True, True)[0], "Suas curtidas, do começo.")
    def test_normal_nao_mexe_no_aleatorio_e_tem_capa(s):
        fala, p, capa = s._roda(False); s.assertEqual(fala, "Tocando suas músicas curtidas."); s.assertNotIn("/me/player/shuffle", [x[1] for x in p]); capa.assert_called_once()


if __name__ == "__main__": unittest.main()
