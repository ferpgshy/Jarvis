"""A ilha vira um portão ao abrir programa: só escancara quando a janela aparece. Nada é aberto nem fechado aqui."""
import os, sys, time, unittest
from unittest import mock
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); sys.argv = ["jarvis.py", "--texto"]
import abertura, ilha_abrir, jarvis as J
from comandos import norm

class IlhaFalsa:
    def __init__(s): s.l = []
    def cartao(s, tipo, **d): s.l.append(("cartao", d.get("fase"), d.get("ss")))
    def atualiza(s, tipo, **d): s.l.append(("atualiza", d.get("fase"), d.get("ss")))
    def fecha_clipe(s, t): s.l.append(("fecha", t, None))

class DonoDaJanela(unittest.TestCase):
    def test_reconhece(s):
        for n, t, x in (("Discord", "#geral | Servidor - Discord", "Discord.exe"), ("Spotify", "Banda - Música", "Spotify.exe"), ("Visual Studio Code", "main.py - projeto - Visual Studio Code", "Code.exe"), ("Visual Studio Code", "Bem-vindo", "Code.exe"), ("Brave", "Nova guia - Brave", "brave.exe"), ("Steam", "Steam", "steamwebhelper.exe"),
                        ("Bloco de notas", "Sem título - Bloco de notas", "Notepad.exe"), ("Rocket League", "Rocket League (64-bit, DX11, Cooked)", "RocketLeague.exe"), ("Roblox Player", "Roblox", "RobloxPlayerBeta.exe"), ("Calculadora", "Calculadora", "ApplicationFrameHost.exe"), ("Microsoft Word", "Documento1 - Word", "WINWORD.EXE")):
            with s.subTest(n): s.assertTrue(abertura.e_dele(n, t, x, norm))
    def test_nao_confunde(s):
        for n, t, x in (("Discord", "Nova guia - Brave", "brave.exe"), ("Steam", "Configurações", "SystemSettings.exe"), ("Rocket League", "Steam", "steamwebhelper.exe"), ("Spotify", "WhatsApp", "WhatsApp.exe"), ("", "x", "x.exe"), ("OBS Studio", "Roblox Studio", "RobloxStudioBeta.exe")):
            with s.subTest(n + t): s.assertFalse(abertura.e_dele(n, t, x, norm))

