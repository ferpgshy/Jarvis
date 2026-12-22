"""Caminho do "Ei Jarvis" (mutar a call, avisos pra ilha e núcleo) sem microfone: pega erro como o da 1.0.39,
em que mutar a call chamava a si mesmo e o Jarvis caía a cada "Ei Jarvis"."""
import os, pathlib, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["JARVIS_DADOS"] = tempfile.mkdtemp(); sys.argv = ["jarvis.py", "--texto"]
import jarvis as J, acoes

class Caminho(unittest.TestCase):
    def test_muta_call(self):
        chamadas = []; velho = acoes.mudo_chamada; acoes.mudo_chamada = chamadas.append
        try: J.muta_call(True); J.muta_call(False)
        finally: acoes.mudo_chamada = velho
        self.assertEqual(chamadas, [True, False])
    def test_avisos_pra_ilha_e_nucleo(self):
        class Tela:
            def __init__(s): s.ev = []
            def __getattr__(s, n): return lambda *a, **k: s.ev.append(n)
        a, b = Tela(), Tela(); t = J._Telas(a, b)
        for ev in ("ouvindo", "nivel", "entendi", "resposta", "mudo", "ocioso"): getattr(t, ev)(0.1)
        self.assertEqual(a.ev, b.ev); self.assertEqual(len(a.ev), 6)
    def test_nucleo_recebe_tudo(self):
        from nucleo import Nucleo
        n = Nucleo(); t = J._Telas(n)
        t.ouvindo(); t.nivel(0.05); self.assertEqual(n.estado, "ouvindo"); t.entendi("x"); self.assertEqual(n.estado, "pensando")
        import numpy as np; n.fala(np.zeros(24000, np.float32), 24000); self.assertEqual(n.estado, "falando"); t.erro("x"); self.assertEqual(n.estado, "erro")



class Interromper(unittest.TestCase):
    """Chamar "Ei Jarvis" no meio: a fala para e o pedido velho não executa mais nada (sem som: tocador falso)."""
    def test_interrompe_fala_e_acao(self):
        import threading, time, types, numpy as np
        tocadas, parou = [], threading.Event()
        sd = types.SimpleNamespace(play=lambda a, sr: (tocadas.append(len(a)), parou.clear()), wait=lambda: parou.wait(0.3), stop=lambda: parou.set())
        sys.modules["sounddevice"] = sd
        velho_voz, velho_texto, velho_exec = J.voz, J.TEXTO, J.acoes.FUNCOES.get("hora")
        J.voz = types.SimpleNamespace(audio=lambda t: (np.zeros(2400, np.float32), 24000)); J.TEXTO = False
        executou = []; J.acoes.FUNCOES["hora"] = lambda: executou.append(1) or "ok"
        def atender_falso(f): J.falar("Frase um. Frase dois. Frase três. Frase quatro."); J.executar("hora", {})
        velho_at = J.atender; J.atender = atender_falso
        try:
            t = threading.Thread(target=J._roda_pedido, args=("x", J.GERACAO[0])); t.start()
            time.sleep(0.45); J.interromper("teste"); t.join(3)
            self.assertFalse(t.is_alive()); self.assertLess(len(tocadas), 4, "a fala tinha que parar no meio"); self.assertEqual(executou, [], "o pedido velho não pode executar a ação")
            self.assertFalse(J.FALANDO.is_set())
        finally:
            J.voz, J.TEXTO, J.atender = velho_voz, velho_texto, velho_at; J.acoes.FUNCOES["hora"] = velho_exec; sys.modules.pop("sounddevice", None)
    def test_pedido_novo_roda_normal(self):
        g = J.GERACAO[0]; J.interromper("teste"); self.assertEqual(J.GERACAO[0], g + 1); self.assertTrue(J._valido())  # a thread principal segue valendo

if __name__ == "__main__": unittest.main()


class TextoDaIlha(unittest.TestCase):
    """O número grande ("20°") já aparece na ilha: o texto não repete ("Liguei o ar e deixei em 20 graus")."""
    def test_sem_repetir(self):
        import jarvis as J
        for t, g, esp in [("Liguei o ar e deixei em 20 graus.", "20°", "Liguei o ar."), ("Volume em 30.", "30%", "Volume"), ("Spotify em 35.", "35%", "Spotify"),
                          ("Agora faz 24 graus, chuva fraca. Hoje máxima de 31 e mínima de 22.", "24°", "Chuva fraca. Hoje máxima de 31 e mínima de 22."), ("Tocando Numb.", None, "Tocando Numb.")]:
            with self.subTest(t=t): self.assertEqual(J.texto_da_ilha(t, g), esp)

