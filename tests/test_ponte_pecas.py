"""As peças do chat no site: o som que vai e volta, o QR, a prévia por foto, os dados do PC e a montagem das versões."""
import json, os, pathlib, re, shutil, sys, tempfile, threading, time, unittest
from unittest import mock
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "ferramentas"), str(RAIZ / "tests")]
import numpy as np
import chat_servidor as cs, code_servidor, chat, meu_pc, pasta_code, ponte, previa_longe as pl, qr, voz_longe as vl


class OSom(unittest.TestCase):
    def test_a_curva_vai_e_volta(self):
        a = np.sin(np.linspace(0, 400, 16000)).astype(np.float32) * 0.6; b = vl.abre_mu(vl.fecha_mu(a)) / 32767; self.assertEqual(len(vl.fecha_mu(a)), 16000); self.assertGreater(10 * np.log10((a ** 2).mean() / ((a - b) ** 2).mean()), 33)
        self.assertEqual(vl.fecha_mu([0.0]), b"\xff"); self.assertEqual(int(vl.abre_mu(b"\xff")[0]), 0); self.assertTrue(np.array_equal(vl.abre_mu(bytes(range(256))), vl.abre_mu(vl.fecha_mu(vl.abre_mu(bytes(range(256))) / 32767))))
        self.assertEqual(len(vl.fecha_mu([9.0, -9.0, float(1), -1.0])), 4)  # estourou: segura no máximo
    def test_troca_a_taxa_sem_chiado(self):
        t = np.arange(24000) / 24000; grave, agudo = np.sin(2 * np.pi * 440 * t), np.sin(2 * np.pi * 11000 * t); x = vl.pra_16k(grave, 24000); self.assertEqual(len(x), 16000); self.assertAlmostEqual(float(np.abs(x[2000:14000]).max()), 1, delta=0.02); self.assertLess(float(np.abs(vl.pra_16k(agudo, 24000)[2000:14000]).max()), 0.02); self.assertEqual(len(vl.pra_16k([], 24000)), 0)
    def test_o_que_a_pessoa_disse(self):
        visto = []; g = {"transcreve": lambda b: visto.append(b) or " oi "}; self.assertEqual(vl.texto(g, vl.fecha_mu(np.zeros(16000))), "oi"); self.assertTrue(all(len(x) == 1280 and x.dtype == np.int16 for x in visto[0])); self.assertEqual(vl.texto(g, b"\xff" * 100), ""); vl.texto(g, b"\xff" * 16000 * 200); self.assertLessEqual(len(visto[-1]) * 1280, 16000 * 45 + 1280); self.assertRaises(cs.Erro, vl.texto, {}, b"")
    def test_a_fala_vai_em_frases_e_para_na_hora(self):
        saiu = []; g = {"transcreve": lambda b: "oi", "audio": lambda f: (np.zeros(12000, np.float32), 24000)}; s = vl.som(g, saiu.append, "a"); s["abre"](); self.assertTrue(s["fala"]("Uma. Duas.", lambda: False)); self.assertEqual([x["t"] for x in saiu], ["som", "som"]); self.assertFalse(s["fala"]("Uma. Duas. Três.", lambda: True)); self.assertEqual(saiu[-1], {"t": "cala"})
        saiu.clear(); self.assertFalse(vl.chegou("b", b"x")); self.assertTrue(vl.chegou("a", vl.fecha_mu(np.zeros(16000)))); self.assertFalse(s["fala"]("Uma.", lambda: False)); self.assertEqual(saiu[-1], {"t": "cala"}); self.assertEqual(s["ouve"](1, None, lambda: False, lambda: None), ("oi", "")); s["fecha"](); self.assertFalse(vl.chegou("a", b"x"))
    def test_outra_ligacao_do_mesmo_aparelho_nao_perde_a_dela(self): g = {"transcreve": 1, "audio": 1}; a, b = vl.som(g, None, "z"), vl.som(g, None, "z"); a["abre"](); b["abre"](); a["fecha"](); self.assertTrue(vl.chegou("z", b"x")); b["fecha"](); self.assertFalse(vl.chegou("z", b"x"))