class OPortao(unittest.TestCase):
    def setUp(s): s.i = IlhaFalsa(); s.w = [(1, "Nova guia - Brave", "brave.exe")]; s.p = {"brave.exe"}; s.fr = 1; s.px = (1200, 800); s.o = abertura.Porta(s.i, lambda: list(s.w), lambda: s.p, norm, lambda: s.fr, lambda h: s.px, lambda t: time.sleep(0.01))
    def ate(s, n, lim=4):
        f = time.time() + lim
        while len(s.i.l) < n and time.time() < f: time.sleep(0.01)
        return s.i.l
    def test_so_abre_com_a_janela(s):
        s.o.comeca({"nome": "Discord"}, *s.o.antes()); time.sleep(0.2); s.assertEqual(s.i.l, []); s.w.append((2, "Discord", "Discord.exe")); l = s.ate(2); s.assertEqual(l[0][:2], ("atualiza", "aberto")); s.assertRegex(l[0][2], r"Aberto em 0,\d s"); s.assertEqual(l[1][:2], ("fecha", 2.3))
    def test_janelinha_de_carregar_nao_vale(s): s.px = (300, 300); s.o.comeca({"nome": "Discord"}, *s.o.antes()); s.w.append((2, "Discord Updater", "Discord.exe")); time.sleep(0.25); s.assertEqual(s.i.l, []); s.px = (1200, 800); s.assertEqual(s.ate(1)[0][1], "aberto")
    def test_ja_estava_aberto_e_veio_pra_frente(s): s.w.append((3, "Spotify Premium", "Spotify.exe")); s.o.comeca({"nome": "Spotify"}, *s.o.antes()); time.sleep(0.15); s.assertEqual(s.i.l, []); s.fr = 3; s.assertEqual(s.ate(1)[0][1], "aberto")
    def test_jogo_da_loja_com_titulo_diferente(s): s.o.comeca({"nome": "Jogo Tal"}, *s.o.antes(), jogo=True); s.w.append((4, "Steam", "steamwebhelper.exe")); time.sleep(0.15); s.assertEqual(s.i.l, []); s.w.append((5, "JT_Final", "jt64.exe")); s.fr = 5; s.assertEqual(s.ate(1)[0][1:], ("aberto", "Bom jogo"))
    def test_riot_espera_o_clique(s):
        v, t = s.o.antes(); s.o.comeca({"nome": "VALORANT"}, v, t - 2.3, riot=("VALORANT-Win64-Shipping.exe",)); s.w.append((6, "VALORANT", "Riot Client.exe")); l = s.ate(1); s.assertEqual(l[0][:2], ("atualiza", "falta")); time.sleep(0.1); s.assertEqual(len(s.i.l), 1); s.p = {"valorant-win64-shipping.exe"}; s.assertEqual(s.ate(2)[1], ("atualiza", "aberto", "Bom jogo"))
    def test_riot_nao_fica_preso_na_tela(s):  # 20/12/2026: "n saiu da tela" (esperava 30 s)
        s.assertLessEqual(s.o.CALMA_RIOT, 10); s.o.CALMA_RIOT = 2.5; v, t = s.o.antes(); s.o.comeca({"nome": "VALORANT"}, v, t - 2.3, riot=("VALORANT.exe",)); l = s.ate(2); s.assertEqual([x[:2] for x in l], [("atualiza", "falta"), ("fecha", 0)]); time.sleep(0.15); s.assertEqual(len(s.i.l), 2)
        s.p = {"valorant.exe"}; s.assertEqual(s.ate(3)[2], ("cartao", "aberto", "Bom jogo"))
    def test_abriu_antes_de_o_cartao_aparecer(s):  # 20/12/2026: o VALORANT já estava aberto e "Abrindo VALORANT" ficou preso na tela
        s.p = {"valorant.exe"}; s.o.comeca({"nome": "VALORANT"}, *s.o.antes(), riot=("VALORANT.exe",), espera=True); time.sleep(0.3); s.assertEqual(s.i.l, [])
        s.o.visto.set(); l = s.ate(2); s.assertEqual((l[0][:2], l[1][0]), (("atualiza", "aberto"), "fecha"))
    def test_nada_cancela(s): s.o.comeca({"nome": "Discord"}, *s.o.antes()); s.o.cancela(); s.w.append((2, "Discord", "Discord.exe")); time.sleep(0.25); s.assertEqual(s.i.l, [("fecha", 0, None)])
    def test_demorou_sai_da_frente_e_volta(s): s.o.CALMA = 0.1; s.o.comeca({"nome": "Discord"}, *s.o.antes()); s.assertEqual(s.ate(1)[0][:2], ("fecha", 0)); s.w.append((2, "Discord", "Discord.exe")); s.assertEqual(s.ate(2)[1][:2], ("cartao", "aberto"))
    def test_nunca_abriu_nao_mente(s): s.o.CALMA, s.o.DESISTE = 0.05, 0.2; s.o.comeca({"nome": "Discord"}, *s.o.antes()); time.sleep(0.5); s.assertNotIn("aberto", [x[1] for x in s.i.l])
    def test_pedido_novo_cancela_o_velho(s): v = s.o.antes(); s.o.comeca({"nome": "Discord"}, *v); s.o.comeca({"nome": "Spotify"}, *v); s.w.append((2, "Discord", "Discord.exe")); time.sleep(0.3); s.assertEqual(s.i.l, [])

