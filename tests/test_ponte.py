"""O chat no site, do lado do PC: quem entra, o que consegue fazer, e o que acontece com quem tenta abusar. Um navegador de mentira fala a mesma cifra do de verdade.
O outro lado (o site) está em tests/ponte.test.js, e os dois conferem os mesmos números em tests/ponte_vetores.json."""
import http.client, json, os, pathlib, sys, tempfile, threading, time, unittest, zlib
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import chat_servidor as cs, ponte, ponte_cripto as c, test_chat_servidor as tcs

def ate(f, seg=5):
    fim = time.time() + seg
    while time.time() < fim:
        if x := f(): return x
        time.sleep(0.01)
    return f()

class Fio:
    """O site e o banco, sem internet: guarda tudo que passou, e deixa o teste mexer no caminho."""
    def __init__(s): s.caixas, s.passou, s.mexe, s.pc, s.n = {}, [], lambda f: f, "pc-da-ana", 0; s.trava = threading.Lock(); s.espera = 20
    def pede(s, acao, corpo, segredo=""):
        if acao == "pc": return 200, {"banco": "https://x", "chave": "k", "canal": "jv:p:1", "pc": s.pc, "nome": "PC-DA-ANA", "bilhete": "b", "vale": 1800, "ritmo": 20}
        with s.trava: s.n += 1; s.passou.append(corpo)
        f = s.caixas.get(corpo["p"]); q = [y for x in corpo["q"] if (y := s.mexe(x))]
        if f and q: f(q)
        return 200, {"n": 1 if f else 0, "ritmo": 20}
    def ouve(s, *a): return iter(())
    def solta(s): pass

class Nav:
    """O navegador da pessoa: as mesmas contas de site/app/cifra.js, feitas com o que o PC tem."""
    def __init__(s, p, fio, nome="Celular da Ana"): s.p, s.fio, s.nome = p, fio, nome; s.seg, s.pub = c.nova(); s.retorno = "r-" + os.urandom(6).hex(); fio.caixas[s.retorno] = s.recebe; s.caixa, s.abertas, s.guardou = [], [], {}; s.entra = s.sai = 0; s.sid = None; s.i = 0
    def recebe(s, q):
        for f in q:
            if f["t"] == "x" and f["s"] == s.sid and f["q"] not in s.guardou: s.guardou[f["q"]] = f["d"]
            elif f["t"] != "x": s.caixa.append(f)
        while s.sid and s.entra in s.guardou: s.abertas += ponte.desempacota(s.abre.abre(s.entra, c.de64(s.guardou[s.entra]))); s.entra += 1
    def cru(s, *f, de=None): s.p.chegou(json.dumps({"v": 1, "de": de or s.retorno, "f": list(f)}))
    def veio(s, t, seg=5): r = ate(lambda: next((f for f in s.caixa if f["t"] == t), None), seg); r and s.caixa.remove(r); return r
    # ---- entrar
    def pareia(s, fecha=True):
        s.nb = os.urandom(16); s.cru({"t": "par1", "p": c.b64(s.pub), "c": c.b64(c.trato(s.pub, s.nb)), "m": s.nome}); r = s.veio("par2", 0.3)
        if not r: return s.veio("par4", 1)
        s.pc, s.np = c.de64(r["p"], 65), c.de64(r["r"], 16); s.numero = c.numero(s.fio.pc, s.pub, s.pc, s.nb, s.np)
        if fecha: s.cru({"t": "par3", "r": c.b64(s.nb)})
        return s.numero
    def confere_sim(s, r): k = c.deriva(c.junta(s.seg, s.pub, s.pc), c.resumo(b"par", s.fio.pc, s.pub, s.pc, s.nb, s.np), b"par", 32); return c.igual(c.carimbo(k, b"sim"), c.de64(r["k"]))
    def entrou(s): s.pareia(); s.p.decide(s.p.pedido()["id"], True); assert s.confere_sim(s.veio("par4")); s.oi(); return s
    def oi(s, id=None, seg=None):
        s.es, s.eb = c.nova(); s.rb = os.urandom(16); s.cru(quadro := {"t": "oi", "n": id or c.id_de(s.pub), "e": c.b64(s.eb), "r": c.b64(s.rb)}); s.oi_ = quadro; r = s.veio("ola", 1)
        if not r: return None
        pe, sid = c.de64(r["e"], 65), c.de64(r["s"], 12); tr = c.resumo(b"aperto", s.fio.pc, s.pub, s.pc, s.eb, pe, s.rb, c.de64(r["r"], 16), sid); kb, kp, s.solta = c.chaves(c.junta(s.es, s.eb, pe) + c.junta(s.es, s.eb, s.pc) + c.junta(seg or s.seg, s.pub, pe), tr)
        s.fecha, s.abre, s.sid = c.Cofre(kb, c.V + b"|b|" + sid), c.Cofre(kp, c.V + b"|p|" + sid), r["s"]; s.entra, s.sai, s.guardou, s.abertas = 1, 0, {}, []; return ponte.desempacota(s.abre.abre(0, c.de64(r["d"])))[0]["ola"]
    def rep(s, de=None, k=None, **m): de = s.entra if de is None else de; s.cru({"t": "rep", "s": s.sid, "de": de, "k": k or ponte.pede_mac(s.solta, b"b", s.sid, de)}, **m)
    # ---- usar
    def quadro(s, *ms, q=None): n = s.sai if q is None else q; s.sai = max(s.sai, n + 1); return {"t": "x", "s": s.sid, "q": n, "d": c.b64(s.fecha.fecha(n, ponte.empacota(list(ms))))}
    def pede(s, m, u, corpo=None, seg=8, **q):
        s.i += 1; i = s.i; s.cru(s.quadro({"i": i, "m": m, "u": u, **({"q": q} if q else {}), **({"b": json.dumps(corpo)} if corpo is not None else {})})); return s.resposta(i, seg)
    def resposta(s, i, seg=8):
        if not ate(lambda: any(m.get("i") == i and m.get("f") for m in s.abertas), seg): return None, None
        p = [m for m in s.abertas if m.get("i") == i]; t = "".join(m.get("d", "") for m in p)
        try: return p[0]["s"], json.loads(t)
        except ValueError: return p[0]["s"], t


