"""Configurações que acompanham a conta: dois PCs de mentira, com o código de verdade do launcher e do servidor, trocando pela conta."""
import json, os, pathlib, re, shutil, socket, subprocess, tempfile, time, unittest, urllib.error, urllib.request
R = pathlib.Path(__file__).resolve().parent.parent; CSC = pathlib.Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"); FONTES = [R / "launcher" / f for f in ("Versao.cs", "Nucleo.cs", "Jogos.cs", "Clipes.cs", "Desempenho.cs", "Conta.cs", "Guardado.cs", "Rapido.cs", "JanelaChat.cs", "Moldura.cs", "Fluido.cs", "Janela.cs")]
class SemIr(urllib.request.HTTPRedirectHandler):
    def redirect_request(*a): return None

class PC:
    def __init__(s, t, nome): s.t, s.raiz = t, t.tmp / nome; s.nome = nome; (s.raiz / "app").mkdir(parents=True); (s.raiz / "dados").mkdir(); shutil.copy(R / "config.padrao.json", s.raiz / "app")
    def faz(s, *a, url=None):
        r = subprocess.run([str(s.t.exe), *a], capture_output=True, text=True, encoding="utf-8", timeout=40, env={**os.environ, "JARVIS_LAUNCHER_RAIZ": str(s.raiz), "JARVIS_LAUNCHER_PC": s.nome, "JARVIS_CONTA_URL": url or s.t.site.replace("localhost", "127.0.0.1"), "JARVIS_TELEMETRIA_URL": "http://127.0.0.1:9/"})
        if r.returncode or not r.stdout: raise AssertionError(r.stderr or "sem resposta")
        return json.loads(r.stdout)
    def cfg(s, **m):
        f = s.raiz / "dados" / "config.json"; c = json.loads(f.read_text("utf-8")) if f.exists() else {}
        if m: c.update(m); f.write_text(json.dumps(c, ensure_ascii=False), "utf-8")
        return c
    def notas(s, l=None):
        f = s.raiz / "dados" / "notas.json"
        if l is not None: f.write_text(json.dumps({"notas": [{"texto": t, "quando": q} for t, q in l], "apagadas": []}, ensure_ascii=False), "utf-8")
        return [n["texto"] for n in json.loads(f.read_text("utf-8"))["notas"]] if f.exists() else []