class NoJarvis(unittest.TestCase):
    def roda(s, acao, args, r, app=None):
        ilha, porta = mock.Mock(), mock.Mock(); porta.antes.return_value = (set(), 1.0); J.CONTEXTO.pop("cartao", None)
        def faz(**k): J.acoes.ULTIMO_APP, J.acoes.ULTIMO_NOME = app or (None, ""); return r
        with mock.patch.object(J, "ilha", ilha, create=True), mock.patch.object(J, "PORTA", [porta]), mock.patch.dict(J.acoes.FUNCOES, {acao: faz}), mock.patch.object(J.acoes, "acha_app", lambda n, **k: ("Discord", "x") if n == "discord" else None): J.executar(acao, args)
        return ilha, porta
    def test_abrir(s):
        i, p = s.roda("abrir", {"nome": "discord"}, "Abrindo Discord.", ("x", "Discord")); s.assertEqual(i.cartao.call_args.args, ("abrir",)); s.assertEqual((i.cartao.call_args.kwargs["e"], i.cartao.call_args.kwargs["d"]), ("Abrindo", "Discord")); s.assertTrue(p.comeca.called); s.assertFalse(i.resposta.called)
        i, p = s.roda("abrir", {"nome": "valorant"}, "Abrindo o VALORANT no Riot Client. Clica em Jogar, que a Riot não deixa abrir o jogo sozinho.", ("y", "VALORANT")); s.assertIn("VALORANT.exe", p.comeca.call_args.kwargs["riot"])
        i, p = s.roda("abrir", {"nome": "jogo"}, "Abrindo Jogo.", ("steam://rungameid/1", "Jogo")); s.assertTrue(p.comeca.call_args.kwargs["jogo"])
    def test_site_e_pasta_continuam_normais(s): i, p = s.roda("abrir", {"nome": "downloads"}, "Abrindo downloads."); s.assertFalse(p.comeca.called); s.assertTrue(i.resposta.called)
    def test_fechar(s):
        i, p = s.roda("fechar", {"nome": "discord"}, "Fechando discord."); s.assertEqual(i.cartao.call_args.kwargs["fase"], "fechado"); s.assertFalse(p.comeca.called)
        i, p = s.roda("fechar", {"nome": "xyz"}, "Não achei xyz aberto."); s.assertFalse(i.cartao.called)

class PontaAPonta(unittest.TestCase):
    """A ilha de verdade (sem desenhar) com o pedido inteiro: em qualquer caso, o cartão sai sozinho."""
    def cena(s, resposta, processos, janela=None, app=("riot://x", "VALORANT"), demora=0.0):
        import abertura, ilha
        class F(ilha.Ilha):
            def _mostra(x, sim): x.visivel = sim
            def _envia(x): pass
        i = F(); w = []; p = abertura.Porta(i, lambda: list(w), lambda: processos, norm, lambda: 1, lambda h: (1200, 800)); p.CALMA = p.CALMA_RIOT = 1.5; vistos = []
        def faz(**k): J.acoes.ULTIMO_APP, J.acoes.ULTIMO_NOME = app; w.extend([janela] if janela else []); return resposta
        def fala(t): time.sleep(demora); c = J.CONTEXTO.pop("cartao", None); J._mostra_cartao(c) if c else None
        J.CONTEXTO.pop("cartao", None)
        with mock.patch.object(J, "ilha", i, create=True), mock.patch.object(J, "nucleo", None, create=True), mock.patch.object(J, "PORTA", [p]), mock.patch.object(J, "falar", fala), mock.patch.dict(J.acoes.FUNCOES, {"abrir": faz}):
            J.executar("abrir", {"nome": "valorant"}); fim = time.time() + 6
            while time.time() < fim and not (vistos and i.estado == "oculto"):
                f = (i.extra or {}).get("fase") if i.estado == "abrir" else None
                if f and (not vistos or vistos[-1] != f): vistos.append(f)
                time.sleep(0.02)
        s.assertEqual(i.estado, "oculto", vistos); return vistos
    ABRINDO = "Abrindo o VALORANT no Riot Client. Clica em Jogar, que a Riot não deixa abrir o jogo sozinho."
    def test_jogo_ja_aberto(s): s.assertEqual(s.cena("O VALORANT já está aberto.", {"valorant.exe"})[-1], "aberto")
    def test_ja_rodando_mas_a_fala_demora(s): s.assertEqual(s.cena(s.ABRINDO, {"valorant.exe"}, demora=0.8)[-1], "aberto")
    def test_ninguem_clicou_em_jogar(s): s.assertNotIn("aberto", s.cena(s.ABRINDO, set()))
    def test_programa_abre_num_piscar(s): s.assertEqual(s.cena("Abrindo Discord.", set(), (1, "Discord", "Discord.exe"), ("x", "Discord"), demora=0.6)[-1], "aberto")
    def test_programa_que_nunca_abre(s): s.assertNotIn("aberto", s.cena("Abrindo Discord.", set(), None, ("x", "Discord")))

