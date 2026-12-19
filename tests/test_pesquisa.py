"""Pesquisa escondida: responde por trás com o texto da Wikipédia; sem texto que responda, não inventa."""
import os, sys, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); sys.argv = ["jarvis.py", "--texto"]
import comandos, pesquisa as P, jarvis as J

PG = [{"titulo": "Santos Dumont", "url": "https://pt.wikipedia.org/wiki/Santos_Dumont", "texto": "Alberto Santos Dumont foi um aeronauta brasileiro. Voou no 14-Bis em 1906."}]
ABRE = """abre aí | abre | pode abrir | abre isso | abre pra mim | abre a página | abre o site | abre o link | abre no navegador | abre lá | abre aí pra mim | mostra aí | mostra a página | mostra isso | mostra pra mim | mostra na tela
    quero ver | quero ver a página | deixa eu ver | quero ver isso | quero ver mais | abre o artigo | abre a fonte | abre na tela | bota na tela | coloca na tela | joga no navegador | Jarvis, abre aí | sim, abre | abre essa página | abre a wikipédia"""
NAO_ABRE = "abre o discord | abre o valorant | mostra o núcleo | quero ver um vídeo | abre o spotify | valeu | toca uma música | quero ver o jogo do flamengo"
POR_TRAS = """pesquisa quem foi santos dumont | procura sobre a guerra fria | busca a altura do everest | pesquisa pra mim o que é fotossíntese | pesquise quem inventou o avião | pesquisa aí o que é buraco negro | pesquisar sobre vulcões
    procura o que é inflação | busca quem pintou a mona lisa | pesquisa sobre a história do xadrez | procure quem descobriu o brasil | pesquisa a capital da austrália | pesquisa o significado de ouroboros"""
ABRE_TELA = "pesquisa no google buraco negro | pesquisa no navegador gatos | pesquisa imagens de gato | pesquisa o preço do iphone | pesquisa notícias do flamengo | pesquisa onde comprar mouse barato"
L = lambda t: [f.strip() for l in t.splitlines() for f in l.split("|") if f.strip()]


class Pesquisa(unittest.TestCase):
    def roda(s, ia, pgs=PG):
        with mock.patch.object(P, "paginas", lambda q: pgs), mock.patch.object(P.cerebro, "pergunta_curta", lambda *a: ia), mock.patch.object(P.time, "sleep"): return P.responde("quem foi santos dumont", {"cerebro": "local"})
    def test_responde_e_guarda_a_pagina(s): s.assertEqual(s.roda("Foi um aeronauta brasileiro."), "Foi um aeronauta brasileiro."); s.assertIn("Santos_Dumont", P.ULTIMA["url"]); s.assertEqual(P.CARTAO["fontes"], [("Santos Dumont", True)])
    def test_nao_inventa(s):
        for ia in ("NAO", "Não.", "não", "Não sei essa com certeza.", "", "O texto não menciona a altura exata, apenas cita uma escala de 1922. NAO.", "NAO. O texto fornecido não menciona o nome do prefeito."): s.assertEqual(s.roda(ia), "", ia)
        s.assertEqual(s.roda("qualquer coisa inventada", []), "")
    def test_sem_ia_le_o_comeco(s):
        with mock.patch.object(P, "paginas", lambda q: PG), mock.patch.object(P.time, "sleep"): s.assertEqual(P.responde("x", {"cerebro": "nenhum"}), PG[0]["texto"])
    def test_abre_ai(s):
        with mock.patch.object(P.webbrowser, "open") as ab:
            for f in L(ABRE): P.ULTIMA.update(url="u", quando=time.time()); s.assertTrue(P.abre_a_ultima(f), f)
            for f in L(NAO_ABRE): P.ULTIMA.update(url="u", quando=time.time()); s.assertFalse(P.abre_a_ultima(f), f)
            P.ULTIMA.update(url="u", quando=time.time() - 200); s.assertFalse(P.abre_a_ultima("abre aí"))
    def test_quais_vao_por_tras(s):
        for f in L(POR_TRAS): r = comandos.interpretar(f); s.assertEqual(r[0][0], "pesquisar", f); s.assertTrue(P.escondida(comandos.norm(f)), f)
        for f in L(ABRE_TELA): s.assertFalse(P.escondida(comandos.norm(f)), f)
    def test_no_jarvis(s):
        ditos = []
        with mock.patch.object(P, "responde", lambda q, c, m: "Foi um aeronauta."), mock.patch.object(J, "falar", ditos.append), mock.patch.object(J.acoes, "FUNCOES", {"pesquisar": lambda **a: s.fail("abriu o navegador")}), mock.patch.object(J, "PEDIDO_TEXTO", ["pesquisa quem foi santos dumont"]):
            J.executar("pesquisar", {"texto": "quem foi santos dumont", "onde": "google"})
        s.assertEqual(ditos, ["Foi um aeronauta."])


if __name__ == "__main__": unittest.main()
