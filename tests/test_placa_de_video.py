"""Opção da placa de vídeo: desligada = zero VRAM (num_gpu 0); ligada = IA na placa com o modelo maior, menos durante jogo."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cerebro, caminhos, acoes, placa

def setUpModule():  # o teste não pode depender do que está aberto no PC (um Ollama ou outra IA de verdade aberta)
    global _velho, _na; _velho, _na = placa.ia_na_placa, placa.NA_PLACA[0]; placa.ia_na_placa = lambda *a, **k: None; placa.NA_PLACA[0] = lambda: False
def tearDownModule(): placa.ia_na_placa = _velho; placa.NA_PLACA[0] = _na

class Placa(unittest.TestCase):
    def setUp(self): self.velhos = (cerebro._SRV_GPU[0], acoes.em_jogo, caminhos.ia_local_instalada, placa.estado); caminhos.ia_local_instalada = lambda m: True; placa.estado = lambda: (10, 8.0)
    def tearDown(self): cerebro._SRV_GPU[0], acoes.em_jogo, caminhos.ia_local_instalada, placa.estado = self.velhos
    def test_modelo_de_terceiros_tem_dono(self):
        """"dono/nome:versao" fica na pasta do dono, e não na "library" do Ollama: sem isso, a IA sem trava parecia não instalada."""
        import pathlib, shutil, tempfile; caminhos.ia_local_instalada = self.velhos[2]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(caminhos.pathlib.Path, "home", lambda: pathlib.Path(d)), mock.patch.object(shutil, "which", lambda n: __file__):
            for m, onde in (("qwen3.5:4b", "library/qwen3.5/4b"), ("huihui_ai/qwen3.5-abliterated:9b", "huihui_ai/qwen3.5-abliterated/9b"), ("hf.co/mradermacher/Qwen3.5-4B-heretic-GGUF:Q4_K_M", "../hf.co/mradermacher/Qwen3.5-4B-heretic-GGUF/Q4_K_M")):
                self.assertFalse(caminhos.ia_local_instalada(m)); a = pathlib.Path(d) / ".ollama/models/manifests/registry.ollama.ai" / onde; a.parent.mkdir(parents=True); a.write_text("{}"); self.assertTrue(caminhos.ia_local_instalada(m), m)
    def test_pico_de_um_instante_nao_tira_da_placa(self):
        """Abrir uma janela dá um pico de uso de uma fração de segundo: o pedido inteiro ia pro processador, 5 a 10 vezes mais lento."""
        for seq, quer, por in (([(95, 8.0), (20, 8.0)], True, ""), ([(10, 1.0), (90, 1.5), (30, 6.0)], True, ""), ([(97, 8.0)], False, "97% de uso"), ([(10, 0.8)], False, "0.8 GB livres")):
            placa._CHEIA[0] = 0.0; l = list(seq); self.assertEqual(placa.livre(em_jogo=False, ler=lambda: l.pop(0) if len(l) > 1 else l[0]), quer, seq); self.assertIn(por, placa.PORQUE[0]); self.assertEqual(bool(placa.PORQUE[0]), not quer)
        import time; t = time.time(); placa.livre(em_jogo=False, ler=lambda: (97, 8.0)); t1 = time.time(); self.assertFalse(placa.livre(em_jogo=False, ler=lambda: (97, 8.0))); self.assertLess(time.time() - t1, 0.1)  # acabou de confirmar: não espera de novo
        placa._CHEIA[0] = 0.0; self.assertFalse(placa.livre(em_jogo=True, ler=lambda: (5, 9.0))); self.assertEqual(placa.PORQUE[0], "jogo em tela cheia")
    def test_relatorio_diz_por_que_foi_pro_processador(self):
        with mock.patch.dict(cerebro.MEDIDA, {"onde": "cpu", "carregar": 4.0}, clear=True), mock.patch.object(placa, "PORQUE", ["jogo aberto"]): self.assertEqual(cerebro.medidas(), {"Carregar a IA": "4.0 s", "Por que no processador": "jogo aberto"})
        with mock.patch.dict(cerebro.MEDIDA, {"onde": "gpu", "carregar": 4.0}, clear=True), mock.patch.object(placa, "PORQUE", ["jogo aberto"]): self.assertEqual(cerebro.medidas(), {"Carregar a IA": "4.0 s"})
    def cfg(self, gpu, modo=None): return {"processamento": modo or ("misto" if gpu else "cpu"), "modelo_local": "qwen3.5:4b", "modelo_local_gpu": "qwen3.5:9b"}
    def test_desligada_zero_vram(self):
        cerebro._SRV_GPU[0] = True; acoes.em_jogo = lambda: False
        self.assertEqual(cerebro.opcoes(self.cfg(False), temperature=0)["num_gpu"], 0); self.assertEqual(cerebro.modelo(self.cfg(False)), "qwen3.5:4b")
    def test_ligada_vai_pra_placa(self):
        cerebro._SRV_GPU[0] = True; acoes.em_jogo = lambda: False
        o = cerebro.opcoes(self.cfg(True), temperature=0); self.assertNotIn("num_gpu", o); self.assertEqual(o["temperature"], 0)
        self.assertEqual(cerebro.modelo(self.cfg(True)), "qwen3.5:4b")  # um modelo só
    def test_em_jogo_volta_pra_cpu(self):
        cerebro._SRV_GPU[0] = True; acoes.em_jogo = lambda: True
        self.assertEqual(cerebro.opcoes(self.cfg(True))["num_gpu"], 0); self.assertEqual(cerebro.modelo(self.cfg(True)), "qwen3.5:4b")
    def test_servidor_sem_placa(self):
        cerebro._SRV_GPU[0] = None; acoes.em_jogo = lambda: False
        self.assertEqual(cerebro.opcoes(self.cfg(True))["num_gpu"], 0)
    def test_padrao_desligada(self):
        import json, pathlib
        c = json.loads((pathlib.Path(cerebro.__file__).parent / "config.padrao.json").read_text("utf-8")); self.assertEqual(c["processamento"], "misto"); self.assertEqual(c["modelo_local"], "qwen3.5:4b")

class Modos(unittest.TestCase):
    def test_config_antiga(self):
        self.assertEqual(placa.modo({"placa_de_video": True}), "misto"); self.assertEqual(placa.modo({}), "cpu")
    def test_gpu_sempre_na_placa(self):
        self.assertTrue(placa.usar({"processamento": "gpu"}, em_jogo=True, ler=lambda: (99, 0.5)))
    def test_misto(self):
        u = lambda e, j=False: placa.usar({"processamento": "misto"}, em_jogo=j, ler=lambda: e)
        self.assertTrue(u((20, 6.0))); self.assertFalse(u((85, 6.0))); self.assertFalse(u((20, 1.0))); self.assertFalse(u((20, 6.0), True))
        self.assertFalse(u(None))  # sem NVIDIA: o Misto fica na CPU
    def test_nao_foge_do_proprio_uso(self):
        """Logo depois de a IA responder, a placa ainda mostra o uso dela mesma. O passo seguinte do Code ia pro processador por isso."""
        cfg = {"processamento": "misto"}; ls = [(86, 6.0), (80, 6.0), (9, 6.0)]; ler = lambda: ls.pop(0) if len(ls) > 1 else ls[0]
        with placa.meu({"options": {}}): self.assertTrue(placa.usar(cfg, em_jogo=False, ler=lambda: (97, 6.0)))  # a voz perguntando com a IA no meio da resposta
        self.assertTrue(placa.usar(cfg, em_jogo=False, ler=ler))
        placa._MEU[1] = placa.time.time() - 0.7; self.assertFalse(placa.usar(cfg, em_jogo=False, ler=lambda: (90, 6.0)))  # continuou alto: é de outro programa
        placa._MEU[1] = 0.0; self.assertFalse(placa.usar(cfg, em_jogo=False, ler=lambda: (86, 6.0)))
        with placa.meu({"options": {"num_gpu": 0}}): self.assertFalse(placa.usar(cfg, em_jogo=False, ler=lambda: (86, 6.0)))  # a IA está no processador: quem usa a placa é outro
        self.assertEqual(placa._MEU[0], 0)
    def test_memoria_que_e_dela_mesma(self):
        with mock.patch.object(placa, "NA_PLACA", [lambda: True]): self.assertTrue(placa.usar({"processamento": "misto"}, em_jogo=False, ler=lambda: (5, 1.2)))
        self.assertFalse(placa.usar({"processamento": "misto"}, em_jogo=False, ler=lambda: (5, 1.2)))
    def test_jogo_da_lista_aberto(self):
        cfg = {"processamento": "misto", "jogos": [{"nome": "VALORANT", "pasta": "C:\\Riot Games\\VALORANT\\live", "ativo": True}, {"nome": "Forza", "pasta": "D:\\Steam\\Forza", "ativo": False}]}
        val = {"c:\\riot games\\valorant\\live\\shootergame\\binaries\\win64\\valorant-win64-shipping.exe"}
        self.assertEqual(placa.jogo_aberto(cfg, val), "VALORANT")
        self.assertFalse(placa.usar(cfg, em_jogo=False, ler=lambda: (5, 9.0), abertos=val))
        self.assertIsNone(placa.jogo_aberto(cfg, {"d:\\steam\\forza\\forza.exe"}))  # desligado na lista
        self.assertIsNone(placa.jogo_aberto(cfg, {"c:\\riot games\\valorant\\livex\\a.exe"}))  # pasta parecida não conta
        self.assertTrue(placa.usar(cfg, em_jogo=False, ler=lambda: (5, 9.0), abertos={"c:\\windows\\explorer.exe"}))
    def test_jogo_com_anti_cheat_pelo_nome(self):
        import tempfile, os
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "Binaries", "Win64")); open(os.path.join(d, "Binaries", "Win64", "RocketLeague.exe"), "w").close()
        open(os.path.join(d, "unins000.exe"), "w").close()
        cfg = {"jogos": [{"nome": "Rocket League", "pasta": d, "ativo": True}]}
        self.assertEqual(placa.jogo_aberto(cfg, abertos=set(), nomes={"rocketleague.exe"}), "Rocket League")  # caminho escondido pelo anti-cheat
        self.assertIsNone(placa.jogo_aberto(cfg, abertos=set(), nomes={"unins000.exe", "discord.exe"}))
    def test_opcao_outra_ia(self):
        with mock.patch.object(placa, "ia_na_placa", lambda *a, **k: "claude.exe"):
            self.assertIsNone(placa.outra_ia({"outra_ia": "placa"}))  # padrão: segue na placa
            self.assertEqual(placa.outra_ia({"outra_ia": "cpu"}), "claude.exe")
            cfg = {"processamento": "misto", "outra_ia": "cpu", "jogos": []}
            self.assertFalse(placa.livre(em_jogo=False, ler=lambda: (5, 9.0), cfg=cfg))
            self.assertTrue(placa.livre(em_jogo=False, ler=lambda: (5, 9.0), cfg={**cfg, "outra_ia": "placa"}))
    def test_outra_ia_na_placa(self):
        self.assertEqual(_velho([(1, "explorer.exe"), (2, "lm studio.exe")], meu=999), "lm studio.exe")
        self.assertEqual(_velho([(3, "comfyui.exe")], meu=999), "comfyui.exe")
        self.assertIsNone(_velho([(1, "discord.exe"), (2, "valorant.exe"), (3, "spotify.exe")], meu=999))
        self.assertEqual(_velho([(4, "claude.exe")], meu=999), "claude.exe")  # Claude, ChatGPT, Gemini contam (a opção decide o que fazer)
    def test_cpu_nunca(self):
        self.assertFalse(placa.usar({"processamento": "cpu"}, em_jogo=False, ler=lambda: (0, 12.0)))

if __name__ == "__main__": unittest.main()


class SaiDaPlacaComJogo(unittest.TestCase):
    """Misto: jogo abriu -> a IA e a voz que já estavam carregadas saem da placa na hora (antes ficavam até 10 min)."""
    def test_solta_a_ia(self):
        ps = mock.Mock(); ps.json.return_value = {"models": [{"name": "qwen3.5:4b", "size_vram": 3_000_000_000}, {"name": "cpu:1b", "size_vram": 0}]}
        with mock.patch("requests.get", return_value=ps), mock.patch("requests.post") as post:
            self.assertEqual(cerebro.soltar_placa(), ["qwen3.5:4b"])
        post.assert_called_once(); self.assertEqual(post.call_args.kwargs["json"], {"model": "qwen3.5:4b", "keep_alive": 0})

    def test_vigia(self):
        import jarvis as J
        chamadas = []
        def para(*a):
            chamadas.append(1)
            if len(chamadas) > 1: J.SAIR.set()
        with mock.patch.dict(J.CFG, {"processamento": "misto"}), mock.patch.object(J.acoes, "em_jogo", return_value=False), \
             mock.patch.object(placa, "jogo_aberto", return_value="VALORANT"), \
             mock.patch.object(J.cerebro, "soltar_placa", return_value=["qwen3.5:4b"]) as solta, mock.patch.object(J.time, "sleep", para):
            try: J.vigia_placa()
            finally: J.SAIR.clear()
        solta.assert_called()

    def test_vigia_sem_jogo_so_olha_a_ram(self):
        import jarvis as J
        def roda(modo, fica):
            n = []
            def para(*a):
                n.append(1)
                if len(n) > 1: J.SAIR.set()
            with mock.patch.dict(J.CFG, {"processamento": modo}), mock.patch.object(J.acoes, "em_jogo", return_value=False), mock.patch.object(placa, "jogo_aberto", return_value=None), \
                 mock.patch.object(placa, "outra_ia", return_value=None), mock.patch.object(J.cerebro, "fica_de_proposito", return_value=fica), \
                 mock.patch.object(J.cerebro, "soltar_placa", return_value=[]) as solta, mock.patch.object(J.time, "sleep", para):
                try: J.vigia_placa()
                finally: J.SAIR.clear()
            return [c.kwargs for c in solta.call_args_list]
        for modo in ("cpu", "misto"):
            self.assertEqual(roda(modo, True), [], modo); self.assertIn({"so_ram": True}, roda(modo, False), modo)  # sobra RAM: deixa; faltou: tira só a da RAM
        self.assertEqual(roda("gpu", False), [])

    def test_ilha_avisa_a_espera(self):
        import jarvis as J
        for carregada, pc, quer in ((False, 10, ("Carregando a IA", "a primeira pergunta demora mais")), (False, 97, ("Carregando a IA", "PC no limite: pode demorar bastante")), (True, 97, ("Pensando", "PC no limite: pode demorar")), (True, 10, None)):
            tela = mock.Mock()
            with mock.patch.object(J, "ilha", tela, create=True), mock.patch.object(J.VIGIA, "pc", pc): J._avisa_ia(carregada)
            self.assertEqual(tela.pensando.call_args and tela.pensando.call_args.args, quer)

    def test_voz_se_fecha_sozinha(self):
        """O processo da voz fecha a voz da placa sozinho com jogo aberto, sem ordem pelo canal das falas (era o que travava o Jarvis)."""
        import ouvir, threading
        f = mock.Mock(); f.placa.ativa.return_value = True; parado = threading.Event()
        f.placa.parar.side_effect = lambda: parado.set()
        with mock.patch.object(ouvir, "_placa_livre", return_value=False):
            t = threading.Thread(target=ouvir._vigia_placa, args=(f, 0.01, parado), daemon=True); t.start(); t.join(2)
        self.assertFalse(t.is_alive()); f.placa.parar.assert_called_once()

    def test_parar_nao_prende(self):
        """Fechar a voz da placa com uma fala no meio não pode travar quem pediu."""
        import ouvir, time
        vp = ouvir.VozPlaca(); p = mock.Mock(); trava = __import__("threading").Event()
        p.stdout.close.side_effect = lambda: trava.wait(5)  # fechar o canal "demora" (alguém lendo)
        vp.proc = p; t0 = time.time(); vp.parar(); self.assertLess(time.time() - t0, 0.5); trava.set()