class OQR(unittest.TestCase):
    def test_desenho(self):
        for t in ("a", "https://ei-jarvis.vercel.app/app/#l=" + "x" * 80, "é" * 40):
            m = qr.desenha(t); n = len(m); self.assertEqual((n - 17) % 4, 0); self.assertTrue(all(len(l) == n for l in m)); olho = [[1 if max(abs(y - 3), abs(x - 3)) != 2 else 0 for x in range(7)] for y in range(7)]
            for y0, x0 in ((0, 0), (0, n - 7), (n - 7, 0)): self.assertEqual([[int(m[y0 + y][x0 + x]) for x in range(7)] for y in range(7)], olho)
            self.assertEqual([int(m[6][k]) for k in range(8, n - 8)], [1 - k % 2 for k in range(8, n - 8)])
    def test_o_leitor_de_verdade_le(self):
        try: import cv2
        except ImportError: self.skipTest("sem o leitor nesta máquina")
        t = "https://ei-jarvis.vercel.app/app/#l=4042051dc364." + "Ab3-_" * 9; m = np.array([[int(x) for x in l] for l in qr.desenha(t)], np.uint8); im = np.kron(np.pad(1 - m, 4, constant_values=1) * 255, np.ones((8, 8), np.uint8)).astype(np.uint8); self.assertEqual(cv2.QRCodeDetector().detectAndDecode(im)[0], t)


class APrevia(unittest.TestCase):
    def test_so_abre_o_que_e_deste_pc(self):
        """O navegador escondido não vira porta pra rede da casa, pra arquivo, nem pra janela do próprio Jarvis."""
        with mock.patch.object(pl, "_faz", lambda q, f: "abriu"), mock.patch.dict(cs._E, {"porta": 51359}):
            for u in ("file:///C:/Windows/win.ini", "http://192.168.0.1/", "http://169.254.169.254/latest", "https://exemplo.com", "http://localhost.exemplo.com:3000", "http://127.0.0.1@exemplo.com/", "http://exemplo.com#127.0.0.1", "javascript:alert(1)", "data:text/html,x", "chrome://settings", "view-source:http://localhost:3000", "\\\\servidor\\pasta", "", "about:blank", "ftp://localhost:21"):
                with self.assertRaises(Exception, msg=u): pl.ve("a", u, 390, 800)
    def test_a_propria_pagina_nao_foge_pra_casa_nem_pro_jarvis(self):
        """A página trocou de endereço sozinha: volta pro projeto, e nenhuma foto do outro lugar sai daqui."""
        o = pl.Olho.__new__(pl.Olho); o.tam = (390, 800); voltou = []; o.abre = lambda *a: voltou.append(a[0]); o.aba = mock.Mock()
        with mock.patch.dict(cs._E, {"porta": 51359}), mock.patch.object(pl.cerebro, "OLLAMA", "http://127.0.0.1:11435"):
            for u in ("http://localhost:51359/", "http://127.0.0.1:11435/api/tags", "http://192.168.0.1/", "https://exemplo.com/"):
                o.url = "http://localhost:3000/"; o.aba.js.return_value = u
                with self.assertRaises(pl.NaoDeu, msg=u): o.aqui()
            o.url = "x"; o.aba.js.return_value = "http://localhost:3000/outra"; o.aqui()
        self.assertEqual(voltou, ["http://localhost:3000/"] * 4)
    def test_o_navegador_escondido_nasce_trancado_e_morre_com_o_jarvis(self):
        """Sem abrir nenhum: confere com o que ele seria chamado, e que ele entra no grupo que cai junto."""
        visto = {}; p = mock.Mock(); p.poll.return_value = 1
        with mock.patch.object(pl.subprocess, "Popen", lambda a, **k: visto.update(a=a) or p), mock.patch.object(pl.olha_code, "edge", lambda: "edge.exe"), mock.patch.object(pl.olha_code, "_mata", lambda p: 0), mock.patch.object(pl.pasta, "_prende", lambda x: visto.update(preso=x)):
            self.assertRaises(pl.NaoDeu, pl.Olho)
        self.assertIs(visto["preso"], p); regra = next(x for x in visto["a"] if x.startswith("--host-resolver-rules=")); self.assertTrue(any(x.startswith("--proxy-pac-url=data:") for x in visto["a"]))
        for x in ("MAP 10.* ", "MAP 192.168.* ", "MAP 172.31.* ", "MAP 100.127.* ", "MAP *.local "): self.assertIn(x, regra)
        self.assertNotIn("172.32.", regra); self.assertNotIn("MAP *.localhost", regra)
    def test_nao_abre_o_proprio_chat(self):
        with mock.patch.object(pl, "_faz", lambda q, f: "abriu"), mock.patch.dict(cs._E, {"porta": 51359}):
            for u in ("http://127.0.0.1:51359/", "http://localhost:51359/api/tudo"):
                with self.assertRaises(Exception, msg=u): pl.ve("a", u, 390, 800)


