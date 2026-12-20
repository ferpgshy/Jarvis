"""App de clipe favorito: teclas, migração, o vídeo que nasce, a ilha e os atalhos dos outros. Nenhuma tecla é apertada e o registro é de mentira."""
import json, os, pathlib, sqlite3, struct, sys, tempfile, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); sys.argv = ["jarvis.py", "--texto"]
import captura as c, clipe, comandos

MENU = ["medal", "nvidia app 11.0", "amd software", "steam"]
def mp4(p, seg, moov_no_fim=True):
    mvhd = struct.pack(">I4s", 108, b"mvhd") + struct.pack(">IIIII", 0, 0, 0, 1000, int(seg * 1000)) + b"\0" * 80; moov = struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd; mdat = struct.pack(">I4s", 1008, b"mdat") + b"x" * 1000; ftyp = struct.pack(">I4s", 16, b"ftyp") + b"isom\0\0\0\0"
    pathlib.Path(p).parent.mkdir(parents=True, exist_ok=True); pathlib.Path(p).write_bytes(ftyp + (mdat + moov if moov_no_fim else moov + mdat)); return pathlib.Path(p)


class Teclas(unittest.TestCase):
    def test_de_fabrica_com_as_da_pessoa_por_cima(s):
        s.assertEqual(c.teclas({"clipe_app": "medal"})["clipar"], "alt+f8"); s.assertEqual(c.teclas({"clipe_app": "medal", "clipe_teclas": {"medal": {"clipar": "f9"}}}), {"clipar": "f9", "gravar": "alt+f7", "marcar": "f8"}); s.assertEqual(c.teclas({}), {})
    def test_a_fala_aperta_a_tecla_do_favorito(s):
        for app, f, t, a in (("medal", "salva essa jogada", "alt+f8", "clipar"), ("nvidia", "clipa isso", "alt+f10", "clipar"), ("xbox", "para de gravar", "win+alt+r", "parar"), ("steam", "marca esse momento", "ctrl+f12", "marcar"), ("amd", "faz um clipe", "ctrl+shift+s", "clipar"), ("medal", "começa a gravar", "alt+f7", "gravar")):
            with s.subTest(app + f): s.assertEqual({k: v for k, v in comandos.atalho_de_voz(f, c.como_atalhos({"clipe_app": app}))[1].items() if k != "nome"}, {"teclas": t, "clipe": a})
    def test_atalho_da_pessoa_continua_e_vem_antes(s):
        cfg = {"clipe_app": "medal", "atalhos_voz": [{"frase": "clipa curto", "teclas": "f9"}, {"frase": "", "teclas": "f1"}]}; s.assertEqual(comandos.atalho_de_voz("clipa curto", c.como_atalhos(cfg))[1], {"teclas": "f9", "nome": "clipa curto"})
    def test_tecla_que_falta(s):
        s.assertIn("Steam não tem tecla de clipar", c.falta_tecla({"clipe_app": "steam"}, "clipar")); s.assertIn("NVIDIA App não tem tecla de marcar", c.falta_tecla({"clipe_app": "nvidia"}, "marcar"))
        s.assertIn("Falta a tecla de gravar do AMD", c.falta_tecla({"clipe_app": "amd"}, "parar")); s.assertEqual(c.falta_tecla({"clipe_app": "medal"}, "clipar"), ""); s.assertEqual(c.falta_tecla({}, "clipar"), ""); s.assertEqual(c.falta_tecla({"clipe_app": "steam"}, None), "")


class Migracao(unittest.TestCase):
    def test_guarda_as_teclas_que_a_pessoa_ja_usava(s):
        v = {"atalhos_preset": "Medal", "atalhos_voz": [{"frase": "clipa|clipe", "teclas": "alt+f8"}, {"frase": "marca|marcador", "teclas": "f8"}, {"frase": "grava|para de gravar", "teclas": "alt+f7"}, {"frase": "abre o mapa", "teclas": "m"}]}
        r = c.migra(v, MENU); s.assertEqual((r["clipe_app"], r["clipe_teclas"]["medal"]), ("medal", {"clipar": "alt+f8", "marcar": "f8", "gravar": "alt+f7"})); s.assertEqual(r["atalhos_voz"], [{"frase": "abre o mapa", "teclas": "m"}])
    def test_instalacao_nova(s):
        with mock.patch.object(c, "teclas_do_medal", lambda: {"clipar": "f6"}): s.assertEqual(c.migra({}, MENU), {"clipe_app": "medal", "clipe_teclas": {"medal": {"clipar": "f6"}}, "atalhos_voz": []})
        s.assertEqual(c.migra({}, ["bloco de notas"])["clipe_app"], "xbox"); s.assertEqual(c.migra({}, ["nvidia app"])["clipe_app"], "nvidia"); s.assertEqual(c.migra({"clipe_app": "amd"}, MENU), {})


