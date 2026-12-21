"""O que chegou pela telemetria (issues #2 a #10 do jarvis-telemetria, 17 a 21/12/2026)."""
import json, os, pathlib, shutil, subprocess, sys, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import comandos, discord_local, ouvir
from comandos import interpretar as I, norm
SITE = pathlib.Path(__file__).resolve().parent.parent / "site"

class Frases(unittest.TestCase):
    def setUp(s): p = mock.patch.object(discord_local, "na_call", lambda n: n in ("portugal", "leo", "ana")); p.start(); s.addCleanup(p.stop)
    def test_as_que_chegaram(s):
        d = lambda **k: [("discord", k)]
        s.assertEqual(I("abaixe a voz do herreiro, que é o portugal."), d(cmd="pessoa_volume", nome="portugal", delta=-30)); s.assertEqual(I("baixa a voz aí do portugal."), d(cmd="pessoa_volume", nome="portugal", delta=-30))
        s.assertEqual(I("deixe os sons no windows 100%."), [("volume", {"valor": 100, "app": None})])
        r = I("manda mensagem pro fabrício dizendo que eu vou sair agora e tô de noite pra jogar."); s.assertEqual((r[0][0], norm(r[0][1]["nome"]), r[0][1]["texto"]), ("mensagem", "fabricio", "eu vou sair agora e tô de noite pra jogar"))
    def test_voz_de_alguem(s):
        ruim = []; J = lambda f: [(a, {**k, "nome": norm(k.get("nome", ""))}) for a, k in I(f) or []]
        for quem, art in (("Léo", "do"), ("Ana", "da"), ("Portugal", "do"), ("Zeca", "do")):
            for pre in ("", "Jarvis, ", "pode ", "por favor "):
                for v, quer in (("baixa", -30), ("abaixa", -30), ("abaixe", -30), ("abaixar", -30), ("diminui", -30), ("diminua", -30), ("reduz", -30), ("aumenta", 30), ("aumente", 30), ("sobe", 30), ("suba", 30)):
                    for f in (f"{pre}{v} a voz {art} {quem}", f"{pre}{v} a voz aí {art} {quem}", f"{pre}{v} um pouco a voz {art} {quem} na call"):
                        if J(f) != [("discord", {"cmd": "pessoa_volume", "nome": norm(quem), "delta": quer})]: ruim.append((f, I(f)))
                for f, k in ((f"{pre}deixa a voz {art} {quem} em 50", {"cmd": "pessoa_volume", "valor": 50}), (f"{pre}coloca a voz {art} {quem} em 80%", {"cmd": "pessoa_volume", "valor": 80}), (f"{pre}deixa a voz {art} {quem} mais baixa", {"cmd": "pessoa_volume", "delta": -30}), (f"{pre}deixa a voz {art} {quem} mais alta", {"cmd": "pessoa_volume", "delta": 30}),
                             (f"{pre}muta a voz {art} {quem}", {"cmd": "pessoa_mudo", "valor": True}), (f"{pre}desmuta a voz {art} {quem}", {"cmd": "pessoa_mudo", "valor": False})):
                    if J(f) != [("discord", {**k, "nome": norm(quem)})]: ruim.append((f, I(f)))
        s.assertEqual(ruim, [])
    def test_voz_que_nao_e_de_pessoa(s):
        for f in ("abaixa a voz do jarvis", "abaixa a voz do vídeo", "tira a voz da música", "aumenta a voz do narrador", "qual a voz do Léo", "a voz do Léo tá baixa", "toca a voz do morro"): s.assertNotEqual((I(f) or [("", {})])[0][0], "discord", f)
    def test_sons_do_windows(s):
        ruim = []
        for v in ("deixa", "deixe", "coloca", "coloque", "bota", "pode deixar"):
            for o in ("os sons do windows", "os sons no windows", "o som do windows", "o som no windows", "os sons do pc", "os sons do computador", "todos os sons do windows"):
                for fim, n in ((" em 100%", 100), (" 100%", 100), (" em 40", 40), (" no máximo", 100), (" em 30 por cento", 30)):
                    if I(v + " " + o + fim) != [("volume", {"valor": n, "app": None})]: ruim.append((v + " " + o + fim, I(v + " " + o + fim)))
        for f, d in (("abaixa os sons do pc", -10), ("aumenta os sons do windows", 10), ("abaixa os sons", -10)):
            if I(f) != [("volume", {"delta": d, "app": None})]: ruim.append((f, I(f)))
        s.assertEqual(ruim, [])
        for f in ("toca sons da natureza", "coloca sons de chuva"): s.assertEqual(I(f)[0][0], "tocar", f)

