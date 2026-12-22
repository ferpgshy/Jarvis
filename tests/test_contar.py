"""Tudo que incomoda alguém vira issue: contar um problema por voz, no launcher e no site, e o que o Jarvis percebe sozinho."""
import importlib.util, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.argv = ["jarvis.py", "--texto"]
import comandos, jarvis as J, relato, resolvidos, telemetria as T
R = pathlib.Path(__file__).resolve().parent.parent; I = comandos.interpretar

class Frases(unittest.TestCase):
    def test_dezenas_de_jeitos(s):
        ruim = []
        for v in ("quero contar", "quero relatar", "quero reportar", "preciso reportar", "conta", "relata", "reporta", "registra", "manda", "abre", "posso reportar", "pode registrar", "deixa eu contar"[9:]):
            for c in ("um problema", "um bug", "um erro", "uma reclamação", "um defeito", "uma falha"):
                for f in (f"{v} {c}", f"Jarvis, {v} {c}", f"{v} {c} por favor"):
                    if I(f) != [("relato", {"texto": "", "tipo": "problema"})]: ruim.append((f, I(f)))
        for f in ("tenho uma sugestão", "quero dar uma sugestão", "tenho uma ideia", "quero mandar uma ideia", "quero sugerir uma melhoria"[:0] or "manda uma sugestão"):
            if I(f) != [("relato", {"texto": "", "tipo": "sugestao"})]: ruim.append((f, I(f)))
        for f in ("você errou", "vc errou de novo", "você entendeu errado", "não era isso", "não foi isso que eu pedi", "não é isso que eu queria", "isso tá bugado", "o Jarvis tá bugado", "bugou", "deu bug"):
            if I(f) != [("relato", {"texto": "", "tipo": "errou"})]: ruim.append((f, I(f)))
        for f, t in (("reporta um bug que a ilha não some da tela", "a ilha não some da tela"), ("quero reclamar que o Jarvis tá lento", "o Jarvis tá lento"), ("avisa o criador do Jarvis que o mute não funcionou", "o mute não funcionou"), ("fala pro teu desenvolvedor que ficou top", "ficou top"), ("registra um problema: a voz ficou robótica", "a voz ficou robótica")):
            r = I(f)
            if not r or r[0][0] != "relato" or r[0][1]["texto"] != t: ruim.append((f, r))
        s.assertEqual(ruim, [])
    def test_o_que_nao_e_relato(s):
        for f in ("me conta um problema de matemática", "tenho um problema no carro", "conta uma piada", "conta uma história", "dá uma ideia de presente", "manda mensagem pro Léo que deu problema", "avisa a Ana no zap que deu erro", "pesquisa erro 404", "abre o Discord", "não é essa música, quero numb"): s.assertNotEqual((I(f) or [("", {})])[0][0], "relato", f)

class PorVoz(unittest.TestCase):
    def roda(s, args, respostas):
        falas, foram = [], []; it = iter(respostas)
        with mock.patch.object(J, "falar", falas.append), mock.patch.object(J, "perguntar", lambda p: (falas.append(p), next(it))[1]), mock.patch.object(J.telemetria, "relato", lambda *a: foram.append(a) or True), mock.patch.object(J, "_contexto_tecnico", lambda: "ctx"): J.executar("relato", args)
        return falas, foram
    def test_pergunta_confirma_e_manda(s):
        f, m = s.roda({"texto": "", "tipo": "errou"}, ["a música parou sozinha.", "manda"]); s.assertIn("Foi mal", f[0]); s.assertIn("A música parou sozinha. Mando", f[1]); s.assertEqual(m, [("A música parou sozinha", "errou", "voz", "ctx")]); s.assertIn("Obrigado", f[-1])
    def test_so_manda_com_sim(s):
        for r in (["a música parou", "não"], ["a música parou", ""], ["nada"], ["esquece"], [""]): s.assertEqual(s.roda({"texto": "", "tipo": "problema"}, r)[1], [], r)
    def test_ia_nao_manda(s):
        with mock.patch.object(J.telemetria, "relato") as m: J.executar("relato", {"texto": "x"}, quieto=True); s.assertFalse(m.called)