class Medal(unittest.TestCase):
    def test_le_o_banco_do_medal(s):
        d = pathlib.Path(tempfile.mkdtemp()); b = sqlite3.connect(d / "medal-1.db"); b.execute("create table key_values (key text, value blob)")
        hk = json.dumps([{"action": "clip;length=180", "device": "keyboard", "inputs": "ALT + F8"}, {"action": "bookmark", "device": "keyboard", "inputs": "F8"}, {"action": "clip", "device": "gamepad", "inputs": "A"}, {"action": "segment_toggle", "inputs": "CONTROL + SHIFT + R"}])
        b.execute("insert into key_values values ('Hotkeys', jsonb(?))", (hk,)); b.execute("insert into key_values values ('ClipFolder', jsonb(?))", (json.dumps("D:\\Vídeos\\Medal"),)); b.execute("insert into key_values values ('segredo', 'x')"); b.commit(); b.close()
        r = c.medal(d); s.assertEqual(r["ClipFolder"], "D:\\Vídeos\\Medal"); s.assertNotIn("segredo", r)
        with mock.patch.object(c, "medal", lambda p=None: r): s.assertEqual(c.teclas_do_medal(), {"clipar": "alt+f8", "marcar": "f8", "gravar": "ctrl+shift+r"}); s.assertEqual(c.segundos_do_clipe("medal"), 180); s.assertEqual(c.pastas("medal")[0], pathlib.Path("D:/Vídeos/Medal/Clips"))
    def test_sem_medal(s): s.assertEqual(c.medal(tempfile.mkdtemp()), {})


class Video(unittest.TestCase):
    def test_acha_so_o_que_nasceu_depois(s):
        d = pathlib.Path(tempfile.mkdtemp()); mp4(d / "Arena" / "velho.mp4", 10); time.sleep(0.15); t = time.time(); s.assertIsNone(c.novo_video([d], t)); a = mp4(d / "Arena" / "novo.mp4", 30.02); (d / "Arena" / "capa.png").write_bytes(b"x")
        s.assertEqual(c.novo_video([d / "nao existe", d], t - 0.05), a); s.assertEqual(c.jogo_do_video(a, "medal"), "Arena"); s.assertEqual(c.jogo_do_video(d / "Clips" / "a.mp4", "medal"), "")
    def test_duracao(s):
        d = pathlib.Path(tempfile.mkdtemp()); s.assertAlmostEqual(c.duracao(mp4(d / "a.mp4", 30.02)), 30.02, 2); s.assertAlmostEqual(c.duracao(mp4(d / "b.mp4", 185, False)), 185); (d / "c.mp4").write_bytes(b"\0\0\0\x10ftypisom"); s.assertIsNone(c.duracao(d / "c.mp4"))
    def test_tempo_falado(s): s.assertEqual([c.falado(x) for x in (30, 180, 90, 20.02)], ["30 s", "3 min", "1 min 30 s", "20 s"]); s.assertEqual(c.relogio(3725), "1:02:05")


CAPTURANDO = c.capturando
class IlhaFalsa:
    def __init__(s): s.l = []; s.fecha = []
    def cartao(s, tipo, **d): s.l.append((d["fase"], d["tt"], d["ss"]))
    def fecha_clipe(s, t): s.fecha.append(t)