class Relogio(unittest.TestCase):
    """Pedido falado -> regra -> executar -> relogio, com a fala capturada (sem som, sem microfone)."""
    def setUp(self):
        import relogio; self.R = relogio
        relogio.AVISOS.clear(); relogio.TOCANDO.clear(); relogio.ULTIMO_TOQUE.update(quando=0.0, aviso=None); relogio.CRONO.update(inicio=None, acumulado=0.0, voltas=[])
        self.ditos = []; self.velho = J.falar; J.falar = self.ditos.append
    def tearDown(self):
        J.falar = self.velho; self.R.AVISOS.clear(); self.R.TOCANDO.clear(); self.R.SINCRONO[0] = False
    def test_cria_pergunta_e_cancela(self):
        J.atender("coloca um timer de 5 minutos pro miojo"); J.atender("quanto falta pro miojo"); J.atender("cancela o timer do miojo")
        self.assertEqual(self.ditos[0], "Timer do miojo: 5 minutos, valendo.")
        self.assertTrue(self.ditos[1].startswith(("Faltam 5 minutos", "Faltam 4 minutos")), self.ditos[1])
        self.assertEqual(self.ditos[2], "Timer do miojo cancelado.")
        self.assertEqual(J._detalhes("Timer cancelado.")["icone"], "relogio")
    def test_toque_e_para(self):
        self.R.SINCRONO[0] = True; self.R._AVISAR[0] = J.aviso_relogio
        J.atender("timer de 1 segundo"); self.R.passo(self.R.agora() + 1.5)
        self.assertEqual(self.ditos[-1], "Acabou o timer de 1 segundo."); self.assertTrue(self.R.TOCANDO)
        J.atender("para"); self.assertFalse(self.R.TOCANDO)
    def test_cronometro_e_cancela_solto(self):
        J.atender("inicia o cronômetro"); J.atender("me lembra de tirar o bolo em 10 minutos"); J.atender("me acorda às 7")
        self.assertEqual(self.ditos[0], "Pronto, o cronômetro está valendo."); self.assertIn("te lembro de tirar o bolo", self.ditos[1]); self.assertIn("alarme pras 7 da manhã", self.ditos[2])
        J.acoes.FUNCOES["cancelar"].__globals__["relogio"].cancelar_curtos()  # o "cancela" solto (sem rodar o shutdown /a do teste)
        self.assertEqual([a["tipo"] for a in self.R.AVISOS], ["alarme"])

class FuncoesNovas(unittest.TestCase):
    """Pedido -> regra -> executar -> resposta, das funções novas (só as que não mexem em nada fora do teste)."""
    def test_caminho(self):
        import notas, sensores, diario
        ditos = []; velho = J.falar; J.falar = ditos.append; v_fps = sensores.fps_apps; sensores.fps_apps = lambda: [(7, "VALORANT-Win64-Shipping.exe", 240.0)]
        notas.ARQ[0] = None; notas._MEM["notas"].clear(); diario.PASTA[0] = None; diario.DIA.clear()
        try:
            for f in ("anota testar o Jarvis amanhã", "o que eu anotei?", "quantos fps", "o que eu fiz hoje"): J.atender(f)
        finally: J.falar = velho; sensores.fps_apps = v_fps
        self.assertEqual(ditos[0], "Anotado. Você tem 1 anotação."); self.assertEqual(ditos[1], "Você tem 1 anotação: Testar o Jarvis amanhã.")
        self.assertEqual(ditos[2], "Valorant a 240 FPS."); self.assertEqual(ditos[3], "Hoje eu ainda não tenho quase nada anotado.")
        self.assertEqual(diario.DIA.get("pedidos"), 4)


