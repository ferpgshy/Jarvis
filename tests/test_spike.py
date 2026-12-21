"""Modo spike: detector (recorte real de um print do Valorant), tempo, fases e falas. Sem jogo e sem som."""
import pathlib, sys, unittest
import numpy as np
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
import spike
from comandos import interpretar

REC = np.load(pathlib.Path(__file__).with_name("spike_recortes.npz"))

class Detector(unittest.TestCase):
    def test_icone_da_spike(s):
        s.assertTrue(spike.tem_spike(REC["plantada"])); s.assertGreater(spike.vermelho(REC["plantada"]), 0.15)
    def test_sem_spike(s):
        s.assertFalse(spike.tem_spike(REC["parede"])); s.assertFalse(spike.tem_spike(np.zeros((82, 100, 3), np.uint8))); s.assertFalse(spike.tem_spike(None))
        relogio = np.full((82, 100, 3), 30, np.uint8); relogio[30:52, 20:80:6] = (200, 30, 30)  # números finos em vermelho (relógio acabando): pouco vermelho
        s.assertFalse(spike.tem_spike(relogio))
    def test_seguindo_aceita_icone_sem_o_anel(s):
        p = REC["plantada"].copy(); claro = p.min(axis=2) >= 160; p[claro] = (90, 90, 90)  # o anel branco apagou (o ícone pulsando)
        s.assertTrue(spike.tem_spike(p)); s.assertTrue(spike.tem_spike(p, seguindo=True))  # o meio é transparente: com fundo escuro, não tem anel branco
        yy, xx = np.mgrid[:82, :100]; faixa = np.full((82, 100, 3), 60, np.uint8); faixa[yy < 30] = (130, 10, 10)
        s.assertFalse(spike.tem_spike(faixa, seguindo=True))  # vermelho sem formato continua não contando
    def test_vermelho_sem_formato_de_spike_nao_conta(s):
        yy, xx = np.mgrid[:82, :100]; base = np.full((82, 100, 3), 60, np.uint8)
        for m in ((yy - 40) ** 2 + (xx - 50) ** 2 < 30 ** 2, (yy > 10) & (yy < 75) & (abs(xx - 50) < (75 - yy) * 0.55), yy < 30, np.ones((82, 100), bool)):
            img = base.copy(); img[m] = (130, 10, 10); s.assertFalse(spike.tem_spike(img))  # círculo, triângulo cheio, faixa, tela toda
    def test_spike_deslocada_ou_outra_resolucao(s):
        p = REC["plantada"]
        for dy, dx in ((5, -7), (-7, 7), (8, 8)): s.assertTrue(spike.tem_spike(np.roll(np.roll(p, dy, 0), dx, 1)))
        grande = p[(np.arange(105) * 82 // 105)[:, None], (np.arange(128) * 100 // 128)[None, :]]  # o mesmo recorte em 2560x1440
        s.assertTrue(spike.tem_spike(np.ascontiguousarray(grande)))
    def test_guarda_recorte(s):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            spike.PASTA[0] = pathlib.Path(d)
            try:
                for i in range(12): spike._guarda(REC["plantada"]); (pathlib.Path(d) / f"plantada_0000_{i:02}.png").touch()
                s.assertLessEqual(len(list(pathlib.Path(d).glob("plantada_*.png"))), 11)
            finally: spike.PASTA[0] = None
    def test_captura_de_verdade(s):
        img = spike.captura(); s.assertIsNotNone(img); s.assertEqual(img.ndim, 3); s.assertEqual(img.shape[2], 3)

class Tempo(unittest.TestCase):
    def setUp(s):
        spike._zera(); spike._E["espera_sumir"] = False; spike.LIGADO[0] = True; s.falas = []; spike.FALAR[0] = None
        spike.CFG.update(spike_defuse=7.0, spike_folga=1.0); spike.EXPLODE = 45.0; spike.SALVAR_TEMPO[0] = None; spike.MEDIDAS.clear()
    def roda(s, ate, visto=True, de=0.0, passo=0.1):
        t = de; ditas = []
        while t <= ate + 1e-9:
            f = spike.passo(round(t, 3), visto(t) if callable(visto) else visto)
            if f: ditas.append((round(t, 1), f))
            t += passo
        return ditas
    def test_fases(s):
        f = spike.fase
        s.assertEqual([f(x) for x in (45, 9.6, 9.4, 8.1, 7.9, 4.6, 4.4, 0)], ["ok", "ok", "agora", "agora", "meio", "meio", "nao", "boom"])
    def test_falas_na_hora_certa(s):
        ditas = s.roda(46.6)
        s.assertEqual([f for _, f in ditas], ["Defusa agora!", "Só se fez meia!", "Foge!"])
        t = dict((f, t) for t, f in ditas)
        s.assertAlmostEqual(t["Defusa agora!"], 45 - 9.5, delta=0.15); s.assertAlmostEqual(t["Só se fez meia!"], 45 - 8, delta=0.15); s.assertAlmostEqual(t["Foge!"], 45 - 4.5, delta=0.15)
    def test_confirma_em_dois_quadros(s):
        spike.passo(0.0, True); s.assertIsNone(spike.estado(0.0))
        spike.passo(0.1, True); e = spike.estado(0.1); s.assertEqual(e["fase"], "ok"); s.assertEqual(e["texto"], "44,8")
    def test_um_quadro_vermelho_solto_nao_conta(s):
        spike.passo(0.0, True); spike.passo(0.1, False); spike.passo(0.2, False); s.assertIsNone(spike.estado(0.2))
    def test_desarmou_some(s):
        s.roda(20); s.roda(21, visto=False, de=20.1)
        s.assertIsNotNone(spike.estado(21))  # sumiu 1 s (algo passou na frente): continua contando, sem recomeçar
        s.roda(22, visto=True, de=21.1); s.assertAlmostEqual(spike.estado(22)["resta"], 23.0, delta=0.11)
        s.roda(25.0, visto=False, de=22.1); s.assertIsNone(spike.estado(25.0))  # sumiu 2,9 s: desarmaram (ou piscou muito)
    def test_voltou_a_ver_continua_sem_recomecar(s):
        s.roda(10); s.roda(13.0, visto=False, de=10.1); s.assertIsNone(spike.estado(13.0))  # perdeu por 3 s: some
        s.roda(14.0, visto=True, de=13.1); e = spike.estado(14.0)
        s.assertAlmostEqual(e["resta"], 45 - 14.05, delta=0.11)  # continua de onde estava, não do 45
    def test_relogio_voltou_some_na_hora(s):
        s.roda(20)
        for k in range(1, 7): spike.passo(20 + k / 10, False, acabou=True)
        s.assertIsNotNone(spike.estado(20.6))  # 0,6 s de relógio: ainda não
        spike.passo(20.8, False, acabou=True); s.assertIsNone(spike.estado(20.8))  # 0,7 s: acabou o round, some sem esperar os 2,5 s
    def test_aprende_o_tempo_com_a_explosao(s):
        salvo = []; spike.SALVAR_TEMPO[0] = salvo.append
        spike.passo(0.0, True); spike.passo(0.1, True)  # detectou o plant (início = -0,05)
        t = 0.2
        while t < 45.4: spike.passo(round(t, 2), True); t += 0.1  # ícone até 45,3 s depois do plant detectado
        while t < 46.3: spike.passo(round(t, 2), False, acabou=True); t += 0.1  # explodiu: o relógio volta
        s.assertAlmostEqual(spike.EXPLODE, 45.4, delta=0.02)  # mediu ~45,4 s (já com o atraso da detecção) e já usa
        import time as _t; _t.sleep(0.05); s.assertEqual(len(salvo), 1); s.assertEqual(salvo[0], [45.4])
        spike.iniciar({"spike_medidas": [45.4, 45.0]}, None, False); s.assertEqual(spike.EXPLODE, 45.2)  # volta com a média salva
    def test_desarme_nao_ensina(s):
        s.roda(30); s.roda(34, visto=False, de=30.1); s.assertEqual(spike.EXPLODE, 45.0)
        s.roda(44.0, de=34.1)  # desarmou com 1 s faltando: o relógio volta, mas não é explosão
        t = 44.1
        while t < 45.0: spike.passo(round(t, 2), False, acabou=True); t += 0.1
        s.assertEqual(spike.EXPLODE, 45.0)
    def test_piscada_do_icone_nao_encerra(s):
        """Medido no jogo: no meio da spike o ícone some por 1 quadro (0,2 s) e às vezes aparece só o cenário claro."""
        t = 0.0; seq = []
        while t < 40:
            pisca = round(t * 10) % 50 in (17, 18)  # 0,2 s sem ícone a cada 5 s, parecendo relógio
            spike.passo(round(t, 2), not pisca, acabou=pisca); t += 0.1
        e = spike.estado(40.0); s.assertIsNotNone(e); s.assertAlmostEqual(e["resta"], 5.0, delta=0.11)
    def test_fim_errado_retoma(s):
        s.roda(20)
        for k in range(1, 9): spike.passo(20 + k / 10, False, acabou=True)
        s.assertIsNone(spike.estado(20.8))
        s.roda(21.5, visto=True, de=21.0); s.assertAlmostEqual(spike.estado(21.5)["resta"], 45 - 21.55, delta=0.11)  # a spike voltou: continua
    def test_detecta_o_relogio(s):
        ao_vivo = np.full((82, 100, 3), 120, np.uint8); ao_vivo[30:55, 30:36] = 245; ao_vivo[30:55, 45:51] = 245; ao_vivo[30:55, 60:66] = 245  # "0:04" em branco
        s.assertTrue(spike.relogio_voltou(ao_vivo)); s.assertFalse(spike.relogio_voltou(REC["plantada"])); s.assertFalse(spike.relogio_voltou(np.zeros((82, 100, 3), np.uint8)))
    def test_muito_depois_e_spike_nova(s):
        s.roda(10); s.roda(13.0, visto=False, de=10.1); s.roda(20.0, visto=False, de=13.1)
        s.roda(20.1, visto=True, de=20.0); s.assertGreaterEqual(spike.estado(20.1)["resta"], 44.8)  # 7 s depois: começa do 45
    def test_retomar_nao_repete_fala(s):
        ditas = s.roda(37.0); s.roda(39.8, visto=False, de=37.1); ditas += s.roda(41.6, visto=True, de=39.9)
        s.assertEqual([f for _, f in ditas], ["Defusa agora!", "Só se fez meia!", "Foge!"])
    def test_explodiu_e_espera_o_icone_sumir(s):
        s.roda(46.6); s.assertIsNone(spike.estado(46.6)); s.assertTrue(spike._E["espera_sumir"])
        spike.passo(46.7, True); spike.passo(46.8, True); s.assertIsNone(spike.estado(46.8))  # ícone ainda na tela: não recomeça
        spike.passo(47.0, False); spike.passo(47.1, True); spike.passo(47.2, True); s.assertIsNone(spike.estado(47.2))  # piscou 0,1 s: ainda é a mesma (não recomeça)
        for k in range(8): spike.passo(48.0 + k / 10, False)  # sumiu de vez (0,8 s)
        spike.passo(60.0, True); spike.passo(60.1, True); s.assertEqual(spike.estado(60.1)["fase"], "ok")  # próxima rodada
    def test_desligado_nao_mostra(s):
        s.roda(1); spike.LIGADO[0] = False; s.assertIsNone(spike.estado(1))
    def test_rotulos(s):
        spike.passo(0.0, True); spike.passo(0.1, True)
        s.assertEqual([spike.estado(t)["rotulo"] for t in (10, 36, 38, 41, 45.2)], ["inteiro até 26,9 s", "DEFUSA AGORA", "só com meia · 2,4 s", "FOGE", "explodiu"])
        e = spike.estado(38); s.assertEqual((e["inteiro"], e["meia"]), (8.0, 4.5)); s.assertAlmostEqual(e["resta"], 6.9, delta=0.051)

RESOLUCOES = [(1280, 720), (1366, 768), (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160),  # 16:9
               (1680, 1050), (1920, 1200), (2560, 1600),  # 16:10
               (1024, 768), (1280, 960), (1440, 1080), (1280, 1024),  # 4:3 e 5:4 (esticado ou não)
               (2560, 1080), (3440, 1440), (3840, 1600), (5120, 1440)]  # 21:9 e 32:9

def tela_com_spike(W, H, barra, desloca=(0, 0)):
    """Uma tela W x H com o ícone onde o Valorant põe (mesma altura relativa, no centro), com faixa preta opcional."""
    img = np.full((H, W, 3), 60, np.uint8)
    if barra: img[:barra] = 0; img[H - barra:] = 0
    x0, y0, x1, y1 = spike.recorte(W, H, barra); h, w = y1 - y0, x1 - x0; p = REC["plantada"]
    icone = p[(np.arange(h) * p.shape[0] // h)[:, None], (np.arange(w) * p.shape[1] // w)[None, :]]
    img[y0 + desloca[0]:y1 + desloca[0], x0 + desloca[1]:x1 + desloca[1]] = icone
    return img

class Resolucoes(unittest.TestCase):
    def test_acha_em_todas(s):
        for W, H in RESOLUCOES:
            for faixa in (False, True):
                b = spike.barra_esperada(W, H) if faixa else 0
                if faixa and not b: continue
                for d in ((0, 0), (2, -3)):  # e com o HUD uns pixels fora do lugar
                    img = tela_com_spike(W, H, b, d); x0, y0, x1, y1 = spike.recorte(W, H, b)
                    s.assertTrue(spike.tem_spike(img[y0:y1, x0:x1]), (W, H, b, d))
            vazio = np.full((H, W, 3), 60, np.uint8); x0, y0, x1, y1 = spike.recorte(W, H)
            s.assertFalse(spike.tem_spike(vazio[y0:y1, x0:x1]), (W, H))
    def test_recorte_mantem_a_proporcao_e_o_centro(s):
        for W, H in RESOLUCOES:
            x0, y0, x1, y1 = spike.recorte(W, H)
            s.assertAlmostEqual((x1 - x0) / (y1 - y0), 100 / 82, delta=0.05, msg=(W, H)); s.assertLessEqual(abs((x0 + x1) / 2 - W / 2), 1, (W, H))
        s.assertEqual(spike.recorte(2000, 1125), (950, 14, 1050, 96))  # o print de referência: o recorte de sempre
    def test_faixa_preta(s):
        s.assertEqual([spike.barra_esperada(W, H) for W, H in ((2560, 1440), (3440, 1440), (1920, 1200), (1280, 960), (1280, 1024))], [0, 0, 60, 120, 152])

class JanelaDoJogo(unittest.TestCase):
    def test_captura_janela_devolve_o_recorte(s):
        img = spike.captura_janela()  # a janela da frente (aqui não é o jogo): só confere o formato
        if img is not None: s.assertEqual(img.ndim, 3); s.assertEqual(img.shape[2], 3); s.assertGreater(img.shape[0], 10)

class Comando(unittest.TestCase):
    def test_regra(s):
        for f in ("Jarvis, modo spike", "modo Valorant", "liga o modo spike", "ativa o timer da spike", "Moto Spike.", "modo valorante", "Ativar modo valorante."): s.assertEqual(interpretar(f), [("spike", {"ligar": True})], f)
        for f in ("desliga o modo spike", "tira o modo Valorant", "sai do modo spike", "desabilitar mode spike.", "parar o modo spike", "para o modo spike", "chega de modo spike",
                  "modo spike off", "tira o mode spike", "desligar modo valorante", "acaba com o modo spike", "parar moda valorante.", "desativar mod spike."): s.assertEqual(interpretar(f), [("spike", {"ligar": False})], f)
        s.assertEqual(interpretar("abre o Valorant")[0][0], "abrir")
    def test_liga_desliga(s):
        salvo = []; spike.SALVAR[0] = salvo.append; spike.FALAR[0] = None
        try:
            s.assertEqual(spike.comando(True), "Modo spike ligado. Quando plantarem, o tempo aparece na ilha."); s.assertTrue(spike.LIGADO[0])
            s.assertEqual(spike.comando(False), "Modo spike desligado."); s.assertFalse(spike.LIGADO[0]); s.assertEqual(salvo, [True, False])
        finally: spike.SALVAR[0] = None

if __name__ == "__main__": unittest.main()

class FalasProntas(unittest.TestCase):
    """Issue 16: a resposta de ligar o modo, no meio do jogo, esperou a voz carregar (5,7 s com o processador a 95%)."""
    def setUp(s): s.velho = (spike.FALAR[0], spike.LIGADO[0], list(spike.MEDIDAS), spike._LACO[0]); spike._LACO[0] = object()
    def tearDown(s): spike.FALAR[0], spike.LIGADO[0], spike.MEDIDAS[:], spike._LACO[0] = s.velho[0], s.velho[1], s.velho[2], s.velho[3]
    def prepara(s, ligado, medidas=()):
        ditas = []; import threading
        antes = set(threading.enumerate()); spike.iniciar({"spike_medidas": list(medidas)}, lambda f, cache: ditas.append((f, cache)), ligado)
        for t in set(threading.enumerate()) - antes: t.join(5)
        return ditas
    def test_quem_usa_ja_tem_as_falas_prontas(s):
        for d in (s.prepara(True), s.prepara(False, [45.0])):
            s.assertTrue(all(c for _, c in d)); f = [x for x, _ in d]
            for x in ("Modo spike ligado.", "Quando plantarem, o tempo aparece na ilha.", "Modo spike desligado.", *spike.FALAS.values()): s.assertIn(x, f)
    def test_quem_nunca_usou_nao_gasta_nada(s): s.assertEqual(s.prepara(False), [])
    def test_frase_fixa_fica_guardada_mesmo_longa(s):
        import ouvir, threading; v = ouvir.Voz.__new__(ouvir.Voz); v.trava = threading.Lock(); v._liga = lambda: None; gerou = []
        class Tubo:
            def send(t, m): gerou.append(m[1])
            def recv(t): return ("ok", ("audio", 24000), True)
        v.tubo = Tubo(); longa = spike.RESPOSTAS[1]
        v.audio(longa); v.audio(longa); s.assertEqual(len(gerou), 2)  # resposta comum longa: gera toda vez (era assim)
        v.audio(longa, guardar=True); v.audio(longa); s.assertEqual(len(gerou), 3)  # a do spike: guardou, a próxima sai na hora