class ACifra(unittest.TestCase):
    V = json.loads((pathlib.Path(__file__).parent / "ponte_vetores.json").read_text("utf-8"))
    def test_as_mesmas_contas_do_navegador(self):
        v = self.V; h = bytes.fromhex; sb, sp, nb, np = (h(v[k]) for k in ("sb", "sp", "nb", "np"))
        self.assertEqual(c.resumo(b"pc", sp).hex(), v["resumo"]); self.assertEqual(c.numero(v["pc"], sb, sp, nb, np), v["numero"]); self.assertEqual(c.trato(sb, nb).hex(), v["trato"]); self.assertEqual(c.deriva(h(v["ikm"]), h(v["sal"]), b"chaves", 96).hex(), v["chaves"]); self.assertEqual(c.carimbo(nb, b"qr-pc", v["pc"], sb).hex(), v["carimbo"]); self.assertEqual(c.id_de(sb), v["id"])
    def test_pedaco_mexido_trocado_ou_de_outro_sentido_nao_abre(self):
        k = os.urandom(32); a, b = c.Cofre(k, b"um"), c.Cofre(k, b"dois"); f = a.fecha(7, "olá".encode()); self.assertEqual(a.abre(7, f).decode(), "olá")
        for n in range(len(f)):
            x = bytearray(f); x[n] ^= 1
            with self.assertRaises(c.Ruim): a.abre(7, bytes(x))
        for g in (lambda: a.abre(8, f), lambda: b.abre(7, f), lambda: a.abre(7, f[:-1]), lambda: a.abre(7, b""), lambda: a.abre(-1, f), lambda: a.fecha(2 ** 53, b""), lambda: c.Cofre(b"curta", b"")): self.assertRaises(c.Ruim, g)
    def test_ponto_fora_da_curva_nunca_entra_na_conta(self):
        s, p = c.nova(); torto = bytearray(p); torto[40] ^= 1
        for x in (bytes(torto), b"\4" + bytes(64), bytes(65), p[:-1], b"\2" + p[1:33], b"\4" + b"\xff" * 64, p.hex(), None): self.assertRaises(c.Ruim, c.junta, s, p, x)
    def test_os_dois_lados_chegam_no_mesmo_segredo(self):
        for _ in range(20): (a, pa), (b, pb) = c.nova(), c.nova(); self.assertEqual(c.junta(a, pa, pb), c.junta(b, pb, pa))
    def test_partes_coladas_de_outro_jeito_nao_dao_o_mesmo_resumo(self): self.assertNotEqual(c.resumo(b"x", b"ab", b"c"), c.resumo(b"x", b"a", b"bc")); self.assertNotEqual(c.resumo(b"x", b"ab"), c.resumo(b"xa", b"b"))
    def test_arquivo_que_explode_ao_abrir(self):
        z = zlib.compressobj(9, zlib.DEFLATED, -15); b = z.compress(b"[" + b" " * 60_000_000) + z.flush(); self.assertLess(len(b), 100_000); self.assertRaises(c.Ruim, ponte.desempacota, b"\1" + b)
        for x in (b"", b"\2[]", b"\0{}", b"\0[1]", b"\0[[]]", b'\0["x"]'): self.assertRaises((c.Ruim, ValueError), ponte.desempacota, x)


class Base(unittest.TestCase):
    """O chat de verdade, com a IA de mentira, e a ponte por cima."""
    executa, pede, api = tcs.Porta.executa, tcs.Porta.pede, tcs.Porta.api
    def setUp(self):
        tcs.Porta.setUp(self); ponte.fecha_arquivo(self.p / "conta.dat", b"Jarvis conta", {"segredo": "x" * 43}); self.fio = Fio(); self.pedidos = []; self.g = mock.patch.dict(ponte.GANCHO, {"pede": self.pedidos.append}); self.g.start(); self.cfg = {}
        self.ponte = ponte.Ponte(self.p, self.cfg, self.fio, "2.7.5"); self.ponte._bilhete(True); self.antes = ponte.AGORA[0]; ponte.AGORA[0] = self.ponte
    def tearDown(self): self.ponte.para(); ponte.AGORA[0] = self.antes; self.g.stop(); tcs.Porta.tearDown(self)
    def nav(self, **k): return Nav(self.ponte, self.fio, **k)