class ColocaOSom(unittest.TestCase):
    """"coloca o som em 30" tocava uma música chamada "em 30"."""
    def test_volume(s):
        for f, k in (("coloca o som em 30", {"valor": 30, "app": None}), ("coloca o volume em 30%", {"valor": 30, "app": None}), ("bota o som no máximo", {"valor": 100, "app": None}), ("coloca o som na metade", {"valor": 50, "app": None}), ("coloca o som do spotify em 20", {"valor": 20, "app": "spotify"}),
                     ("coloca o volume do discord em 40%", {"valor": 40, "app": "discord"}), ("bota o som mais alto", {"delta": 10, "app": None}), ("coloca o volume no 25", {"valor": 25, "app": None}), ("pode colocar o volume em 60", {"valor": 60, "app": None}), ("coloque o som pra 70", {"valor": 70, "app": None})): s.assertEqual(I(f), [("volume", k)], f)
    def test_musica_continua_musica(s):
        for f in ("coloca o som da banda norte", "coloca um som", "bota um som aí", "coloca o som do matuê", "toca o som do matuê com volume em 30"): s.assertEqual(I(f)[0][0], "tocar", f)

class Ouvido(unittest.TestCase):
    def voz(s):
        v = ouvir.Voz(); v.tubo = mock.Mock(); v.tubo.recv.return_value = ("ok", "nada"); v.desligar = mock.Mock(side_effect=lambda: setattr(v, "proc", None))
        def liga(): v.usado = time.time(); v.conferindo = False; v.proc = v.proc or mock.Mock(is_alive=lambda: True)
        v._liga = liga; return v
    B = [__import__("numpy").zeros(1280, "int16")]
    def test_disparo_a_toa_nao_prende_o_ouvido(s):
        v = s.voz(); v._liga(); v.usado = time.time() - 29 * 60; v.transcrever(s.B); v.usado -= 2 * 60; v.descarregar_se_parado(30); s.assertTrue(v.desligar.called)  # usado há 31 min: sai, mesmo com disparo no meio
    def test_ligado_so_pra_conferir_sai_logo(s):
        v = s.voz(); v.transcrever(s.B); v.transcrever(s.B); s.assertTrue(v.conferindo); v.descarregar_se_parado(30); s.assertFalse(v.desligar.called); v.usado -= 6 * 60; v.descarregar_se_parado(30); s.assertTrue(v.desligar.called)
    def test_pedido_de_verdade_mantem(s):
        v = s.voz(); v.transcrever(s.B); v._liga(); v.usado -= 20 * 60; v.descarregar_se_parado(30); s.assertFalse(v.desligar.called)

class Insiste(unittest.TestCase):
    def test_avisa_uma_vez(s):
        i = ouvir.Insistindo(); s.assertEqual([i.recusou(t) for t in (0, 20, 40, 45, 50)], [False, False, True, False, False]); i.atendeu(); s.assertEqual([i.recusou(t) for t in (100, 110, 120)], [False, False, True])
    def test_era_conversa_da_folga(s):
        i = ouvir.Insistindo(); [i.recusou(t) for t in (0, 1, 2)]; i.folga(2); s.assertFalse(any(i.recusou(t) for t in range(3, 600, 5))); s.assertEqual([i.recusou(t) for t in (700, 710, 720)], [False, False, True])
    def test_recusas_espalhadas_nao_avisam(s): i = ouvir.Insistindo(); s.assertFalse(any(i.recusou(t) for t in range(0, 3000, 40)))

