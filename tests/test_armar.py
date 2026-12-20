"""O aviso do modo spike na ilha: aparece ao ligar e desligar, some sozinho e vira o timer se plantarem no meio."""
import os, sys, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.argv = ["jarvis.py", "--texto"]
import comandos, ilha, ilha_spike, jarvis as J, spike

class F(ilha.Ilha):
    def _mostra(s, sim): s.visivel = sim
    def _envia(s): pass
    def _desenha(s, *a):
        try: super()._desenha(*a); s.feitos = getattr(s, "feitos", 0) + 1
        except Exception as e: s.falha = e; raise
SPK = {"texto": "44,1", "spike": True, "fase": "ok", "resta": 44.1, "prog": 0.98, "rotulo": "inteiro até 8,0 s", "inteiro": 8.0, "meia": 4.5}

class Cartao(unittest.TestCase):
    def manda(s, frase):
        i = mock.Mock(); r = comandos.interpretar(frase); s.assertEqual(r[0][0], "spike", frase)
        with mock.patch.object(J, "ilha", i, create=True), mock.patch.object(J, "nucleo", None, create=True), mock.patch.object(spike, "SALVAR", [None]), mock.patch.object(spike, "FALAR", [None]), mock.patch.object(spike, "LIGADO", [False]): J.CONTEXTO.pop("cartao", None); J.executar(*r[0])
        return i.cartao.call_args
    def test_ligar_e_desligar(s):
        for f in ("modo spike", "modo valorant", "liga o modo spike", "ligue o modo valorant", "ativa o modo spike", "pode ligar o modo spike"): c = s.manda(f); s.assertEqual((c.args, c.kwargs["fase"]), (("armar",), "ligou"), f); s.assertEqual((c.kwargs["inteiro"], c.kwargs["meia"]), (spike.CFG["spike_defuse"] + spike.CFG["spike_folga"], spike.CFG["spike_defuse"] / 2 + spike.CFG["spike_folga"]))
        for f in ("desliga o modo spike", "desligue o modo valorant", "para o modo valorant", "pode desligar o modo spike"): s.assertEqual(s.manda(f).kwargs["fase"], "desligou", f)

class NaIlha(unittest.TestCase):
    def setUp(s): s.conta = [None]; s.i = F(contagem=lambda: s.conta[0]); time.sleep(0.3)
    def ate(s, estado, seg):
        fim = time.time() + seg
        while time.time() < fim and s.i.estado != estado: time.sleep(0.02)
        s.assertEqual(s.i.estado, estado)
    def test_some_sozinho_e_o_fim_da_fala_nao_corta(s):
        with mock.patch.multiple(ilha_spike, CHEIO=0.8, MINI=0.3, SAIDA=0.6):
            for fase in ("ligou", "desligou"): s.i.cartao("armar", fase=fase); s.ate("armar", 1); s.i.ocioso(0); time.sleep(0.2); s.assertEqual(s.i.estado, "armar"); s.ate("oculto", 3)
    def test_plantaram_no_meio_vira_o_timer(s):
        s.i.cartao("armar", fase="ligou"); s.ate("armar", 1); s.conta[0] = {"texto": "4:59", "fase": "ok"}; time.sleep(0.2); s.assertEqual(s.i.estado, "armar")  # timer do miojo espera o aviso acabar
        s.conta[0] = dict(SPK); s.ate("contagem", 1); s.conta[0] = None; s.ate("oculto", 2)
    def test_desenha_cada_momento(s):
        for tema in ("escuro", "claro"):
            s.i.tema = tema
            for fase, ts in (("ligou", (0.1, 0.3, 0.6, 0.86, 1.3, 1.7, 2.2, 3.0, 4.4, 4.8, 5.5)), ("desligou", (0.1, 0.4, 0.8, 1.5))):
                for t in ts:  # quem desenha é a thread da própria ilha
                    s.i.cartao("armar", fase=fase); s.ate("armar", 1); s.i.t0 = time.time() - t; n = s.i.feitos; fim = time.time() + 1
                    while s.i.feitos < n + 3 and time.time() < fim: time.sleep(0.01)
                    s.assertIsNone(getattr(s.i, "falha", None), (tema, fase, t)); s.assertGreater(s.i.feitos, n)
        s.i.tema = "escuro"; ilha.aplica_tema("escuro")
if __name__ == "__main__": unittest.main()
