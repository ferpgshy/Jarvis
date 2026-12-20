"""Recado no WhatsApp: dezenas de jeitos de pedir, e o cartão na ilha (escrevendo, "Mando?", enviada, cancelada)."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.argv = ["jarvis.py", "--texto"]
import comandos, jarvis as J, mensagem
from comandos import norm

class Frases(unittest.TestCase):
    def test_dezenas_de_jeitos(s):
        ruim = []
        for a in ("no zap", "no whats", "no WhatsApp", "pelo WhatsApp", "no meu zap"):
            for f in (f"manda {a} pra Maria que tô chegando", f"manda pra Maria {a} que tô chegando", f"manda mensagem {a} pra Maria dizendo que tô chegando", f"mande {a} pra Maria que tô chegando", f"pode mandar {a} pra Maria que tô chegando", f"envie uma mensagem {a} pra Maria dizendo que tô chegando",
                      f"avisa a Maria {a} que tô chegando", f"avise a Maria {a} que tô chegando", f"pode avisar a Maria {a} que tô chegando", f"avisa pra Maria {a} que tô chegando", f"fala pra Maria {a} que tô chegando", f"diga pra Maria {a} que tô chegando", f"responde a Maria {a} dizendo que tô chegando", f"responda a Maria {a} que tô chegando",
                      f"escreve {a} pra Maria que tô chegando", f"escreva pra Maria {a} que tô chegando", f"quero que você avise a Maria {a} que tô chegando", f"pergunta pra Maria {a} se ela vem hoje", f"pergunte pra Maria {a} se ela vem hoje", f"pergunta pra Maria {a}: ela vem hoje?"):
                r = comandos.interpretar(f); x = r[0][1] if r and r[0][0] == "mensagem" else {}
                if x.get("app") != "whatsapp" or norm(x["nome"]) != "maria" or norm(x["texto"]).strip("?") not in ("to chegando", "ela vem hoje"): ruim.append((f, r))
        s.assertEqual(ruim, [])
    def test_nao_e_recado(s):
        for f in ("abre o whatsapp", "fecha o zap", "abaixa o whatsapp", "o que é whatsapp", "me avisa quando chegar mensagem no zap"): s.assertNotEqual(((comandos.interpretar(f) or [("", {})])[0])[0], "mensagem", f)

class Cartao(unittest.TestCase):
    def roda(s, resposta):
        ilha = mock.Mock(); vistos = []; ilha.cartao.side_effect = lambda t, **d: vistos.append((t, d["fase"], d["quem"], d["texto"]))
        def fala(t):
            c = J.CONTEXTO.pop("cartao", None)
            if c: J._mostra_cartao(c)
        def pergunta(p): fala(p); return resposta
        J.CONTEXTO.pop("cartao", None); teclas = []
        with mock.patch.object(J, "ilha", ilha, create=True), mock.patch.object(J, "nucleo", None, create=True), mock.patch.object(J, "falar", fala), mock.patch.object(J, "perguntar", pergunta), mock.patch.object(J.acoes, "em_jogo", lambda: False), mock.patch.object(J.acoes, "janelas", lambda: [(7, "WhatsApp", "WhatsApp.exe")]), \
             mock.patch.object(J.acoes, "digitar", lambda t: None), mock.patch.object(J.acoes, "tecla", teclas.append), mock.patch.object(mensagem, "focar", lambda h: True), mock.patch.object(mensagem, "_focado_uia", mock.Mock(side_effect=[("Pesquisar", 1), ("Digite uma mensagem", 1)])), mock.patch.object(mensagem.time, "sleep", lambda t: None), mock.patch.object(mensagem, "u32", mock.Mock(GetForegroundWindow=lambda: 7)):
            J.executar("mensagem", {"app": "whatsapp", "nome": "Maria", "texto": "tô chegando"})
        return vistos, teclas
    def test_mandou(s):
        v, t = s.roda("manda"); s.assertEqual([x[1] for x in v], ["escrevendo", "pronta", "enviada"]); s.assertEqual(v[1][2:], ("Maria", "tô chegando")); s.assertEqual(t[-1], "enter")
    def test_desistiu(s):
        for r in ("cancela", "não", ""): v, t = s.roda(r); s.assertEqual([x[1] for x in v], ["escrevendo", "pronta", "cancelada"], r); s.assertEqual(t, ["ctrl+f", "enter"], r)  # o enter é o da busca: a mensagem não saiu
if __name__ == "__main__": unittest.main()