class OPC(unittest.TestCase):
    def setUp(self): self.p = mock.Mock(pc={"nome": "PC-DA-ANA"}); self.p._segredo.return_value = "x" * 43; meu_pc._NET.update(quando=0.0, desce=None, sobe=None, ida=None, erro="")
    def test_mostra_o_essencial_e_nada_que_identifique(self):
        with mock.patch.object(meu_pc, "mede", lambda s, f=False: meu_pc._NET), mock.patch.dict(chat.GANCHO, {"jogo": lambda: True}): d = meu_pc.mostra(self.p)
        self.assertEqual(d["nome"], "PC-DA-ANA"); self.assertGreater(d["pecas"]["ram"], 1); self.assertTrue(d["pecas"]["processador"]); self.assertGreaterEqual(d["agora"]["cpu"], 0); t = json.dumps(d, ensure_ascii=False); self.assertNotIn("x" * 43, t); self.assertNotIn(os.environ.get("USERNAME", "\0"), t); self.assertNotRegex(t, r"\b(?:\d{1,3}\.){3}\d{1,3}\b"); self.assertNotRegex(t, r"(?i)(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}")
    def test_sem_internet_nao_inventa_velocidade(self):
        with mock.patch.object(ponte, "SITE", "http://127.0.0.1:9"): x = dict(meu_pc.mede("s", True)); self.assertEqual((x["desce"], x["sobe"], x["ida"]), (None, None, None)); self.assertTrue(x["erro"])
    def test_nao_mede_toda_hora(self):
        meu_pc._NET.update(quando=time.time() - 30, desce=5)
        with mock.patch.object(meu_pc.http.client, "HTTPSConnection", side_effect=AssertionError("mediu")): self.assertEqual(meu_pc.mede("s", True)["desce"], 5); meu_pc._NET["quando"] = time.time() - 600; self.assertEqual(meu_pc.mede("s")["desce"], 5)


class AMontagem(unittest.TestCase):
    def test_cada_versao_leva_os_arquivos_na_ordem_da_janela(self):
        import app_site; d = pathlib.Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, d, True)
        with mock.patch.object(app_site, "APP", d): vs = app_site.tudo(); import versao; self.assertEqual(vs[-1]["v"], versao.VERSAO)
        v = vs[-1]; p = d / v["v"]; self.assertEqual(v["js"], re.findall(r'<script src="/([a-z]+)\.js">', (RAIZ / "janela_chat/index.html").read_text("utf-8"))); self.assertEqual({x.name for x in p.iterdir()}, {n + ".js" for n in v["js"]} | {"chat.css"}); self.assertEqual(json.loads((d / "versoes.json").read_text("utf-8")), vs)
    def test_a_janela_nao_tem_nada_que_a_pagina_segura_barra(self):
        for f in (RAIZ / "janela_chat").glob("*.js"): t = f.read_text("utf-8"); self.assertNotRegex(t, r"\beval\(|new Function|insertAdjacentHTML|document\.write|outerHTML", f.name)


class AsFontes(unittest.TestCase):
    def test_todo_numero_citado_tem_a_fonte_do_lado(self):
        t = (RAIZ / "chat.py").read_text("utf-8"); self.assertIn("[:None if citadas else 6]", t)


if __name__ == "__main__": unittest.main()