class ModoConversa(unittest.TestCase):
    """Bate-papo: depois da resposta da IA ele continua ouvindo sem "Ei Jarvis" até a pessoa encerrar, ficar quieta ou pedir comando."""
    def test_encerra(self):
        for f in ("valeu", "Valeu, Jarvis", "beleza, valeu", "tá, obrigado", "tchau", "chega", "só isso", "deixa pra lá", "boa noite, até amanhã"):
            self.assertTrue(J.encerra_papo(f), f)
        for f in ("para onde eu vou viajar?", "e o que você acha de pizza?", "qual o melhor jogo?", "nada a ver o que você falou, conta outra"):
            self.assertFalse(J.encerra_papo(f), f)
    def _roda(self, falas):
        ouvidas = list(falas); atendidas, faladas = [], []
        velhos = (J.escutar, J.atender, J.falar, J.muta_call, J.esvaziar, J.ilha, J.LOCUTOR[0], J.TEXTO)
        J.escutar = lambda **k: ouvidas.pop(0) if ouvidas else ""; J.atender = lambda f, papo=False: atendidas.append((f, papo))
        J.falar = faladas.append; J.muta_call = lambda v: None; J.esvaziar = lambda: None; J.ilha = None; J.LOCUTOR[0] = None
        try: J._papo()
        finally: J.escutar, J.atender, J.falar, J.muta_call, J.esvaziar, J.ilha, J.LOCUTOR[0], J.TEXTO = velhos
        return atendidas, faladas
    def test_continua_ate_valeu(self):
        atendidas, faladas = self._roda(["e você, torce pra qual time?", "e qual o melhor jogador?", "valeu"])
        self.assertEqual(atendidas, [("e você, torce pra qual time?", True), ("e qual o melhor jogador?", True)])
        self.assertEqual(len(faladas), 1)  # a despedida curta
    def test_nada_encerra_calado(self):
        """"Nada" no meio do papo: ele respondia "Falou! Qualquer coisa, me chama."."""
        for f in ("Nada.", "nada não", "pra nada.", "Você nada.", "deixa pra lá", "chega", "esquece", "não falei com você"):
            with unittest.mock.patch.object(J, "executar") as ex: atendidas, faladas = self._roda([f, "isso não devia ser ouvido"])
            self.assertEqual((atendidas, faladas), ([], []), f); ex.assert_called_once_with("parar", {})
    def test_quieto_encerra(self):
        atendidas, _ = self._roda(["me conta uma curiosidade", ""])
        self.assertEqual(len(atendidas), 1)
    def test_comando_sai_do_papo(self):
        atendidas, _ = self._roda(["abre o discord", "isso não devia ser ouvido"])
        self.assertEqual(atendidas, [("abre o discord", True)])


class MemoriaDoPapo(unittest.TestCase):
    """O bate-papo lembra do que já foi dito até a pessoa encerrar (ou ficar uns minutos sem falar)."""
    def setUp(self): J.cerebro.esquece()
    tearDown = setUp
    def test_lembra_e_manda_junto(self):
        c = J.cerebro; c.lembra("quem é o melhor jogador do Brasil?", "Hoje eu diria o Vini Jr.")
        m = c._mensagens_do_papo()
        self.assertEqual([x["role"] for x in m], ["user", "assistant"]); self.assertIn("Vini", c._papo_em_texto())
    def test_esquece_depois_de_um_tempo(self):
        c = J.cerebro; c.lembra("a", "b"); c.PAPO_T[0] -= c.PAPO_VALIDADE + 1
        self.assertEqual(c._mensagens_do_papo(), [])
    def test_limite(self):
        c = J.cerebro
        for i in range(30): c.lembra(str(i), "r")
        self.assertEqual(len(c.PAPO), c.PAPO_MAX); self.assertEqual(c.PAPO[-1][0], "29")
    def test_pensar_guarda_o_que_falou(self):
        c = J.cerebro; falas = []
        velho = c._pensar; c._pensar = lambda p, n, cfg, ex, falar, v: falar("Canberra.")
        try: c.pensar("capital da Austrália?", 1, {"cerebro": "local"}, None, falas.append)
        finally: c._pensar = velho
        self.assertEqual(falas, ["Canberra."]); self.assertEqual(c.PAPO, [("capital da Austrália?", "Canberra.")])
    def test_valeu_apaga(self):
        J.cerebro.lembra("oi", "fala!")
        velhos = (J.escutar, J.atender, J.falar, J.muta_call, J.esvaziar, J.ilha, J.LOCUTOR[0])
        J.escutar = lambda **k: "valeu"; J.falar = lambda t: None; J.muta_call = lambda v: None; J.esvaziar = lambda: None; J.ilha = None; J.LOCUTOR[0] = None
        try: J._papo()
        finally: J.escutar, J.atender, J.falar, J.muta_call, J.esvaziar, J.ilha, J.LOCUTOR[0] = velhos
        self.assertEqual(J.cerebro.PAPO, [])


class QualMusica(unittest.TestCase):
    def test_windows_sabe_o_nome_nao_reconhece(self):
        import reconhecer
        velhos = (acoes.musica_info, acoes.tocando_agora, reconhecer.reconhecer)
        acoes.musica_info = lambda: {"tocando": True, "titulo": "T", "sem_nome": False}; acoes.tocando_agora = lambda: "T, de A."
        reconhecer.reconhecer = lambda *a, **k: self.fail("não devia ouvir")
        try: self.assertEqual(J._qual_musica(), "T, de A.")
        finally: acoes.musica_info, acoes.tocando_agora, reconhecer.reconhecer = velhos
    def test_sem_nome_reconhece(self):
        import reconhecer
        velhos = (acoes.musica_info, reconhecer.reconhecer, reconhecer.disponivel, J.falar, J.ilha)
        acoes.musica_info = lambda: {"tocando": True, "titulo": "Som no Brave", "sem_nome": True}
        reconhecer.disponivel = lambda: True; reconhecer.reconhecer = lambda ler, seg: ({"titulo": "Música", "artista": "Artista"}, "pc")
        J.falar = lambda t: None; J.ilha = None
        try: self.assertEqual(J._qual_musica(), "Essa é Música, de Artista.")
        finally: acoes.musica_info, reconhecer.reconhecer, reconhecer.disponivel, J.falar, J.ilha = velhos