class Sinais(unittest.TestCase):
    def setUp(s): s.d = tempfile.TemporaryDirectory(); s.addCleanup(s.d.cleanup); p = mock.patch.dict(T._E, {"ligada": True, "fila": [], "vistos": set(), "arq": pathlib.Path(s.d.name) / "t.json"}); p.start(); s.addCleanup(p.stop)
    def test_so_com_autorizacao(s): T._E["ligada"] = False; s.assertFalse(T.sinal("x", "y")); s.assertEqual(T._E["fila"], [])
    def test_acao_que_falhou_vai_sem_o_pedido(s):
        with mock.patch.object(J, "falar"), mock.patch.dict(J.acoes.FUNCOES, {"abrir": lambda **k: "Não consegui abrir a planilha da Maria."}): J.executar("abrir", {"nome": "planilha da maria"})
        s.assertEqual([(e["nome"], e["detalhe"]) for e in T._E["fila"]], [("Ação falhou", "abrir: Não consegui")]); s.assertNotIn("aria", json.dumps(T._E["fila"]))
    def test_relato_nao_precisa_da_autorizacao_mas_limpa(s):
        T._E["ligada"] = False; foi = []; s.assertTrue(T.relato("falhou, me chama em ana@exemplo.com", post=lambda p: foi.append(p) or True)); s.assertIn("<email>", foi[0]["eventos"][0]["texto"]); s.assertFalse(T.relato("oi", post=lambda p: True)); s.assertFalse(T.relato("sem internet aqui", post=mock.Mock(side_effect=OSError)))

class Resolvidos(unittest.TestCase):
    LOG = "Você: Desconecte da cal.\n[ignorei] pedaço de frase sem pedido\nJarvis: Não entendi. Fala de novo?\nVocê: meu deus do céu.\n[ignorei] pedaço de frase sem pedido\nVocê: Desconecte da cal.\n[ignorei] pedaço de frase sem pedido\nVocê: volume em 30.\nJarvis: Volume em 30.\nVocê: manda mensagem pra Ana dizendo oi.\nJarvis: Não entendi. Fala de novo?\n"
    def test_so_o_que_agora_funciona(s): s.assertEqual(resolvidos.acha(s.LOG, I), ["Desconecte da cal"])
    def test_uma_vez_por_versao(s):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); (d / "jarvis.log").write_text(s.LOG, "utf-8"); s.assertEqual(resolvidos.confere(d, "9", I), ["Desconecte da cal"]); s.assertEqual(resolvidos.confere(d, "9", mock.Mock(side_effect=AssertionError)), ["Desconecte da cal"]); (d / "jarvis.log").unlink(); s.assertEqual(resolvidos.confere(d, "10", I), [])
    def test_site_e_launcher_mostram_a_mesma_lista(s):
        if not (R / "site").exists(): s.skipTest("sem a pasta site")
        e = importlib.util.spec_from_file_location("rs", R / "ferramentas" / "paginas_site.py"); m = importlib.util.module_from_spec(e); e.loader.exec_module(m)
        l = json.loads((R / "resolvidos.json").read_text("utf-8")); s.assertIn(m.resolvidos(l), (R / "site" / "novidades" / "index.html").read_text("utf-8"), "rode python ferramentas/paginas_site.py"); log = (R / "CHANGELOG.md").read_text("utf-8")
        for d in l: s.assertIn("## " + d["versao"] + "\n", log.replace("\r\n", "\n")); s.assertGreaterEqual(m.dia(d["resolvido"]), m.dia(d["contado"]))

