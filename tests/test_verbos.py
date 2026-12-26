"""O verbo de qualquer jeito: "desconecta", "desconecte", "desconectar", "pode desconectar", "quero que você desconecte"."""
import os, pathlib, re, sys, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import comandos, frases, ilha, verbos
from comandos import interpretar as I, norm

class Call(unittest.TestCase):
    def test_sair_da_call(s):  # 20/12/2026: "Desconecte da cal." virava "Não entendi"
        verbos_ = ["desconecta", "desconecte", "desconectar", "pode desconectar", "quero que você desconecte", "me desconecta", "me desconecte", "saia", "sai", "sair", "pode sair", "me tira", "me tire", "pode me tirar"]
        ruim = [f for v in verbos_ for c in ("call", "cal", "col", "qual", "cor") for fim in ("", " por favor", " agora") for f in [f"{v} da {c}{fim}."] if I(f) != [("discord", {"cmd": "sair"})]]
        s.assertEqual(ruim, [])

class QualquerVerbo(unittest.TestCase):
    def test_todas_as_frases_conhecidas(s):
        todas = [i[0] for g in frases.GRUPOS.values() for i in g]
        for q in pathlib.Path(__file__).parent.glob("test_*.py"):
            if q.name != "test_verbos.py": todas += [m for m in re.findall(r'"([a-zà-ú][^"\\{}]{5,70})"', q.read_text(encoding="utf-8")) if " " in m]
        n, ruim = 0, []; acao = lambda r: [(a, {**g, "texto": bool(g["texto"])} if g.get("cmd") == "criar" and "texto" in g else g) for a, g in r or []]  # criar imagem leva a fala dela inteira pro chat, com o verbo que ela usou
        for f in dict.fromkeys(todas):
            t = norm(f); ps = t.split(" ", 1)
            try: o = I(t)
            except Exception: continue
            for v in verbos.flexiona(ps[0]) if o else ():
                for pre in ("", "pode ", "quero que voce "):
                    n += 1; x = pre + " ".join([v] + ps[1:]); r = I(x)
                    if acao(r) != acao(o): ruim.append((x, r, o))
        s.assertGreater(n, 2500); s.assertLess(len(ruim), 8, ruim[:12])  # as que sobram pedem a mesma coisa por outro caminho
    def test_conversa_nao_vira_pedido(s):
        for f in ("quero entrar na faculdade", "entrar em contato", "quero trocar de carro", "quero descansar", "eu quero comer", "preciso acordar cedo", "vou abrir mão disso", "quero que você se dane", "mudar de vida", "pode ser", "pode crer", "quero jogar bola", "vamos sair hoje", "quero subir de elo", "quero parar de fumar", "quero fazer uma tatuagem"):
            s.assertIsNone(I(f), f)
    def test_nao_faz_o_contrario(s):
        for f in ("trava a aleta", "trave a aleta", "pode travar a aleta", "fixe a aleta do ar"): s.assertEqual(I(f), [("ar", {"cmd": "swing", "valor": False})], f)
        for f in ("marca uma volta no cronômetro", "marque uma volta no cronômetro", "pode marcar uma volta no cronômetro"): s.assertEqual(I(f), [("relogio", {"cmd": "crono", "acao": "volta"})], f)

class NadaPreso(unittest.TestCase):
    """Todo cartão da ilha some sozinho se ninguém mandar ele sumir."""
    def test_todos_os_estados(s):
        class F(ilha.Ilha):
            def _mostra(s, sim): s.visivel = sim
            def _envia(s): pass
            def _tique(s): (None if getattr(s, "manual", False) else super()._tique())
        i = F(); i.manual = True; time.sleep(0.3); real = time.time
        try:
            for e in ("som", "call", "msg", "busca", "clipe", "abrir", "ouvindo", "pensando", "resposta", "erro"):
                i.estado, i.dado, i.extra, i.ate, i.t0, i.novidade = e, "", {}, 0.0, real() - 400, real() - 400
                i.manual = False; i.manual = True
                try: ilha.Ilha._tique(i)
                except Exception: pass
                s.assertEqual(i.estado, "oculto", e)
                i.estado, i.ate, i.t0, i.novidade = e, 0.0, real() - 400, real() - 1  # acabou de ter novidade: continua
                try: ilha.Ilha._tique(i)
                except Exception: pass
                s.assertIn(i.estado, (e, "pensando"), e)
        finally: i.estado = "oculto"

if __name__ == "__main__": unittest.main()