class AvisoTemperatura(unittest.TestCase):
    def test_ilha_some_depois_do_aviso(self):
        import time
        chamadas = []
        class IlhaFalsa:
            def ocioso(s, d): chamadas.append(d)
        velhos = (J.falar, J.ilha); J.falar = lambda t: None; J.ilha = IlhaFalsa()
        try:
            J.aviso_temperatura("Atenção: o processador chegou a 91 graus."); time.sleep(0.8)
            self.assertEqual(chamadas, [4])
        finally: J.falar, J.ilha = velhos


class ConfigSemReinicio(unittest.TestCase):
    """O launcher grava a lista de jogos (e os modelos baixados) sem o Jarvis reiniciar; o resto da config ainda reinicia."""
    def test_jogos_nao_reinicia(self):
        import json, time, caminhos, tempfile
        from unittest import mock
        arq = pathlib.Path(tempfile.mkdtemp()) / "config.json"  # nunca a config de verdade
        patch = mock.patch.object(caminhos, "CONFIG_USUARIO", arq); patch.start(); self.addCleanup(patch.stop)
        velho = dict(J.CFG); self.addCleanup(lambda: (J.CFG.clear(), J.CFG.update(velho)))
        base = {}
        arq.write_text(json.dumps(base), "utf-8"); J.CFG.clear(); J.CFG.update(caminhos.config())
        J._versao = None; J._visto = 0; J.codigo_mudou()
        import os; t0 = arq.stat().st_mtime
        arq.write_text(json.dumps({**base, "jogos": [{"nome": "Rocket", "pasta": "C:\\\\x", "ativo": True}]}), "utf-8"); os.utime(arq, (t0 + 5, t0 + 5)); J._visto = 0
        self.assertFalse(J.codigo_mudou()); self.assertEqual(J.CFG["jogos"][0]["nome"], "Rocket")
        arq.write_text(json.dumps({**base, "jogos": J.CFG["jogos"], "sensibilidade": 0.123}), "utf-8"); os.utime(arq, (t0 + 10, t0 + 10)); J._visto = 0
        self.assertTrue(J.codigo_mudou())


class ConfigAoVivo(unittest.TestCase):
    """Ilha, volume e outras opções do launcher entram na hora, sem reiniciar (cada reinício mostrava "Jarvis online")."""
    def test_aplica_sem_reiniciar(self):
        import json, os, caminhos, tempfile
        from unittest import mock
        arq = pathlib.Path(tempfile.mkdtemp()) / "config.json"
        patch = mock.patch.object(caminhos, "CONFIG_USUARIO", arq); patch.start(); self.addCleanup(patch.stop)
        velho = dict(J.CFG); self.addCleanup(lambda: (J.CFG.clear(), J.CFG.update(velho)))
        falsa = mock.Mock(); J.ILHA_VIVA[0] = falsa; self.addCleanup(lambda: J.ILHA_VIVA.__setitem__(0, None))
        vol = os.environ.get("JARVIS_VOZ_VOLUME"); self.addCleanup(lambda: os.environ.__setitem__("JARVIS_VOZ_VOLUME", vol) if vol else os.environ.pop("JARVIS_VOZ_VOLUME", None))
        arq.write_text("{}", "utf-8"); J.CFG.clear(); J.CFG.update(caminhos.config()); J._versao = None; J._visto = 0; J.codigo_mudou()
        t0 = arq.stat().st_mtime
        arq.write_text(json.dumps({"ilha_musica": True, "volume_voz": 40, "tema_ilha": "claro", "ilha_em_jogo": True, "confirmar_desligar": False}), "utf-8")
        os.utime(arq, (t0 + 5, t0 + 5)); J._visto = 0
        self.assertFalse(J.codigo_mudou())
        falsa.musica_fixa.assert_called_once(); self.assertEqual(os.environ["JARVIS_VOZ_VOLUME"], "40")
        self.assertEqual(falsa.tema, "claro"); self.assertTrue(falsa.mostrar_em_jogo); self.assertFalse(J.CFG["confirmar_desligar"])