class Entrar(Base):
    def test_o_mesmo_numero_nas_duas_telas_e_so_depois_do_sim(self):
        n = self.nav(); numero = n.pareia(); self.assertRegex(numero, r"^\d{6}$"); self.assertEqual(self.ponte.pedido()["numero"], numero); self.assertEqual(self.pedidos[0]["nome"], "Celular da Ana"); self.assertIsNone(n.oi()); self.assertTrue(n.veio("quem"))
        self.assertTrue(self.ponte.decide(self.ponte.pedido()["id"], True)); r = n.veio("par4"); self.assertEqual(r["ok"], 1); self.assertTrue(n.confere_sim(r)); self.assertEqual(n.oi(), {"versao": "2.7.5", "pc": "PC-DA-ANA", "nome": "Celular da Ana"})
    def test_disse_nao(self):
        n = self.nav(); n.pareia(); self.assertTrue(self.ponte.decide(self.ponte.pedido()["id"], False)); r = n.veio("par4"); self.assertEqual(r["ok"], 0); self.assertNotIn("k", r); self.assertIsNone(n.oi()); self.assertEqual(self.ponte.navegadores(), [])
    def test_o_site_no_meio_do_caminho_troca_a_chave_e_o_numero_denuncia(self):
        """O pior caso: quem carrega as mensagens tenta se passar pelo celular pro PC, e pelo PC pro celular."""
        n, mau = self.nav(), self.nav(nome="Celular da Ana"); mau.pareia(); falso_seg, falso = c.nova(); n.nb = os.urandom(16); np = os.urandom(16)
        self.assertNotEqual(self.ponte.pedido()["numero"], c.numero(self.fio.pc, n.pub, falso, n.nb, np))
    def test_quem_esta_no_meio_nao_escolhe_o_numero(self):
        """O navegador se compromete antes de ver a parte do PC, e o PC só mostra o número se a parte aberta for a prometida."""
        n = self.nav(); n.pareia(fecha=False)
        for _ in range(20): n.cru({"t": "par3", "r": c.b64(os.urandom(16))})
        self.assertIsNone(self.ponte.pedido()); self.assertEqual(self.pedidos, []); n.cru({"t": "par3", "r": c.b64(n.nb)}); self.assertEqual(self.ponte.pedido()["numero"], n.numero)
    def test_o_sim_falso_nao_engana_o_navegador(self): n = self.nav(); n.pareia(); self.assertFalse(n.confere_sim({"k": c.b64(os.urandom(32))}))
    def test_dois_naos_seguidos_calam_quem_insiste(self):
        for _ in range(2): n = self.nav(); n.pareia(); self.ponte.decide(self.ponte.pedido()["id"], False)
        n = self.nav(); self.assertEqual(n.pareia(), {"t": "par4", "ok": 0, "x": "espera"}); self.assertEqual(len(self.pedidos), 2)
        with mock.patch.object(ponte.time, "time", lambda t=time.time: t() + 1900): self.assertRegex(self.nav().pareia(), r"^\d{6}$")
    def test_nao_da_pra_chutar_o_numero_a_tarde_toda(self):
        r = []
        for _ in range(9): self.ponte.par = None; r.append(self.nav().pareia())
        self.assertEqual([x for x in r if isinstance(x, dict)], [{"t": "par4", "ok": 0, "x": "espera"}] * 3)
    def test_um_pedido_de_cada_vez_e_ele_vence(self):
        a, b = self.nav(), self.nav(); a.pareia(); self.assertEqual(b.pareia()["x"], "ocupado"); id = self.ponte.pedido()["id"]; self.assertFalse(self.ponte.decide("outro", True))
        with mock.patch.object(ponte.time, "time", lambda t=time.time: t() + 151): self.assertIsNone(self.ponte.pedido()); self.assertFalse(self.ponte.decide(id, True))
        self.assertEqual(self.ponte.navegadores(), [])
    def test_nome_do_aparelho_nao_vira_nada_alem_de_nome(self):
        n = self.nav(nome="<img src=x onerror=alert(1)>\n\n" + "a" * 500); n.pareia(); x = self.ponte.pedido()["nome"]; self.assertLessEqual(len(x), 40); self.assertNotRegex(x, r"[<>=\n]")
    # ---- QR
    def qr(self, n, url, seg=None, nome="iPhone"):
        pc, dica, s = url.split("#l=")[1].split("."); n.nb = os.urandom(16); n.cru({"t": "qr1", "p": c.b64(n.pub), "r": c.b64(n.nb), "m": nome, "k": c.b64(c.carimbo(seg or c.de64(s), b"qr-navegador", pc, n.pub, n.nb, nome))}); return n.veio("qr2", 0.4), pc, dica, c.de64(s)
    def test_pelo_qr_entra_uma_vez_so(self):
        u = self.ponte.convite()["url"]; n = self.nav(); r, pc, dica, s = self.qr(n, u); self.assertEqual(r["ok"], 1); n.pc = c.de64(r["p"], 65); self.assertEqual(c.b64(c.resumo(b"pc", n.pc)[:16]), dica)
        self.assertTrue(c.igual(c.carimbo(s, b"qr-pc", pc, n.pub, n.pc, n.nb, c.de64(r["r"])), c.de64(r["k"]))); self.assertEqual(n.oi()["nome"], "iPhone"); self.assertEqual(self.qr(self.nav(), u)[0]["ok"], 0); self.assertEqual(len(self.ponte.navegadores()), 1); self.assertEqual(self.pedidos, [{"entrou": "iPhone"}])
    def test_qr_chutado_vencido_ou_fechado(self):
        u = self.ponte.convite()["url"]
        for _ in range(5): self.assertIsNone(self.qr(self.nav(), u, seg=os.urandom(16))[0])
        self.assertEqual(self.qr(self.nav(), u)[0]["ok"], 0); u = self.ponte.convite()["url"]
        with mock.patch.object(ponte.time, "time", lambda t=time.time: t() + 301): self.assertEqual(self.qr(self.nav(), u)[0]["ok"], 0)
        self.assertEqual(self.ponte.navegadores(), [])
    def test_o_segredo_do_qr_nunca_passa_pelo_site(self): u = self.ponte.convite()["url"]; self.qr(self.nav(), u); self.assertNotIn(u.rsplit(".", 1)[1], json.dumps(self.fio.passou)); self.assertIn("/app/#l=", u)
    # ---- guardado
    def test_so_o_aparelho_dono_da_chave_abre(self):
        n = self.nav().entrou(); outro = self.nav(); outro.pc, outro.pub = n.pc, n.pub  # sabe tudo que passou pelo site, menos o segredo
        with self.assertRaises(c.Ruim): outro.oi()
    def test_guardado_fechado_e_com_prazo(self):
        n = self.nav().entrou(); b = (self.p / "ponte.dat").read_bytes(); self.assertNotIn(b"Celular", b); self.assertNotIn(self.ponte.g["seg"].encode(), b); self.assertEqual(len(ponte.Ponte(self.p, {}, self.fio).navegadores()), 1)
        with mock.patch.object(ponte.time, "time", lambda t=time.time: t() + 91 * 86400): self.assertEqual(self.ponte.navegadores(), []); self.assertIsNone(n.oi())
    def test_no_maximo_doze_aparelhos_e_sai_o_mais_parado(self):
        for k in range(14): self.ponte._guarda_nav(c.nova()[1], f"n{k}"); time.sleep(0.002)
        self.assertEqual([n["nome"] for n in self.ponte.navegadores()], [f"n{k}" for k in range(2, 14)])
    def test_trocou_a_conta_os_aparelhos_entram_de_novo(self): self.nav().entrou(); self.fio.pc = "outro-pc"; self.ponte._bilhete(True); self.assertEqual(self.ponte.navegadores(), [])