@unittest.skipUnless(shutil.which("node") and SITE.exists(), "precisa do node")
class Servidor(unittest.TestCase):
    JS = """const {registra}=require('./api/telemetria.js');const d=JSON.parse(process.argv[1]),log=[];const f=async(u,o)=>{log.push([o.method,u.split('repos/a/b')[1].split('?')[0],o.body?JSON.parse(o.body).state||JSON.parse(o.body).title||'coment':'']);const j=o.method==='GET'?d.lista:{number:77};return{ok:true,status:200,json:async()=>j}};registra({id:'0'.repeat(32),versao:'1',windows:'w',eventos:[d.ev]},{fetcher:f,token:'t',repo:'a/b'}).then(()=>console.log(JSON.stringify(log)))"""
    def roda(s, ev, lista=()): p = subprocess.run(["node", "-e", s.JS, json.dumps({"ev": ev, "lista": list(lista)})], cwd=SITE, capture_output=True, text=True, encoding="utf-8"); s.assertEqual(p.returncode, 0, p.stderr[:400]); return json.loads(p.stdout)
    def ch(s, atendeu, recusou): return {"tipo": "chamados", "sig": "1234567890", "dados": {"horas": 1, "por": {"ei": {"atendeu": atendeu, "voz_recusou": recusou, "voz": [0, 0, recusou, 0, 0, 0, 0, 0, 0, 0]}, "pt": {"atendeu": 0, "voz_recusou": 40, "voz": [20, 10, 10, 0, 0, 0, 0, 0, 0, 0]}}}}
    # issue 48: 60 disparos, nenhum atendido, mas as vozes eram de outra pessoa (conversa ou vídeo perto do microfone)
    def outra(s, **mais): return {"tipo": "chamados", "sig": "1234567890", "dados": {"horas": 2.2, "por": {"pt": {"tentativas": 33, "atendeu": 0, "voz_recusou": 29, "quase": 4, "voz": [16, 10, 5, 1, 1, 0, 0, 0, 0, 0]}, "ei": {"tentativas": 26, "atendeu": 0, "voz_recusou": 8, "quase": 18, "voz": [6, 2, 0, 0, 0, 0, 0, 0, 0, 0]}}, **mais}}
    def test_conversa_em_volta_nao_abre(s):
        for e in (s.outra(), s.outra(atendeu_ha_h=3.0, contando_ha_h=90), s.outra(atendeu_ha_h=None, contando_ha_h=2.2)): s.assertNotIn(["PATCH", "/issues/5", "open"], s.roda(e, [s.UNICA]))
    def test_nunca_atendeu_ninguem_abre(s): s.assertIn(["PATCH", "/issues/5", "open"], s.roda(s.outra(atendeu_ha_h=None, contando_ha_h=30), [s.UNICA]))
    def test_disse_jarvis_e_foi_recusado_abre(s): e = s.outra(); e["dados"]["por"]["pt"]["disse_jarvis"] = 1; s.assertIn(["PATCH", "/issues/5", "open"], s.roda(e, [s.UNICA]))
    UNICA = {"number": 5, "state": "closed", "title": "[chamados] x · sig:c4a3ad05aa", "comments": 1}
    def test_estatistica_nao_abre_issue(s):
        s.assertEqual([x[0] for x in s.roda(s.ch(4, 2))], ["GET", "POST", "PATCH"]); s.assertEqual(s.roda(s.ch(4, 2))[2][2], "closed"); s.assertEqual([x[:2] for x in s.roda(s.ch(4, 2), [s.UNICA])], [["GET", "/issues"], ["POST", "/issues/5/comments"]])
    def test_quem_nao_consegue_chamar_abre(s): s.assertIn(["PATCH", "/issues/5", "open"], s.roda(s.ch(0, 8), [s.UNICA]))
    def test_nao_entendi_continua_igual(s): e = {"tipo": "nao_entendi", "sig": "aaaaaaaaaa", "texto": "x"}; s.assertEqual([x[0] for x in s.roda(e)], ["GET", "POST"]); s.assertIn(["PATCH", "/issues/9", "open"], s.roda(e, [{"number": 9, "state": "closed", "title": "t · sig:aaaaaaaaaa", "comments": 0}]))
if __name__ == "__main__": unittest.main()
