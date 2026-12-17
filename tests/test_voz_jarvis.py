"""Voz do Jarvis (uma só): a perfeita na placa de vídeo quando dá, a leve (Piper treinado) enquanto ela carrega ou com jogo aberto,
e a padrão sem as duas. Tudo com peças de mentira: nada de placa de vídeo nem de som."""
import io, json, os, pathlib, struct, sys, tempfile, threading, types, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import ouvir, voz_placa

AUDIO = (np.ones(10, np.float32) * 0.5, 22050)

class PlacaFalsa:
    def __init__(s, pronto=True): s.pronto = pronto; s.ligou = s.parou = 0; s.textos = []
    def ligar(s): s.ligou += 1
    def ativa(s): return getattr(s, 'pronto', False)
    def parar(s): s.parou += 1; s.pronto = False
    def falar(s, texto): s.textos.append(texto); return np.zeros(5, np.float32), 24000

class Escolha(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory(); (pathlib.Path(self.pasta.name) / "voz").mkdir()
        self.env = mock.patch.dict(os.environ, {"JARVIS_VOZ_PLACA": "1"}); self.env.start()
        self.livre = True; self.carregadas = []
        piper = types.ModuleType("piper_tts"); piper.PiperVoice = types.SimpleNamespace(load=lambda arq: self.carregadas.append(pathlib.Path(arq).name) or "leve")
        self.patches = [mock.patch.object(ouvir, "M", pathlib.Path(self.pasta.name)), mock.patch.object(ouvir, "VOZ_APP", pathlib.Path(self.pasta.name) / "sem_voz_no_app"), mock.patch.object(ouvir, "_placa_instalada", lambda: True),
                        mock.patch.object(ouvir, "_placa_livre", lambda **k: self.livre), mock.patch.dict(sys.modules, {"piper_tts": piper}),
                        mock.patch.object(ouvir, "_carrega_padrao", lambda: ("kokoro", "padrao")),
                        mock.patch.object(ouvir, "_sintetiza", lambda voz, t: ("piper:" + voz, t)), mock.patch.object(ouvir, "_sintetiza_kokoro", lambda k, t: ("kokoro:" + k, t))]
        for p in self.patches: p.start()
    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.env.stop(); self.pasta.cleanup()
    def com_leve(self): (pathlib.Path(self.pasta.name) / "voz" / ouvir.LEVE).write_bytes(b"x")

    def test_placa_pronta_fala_perfeita(self):
        f = ouvir.Falante(PlacaFalsa(pronto=True)); r, definitiva = f.falar("São 24 graus.")
        self.assertEqual(r[1], 24000); self.assertTrue(definitiva)
        self.assertEqual(f.placa.textos, ["São vinte e quatro graus."])  # números por extenso também na voz da placa
        self.assertIsNone(f.leve); self.assertIsNone(f.padrao)  # não carrega a da CPU à toa
    def test_carregando_usa_a_leve(self):
        self.com_leve(); f = ouvir.Falante(PlacaFalsa(pronto=False)); r, definitiva = f.falar("Oi.")
        self.assertEqual(r, ("piper:leve", "Oi.")); self.assertFalse(definitiva); self.assertEqual(f.placa.ligou, 1)
        self.assertEqual(self.carregadas, [ouvir.LEVE])
    def test_carregando_sem_leve_usa_a_padrao(self):
        f = ouvir.Falante(PlacaFalsa(pronto=False)); r, definitiva = f.falar("Oi.")
        self.assertEqual(r, ("kokoro:padrao", "Oi.")); self.assertFalse(definitiva); self.assertEqual(f.placa.ligou, 1)
    def test_jogo_aberto_fecha_o_servidor(self):
        self.com_leve(); self.livre = False; f = ouvir.Falante(PlacaFalsa(pronto=True)); r, _ = f.falar("Oi.")
        self.assertEqual(r, ("piper:leve", "Oi.")); self.assertEqual((f.placa.parou, f.placa.ligou, f.placa.textos), (1, 0, []))
        self.livre = True; f.falar("Oi."); self.assertEqual(f.placa.ligou, 1)  # placa livre de novo: liga outra vez
    def test_jogo_aberto_sem_leve_usa_a_padrao(self):
        self.livre = False; f = ouvir.Falante(PlacaFalsa(pronto=True)); r, _ = f.falar("Oi.")
        self.assertEqual(r, ("kokoro:padrao", "Oi.")); self.assertEqual(f.placa.parou, 1)
    def test_so_cpu_nunca_liga_o_servidor(self):
        os.environ["JARVIS_VOZ_PLACA"] = "0"; self.com_leve(); f = ouvir.Falante(PlacaFalsa(pronto=True))
        with mock.patch.object(ouvir, "_placa_livre", lambda **k: self.fail("nem pergunta da placa")):
            r, definitiva = f.falar("Oi."); f.preparar()
        self.assertEqual(r, ("piper:leve", "Oi.")); self.assertTrue(definitiva); self.assertEqual(f.placa.ligou, 0)
    def test_sem_placa_instalada_nunca_liga(self):
        f = ouvir.Falante(PlacaFalsa(pronto=True))
        with mock.patch.object(ouvir, "_placa_instalada", lambda: False): r, definitiva = f.falar("Oi.")
        self.assertEqual(r, ("kokoro:padrao", "Oi.")); self.assertTrue(definitiva); self.assertEqual(f.placa.ligou, 0)
    def test_preparar_liga_o_servidor(self):
        f = ouvir.Falante(PlacaFalsa(pronto=False)); f.preparar(); self.assertEqual(f.placa.ligou, 1); self.assertEqual(f.padrao, ("kokoro", "padrao"))
        g = ouvir.Falante(PlacaFalsa(pronto=True)); g.preparar(); self.assertIsNone(g.padrao)  # já pronta: nada de carregar a da CPU
    def test_erro_na_frase_cai_pra_leve(self):
        self.com_leve(); p = PlacaFalsa(pronto=True); p.falar = lambda t: None; f = ouvir.Falante(p)
        self.assertEqual(f.falar("Oi.")[0], ("piper:leve", "Oi."))
    def test_previa_nao_usa_a_placa(self):
        self.com_leve()
        with mock.patch.object(ouvir, "_sintetiza", lambda voz, t: AUDIO), mock.patch.object(ouvir.VozPlaca, "ligar", lambda s: self.fail("prévia não liga a placa")):
            with mock.patch.dict(os.environ, {"JARVIS_VOZ_VOLUME": "50"}): a, taxa = ouvir.fala_audio("Oi.")
        self.assertEqual(taxa, 22050); self.assertAlmostEqual(float(a[0]), 0.25)

class TuboFalso:
    def __init__(s, respostas): s.respostas = list(respostas); s.enviados = []
    def send(s, m): s.enviados.append(m)
    def recv(s): return s.respostas.pop(0)

class Cache(unittest.TestCase):
    def voz(self, *respostas):
        v = ouvir.Voz(); v._liga = lambda: None; v.tubo = TuboFalso(respostas); return v
    def test_so_guarda_a_definitiva(self):
        v = self.voz(("audio", AUDIO, False), ("audio", AUDIO, True))
        v.audio("Pausado."); self.assertEqual(v.cache, {})  # leve enquanto a da placa carrega: não fica no lugar dela
        v.audio("Pausado."); self.assertEqual(len(v.cache), 1); v.audio("Pausado."); self.assertEqual(len(v.tubo.enviados), 2)

class Protocolo(unittest.TestCase):
    def test_quadro_ida_e_volta(self):
        pedido = json.dumps({"texto": "Olá, ação!"}).encode("utf-8"); b = io.BytesIO(ouvir._quadro(pedido) + ouvir._quadro(b""))
        self.assertEqual(ouvir._le_quadro(b.read), pedido); self.assertEqual(ouvir._le_quadro(b.read), b""); self.assertIsNone(ouvir._le_quadro(b.read))
        self.assertIsNone(ouvir._le_quadro(io.BytesIO(struct.pack("<I", 10) + b"abc").read))  # caiu no meio
    def test_lado_do_servidor(self):
        entrada = types.SimpleNamespace(buffer=io.BytesIO(ouvir._quadro(b'{"texto": "Oi."}'))); saida = types.SimpleNamespace(buffer=io.BytesIO())
        with mock.patch.object(voz_placa.sys, "stdin", entrada), mock.patch.object(voz_placa.sys, "stdout", saida):
            self.assertEqual(json.loads(voz_placa._le(struct.unpack("<I", voz_placa._le(4))[0])), {"texto": "Oi."})
            a = np.array([0.1, -0.2], np.float32); voz_placa._manda(a.tobytes())
        self.assertEqual(ouvir._le_quadro(io.BytesIO(saida.buffer.getvalue()).read), a.tobytes())

    def proc(self, resposta=b"", stderr=()):
        return types.SimpleNamespace(stdin=io.BytesIO(), stdout=io.BytesIO(resposta), stderr=iter(stderr), terminate=lambda: None)
    def test_cliente_fala(self):
        a = np.array([0.1, -0.4, 0.2], np.float32); v = ouvir.VozPlaca(); v.proc = p = self.proc(ouvir._quadro(a.tobytes())); v.pronto = True
        r = v.falar("Bom dia.")
        self.assertEqual(r[1], 24000); self.assertAlmostEqual(float(np.abs(r[0]).max()), 0.95, places=5)
        self.assertEqual(ouvir._le_quadro(io.BytesIO(p.stdin.getvalue()).read), json.dumps({"texto": "Bom dia."}).encode())
    def test_cliente_erro_e_queda(self):
        v = ouvir.VozPlaca(); v.proc = p = self.proc(ouvir._quadro(b"")); v.pronto = True
        self.assertIsNone(v.falar("x")); self.assertIs(v.proc, p)  # erro só naquela frase: continua ligado
        v.proc = self.proc(b""); v.pronto = True
        self.assertIsNone(v.falar("x")); self.assertIsNone(v.proc); self.assertFalse(v.pronto); self.assertGreater(v.falhou, 0)  # caiu: fecha
        with mock.patch.object(v, "_abre", lambda: self.fail("abriu de novo")): v.ligar()  # e não tenta de novo na hora
        self.assertIsNone(v.proc)
    def test_espera_pelo_pronto(self):
        v = ouvir.VozPlaca(); v.proc = p = self.proc(stderr=[b"carregando...\n", b"pronto\n"]); v._espera(p)
        self.assertTrue(v.pronto); self.assertIs(v.proc, p)
        v = ouvir.VozPlaca(); v.proc = p = self.proc(stderr=[b"Traceback\n", b"ImportError: torch\n"])
        with mock.patch("builtins.print"): v._espera(p)
        self.assertFalse(v.pronto); self.assertIsNone(v.proc); self.assertGreater(v.falhou, 0)
    def test_ligar_em_segundo_plano(self):
        v = ouvir.VozPlaca(); p = self.proc(stderr=[b"pronto\n"]); feito = threading.Event()
        espera = v._espera
        def _espera(proc): espera(proc); feito.set()
        with mock.patch.object(v, "_abre", lambda: p), mock.patch.object(v, "_espera", _espera):
            v.ligar(); v.ligar()  # a segunda não abre outro
        self.assertTrue(feito.wait(2)); self.assertTrue(v.pronto)
        v.parar(); self.assertIsNone(v.proc); self.assertFalse(v.pronto)

class Config(unittest.TestCase):
    def test_config_padrao_e_ambiente(self):
        cfg = json.loads((pathlib.Path(ouvir.__file__).parent / "config.padrao.json").read_text(encoding="utf-8"))
        self.assertIn("volume_voz", cfg)
        with mock.patch.dict(os.environ, {}):
            ouvir.ambiente_da_voz({**cfg, "processamento": "cpu"}); self.assertEqual(os.environ["JARVIS_VOZ_PLACA"], "0")
            ouvir.ambiente_da_voz({**cfg, "processamento": "misto"}); self.assertEqual(os.environ["JARVIS_VOZ_PLACA"], "1")
            self.assertEqual(os.environ["JARVIS_VOZ_VOLUME"], str(cfg["volume_voz"]))
    def test_arquivos_da_voz_perfeita(self):
        aqui = pathlib.Path(ouvir.__file__).parent
        self.assertTrue((aqui / "voz_placa.py").exists())
        if not (aqui / "jarvis_voz.wav").exists(): self.skipTest("a voz de referência entra junto com a voz na placa (ainda desligada)")

if __name__ == "__main__": unittest.main()



class SemLigaDesliga(unittest.TestCase):
    """Com a voz já carregada, a memória e o uso da placa são dela: só jogo ou outra IA fazem ela sair."""
    def test_ja_ligada_ignora_memoria(self):
        import placa, acoes
        cfg = {"processamento": "misto", "jogos": []}
        with mock.patch.object(ouvir.caminhos, "config", lambda: cfg), mock.patch.object(placa, "estado", lambda: (95, 0.5)), \
             mock.patch.object(acoes, "em_jogo", lambda: False), mock.patch.object(placa, "ia_na_placa", lambda *a, **k: None):
            self.assertFalse(ouvir._placa_livre())  # sem a voz: placa cheia = ocupada
            self.assertTrue(ouvir._placa_livre(ja_ligada=True))  # com a voz: é ela mesma
        with mock.patch.object(ouvir.caminhos, "config", lambda: cfg), mock.patch.object(acoes, "em_jogo", lambda: True), mock.patch.object(placa, "ia_na_placa", lambda *a, **k: None):
            self.assertFalse(ouvir._placa_livre(ja_ligada=True))  # abriu jogo: solta



class NaoFicaMudo(unittest.TestCase):
    """Placa disputada com jogo: se a voz perfeita demorar, a frase sai na leve e a resposta atrasada é descartada."""
    def test_demora_cai_pra_leve(self):
        import io, json, struct, threading, time
        class Lento:
            def __init__(s): s.ev = threading.Event()
            def read(s, n): s.ev.wait(3); return b""
        class Proc:
            def __init__(s): s.stdin = io.BytesIO(); s.stdout = Lento()
            def poll(s): return None
        v = ouvir.VozPlaca(); v.proc = Proc(); v.pronto = True
        t = time.time(); self.assertIsNone(v.falar("Oi.", limite=0.2)); self.assertLess(time.time() - t, 1.0)
        self.assertIsNone(v.falar("Outra.", limite=0.2))  # ainda esperando a atrasada: nem manda outra


class VozLeveDeVerdade(unittest.TestCase):
    """A voz leve do Jarvis (treinada a partir da voz dele) vem com o app e fala na CPU."""
    def test_fala_na_cpu(self):
        aqui = pathlib.Path(ouvir.__file__).parent / "voz_jarvis" / ouvir.LEVE
        self.assertTrue(aqui.exists() and aqui.with_suffix(".onnx.json").exists())
        with mock.patch.dict(os.environ, {"JARVIS_VOZ_PLACA": "0"}):
            f = ouvir.Falante(); r, _ = f.falar("Pronto, abri o Discord.")
        self.assertIsNotNone(f.leve)  # usou a voz leve do Jarvis, não a padrão
        a, taxa = r; self.assertEqual(taxa, 22050); self.assertGreater(len(a) / taxa, 0.8)


class VozPlacaAchaLibs(unittest.TestCase):
    """O Python embutido ignora PYTHONPATH (o ._pth manda): o voz_placa.py tem de pôr a pasta libs na busca sozinho."""
    def test_libs_ao_lado_do_modelo(self):
        import importlib, tempfile, pathlib as P
        vp = importlib.import_module("voz_placa"); raiz = P.Path(tempfile.mkdtemp())
        (raiz / "modelo").mkdir(); (raiz / "libs" / "pacote_so_da_placa").mkdir(parents=True)
        (raiz / "libs" / "pacote_so_da_placa" / "__init__.py").write_text("OK = 1", "utf-8")
        velho = list(sys.path); ambiente = os.environ.pop("PYTHONPATH", None)
        try:
            vp._usa_libs(str(raiz / "modelo")); self.assertEqual(sys.path[0], str(raiz / "libs"))
            self.assertEqual(importlib.import_module("pacote_so_da_placa").OK, 1)
        finally:
            sys.path[:] = velho; sys.modules.pop("pacote_so_da_placa", None)
            if ambiente is not None: os.environ["PYTHONPATH"] = ambiente