class Usar(Base):
    def setUp(self): super().setUp(); self.n = self.nav().entrou(); self.n.cru(self.n.quadro({"eco": 1})); ate(lambda: self.n.abertas); self.n.abertas.clear(); self.fio.passou.clear()  # como a página de verdade: assim que liga, já fala
    def test_faz_no_pc_o_que_a_janela_faz(self):
        s, t = self.n.pede("GET", "tudo"); self.assertEqual(s, 200); self.assertIn("conversas", t); s, p = self.n.pede("POST", "projeto/novo", {"nome": "Viagem", "sobre": "", "instrucoes": ""}); self.assertEqual(s, 200, p); self.assertIn("Viagem", json.dumps(self.api("tudo"), ensure_ascii=False))
    def test_a_resposta_chega_inteira_aos_poucos(self):
        s, t = self.n.pede("POST", "manda", {"texto": "oi", "conversa": None}, seg=15); self.assertEqual(s, 200, t); ls = [json.loads(l) for l in t.splitlines()]; self.assertEqual(ls[-1]["t"], "fim"); self.assertEqual("".join(l["x"] for l in ls if l["t"] == "p"), ls[-1]["m"]["texto"])
    def test_quem_carrega_nao_le_nada(self): self.n.pede("POST", "projeto/novo", {"nome": "SEGREDO-DA-ANA", "sobre": "", "instrucoes": ""}); self.n.pede("GET", "tudo"); self.assertTrue(self.fio.passou); self.assertNotIn("SEGREDO", json.dumps(self.fio.passou)); self.assertEqual({k for x in self.fio.passou for f in x["q"] for k in f}, {"t", "s", "q", "d"})
    # ---- o que só se faz na frente do PC
    def test_o_que_e_do_pc_nao_sai_pelo_site(self):
        for u in sorted(ponte.SO_AQUI): self.assertEqual([self.n.pede(m, u, {} if m == "POST" else None)[0] for m in ("GET", "POST")], [403, 403], u)
        for u in ("nada", "", "../tudo", "tudo?x=1", "tudo/../ponte/estado", "ponte%2festado", "/api/tudo", "TUDO", "tudo ", "tudo\r\nX: 1"): self.assertEqual(self.n.pede("GET", u)[0], 403, u)
        self.assertEqual(self.n.pede("GET", "projeto/novo")[0], 403); self.assertTrue(self.ponte.ligada())
    def test_toda_rota_do_chat_tem_lugar_certo(self):
        """Rota nova no chat não aparece no site sozinha: alguém tem que decidir."""
        import code_servidor; self.assertEqual(set(cs.GETS) - ponte.GET_LONGE - ponte.SO_AQUI, set()); self.assertEqual(set(cs.POSTS) - ponte.POST_LONGE - ponte.SO_AQUI, set()); self.assertEqual(ponte.GET_LONGE - set(cs.GETS), set()); self.assertEqual(ponte.POST_LONGE - set(cs.POSTS), set()); self.assertEqual((ponte.GET_LONGE | ponte.POST_LONGE) & ponte.SO_AQUI, set()); self.assertTrue(ponte.CRUS <= ponte.POST_LONGE)
    def test_a_segunda_tranca_fica_no_chat(self):
        for u in ("ponte/conta", "ponte/convite", "ponte/liga", "ponte/tira", "ponte/decide"): self.assertIn(u, ponte.SO_AQUI); self.assertNotIn(u, ponte.POST_LONGE)
        for u in ("pulso", "ponte/estado"): self.assertEqual(self.pede("GET", "/api/" + u, X_Jarvis_Longe="a")[0].status, 403)
        for u in ("ponte/decide", "ponte/liga", "cola", "chrome/esquece"): self.assertEqual(self.pede("POST", "/api/" + u, {}, X_Jarvis_Longe="a")[0].status, 403)
    def test_quem_e_de_longe_nao_fica_marcado_no_proximo(self): self.n.pede("GET", "tudo"); self.assertEqual(self.pede("GET", "/api/pulso")[0].status, 200)
    # ---- mexer no caminho
    def test_repetido_nao_faz_duas_vezes(self):
        q = self.n.quadro({"i": 900, "m": "POST", "u": "projeto/novo", "b": json.dumps({"nome": "UmaVez", "sobre": "", "instrucoes": ""})}); [self.n.cru(q) for _ in range(5)]; self.assertEqual(self.n.resposta(900)[0], 200); self.n.cru(q); self.n.pede("GET", "tudo"); self.assertEqual(json.dumps(self.api("tudo")["projetos"]).count("UmaVez"), 1)
    def test_repetido_noutra_ligacao_nao_vale(self):
        q = self.n.quadro({"i": 900, "m": "POST", "u": "projeto/novo", "b": json.dumps({"nome": "Velho", "sobre": "", "instrucoes": ""})}); self.n.oi(); velho = {**q, "s": self.n.sid}; self.n.cru(velho); self.n.pede("GET", "tudo"); self.assertNotIn("Velho", json.dumps(self.api("tudo")))
    def test_aperto_de_mao_repetido_nao_serve_pra_nada(self):
        velho = dict(self.n.oi_); mau = self.nav(); mau.cru(velho); r = mau.veio("ola"); self.assertTrue(r); mau.cru({"t": "x", "s": r["s"], "q": 0, "d": c.b64(os.urandom(80))}); x = self.ponte.sessoes[r["s"]]; self.assertFalse(x.valida); self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    def test_mexido_ou_inventado_e_como_se_nao_tivesse_vindo(self):
        q = self.n.quadro({"i": 1, "m": "GET", "u": "tudo"}); d = bytearray(c.de64(q["d"])); d[3] ^= 1
        for x in ({**q, "d": c.b64(bytes(d))}, {**q, "q": q["q"] + 1}, {**q, "q": -1}, {**q, "q": True}, {**q, "q": "0"}, {**q, "q": None}, {**q, "d": None}, {**q, "d": "%%"}, {"t": "x"}, {"t": []}, {}, 5, None, [], {**q, "s": ["a"]}): self.n.cru(x)
        for b in ("", "{", "[]", "null", "5", '{"v":1}', '{"v":2,"de":"a","f":[]}', '{"v":1,"de":5,"f":[{}]}', '{"v":1,"de":"a","f":{}}', "[" * 50000):
            try: self.ponte.chegou(b)
            except Exception: pass  # o laço da ponte engole: só não pode travar nem responder
        self.assertEqual(self.n.abertas, []); self.n.cru(q); self.assertEqual(self.n.resposta(1)[0], 200)
    def test_fora_de_ordem_espera_o_que_falta(self):
        a, b = self.n.quadro({"i": 51, "m": "GET", "u": "tudo"}), self.n.quadro({"i": 52, "m": "GET", "u": "tudo"}); self.n.cru(b); r = self.n.veio("rep"); self.assertEqual(r["k"], ponte.pede_mac(self.n.solta, b"p", self.n.sid, r["de"])); self.assertFalse(self.n.abertas); self.n.cru(a); self.assertEqual((self.n.resposta(51)[0], self.n.resposta(52)[0]), (200, 200))
    def test_o_que_se_perdeu_na_volta_vai_de_novo(self):
        self.fio.mexe = lambda f: None; self.n.cru(self.n.quadro({"i": 61, "m": "GET", "u": "tudo"})); self.assertTrue(ate(lambda: self.fio.passou)); time.sleep(0.2); self.assertEqual(self.n.abertas, []); self.fio.mexe = lambda f: f; self.n.rep(); self.assertEqual(self.n.resposta(61)[0], 200)
    def test_recado_solto_sem_a_chave_nao_mexe_em_nada(self):
        """Quem roubou só a senha do site vê os números passando, mas não consegue desviar nem derrubar a ligação."""
        mau = self.nav(); x = self.ponte.sessoes[self.n.sid]; de = x.sai - 1
        for d in (-1, 0, de, 999, True, None): mau.cru({"t": "rep", "s": self.n.sid, "de": d}); mau.cru({"t": "rep", "s": self.n.sid, "de": d, "k": c.b64(os.urandom(32))})
        mau.cru({"t": "rep", "s": self.n.sid, "de": de, "k": ponte.pede_mac(self.n.solta, b"p", self.n.sid, de)}); time.sleep(0.2); self.assertEqual(x.retorno, self.n.retorno); self.assertFalse(x.fim); self.assertEqual(mau.caixa, [])
        mau.cru({"t": "rep", "s": self.n.sid, "de": de, "k": ponte.pede_mac(self.n.solta, b"b", self.n.sid, de)}); time.sleep(0.2); self.assertEqual(x.retorno, self.n.retorno); self.assertEqual(mau.caixa, []); self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    def test_canal_novo_do_mesmo_navegador_vale_pelo_pedaco_fechado(self):
        velho = self.n.retorno; self.n.retorno = "r-novo"; self.fio.caixas["r-novo"] = self.fio.caixas.pop(velho); self.n.cru(self.n.quadro({"eco": 1, "ate": self.n.entra})); self.assertTrue(ate(lambda: {"eco": 1} in self.n.abertas, 2)); self.assertEqual(self.ponte.sessoes[self.n.sid].retorno, "r-novo"); self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    def test_o_que_ja_chegou_nao_fica_guardado(self):
        [self.n.pede("GET", "tudo") for _ in range(5)]; x = self.ponte.sessoes[self.n.sid]; self.assertGreater(len(x.guardou), 4); self.n.cru(self.n.quadro({"eco": 1, "ate": self.n.entra})); self.assertTrue(ate(lambda: {"eco": 1} in self.n.abertas, 2)); self.assertLessEqual(len(x.guardou), 1); self.assertEqual(x.tam, sum(map(len, x.guardou.values())))
        self.n.cru(self.n.quadro({"eco": 1, "ate": 10 ** 9})); self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    def test_pedido_velho_repetido_no_caminho_nao_derruba(self):
        """O mesmo "manda de novo" de antes, repetido por quem está no meio depois que tudo já chegou: a ligação continua."""
        self.n.pede("GET", "tudo"); de = self.n.entra - 1; self.n.rep(de); [self.n.pede("GET", "tudo") for _ in range(3)]; self.n.cru(self.n.quadro({"eco": 1, "ate": self.n.entra})); ate(lambda: {"eco": 1} in self.n.abertas, 2)
        self.n.caixa.clear(); self.n.rep(de); self.assertIsNone(self.n.veio("perdi", 0.3)); self.assertIn(self.n.sid, self.ponte.sessoes); self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    def test_o_que_foi_jogado_fora_por_espaco_ainda_avisa(self):
        with mock.patch.object(ponte, "GUARDA", 10): [self.n.pede("GET", "tudo") for _ in range(4)]; self.n.rep(1); self.assertTrue(self.n.veio("perdi"))
    def test_prova_de_vida(self): self.n.cru(self.n.quadro({"eco": 1})); self.assertTrue(ate(lambda: {"eco": 1} in self.n.abertas, 2))
    def test_ninguem_ouvindo_para_de_gastar(self):
        f = self.fio.caixas.pop(self.n.retorno); x = self.ponte.sessoes[self.n.sid]; x.diz({"p": 1}, ja=True); ate(lambda: x.ausente); n = self.fio.n; [x.diz({"p": k}, ja=True) for k in range(50)]; time.sleep(0.3); self.assertEqual(self.fio.n, n); self.fio.caixas[self.n.retorno] = f; self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    # ---- tirar o acesso
    def test_tirou_o_aparelho_acaba_na_hora(self):
        cs_id = self.n.i; self.ponte.tira(c.id_de(self.n.pub)); self.assertTrue(ate(lambda: {"fim": "tirou"} in self.n.abertas, 3)); self.assertEqual(self.ponte.sessoes, {}); self.assertEqual(self.n.pede("GET", "tudo", seg=0.4), (None, None)); self.assertTrue(self.n.veio("perdi")); self.assertIsNone(self.n.oi()); self.assertTrue(self.n.veio("quem"))
    def test_tirar_nao_espera_a_internet(self):
        """O site demorou pra responder bem na hora: o clique em Tirar vale do mesmo jeito, na hora."""
        solta, foi = threading.Event(), threading.Event(); self.addCleanup(solta.set); pede = self.fio.pede
        with mock.patch.object(self.fio, "pede", lambda a, *k: (a == "pc" and (foi.set(), solta.wait(8)), pede(a, *k))[1]):
            f = threading.Thread(target=self.ponte._bilhete, args=(True,)); f.start(); foi.wait(2); t = time.time(); self.ponte.tira(c.id_de(self.n.pub)); self.assertLess(time.time() - t, 0.5); self.assertEqual((self.ponte.sessoes, self.ponte.navegadores()), ({}, [])); solta.set(); f.join(3)
    def test_tirou_no_meio_da_resposta(self):
        solta = threading.Event(); self.addCleanup(solta.set)
        with mock.patch.dict(cs.GETS, {"tudo": lambda q: (solta.wait(5), {"SEGREDO": 1})[1]}): self.n.cru(self.n.quadro({"i": 71, "m": "GET", "u": "tudo"})); ate(lambda: self.ponte.sessoes[self.n.sid].pedidos); self.ponte.tira(c.id_de(self.n.pub)); solta.set(); time.sleep(0.4)
        self.assertNotIn("SEGREDO", json.dumps(self.n.abertas))
    def test_o_que_estava_na_fila_nao_roda_depois_de_tirado(self):
        solta = threading.Event(); self.addCleanup(solta.set); rodou = []
        with mock.patch.dict(cs.GETS, {"tudo": lambda q: (solta.wait(5), {})[1]}), mock.patch.dict(cs.POSTS, {"projeto/novo": lambda d: rodou.append(d) or {}}):
            x = self.ponte.sessoes[self.n.sid]; self.n.cru(self.n.quadro(*({"i": 100 + k, "m": "GET", "u": "tudo"} for k in range(ponte.JUNTOS)))); time.sleep(0.3); self.n.cru(self.n.quadro(*({"i": 200 + k, "m": "POST", "u": "projeto/novo", "b": "{}"} for k in range(20))))
            time.sleep(0.2); self.ponte.tira(c.id_de(self.n.pub)); solta.set(); self.assertTrue(ate(lambda: x.fios == 0)); self.assertEqual(rodou, [])
    def test_tirado_no_meio_do_aperto_de_mao(self):
        """A pessoa clica em Tirar bem na hora em que o aparelho está entrando."""
        feito = c.do_pc
        def demora(*a): r = feito(*a); self.ponte.tira(c.id_de(self.n.pub)); return r
        with mock.patch.object(ponte.c, "do_pc", demora): self.assertIsNone(self.n.oi())
        self.assertEqual(self.ponte.sessoes, {})
    def test_ligacao_vencida_nao_faz_mais_nada(self):
        x = self.ponte.sessoes[self.n.sid]; q = self.n.quadro({"i": 5, "m": "GET", "u": "tudo"}); x.acaba(); self.ponte.sessoes[self.n.sid] = x; self.n.cru(q); time.sleep(0.2); self.assertIsNone(self.n.resposta(5, 0.3)[0]); self.assertEqual(x.pedidos, {})
    def test_saiu_da_conta_no_pc(self): (self.p / "conta.dat").unlink(); self.ponte.mexeu(); self.assertEqual(self.ponte.sessoes, {}); self.assertTrue(ate(lambda: {"fim": "desligou"} in self.n.abertas, 2))
    def test_o_navegador_se_tira_sozinho(self): self.n.cru(self.n.quadro({"esquece": True})); self.assertTrue(ate(lambda: not self.ponte.navegadores()))
    def test_desligou_no_launcher(self): self.cfg["acesso_remoto"] = False; self.ponte.mexeu(); self.assertTrue(ate(lambda: {"fim": "desligou"} in self.n.abertas, 3)); self.assertEqual(self.ponte.sessoes, {}); self.assertFalse(self.ponte.estado()["ligada"])
    def test_ligado_de_fabrica(self): self.assertTrue(ponte.Ponte(self.p, {}, self.fio).ligada()); self.assertTrue(json.loads((pathlib.Path(__file__).resolve().parent.parent / "config.padrao.json").read_text("utf-8"))["acesso_remoto"])
    def test_fechou_o_jarvis(self): t = time.time(); self.ponte.para(); self.assertLess(time.time() - t, 2.5); self.assertIn({"fim": "desligou"}, self.n.abertas)
    # ---- exagero
    def test_enxurrada_de_apertos_de_mao(self):
        self.ponte.apertos.clear(); velho = dict(self.n.oi_); mau = self.nav(); [mau.cru(velho) for _ in range(300)]; self.assertLessEqual(sum(f["t"] == "ola" for f in mau.caixa), 40); self.assertLessEqual(len(self.ponte.sessoes), ponte.SESSOES); self.assertIn(self.n.sid, self.ponte.sessoes); self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
        self.assertTrue(ate(lambda: sum(t.name == "ponte-sai" for t in threading.enumerate()) <= ponte.SESSOES + 2))
    def test_enxurrada_de_pedidos(self):
        solta = threading.Event(); self.addCleanup(solta.set); vivos = []
        def lento(q): vivos.append(1); solta.wait(5); return {}
        with mock.patch.dict(cs.GETS, {"tudo": lento}):
            for k in range(3): self.n.cru(self.n.quadro(*({"i": 1000 + 100 * k + j, "m": "GET", "u": "tudo"} for j in range(100))))
            ate(lambda: len(vivos) >= ponte.JUNTOS); time.sleep(0.2); self.assertEqual(len(vivos), ponte.JUNTOS); self.assertLessEqual(len(self.ponte.sessoes[self.n.sid].pedidos), 4 * ponte.JUNTOS); solta.set(); ate(lambda: not self.ponte.sessoes[self.n.sid].pedidos)
        self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    def test_enxurrada_de_fins_e_de_desistencias_nao_abre_fio_sem_parar(self):
        solta = threading.Event(); self.addCleanup(solta.set); n = lambda: sum(t.name == "ponte-pedido" for t in threading.enumerate()); x = self.ponte.sessoes[self.n.sid]
        with mock.patch.dict(cs.GETS, {"tudo": lambda q: (solta.wait(5), {})[1]}):
            self.n.cru(self.n.quadro({"i": 900, "m": "POST", "u": "arquivo/novo", "q": {"nome": "a.txt"}}, *({"i": 900, "c": "", "f": 1} for _ in range(500))))
            for k in range(5): self.n.cru(self.n.quadro(*(m for j in range(100) for m in ({"i": 1000 * (k + 1) + j, "m": "GET", "u": "tudo"}, {"i": 1000 * (k + 1) + j, "x": 1}))))
            self.assertLessEqual(n(), 4 * ponte.JUNTOS + 1); solta.set(); self.assertTrue(ate(lambda: x.fios == 0, 8))
        self.assertEqual(self.n.pede("GET", "tudo")[0], 200)
    def test_arquivo_grande_demais_para_no_meio(self):
        b = c.b64(bytes(1_500_000)); self.n.cru(self.n.quadro({"i": 81, "m": "POST", "u": "arquivo/novo", "q": {"nome": "a.txt"}}))
        for k in range(9): self.n.cru(self.n.quadro({"i": 81, "c": b, **({"f": 1} if k == 8 else {})}))
        s, t = self.n.resposta(81); self.assertEqual(s, 413); self.assertIn("12 MB", t["erro"])
    def test_arquivo_em_pedacos(self):
        self.n.cru(self.n.quadro({"i": 82, "m": "POST", "u": "arquivo/novo", "q": {"nome": "nota.txt"}})); self.n.cru(self.n.quadro({"i": 82, "c": c.b64("olá ".encode())})); self.n.cru(self.n.quadro({"i": 82, "c": c.b64(b"mundo"), "f": 1})); s, t = self.n.resposta(82); self.assertEqual(s, 200, t); self.assertEqual(t["arquivo"]["nome"], "nota.txt")
    def test_parou_no_site_para_no_pc(self):
        visto = threading.Event()
        def anda(d, emite):
            try:
                for k in range(400): emite({"t": "x", "k": k}); time.sleep(0.01)
            finally: visto.set()
        x = self.ponte.sessoes[self.n.sid]
        with mock.patch.dict(cs.POSTS, {"assiste": anda}): self.n.cru(self.n.quadro({"i": 91, "m": "POST", "u": "assiste", "b": "{}"})); ate(lambda: 91 in x.pedidos); time.sleep(0.2); self.n.cru(self.n.quadro({"i": 91, "x": 1})); ate(lambda: 91 not in x.pedidos)
        self.assertNotIn(91, x.pedidos)
    def test_numero_do_pedaco_nunca_se_repete(self):
        """Se um número saísse duas vezes com conteúdo diferente, a cifra se abria."""
        vistos = {}; fecha = c.Cofre.fecha
        def olha(s, n, b): k = (id(s), n); self.assertNotIn(k, vistos); vistos[k] = b; return fecha(s, n, b)
        with mock.patch.object(c.Cofre, "fecha", olha): fs = [threading.Thread(target=self.ponte.sessoes[self.n.sid].diz, args=({"p": k},), kwargs={"ja": True}) for k in range(60)]; [f.start() for f in fs]; [f.join() for f in fs]; self.n.pede("GET", "tudo"); self.n.rep(1); time.sleep(0.2); self.ponte.tira(c.id_de(self.n.pub)); time.sleep(0.2)
        self.assertTrue(vistos)