@unittest.skipUnless(shutil.which("node") and (R / "site").exists(), "precisa do node")
class Servidor(unittest.TestCase):
    JS = """const {registra,valida}=require('./api/telemetria.js');const d=JSON.parse(process.argv[1]),log=[];const f=async(u,o)=>{log.push([o.method,o.body?JSON.parse(o.body):null]);return{ok:true,status:200,json:async()=>o.method==='GET'?d.lista:{number:7}}};const p=valida({id:'0'.repeat(32),versao:'1',windows:'w',eventos:[d.ev]});if(!p)console.log('null');else registra(p,{fetcher:f,token:'t',repo:'a/b'}).then(()=>console.log(JSON.stringify(log.filter(x=>x[0]!=='GET').map(x=>x[1])))).catch(e=>console.log(JSON.stringify({cheio:!!e.cheio})))"""
    def roda(s, ev, lista=()): p = subprocess.run(["node", "-e", s.JS, json.dumps({"ev": {"sig": "aaaaaaaaaa", **ev}, "lista": list(lista)})], cwd=R / "site", capture_output=True, text=True, encoding="utf-8"); s.assertEqual(p.returncode, 0, p.stderr[:400]); return json.loads(p.stdout)
    def test_relato_vira_issue_limpa_e_sem_marcar_ninguem(s):
        r = s.roda({"tipo": "relato", "texto": "parou, me liga (41) 99999-8888 ou x@y.com @fulano", "origem": "site"})[0]; s.assertEqual(r["labels"], ["relato"]); s.assertTrue(r["title"].startswith("[relato] parou")); s.assertNotIn("99999", json.dumps(r)); s.assertNotIn("x@y.com", json.dumps(r)); s.assertRegex(r["body"], r"(?s)```\n.*@fulano.*```")
        s.assertTrue(s.roda({"tipo": "relato", "texto": "tocar podcast", "classe": "sugestao"})[0]["title"].startswith("[ideia] "))
    def test_sinal(s): s.assertEqual(s.roda({"tipo": "sinal", "nome": "RAM alta", "detalhe": "mais de 4 GB"})[0]["labels"], ["sinal"])
    def test_recusa_lixo(s):
        for e in ({"tipo": "relato", "texto": "a"}, {"tipo": "sinal"}, {"tipo": "outro", "texto": "abcdef"}): s.assertIsNone(s.roda(e))
    def test_limite_por_dia(s):
        import datetime; agora = datetime.datetime.now(datetime.timezone.utc).isoformat(); i = {"created_at": agora, "title": "x", "body": "instalação 00000000", "number": 1, "state": "open", "comments": 0}
        s.assertEqual(s.roda({"tipo": "relato", "texto": "mais um problema"}, [i] * 8), {"cheio": True}); s.assertEqual(len(s.roda({"tipo": "relato", "texto": "mais um problema"}, [{**i, "body": "instalação 11111111"}] * 8)), 1); s.assertEqual(s.roda({"tipo": "relato", "texto": "mais um problema"}, [{**i, "body": "outra"}] * 60), {"cheio": True})
class ContaQueTrava(unittest.TestCase):
    def test_demora_ou_e_grande(s):
        import conta, time
        for e in ("comb(1000000,500000)", "perm(5000000,4000000)", "permutacao(3000000)"): t = time.time(); s.assertIn("grande demais", conta.resolve(e), e); s.assertLess(time.time() - t, 1, e)
        with unittest.mock.patch.object(conta.time, "perf_counter", side_effect=iter(range(0, 10**9, 1)).__next__): s.assertIn("demora demais", conta.resolve("integra(integra(x,0,1),0,1)"))
        for e, r in (("comb(10,3)", "120"), ("comb(3,5)", "0"), ("perm(5,2)", "20"), ("permutacao(5)", "120"), ("integra(x,0,4)", "8"), ("soma(n,1,10)", "55"), ("integra(x**2, x, 0, 3)", "9")): s.assertEqual(conta.resolve(e), r, e)
        s.assertIn("Não consegui", conta.resolve("integra(x)"))

if __name__ == "__main__": unittest.main()