class JaAberto(unittest.TestCase):
    def test_nao_abre_de_novo(s):
        with mock.patch.object(J.acoes, "processos", lambda: {"valorant.exe", "valorant-win64-shipping.exe"}), mock.patch.object(J.acoes, "janelas", lambda: []), mock.patch.object(J.acoes, "acha_app", lambda n, **k: ("VALORANT", "riot://x")), mock.patch.object(J.acoes, "CFG", {"apelidos_apps": {}, "sites": {}}), mock.patch.object(J.acoes.subprocess, "Popen") as p:
            s.assertEqual(J.acoes.abrir("valorant"), "O VALORANT já está aberto."); s.assertFalse(p.called)

class Parar(unittest.TestCase):
    def test_nada_tira_o_portao(s):
        p = mock.Mock()
        with mock.patch.object(J, "ilha", mock.Mock(), create=True), mock.patch.object(J, "PORTA", [p]): J.executar("parar", {})
        s.assertTrue(p.cancela.called)

class ODesenho(unittest.TestCase):
    def test_cor_do_icone(s):
        a = np.zeros((64, 64, 4), np.float32); a[..., 3] = 1; a[10:50, 10:50, 0] = 1; s.assertEqual(ilha_abrir.cor_do_icone(a), (255, 0, 0)); s.assertEqual(ilha_abrir.cor_do_icone(np.zeros((64, 64, 4), np.float32)), (123, 135, 148)); s.assertEqual(ilha_abrir.cor_do_icone(None), (123, 135, 148))
    def test_todas_as_fases_desenham(s):
        import ilha
        erros = []
        class F(ilha.Ilha):
            def _mostra(x, sim): x.visivel = sim
            def _envia(x): pass
            def _desenha(x, *a):
                try: super()._desenha(*a)
                except Exception as e: erros.append(repr(e))
        for tam in ("enorme",):  # uma ilha por processo (a classe da janela é uma só)
            i = F(tamanho=tam); b = dict(nome="Um Programa de Nome Muito Comprido Mesmo Pra Testar", cor=(200, 40, 60), img=None, quando=time.time())
            i.cartao("abrir", **b, fase="abrindo", e="Abrindo", d=b["nome"]); time.sleep(0.4); s.assertLessEqual(i._alvo()[0], 480 * i.k); i.atualiza("abrir", fase="falta", e=b["nome"], es="no Riot Client", d="Clica em Jogar", ds="a Riot só abre com o clique"); time.sleep(0.3); i.atualiza("abrir", fase="aberto", ss="Aberto"); time.sleep(0.4)
            i.ocioso(0); time.sleep(0.15); s.assertEqual(i.estado, "abrir"); i.fecha_clipe(0); time.sleep(0.2); s.assertEqual(i.estado, "oculto"); i.cartao("abrir", **b, fase="fechado", e="X", d="Fechado"); time.sleep(0.5); i.fecha_clipe(0)
        s.assertEqual(erros, [])

if __name__ == "__main__": unittest.main()