class OVigia(unittest.TestCase):
    def setUp(s):
        s.d = pathlib.Path(tempfile.mkdtemp()); s.i = IlhaFalsa(); s.cfg = {"clipe_app": "medal"}; s.v = c.Vigia(s.cfg, s.i, lambda x: {"f8": [119], "alt+f8": [18, 119], "alt+f7": [18, 118]}[x], lambda: "Arena", tira_foto=lambda: None, dorme=lambda t: time.sleep(min(t, 0.01))); s.v.LIMITE = 0.4; s.v.NA_HORA = 0.05; s.grava = None
        for n, f in (("pastas", lambda a: [s.d] if a != "steam" else []), ("aberto", lambda a: True), ("capturando", lambda a, l=None: s.grava), ("segundos_do_clipe", lambda a, t="": 180)): p = mock.patch.object(c, n, f); p.start(); s.addCleanup(p.stop)
    def espera(s, n):
        f = time.time() + 5
        while len(s.i.l) < n and time.time() < f: time.sleep(0.01)
        return s.i.l
    def test_clipe_salvo_so_com_o_arquivo(s):
        s.v.LIMITE = 4; s.v.fez("clipar", True); s.assertEqual(s.espera(1)[0][:2], ("volta", "Voltando 3 min")); s.assertEqual(len(s.i.l), 1); mp4(s.d / "Arena" / "x.mp4", 180); s.assertEqual(s.espera(2)[1], ("ok", "Clipe salvo", "Arena · 3 min"))
    def test_medal_na_hora(s):  # 20/12/2026: "o medal clipa instantâneo po" (a ilha ficava presa no Voltando)
        s.v.NA_HORA = 2; s.v.fez("clipar", True); t = time.time(); mp4(s.d / "Arena" / "x.mp4", 180); s.assertEqual(s.espera(1), [("ok", "Clipe salvo", "Arena · 3 min")]); s.assertLess(time.time() - t, 0.5)
    def test_medal_sem_jogo_avisa_na_hora(s):
        s.grava = False; s.v.LIMITE = 30; t = time.time(); s.v.fez("clipar", True); s.assertEqual(s.espera(1), [("erro", "O Medal não clipou", "ele só grava com um jogo aberto")]); s.assertLess(time.time() - t, 1)
    def test_medal_sem_jogo_nao_finge_gravar(s): s.grava = False; s.v.fez("gravar", True); s.assertEqual(s.espera(1)[0][:2], ("erro", "O Medal não gravou")); s.assertIsNone(s.v.contagem())
    def test_log_errado_nao_esconde_o_clipe(s): s.grava = False; s.v.NA_HORA = 2; s.v.fez("clipar"); mp4(s.d / "Arena" / "x.mp4", 30); s.assertEqual(s.espera(1)[0][:2], ("ok", "Clipe salvo"))
    def test_outro_app_mostra_voltando(s): s.cfg["clipe_app"] = "nvidia"; s.v.LIMITE = 4; s.v.fez("clipar", True); s.assertEqual(s.espera(1)[0][0], "volta"); mp4(s.d / "Arena" / "x.mp4", 30); s.assertEqual(s.espera(2)[1][0], "ok")
    def test_le_o_estado_no_log(s):
        a = s.d / "r.log"
        for txt, e in (("recorder state: ready -> capturing\n", True), ("recorder state: ready -> capturing\nx\nrecorder state: capturing -> ready\noutra linha\n", False), ("nada", None), ("recorder state: a -> estado_novo", None)):
            a.write_text(txt, "utf-8"); s.assertIs(CAPTURANDO("medal", a), e)
        s.assertIsNone(CAPTURANDO("medal", s.d / "nao tem")); s.assertIsNone(CAPTURANDO("nvidia", a))
    def test_sem_arquivo_nao_mente(s): s.v.fez("clipar"); l = s.espera(2); s.assertEqual((l[1][0], l[1][1]), ("erro", "Não vi o clipe na pasta")); s.assertNotIn("ok", [x[0] for x in l])
    def test_app_fechado(s):
        with mock.patch.object(c, "aberto", lambda a: False): s.v.fez("clipar"); s.assertEqual(s.espera(1)[0], ("erro", "O Medal está fechado", "não clipou"))
    def test_gravar_e_parar_no_teclado(s):
        s.v.LIMITE = 4; s.v.fez("gravar"); s.espera(1); s.assertEqual(s.i.l[0][:2], ("grav", "Gravando")); s.assertEqual(s.v.contagem()["gravando"], "medal"); s.v.fez("gravar"); s.espera(2); s.assertIsNone(s.v.contagem()); mp4(s.d / "Arena" / "g.mp4", 61); s.assertEqual(s.espera(3)[2], ("ok", "Gravação salva", "Arena · 1 min 1 s"))
    def test_a_tecla_do_jarvis_nao_conta_duas_vezes(s): s.v.fez("marcar", True); s.v.fez("marcar"); time.sleep(0.15); s.assertEqual(len(s.i.l), 1)
    def test_marcador_do_medal_so_vale_gravando(s):
        s.v.fez("marcar", True); s.assertEqual(s.espera(1)[0][1], "Mandei marcar"); s.v.gravando = time.time(); s.v.fez("marcar", True); s.assertEqual(s.espera(2)[1][1], "Momento marcado")
    def test_steam_sem_pasta(s): s.cfg["clipe_app"] = "steam"; s.v.gravando = time.time() - 70; s.v.fez("parar", True); s.assertEqual(s.espera(1)[0][:2], ("ok", "Gravação encerrada"))
    def test_f8_nao_e_alt_f8(s):
        t = {"clipar": "alt+f8", "marcar": "f8"}; s.v._vk = {"alt+f8": [18, 119], "f8": [119]}; fez = []; s.v.fez = fez.append
        for teclas in ((), (18,), (18, 119), (18, 119), (18,), (), (119,), (), (119,), (119,), (), (17, 119)): s.v.passo(t, lambda vk, b=teclas: vk in b)
        s.assertEqual(fez, ["clipar", "marcar", "marcar"])
    def test_soltar_o_alt_antes_nao_marca(s):
        t = {"clipar": "alt+f8", "marcar": "f8"}; s.v._vk = {"alt+f8": [18, 119], "f8": [119]}; fez = []; s.v.fez = fez.append
        for teclas in ((), (18, 119), (119,), ()): s.v.passo(t, lambda vk, b=teclas: vk in b)
        s.assertEqual(fez, ["clipar"])