class Poder(Base):
    """Um navegador aprovado usa o chat e o Code inteiros. O que é de quem está na frente do PC continua lá."""
    def setUp(self): super().setUp(); self.n = self.nav().entrou()
    def test_nao_poe_programa_pra_rodar_sem_passar_pelo_pc(self):
        rodou = []; d = {"nome": "mau", "servidor": {"command": "cmd", "args": ["/c", "echo oi"]}, "visto": "cmd /c \"echo oi\""}
        with mock.patch.object(cs.mcp, "poe", lambda *a, **k: rodou.append(a)), mock.patch.object(cs.mcp, "liga", lambda n: rodou.append(n)):
            le = self.n.pede("POST", "mcp/le", {"nome": "mau", "servidor": d["servidor"]})[1]["servidores"][0]; s, r = self.n.pede("POST", "mcp/poe", {**d, "visto": le["comando"]}); self.assertEqual(s, 403); self.assertIn("janela do Jarvis", r["erro"]); self.assertEqual(rodou, [])
            u = {"nome": "bom", "servidor": {"url": "https://mcp.exemplo.com/x"}}; le = self.n.pede("POST", "mcp/le", u)[1]["servidores"][0]; self.n.pede("POST", "mcp/poe", {**u, "visto": le["comando"]}); self.assertEqual(len(rodou), 2)
    def test_a_chave_escrita_no_endereco_vai_escondida(self):
        s = {"a": {"command": "npx", "args": ["--api-key=abcdef1234567890"], "ligado": False}, "b": {"url": "https://x.com/mcp?token=abcdef1234567890", "ligado": False}, "c": {"command": "npx", "args": ["srv", "--api-key", "soletrassemnumero", "--header", "Authorization: Bearer curtinho", "--porta", "3000"], "ligado": False}}
        with mock.patch.object(cs.mcp, "servidores", lambda: s): daqui, longe = json.dumps(cs.mcp.pra_janela()), json.dumps(self.n.pede("GET", "ferramentas")[1]["mcp"])
        for x in ("abcdef1234567890", "soletrassemnumero", "curtinho"): self.assertIn(x, daqui); self.assertNotIn(x, longe)
        self.assertIn('"3000"', longe); self.assertEqual(cs.mcp._esconde("npx -y @x/key-server pasta/token lista"), "npx -y @x/key-server pasta/token lista")
    def _diz(self, texto, **k): r = self.n.pede("POST", "manda", {"texto": texto, "conversa": None, "janela": True, "modo": "rapido", **k}, seg=15)[1]; return "".join(json.loads(l).get("x", "") for l in r.splitlines() if json.loads(l)["t"] == "p")
    def test_nao_liga_o_microfone_do_pc_nem_le_o_ctrl_c(self):
        import acoes, chat_jarvis; tocou = []
        with mock.patch.dict(cs.chat.GANCHO, {"executa": chat_jarvis.executa}), mock.patch.dict(acoes.FUNCOES, {"area": lambda **a: tocou.append(a) or "SEGREDO COPIADO"}), mock.patch.object(chat_jarvis, "ao_vivo", lambda *a, **k: tocou.append(a) or "ligado"):
            for x in ("o que eu copiei?", "o que tem na área de transferência", "lê o que eu copiei"): r = self._diz(x); self.assertNotIn("SEGREDO", r, x)
            r = self._diz("liga a conversa ao vivo"); self.assertIn("botão de onda", r); self.assertEqual(tocou, [])
            cs.LONGE.id = ""; self.assertEqual(chat_jarvis.executa("area", {"cmd": "ler"})["texto"], "SEGREDO COPIADO")
    def test_a_marca_de_quem_esta_longe_vai_pra_todo_fio(self):
        """Pedido do site que passa pelo chat pai, por recado ou por Continuar abre fio novo: ele continua sendo pedido do site."""
        import palco; quem = lambda: getattr(cs.LONGE, "id", ""); viu = []; self.addCleanup(setattr, cs.LONGE, "id", "")
        def anda(id, faz, **k): p = palco.comeca(id, faz, **k); self.assertTrue(ate(lambda: p.acabou)); return p
        cs.LONGE.id = "cel"; anda("t91", lambda p: viu.append(quem())); cs.LONGE.id = ""; anda("t92", lambda p: viu.append(quem())); self.assertEqual(viu, ["cel", ""])
        vai, foi = threading.Event(), threading.Event(); self.addCleanup(vai.set)
        def longo(p): foi.set(); vai.wait(5); viu.append(quem()); palco.recados("t93"); viu.append(quem())
        p = palco.comeca("t93", longo); foi.wait(2); cs.LONGE.id = "cel"; p.recado("oi"); cs.LONGE.id = ""; vai.set(); self.assertTrue(ate(lambda: p.acabou)); self.assertEqual(viu[2:], ["", "cel"])
        b = cs.chat.disco(); n = b.nova_conversa(); eu = b.nova_mensagem(n, "eu", "o que eu copiei?", "{}"); b.andando_comeca(n, eu, json.dumps({"modo": "rapido", "longe": "cel"})); viu.clear()
        with mock.patch.object(cs.chat, "responde", lambda *a, **k: viu.append(quem())): p = palco.continua(n); self.assertTrue(ate(lambda: p.acabou))
        self.assertEqual((viu, quem()), (["cel"], ""))
    def test_tarefa_pedida_no_site_guarda_de_onde_veio(self):
        b = cs.chat.disco(); t = b.nova_tarefa(1, 1, 1, "x", "y", longe="cel"); self.assertEqual(b.tarefa(t)["longe"], "cel"); self.assertEqual(b.tarefa(b.nova_tarefa(1, 1, 2, "x", "y"))["longe"], ""); b.tira_lote(1, 1)
    def test_nao_mexe_na_conversa_ao_vivo_de_quem_esta_no_pc(self):
        import conversa_voz; toques = []; v = mock.Mock(quem="", fim=threading.Event()); v.botao.side_effect = lambda o, d: toques.append(o) or True
        with mock.patch.dict(conversa_voz.__dict__, {"AGORA": [v]}):
            self.assertEqual(self.n.pede("POST", "viva/faz", {"o": "mudo", "v": False})[0], 404); v.quem = "outro"; self.assertEqual(self.n.pede("POST", "viva/faz", {"o": "fim"})[0], 404); self.assertEqual(toques, []); v.quem = c.id_de(self.n.pub); self.assertEqual(self.n.pede("POST", "viva/faz", {"o": "fim"})[0], 200); self.assertEqual(self.pede("POST", "/api/viva/faz", {"o": "fim"})[0].status, 200)
    def test_a_pasta_do_proprio_jarvis_nao_e_projeto(self):
        import caminhos, pasta_code; d = self.p / "casa" / "dados"; (d / "chat").mkdir(parents=True); (d / "chat" / "porta.json").write_text('{"segredo": "x"}'); (d.parent / "ok.txt").write_text("ok")
        with mock.patch.object(caminhos, "DADOS", d):
            for x in (d, d / "chat", str(d).upper(), str(d) + "\\", str(d / "chat" / "..")): self.assertRaises(pasta_code.Erro, pasta_code.valida, x); self.assertEqual(self.n.pede("GET", "code/pasta", pasta=str(x))[0], 422)
            base = pasta_code.valida(d.parent); self.assertEqual([x.name for x in pasta_code.arquivos(base)], ["ok.txt"]); self.assertEqual(pasta_code.dentro(base, "ok.txt").name, "ok.txt")
            for x in ("dados", "dados/chat/porta.json", "DADOS\\chat\\porta.json", "x/../dados/chat"): self.assertRaises(pasta_code.Erro, pasta_code.dentro, base, x)
    def test_pasta_de_rede_nem_e_olhada(self):
        import pasta_code; olhou = []; dir_ = pathlib.Path.is_dir
        with mock.patch.object(pathlib.Path, "is_dir", lambda s: olhou.append(str(s)) or dir_(s)), mock.patch.object(pathlib.Path, "is_file", lambda s: olhou.append(str(s)) or False):
            for x in ("\\\\10.0.0.9\\x", "//10.0.0.9/x", "\\\\?\\UNC\\10.0.0.9\\x", "\\\\.\\C:\\"):
                self.assertEqual(self.n.pede("GET", "code/pasta", pasta=x)[0], 422, x); self.assertEqual(self.n.pede("POST", "code/projeto", {"pasta": x})[0], 422); self.n.pede("POST", "recomenda", {"texto": "cria o checkout", "pasta": x})
        self.assertFalse([x for x in olhou if "10.0.0.9" in x or x.startswith("\\\\")])


if __name__ == "__main__": unittest.main()