@unittest.skipUnless(CSC.exists() and all(f.exists() for f in FONTES) and shutil.which("node"), "precisa do compilador do Windows, do launcher e do node")
class Guardado(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_guarda_")); c.exe = c.tmp / "teste.exe"
        refs = "System.dll System.Core.dll System.Drawing.dll System.Windows.Forms.dll System.IO.Compression.dll System.IO.Compression.FileSystem.dll System.Management.dll System.Web.Extensions.dll System.Security.dll Microsoft.CSharp.dll".split()
        r = subprocess.run([str(CSC), "/nologo", "/target:exe", "/codepage:65001", "/main:GuardadoTeste", f"/out:{c.exe}", *(f"/r:{x}" for x in refs), *map(str, FONTES), str(R / "tests" / "guardado_teste.cs")], capture_output=True, text=True, encoding="cp850", errors="replace")
        if r.returncode: raise AssertionError(r.stdout)
        with socket.socket() as k: k.bind(("127.0.0.1", 0)); porta = k.getsockname()[1]
        c.site = f"http://localhost:{porta}"; c.no = subprocess.Popen(["node", str(R / "tests" / "conta_falsa.js"), "tudo", str(porta)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); c.no.stdout.readline()
    @classmethod
    def tearDownClass(c): c.no.kill(); c.no.wait(); c.no.stdout.close(); shutil.rmtree(c.tmp, ignore_errors=True)
    def pede(s, m, cam, corpo=None):
        q = urllib.request.Request((cam if cam.startswith("http") else s.site + cam).replace("//localhost", "//127.0.0.1"), method=m, data=None if corpo is None else json.dumps(corpo).encode(), headers={"Origin": s.site, "Content-Type": "application/json", "Cookie": "; ".join(f"{k}={v}" for k, v in s.pote.items())})
        try: x = urllib.request.build_opener(SemIr).open(q)
        except urllib.error.HTTPError as e: x = e
        with x: t = x.read().decode(); h = x.headers
        for c in h.get_all("Set-Cookie") or []: k, v = c.split(";")[0].split("=", 1); s.pote[k] = v
        return h.get("Location") or t
    def setUp(s):
        s.pote = {}; f = s.pede("GET", "/api/conta/ir?com=discord"); s.pede("GET", re.search(r'id=sim href="([^"]+)"', s.pede("GET", f))[1])
        n = s.id().split(".")[-1]; s.a, s.b = PC(s, f"{n}-A"), PC(s, f"{n}-B")
        for p in (s.a, s.b): s.pede("POST", "/api/conta/pc-ligar", {"codigo": p.faz("novo")})
    def tearDown(s): s.pede("POST", "/api/conta/apagar", {"certeza": "apagar"})
    def la(s): return {x["grupo"]: x for x in json.loads(s.pede("GET", "/api/conta/guardado"))}

    def test_nada_vai_sem_ligar(s):
        s.a.cfg(apelidos_apps={"arena": "Arena"}); s.a.notas([("Comprar ração", "2026-12-22T10:00")]); r = s.a.faz("ve"); s.assertEqual(r["r"], 200); s.assertFalse(r["algum"]); s.assertEqual(s.la(), {})
    def test_aparelho_novo_traz_tudo(s):
        s.a.cfg(apelidos_apps={"arena": "Arena", "zap": "WhatsApp"}, sites={"loja": "https://exemplo.com", "ruim": "calc.exe"}, atalhos_voz=[{"frase": "abre o chat", "teclas": "shift+tab"}], tema_ilha="claro", tamanho_ilha="enorme", spotify_client_id="NAO-VAI", microfone="NAO-VAI",
            jogos=[{"nome": "Arena", "pasta": r"C:\NAO-VAI\Arena", "origem": "Steam", "ativo": False, "manual": False}]); s.a.notas([("Comprar ração", "2026-12-22T10:00")])
        s.a.faz("liga", "falas,jogos,aparencia,notas"); s.assertEqual(set(s.la()), {"falas", "jogos", "aparencia", "notas"}); d = s.pede("GET", "/api/conta/dados"); s.assertNotIn("NAO-VAI", d); s.assertNotIn("calc.exe", d); s.assertNotIn("WhatsApp", d)  # "zap" já vem com o Jarvis
        s.b.cfg(apelidos_apps={"bate papo": "Discord"}, jogos=[{"nome": "ARENA", "pasta": r"D:\Jogos\Arena", "origem": "Steam", "ativo": True, "manual": False}]); s.b.notas([("Ligar pra Maria", "2026-12-21T09:00")]); antes = s.b.cfg()
        r = s.b.faz("ve"); s.assertTrue(all(x["Tem"] and not x["Ligado"] for x in r["s"].values())); s.assertEqual(s.b.cfg(), antes)  # só olhar não muda nada
        s.b.faz("traz", "falas,jogos,aparencia,notas"); c = s.b.cfg(); s.assertEqual(c["apelidos_apps"], {"bate papo": "Discord", "arena": "Arena"}); s.assertEqual(c["sites"], {"loja": "https://exemplo.com"}); s.assertEqual(c["atalhos_voz"], [{"frase": "abre o chat", "teclas": "shift+tab"}]); s.assertEqual((c["tema_ilha"], c["tamanho_ilha"]), ("claro", "enorme"))
        s.assertEqual((c["jogos"][0]["ativo"], c["jogos"][0]["pasta"]), (False, r"D:\Jogos\Arena")); s.assertEqual(s.b.notas(), ["Ligar pra Maria", "Comprar ração"])
        r = s.a.faz("ve")["s"]; s.assertTrue(r["falas"]["Difere"] and r["notas"]["Difere"]); s.assertFalse(r["aparencia"]["Difere"] or r["jogos"]["Difere"]); s.assertEqual(s.a.notas(), ["Comprar ração"])  # o que o B somou foi pra conta, e o A só avisa
    def test_mudou_nos_dois_a_pessoa_escolhe(s):
        s.a.cfg(tema_ilha="claro"); s.a.faz("liga", "aparencia"); s.b.cfg(tema_ilha="auto"); r = s.b.faz("liga", "aparencia")["s"]["aparencia"]; s.assertTrue(r["Difere"]); s.assertEqual(r["Pc"], s.a.nome); s.assertEqual(s.b.cfg()["tema_ilha"], "auto")
        s.b.faz("daqui", "aparencia"); s.assertEqual(s.la()["aparencia"]["pc"], s.b.nome); s.assertEqual(s.a.cfg()["tema_ilha"], "claro"); s.a.cfg(ilha=False); s.assertTrue(s.a.faz("ve")["s"]["aparencia"]["Difere"]); s.assertEqual(s.la()["aparencia"]["pc"], s.b.nome)
        s.a.faz("traz", "aparencia"); s.assertEqual((s.a.cfg()["tema_ilha"], s.a.cfg()["ilha"]), ("auto", True)); s.assertEqual(s.la()["aparencia"]["pc"], s.b.nome); s.a.cfg(tema_ilha="escuro"); s.a.faz("ve"); s.assertEqual(s.la()["aparencia"]["pc"], s.a.nome); q = s.la()["aparencia"]["quando"]; s.a.faz("ve"); s.assertEqual(s.la()["aparencia"]["quando"], q)  # sem mudança não regrava
    def test_jogo_que_so_o_outro_tem_continua(s):
        j = lambda n, at=True: {"nome": n, "pasta": "C:\\" + n, "origem": "Steam", "ativo": at, "manual": False}
        s.a.cfg(jogos=[j("Arena"), j("Corrida", False)]); s.a.faz("liga", "jogos"); s.assertTrue(s.b.faz("traz", "jogos")["s"]["jogos"]["Vazio"]); s.b.cfg(jogos=[j("Corrida"), j("Xadrez")]); s.assertTrue(s.b.faz("ve")["s"]["jogos"]["Difere"]); s.b.faz("traz", "jogos")  # trouxe antes de procurar os jogos: não perde a escolha
        s.assertEqual([x["ativo"] for x in s.b.cfg()["jogos"]], [False, True]); s.assertEqual(s.la()["jogos"]["itens"], 3); r = s.a.faz("ve")["s"]["jogos"]; s.assertFalse(r["Difere"]); s.assertEqual(s.la()["jogos"]["itens"], 3)
    def test_apagou_no_site_nao_volta_sozinho(s):
        s.a.notas([("Comprar ração", "2026-12-22T10:00")]); s.a.faz("liga", "notas"); s.pede("POST", "/api/conta/guardado-apaga", {"grupo": "notas"}); r = s.a.faz("ve"); s.assertTrue(r["s"]["notas"]["Apagado"]); s.assertFalse(r["algum"]); s.a.faz("ve"); s.assertEqual(s.la(), {}); s.assertEqual(s.a.notas(), ["Comprar ração"])
    def test_desligado_para_de_mandar(s):
        s.a.cfg(tema_ilha="claro"); s.a.faz("liga", "aparencia"); s.a.faz("desliga", "aparencia"); q = s.la()["aparencia"]; s.a.cfg(tema_ilha="auto"); s.a.faz("ve"); s.assertEqual(s.la()["aparencia"], q)
    def test_sem_internet_ou_sem_conta_nada_muda(s):
        s.a.cfg(tema_ilha="claro"); s.a.faz("liga", "aparencia"); s.b.cfg(tema_ilha="auto"); antes = s.b.cfg(); s.assertEqual(s.b.faz("traz", "aparencia", url="http://127.0.0.1:9")["r"], 0); s.assertEqual(s.b.cfg(), antes); s.b.faz("esquece"); s.assertEqual(s.b.faz("traz", "aparencia")["r"], 401); s.assertEqual(s.b.cfg(), antes)
    def test_arquivo_de_notas_estragado_nao_apaga_a_conta(s):
        s.a.notas([("Comprar ração", "2026-12-22T10:00")]); s.a.faz("liga", "notas"); f = s.a.raiz / "dados" / "notas.json"; f.write_text("{quebrado", "utf-8"); s.assertTrue(s.a.faz("ve")["s"]["notas"]["Ocupado"]); s.assertEqual(s.la()["notas"]["itens"], 1); s.assertEqual(f.read_text("utf-8"), "{quebrado")
if __name__ == "__main__": unittest.main()
