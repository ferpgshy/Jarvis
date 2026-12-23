"""O Jarvis percebendo os próprios problemas: travou, demorou (e por quê), gastou demais, entendeu errado, a pessoa sofrendo, microfone, fechou sozinho."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); sys.path.insert(0, os.path.dirname(__file__))
sys.argv = ["jarvis.py", "--texto"]
import comandos, frases, jarvis as J, telemetria as T, vigia
from comandos import interpretar as I, norm
R = pathlib.Path(__file__).resolve().parent.parent
def V(**sit): l = []; v = vigia.Vigia(lambda *a, **k: l.append((*a, k)), norm, lambda: {"modo": "misto", "jogo": False, "vram": 0.0, **sit}, le=lambda: {}); return v, l

class EntendeuErrado(unittest.TestCase):
    def test_acusa(s):
        for f, cmds, q in (("coloca o pc pra dormir", [("tocar", {"busca": "pc pra dormir"})], "spotify"), ("coloca o som em 30", [("tocar", {"busca": "em 30"})], "spotify"), ("bota a ilha embaixo", [("tocar", {"busca": "ilha embaixo"})], "spotify"), ("pesquisa no google me diz quanto custa", [("pesquisar", {"texto": "me diz quanto custa"})], "pesquisa"), ("pesquisa se dá pra", [("pesquisar", {"texto": "se dá pra"})], "pesquisa"), ("abre que horas fecha o mercado", [("abrir", {"nome": "que horas fecha o mercado"})], "abrir"), ("previsão", [("clima", {"cidade": "noite lá na praia do sul"})], "cidade")):
            r = vigia.suspeita(f, cmds or I(f), norm); s.assertEqual(r and r[0], q, (f, I(f)))
    def test_nao_acusa_o_que_ta_certo(s):
        todas = [i[0] for g in frases.GRUPOS.values() for i in g]
        for q in pathlib.Path(__file__).parent.glob("test_*.py"):
            if q.name != "test_vigia.py": todas += [m for m in re.findall(r'"([a-zà-ú][^"\\{}]{5,70})"', q.read_text(encoding="utf-8")) if " " in m]
        ruim = []
        for f in dict.fromkeys(todas):
            try: r = I(f)
            except Exception: continue
            if vigia.suspeita(f, r, norm): ruim.append(f)
        s.assertGreater(len(todas), 1200); s.assertLess(len(ruim), 6, ruim)

class Consertados(unittest.TestCase):
    """O que o próprio vigia achou ao ser ligado (21/12/2026)."""
    def test_pesquisa_tira_a_pergunta(s):
        for f, t in (("pesquisa no google me diz quanto custa uma passagem", "quanto custa uma passagem"), ("pesquisa jarvis quem ganhou o jogo", "quem ganhou o jogo"), ("pesquisa pra mim quero saber quem descobriu o brasil", "quem descobriu o brasil"), ("pesquisa uma coisa pra mim sobre como que faz bolo", "como faz bolo"), ("procura no google e me fala qual o melhor celular", "qual o melhor celular"), ("pesquisa você sabe me dizer quando estreia o filme", "quando estreia o filme"), ("pesquisa receita de bolo", "receita de bolo"), ("abre que horas fecha o mercado", "que horas fecha o mercado")): r = I(f); s.assertEqual((r[0][0], norm(r[0][1].get("texto", ""))), ("pesquisar", norm(t)), f)
    def test_pergunta_cortada_ele_pede_de_novo(s):
        for f in ("pesquisa se dá pra", "pesquisa no google qual", "pesquisa como", "pesquisa quanto custa uma", "procura no google se tem como"): r = I(f); s.assertEqual(r[0][0], "responder", (f, r)); s.assertTrue(r[0][1]["texto"].endswith("?"))
    def test_nao_toca_o_que_nao_e_musica(s):
        for f in ("bota a ilha embaixo", "bota o teclado em inglês", "coloca o monitor do lado"): s.assertNotEqual((I(f) or [("", {})])[0][0], "tocar", f)
        for f in ("toca janela de vidro", "toca cabelo de sol", "coloca cabelo de sol pra tocar", "toca o som do matuê"): s.assertEqual(I(f)[0][0], "tocar", f)
    def test_call_no_mudo(s):
        for pre in ("", "jarvis ", "pode ", "por favor "):  # issue 47: "muta" ouvido como "muda", com "no discord" no fim
            for fim in ("no discord", "no discord por favor", "ai no discord", "la no discord", "pelo discord", "no meu discord"):
                for v, liga in (("me muda", True), ("me muta", True), ("me multa", True), ("me desmuda", False), ("me desmuta", False)):
                    f = pre + v + " " + fim; s.assertEqual(I(f), [("discord", {"cmd": "mudo", "valor": liga})], f)
        for f, nao in (("me muda pra call casa no discord", "mudo"), ("abre o discord", "mudo"), ("muda a música no discord", "mudo")):
            s.assertNotEqual((I(f) or [("", {})])[0][1].get("cmd"), nao, f)
        for f in ("coloca a call no mudo", "bota a call no mudo", "deixa a call no mute", "ponha a call em mudo"): s.assertEqual(I(f), [("discord", {"cmd": "mudo", "valor": True})], f)
    def test_clima_do_lugar_certo(s): s.assertEqual(norm(I("previsão do tempo pra hoje de noite lá na praia do sul")[0][1]["cidade"]), "praia do sul"); s.assertEqual(norm(I("previsão do tempo pra Curitiba")[0][1]["cidade"]), "curitiba")
    def test_ouvir_de_novo(s): s.assertEqual(I("ouvir de novo"), [("spotify", {"cmd": "inicio"})])

class Insatisfeito(unittest.TestCase):
    def roda(s, *fs): i = vigia.Insatisfeito(); return [i.passa(f, I(f), norm, t) for f, t in fs]
    def test_repetiu(s): s.assertEqual(s.roda(("abre o discord", 0), ("abra o discord", 12))[1], ("repetiu", "abrir"))
    def test_desfez(s): s.assertEqual(s.roda(("abre o discord", 0), ("cancela", 4))[1], ("desfez", "abrir"))
    def test_normal(s):
        for fs in ((("aumenta o volume", 0), ("aumenta o volume", 5)), (("próxima", 0), ("próxima", 3)), (("abre o discord", 0), ("abre o discord", 90)), (("abre o discord", 0), ("abre o spotify", 5)), (("toca numb", 0), ("para", 60))): s.assertIsNone(s.roda(*fs)[1], fs)

class Lento(unittest.TestCase):
    def caso(s, fases, total, pc=20, meu=5, ia="cpu"):
        v, l = V(); v.comeca(); v.pc, v.meu = pc, meu
        for k, x in fases.items(): v.pedido.soma(k, x)
        v.pedido.ini -= total; v.respondeu(ia); return l
    def test_diz_o_culpado(s):
        for f, t, k, quer in (({"ia": 11}, 12, {}, "a IA pensando, rodando no processador"), ({"ia": 11}, 12, {"ia": "gpu"}, "rodando na placa"), ({"agir": 9}, 10, {}, "a ação em si"), ({"ouvir": 9}, 10, {}, "reconhecimento da fala"), ({"voz": 9}, 10, {}, "gerar a voz"), ({"ia": 11}, 12, {"pc": 98, "meu": 6}, "o PC estava no limite"), ({"ia": 3, "agir": 3, "voz": 3}, 10, {}, "soma de todas")): r = s.caso(f, t, **k); s.assertEqual(len(r), 1); s.assertIn(quer, r[0][2]["causa"])
    def test_rapido_nao_avisa(s): s.assertEqual(s.caso({"ia": 2}, 3), [])
    def test_uma_vez_por_pedido(s): v, l = V(); v.comeca(); v.pedido.ini -= 20; v.respondeu(); v.respondeu(); s.assertEqual(len(l), 1)

class Consumo(unittest.TestCase):
    G = 1e9
    def passa(s, seq, parado=600, **sit): v, l = V(**sit); v.ultimo = -parado; r = vigia.Recursos(8); v.recursos = r; [v.gasto(300.0 * i, p) for i, p in enumerate(seq, 1)]; return l
    def test_ram_alta_so_se_continuar(s):
        a, b = {"Jarvis": (1 * s.G, 0), "IA local": (4 * s.G, 0)}, {"Jarvis": (1 * s.G, 0)}; r = s.passa([a, a, a, a]); s.assertEqual([x[0] for x in r], ["RAM alta"]); s.assertIn("IA local", r[0][2]["causa"]); s.assertEqual(s.passa([a, a, b, a]), [])
    def test_ia_na_ram_de_proposito_nao_e_problema(s):
        a, b = {"Jarvis": (1 * s.G, 0), "IA local": (4 * s.G, 0)}, {"Jarvis": (5 * s.G, 0), "IA local": (4 * s.G, 0)}
        s.assertEqual(s.passa([a, a, a, a], ia_fica=True), []); s.assertEqual([x[0] for x in s.passa([b, b, b, b], ia_fica=True)], ["RAM alta"])
    def test_culpa_sai_do_que_entrou_na_conta(s):
        """A issue dizia "RAM 4,2 GB, quem mais segura é a IA local", só que a IA não estava nesses 4,2: a pessoa ia mexer no lugar errado."""
        p = {"Jarvis": (0.2 * s.G, 0), "IA local": (4.3 * s.G, 0), "voz da placa": (2.9 * s.G, 0), "ouvido e voz leve": (1.1 * s.G, 0)}; r = s.passa([p, p, p], ia_fica=True); s.assertIn("voz da placa", r[0][2]["causa"]); s.assertNotIn("IA local", r[0][2]["causa"]); s.assertIn("IA local 4.3", r[0][2]["numeros"]["Por parte"])
    def test_ram_que_e_so_dele(s):
        import psutil; p = mock.Mock(**{"memory_full_info.return_value": mock.Mock(uss=700), "memory_info.return_value": mock.Mock(rss=1000)}); s.assertEqual(vigia.so_dele(p), 700); p.memory_full_info.side_effect = psutil.AccessDenied(1); s.assertEqual(vigia.so_dele(p), 1000)
    def test_processador_parado(s): r = s.passa([{"Jarvis": (1e8, 0)}, {"Jarvis": (1e8, 900)}, {"Jarvis": (1e8, 1800)}]); s.assertEqual([x[0] for x in r], ["Processador alto parado"]); s.assertEqual(s.passa([{"Jarvis": (1e8, 0)}, {"Jarvis": (1e8, 20)}, {"Jarvis": (1e8, 40)}]), [])
    def test_placa_com_jogo(s): p = {"Jarvis": (1e8, 0)}; s.assertEqual([x[0] for x in s.passa([p, p], jogo=True, vram=3.4)], ["Placa de vídeo ocupada sem dever"]); s.assertEqual(s.passa([p, p], jogo=False, vram=3.4), []); s.assertEqual(s.passa([p, p], jogo=True, vram=3.4, modo="gpu"), [])
    def test_programa_que_ele_abriu_nao_e_ele(s):
        """O Edge do chat, o Spotify e o jogo abertos pelo Jarvis entravam na conta dele e viravam "Memória vazando" (0,18 -> 0,82 GB, sem vazamento nenhum)."""
        import psutil
        P = lambda pid, pai, nome, cmd="", mb=100: mock.Mock(pid=pid, **{"ppid.return_value": pai, "name.return_value": nome, "cmdline.return_value": cmd.split(), "memory_full_info.return_value": mock.Mock(uss=mb * 10**6), "memory_info.return_value": mock.Mock(rss=mb * 10**6), "cpu_times.return_value": mock.Mock(user=1.0, system=0.0)})
        eu = P(1, 0, "pythonw.exe", "jarvis.py", 150); fs = [P(2, 1, "pythonw.exe", "-c from multiprocessing.spawn import spawn_main", 800), P(3, 1, "python.exe", "app/voz_placa.py", 500), P(4, 1, "ollama.exe", "serve"), P(5, 4, "ollama_llama_server.exe", "", 3000), P(6, 4, "conhost.exe", "", 10),
            P(7, 1, "Jarvis-Launcher.exe", "Jarvis-Launcher.exe /chat", 40), P(8, 7, "msedgewebview2.exe", "", 200), P(9, 8, "msedgewebview2.exe", "", 300), P(10, 1, "msedge.exe", "--app=http://127.0.0.1:5/entrar", 100), P(11, 10, "msedge.exe", "--type=renderer", 200),
            P(12, 1, "Spotify.exe", "", 900), P(13, 12, "Spotify.exe", "", 900), P(14, 1, "arena.exe", "", 9000), P(15, 14, "python.exe", "mod.py", 700), P(16, 1, "msedge.exe", "--single-argument https://www.google.com", 700), P(17, 1, "Jarvis-Launcher.exe", "/atualizar", 40), P(18, 1, "python.exe", "leitura.py pdf", 60), P(19, 1, "node.exe", "servidor.js", 70), P(20, 19, "node.exe", "", 30)]
        eu.children.return_value = fs
        with mock.patch.object(psutil, "Process", lambda *a: eu), mock.patch.dict(vigia.MEUS, {19: "ferramentas do chat"}): r = {k: round(b / 1e6) for k, (b, _) in vigia.le_processos().items()}
        s.assertEqual(r, {"Jarvis": 150, "ouvido e voz leve": 800, "voz da placa": 500, "IA local": 3110, "janela do chat": 840, "ajudantes": 60, "ferramentas do chat": 100})
    def test_abrir_programa_de_verdade_nao_conta(s):
        p = subprocess.Popen(["ping", "-n", "20", "127.0.0.1"], stdout=subprocess.DEVNULL, creationflags=0x08000000)
        try: time.sleep(0.3); s.assertEqual(set(vigia.le_processos()) - {"ajudantes"}, {"Jarvis"})
        finally: p.kill(); p.wait()
    def test_vazando(s): s.assertEqual([x[0] for x in s.passa([{"Jarvis": (g * s.G, 0)} for g in (0.3, 0.4, 0.95)])], ["Memória vazando"])

class Travou(unittest.TestCase):
    def test_diz_quem_e_onde(s):
        para = threading.Event(); p = vigia.Pulsos(); pronto = threading.Event()
        def presa(): p.registra("a ilha", 20); pronto.set(); para.wait(5)
        threading.Thread(target=presa, daemon=True).start(); pronto.wait(2); time.sleep(0.05); t = time.time()
        s.assertEqual(p.confere(t + 10), []); p.visto = t + 20; r = p.confere(t + 25); s.assertEqual(r[0][0], "a ilha"); s.assertIn("(", r[0][2]); s.assertEqual(p.confere(t + 27), []); para.set()
    def test_pc_dormiu_nao_e_travada(s): p = vigia.Pulsos(); p.registra("x", 20); s.assertEqual(p.confere(time.time() + 3600), [])
    def test_a_ilha_bate_o_ponto(s):
        import ilha
        class F(ilha.Ilha):
            def _mostra(s, x): s.visivel = x
            def _envia(s): pass
        n = []
        with mock.patch.object(ilha, "PULSO", [lambda: n.append(1)]): i = F(); time.sleep(0.6)
        s.assertGreater(len(n), 2)

class Sessao(unittest.TestCase):
    def test_caiu(s):
        with tempfile.TemporaryDirectory() as d:
            a = pathlib.Path(d) / "s.json"; subprocess.run([sys.executable, "-c", f"import sys,os; sys.path.insert(0,r'{R}'); import vigia; x=vigia.Sessao(r'{a}'); x.abre('1.0',0); x.vivo('atendendo um pedido'); os._exit(1)"], check=False)
            r = vigia.Sessao(a).abre("1.1", 0); s.assertEqual((r["versao"], r["fazendo"]), ("1.0", "atendendo um pedido")); x = vigia.Sessao(a); x.arq.write_text(json.dumps({"ini": 100, "pid": 1}), "utf-8"); s.assertIsNone(x.abre("1.1", 200))  # o PC reiniciou depois: não é queda
            x.fecha(); s.assertIsNone(vigia.Sessao(a).abre("1.1", 0))

class Privacidade(unittest.TestCase):
    def setUp(s): p = mock.patch.dict(T._E, {"ligada": True, "fila": [], "vistos": set(), "frases": False}); p.start(); s.addCleanup(p.stop)
    def test_frase_so_com_o_segundo_sim(s):
        a = ("Mandou pro Spotify algo que não é música",); k = dict(area="entendeu errado", causa='procurou a música "festa da maria"', frase="bota a festa da maria"); T.sinal(*a, **k); s.assertNotIn("maria", json.dumps(T._E["fila"])); T._E["frases"] = True; T._E["vistos"].clear(); T.sinal(*a, **k); s.assertEqual(T._E["fila"][1]["frase"], "bota a festa da maria")
    def test_erro_no_vigia_nunca_atrapalha(s): v = vigia.Vigia(mock.Mock(side_effect=ValueError), norm, mock.Mock(side_effect=OSError)); v.comeca(); v.pedido.ini -= 50; v.respondeu(); v.entendeu("bota a ilha embaixo", [("tocar", {"busca": "ilha embaixo"})]); v.passa(); v.gasto()

@unittest.skipUnless(shutil.which("node") and (R / "site").exists(), "precisa do node")
class Servidor(unittest.TestCase):
    JS = "const {titulo,texto,registra}=require('./api/telemetria.js');const d=JSON.parse(process.argv[1]),log=[];const f=async(u,o)=>{if(o.body)log.push([o.method,JSON.parse(o.body)]);return{ok:true,status:200,json:async()=>o.method==='GET'?d.lista:{number:7}}};registra({id:d.id,versao:'1',windows:'w',eventos:[d.ev]},{fetcher:f,token:'t',repo:'a/b'}).then(()=>console.log(JSON.stringify(log)))"
    EV = {"tipo": "sinal", "sig": "aaaaaaaaaa", "nome": "Resposta demorou", "detalhe": "culpa: a IA", "area": "lento", "causa": "a IA pensando", "frase": "oi @fulano", "numeros": {"Total": "12 s | x"}}
    def roda(s, i="a" * 32, lista=()): p = subprocess.run(["node", "-e", s.JS, json.dumps({"id": i, "ev": s.EV, "lista": list(lista)})], cwd=R / "site", capture_output=True, text=True, encoding="utf-8"); s.assertEqual(p.returncode, 0, p.stderr[:500]); return json.loads(p.stdout)
    def test_issue_completa(s): b = s.roda()[0][1]; s.assertTrue(b["title"].startswith("[lento] Resposta demorou")); s.assertEqual(b["labels"], ["sinal", "lento"]); s.assertIn("**Causa provável:** a IA pensando", b["body"]); s.assertIn("| Total | 12 s   x |".replace("   ", " "), re.sub(" +", " ", b["body"])); s.assertIn("<!-- pcs:aaaaaaaa -->", b["body"])
    def test_conta_quantos_pcs(s):
        i = {"number": 3, "state": "open", "comments": 0, "title": "[lento] x · sig:aaaaaaaaaa", "body": "b\n<!-- pcs:aaaaaaaa -->"}; r = s.roda("b" * 32, [i]); s.assertEqual(r[0][1]["title"], "[lento] x · 2 PCs · sig:aaaaaaaaaa"); s.assertIn("pcs:aaaaaaaa,bbbbbbbb", r[0][1]["body"])
        r = s.roda("c" * 32, [{**i, "title": "[lento] x · 2 PCs · sig:aaaaaaaaaa", "body": "<!-- pcs:aaaaaaaa,bbbbbbbb -->"}]); s.assertIn("· 3 PCs ·", r[0][1]["title"]); s.assertNotIn("title", s.roda("a" * 32, [i])[0][1])
if __name__ == "__main__": unittest.main()