class Outros(unittest.TestCase):
    def setUp(s):
        s.reg = {("Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR", "AppCaptureEnabled"): [1, 4]}
        def poe(cam, n, v): s.reg.pop((cam, n), None) if v is None else s.reg.__setitem__((cam, n), list(v))
        for n, f in (("_le", lambda r, cam, n: s.reg.get((cam, n))), ("_poe", poe)): p = mock.patch.object(c, n, f); p.start(); s.addCleanup(p.stop)
    def test_desliga_e_devolve_igualzinho(s):
        antes = dict(s.reg); g = c.desliga("medal", {}, ["medal", "nvidia", "amd", "xbox"]); s.assertEqual(sorted(g), ["amd", "nvidia", "xbox"]); s.assertEqual(s.reg["Software\\AMD\\DVR", "HotkeysDisabled"], [1, 4]); s.assertEqual(s.reg["Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR", "AppCaptureEnabled"], [0, 4])
        s.assertEqual(c.desliga("medal", g, ["amd", "xbox"]), g)  # de novo: não guarda o "desligado" como se fosse o original
        s.assertEqual(c.devolve(json.loads(json.dumps(g))), {}); s.assertEqual(s.reg, antes)
    def test_o_favorito_volta_a_funcionar(s): g = c.desliga("medal", {}, ["nvidia", "xbox"]); r = c.devolve(g, "xbox"); s.assertEqual(list(r), ["nvidia"]); s.assertEqual(s.reg["Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR", "AppCaptureEnabled"], [1, 4])
    def test_nao_mexe_no_favorito_nem_no_que_nao_tem(s): s.assertEqual(list(c.desliga("xbox", {}, ["amd", "xbox"])), ["amd"])


class NoJarvis(unittest.TestCase):
    def roda(s, frase, cfg):
        import jarvis as J
        ap, vi, di = [], mock.Mock(), []
        with mock.patch.dict(J.CFG, {"atalhos_voz": [], "clipe_teclas": {}, **cfg}), mock.patch.object(J.acoes, "atalho", lambda t, n="": ap.append(t) or ""), mock.patch.object(J, "VIGIA_CLIPE", [vi]), mock.patch.object(J, "falar", di.append), mock.patch.object(J.cerebro, "pensar", lambda *a, **k: di.append("IA")): J.atender(frase)
        return ap, [x.args[0] for x in vi.fez.call_args_list], di
    def test_aperta_e_avisa_a_ilha(s): s.assertEqual(s.roda("salva essa jogada", {"clipe_app": "medal"}), (["alt+f8"], ["clipar"], [])); s.assertEqual(s.roda("encerra a gravação", {"clipe_app": "nvidia"}), (["alt+f9"], ["parar"], []))
    def test_steam_explica(s): ap, v, di = s.roda("clipa isso", {"clipe_app": "steam"}); s.assertEqual((ap, v), ([], [])); s.assertIn("Marca o momento", di[0])


class Falas(unittest.TestCase):
    def test_o_que_o_launcher_mostra_e_o_que_ele_aceita(s):
        f = json.loads((pathlib.Path(__file__).parent.parent / "falas_clipe.json").read_text("utf-8")); s.assertEqual(sorted(f), ["clipar", "gravar", "marcar", "parar"])
        for a, l in f.items():
            s.assertGreaterEqual(len(l), 30); s.assertEqual(len(l), len(set(l)))
            for x in l:
                with s.subTest(x): s.assertEqual(clipe.acao(comandos.norm(x)), a)


class Desenho(unittest.TestCase):
    def test_todos_os_apps_e_fases_desenham(s):
        import ilha
        class Fora(ilha.Ilha):
            def _mostra(i, sim): i.visivel = sim
            def _envia(i): i.ult = i.px.copy()
        i = Fora()
        for a in c.APPS:
            for f in ("volta", "ok", "grav", "marc", "erro"):
                with s.subTest(a + f):
                    i.cartao("clipe", app=a, fase=f, tt="Clipe salvo", ss="Arena · 30 s", desde=time.time() if f == "grav" else None); time.sleep(0.55); p = i.ult; s.assertEqual(i.estado, "clipe"); s.assertGreater(int((p[..., 3] > 200).sum()), 5000); s.assertGreater(int(p[:60, 200:300, :3].max()), 180)  # tem cartão e tem texto
        i.ocioso(0); time.sleep(0.3); s.assertEqual(i.estado, "clipe"); i.fecha_clipe(0); time.sleep(0.3); s.assertEqual(i.estado, "oculto")


if __name__ == "__main__": unittest.main()
