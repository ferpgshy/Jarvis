"""A porta do chat: quem não é a janela do Jarvis não entra, e a janela consegue fazer tudo. Sem internet e sem modelo."""
import http.client, json, pathlib, shutil, sys, tempfile, threading, time, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import cerebro, chat, chat_servidor as cs, fontes, web
from ollama_falso import Falso


class Porta(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()); self.q = Falso("Beleza."); self.salvo = {}; self.links = []; self.feito = []
        self.ps = [mock.patch.object(cerebro, "OLLAMA", self.q.url), mock.patch.object(cerebro, "_subir_ollama", lambda c=None: True), mock.patch.object(cerebro, "_rebaixar", lambda p: None), mock.patch.object(cerebro, "usa_gpu", lambda c: True), mock.patch.object(chat, "_PASTA", [self.p]), mock.patch.object(web, "PASTA", [self.p / "buscas"]), mock.patch.object(chat, "DISCO", [None]), mock.patch.object(chat, "TEMP", [None]),
                   mock.patch.object(chat, "CFG", {"cerebro": "local", "modelo_local": "qwen3.5:4b"}), mock.patch.dict(chat.GANCHO, {"executa": self.executa, "ouve": lambda: "falei isso"}), mock.patch.object(cs.caminhos, "salvar_config", lambda **k: self.salvo.update(k)), mock.patch.object(cs.webbrowser, "open", self.links.append),
                   mock.patch.object(fontes, "pesquisa_mais", lambda *a, **k: []), mock.patch.object(fontes, "pesquisa", lambda *a, **k: ([], True)), mock.patch.dict(cs._E, {"srv": None, "porta": 0, "segredo": "", "bilhetes": {}, "abrir": None, "pulsos": 0.0})]
        [p.start() for p in self.ps]; self.porta = cs.ligar(); self.cookie = None; r, _ = self.pede("GET", cs.endereco().split(str(self.porta), 1)[1]); self.assertEqual(r.status, 303); self.cookie = r.getheader("Set-Cookie").split(";")[0]; self.bruto = r.getheader("Set-Cookie")
    def tearDown(self):
        cs.desligar(); [b[0].fecha() for b in (chat.DISCO, chat.TEMP) if b[0]]; [p.stop() for p in self.ps]; self.q.fecha(); shutil.rmtree(self.p, ignore_errors=True)
    def executa(self, a, g, ok):
        self.feito.append((a, g, ok)); return {"ok": True} if a == "_desfaz" else {"pergunta": "Desligar, confirma?"} if not ok and a == "desligar" else {"cartao": {"titulo": "Lembrete", "detalhe": "Amanhã", "desfaz": {"relogio": [7]}}} if a == "relogio" else {"texto": "Desligando."}
    def pede(self, metodo, rota, corpo=None, cookie=True, **cab):
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=10); h = {"X-Jarvis": "1"} if metodo == "POST" else {}
        if cookie and self.cookie: h["Cookie"] = self.cookie
        h.update({k.replace("_", "-"): v for k, v in cab.items()}); h = {k: v for k, v in h.items() if v is not None}
        c.request(metodo, rota, corpo if isinstance(corpo, (bytes, type(None))) else json.dumps(corpo), h); r = c.getresponse(); d = r.read(); c.close(); return r, d
    def api(self, rota, corpo=None):
        r, d = self.pede("POST" if corpo is not None else "GET", "/api/" + rota, corpo); self.assertEqual(r.status, 200, d); return json.loads(d)
    def test_a_que_espera_a_pessoa_aparece_na_lista(self):
        """Estou vendo outra conversa e uma delas parou numa pergunta: a lista do lado precisa contar."""
        import palco; solta = threading.Event(); b = chat.disco(); i = b.nova_conversa("A"); p = palco.comeca(i, lambda q: (q.emite({"t": "pede", "id": "x", "titulo": "Rodar?", "detalhe": ""}), solta.wait(5), q.emite({"t": "pediu", "id": "x", "r": "sim"}), q.emite({"t": "etapa", "x": "Seguindo"})))
        fim = time.time() + 3
        while not self.api("pulso")["esperando"] and time.time() < fim: time.sleep(0.02)
        self.assertEqual(self.api("pulso")["esperando"], [str(i)]); solta.set()
        while not p.acabou and time.time() < fim: time.sleep(0.02)
        self.assertEqual(self.api("pulso")["esperando"], [])
    def test_salvar_a_imagem(self):
        """Vai pra pasta Downloads com um nome limpo, sem passar por cima de nada, e só imagem desta conversa."""
        import arquivos, base64, tempfile, pathlib, shutil
        d = pathlib.Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, d, True); png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
        with mock.patch.object(arquivos, "downloads", lambda: d):
            a = json.loads(self.pede("POST", "/api/arquivo/novo?nome=foto..%5C..%2Fda%20praia%3A.png", png)[1])["arquivo"]; x = self.api("imagem/salva", {"id": a["id"]}); y = self.api("imagem/salva", {"id": a["id"]}); self.assertNotEqual(x["nome"], y["nome"]); fs = sorted(p.name for p in d.iterdir()); self.assertEqual(len(fs), 2, fs); self.assertEqual(sorted((x["nome"], y["nome"])), fs)
            for n in fs: self.assertNotRegex(n, r'[\\/:*?"<>|]'); self.assertTrue((d / n).read_bytes())
            t = json.loads(self.pede("POST", "/api/arquivo/novo?nome=a.txt", b"oi")[1])["arquivo"]; self.assertIn(self.pede("POST", "/api/imagem/salva", {"id": t["id"]})[0].status, (400, 404, 422)); self.assertIn(self.pede("POST", "/api/imagem/salva", {"id": 9999})[0].status, (400, 404)); self.assertEqual(len(list(d.iterdir())), 2)
            self.assertIn(self.pede("POST", "/api/imagem/salva", {"id": a["id"]}, cookie=False)[0].status, (401, 403)); self.assertEqual(len(list(d.iterdir())), 2)
    def manda(self, **k): r, d = self.pede("POST", "/api/manda", k); self.assertEqual(r.status, 200, d); ls = [json.loads(x) for x in d.splitlines()]; return next(x["id"] for x in ls if x["t"] == "conversa"), ls[-1]["m"]

    # ---------- o menu do botão direito ----------
    def test_fixar_arquivar_e_nao_lida(self):
        b = chat.disco(); a, c = b.nova_conversa("Antiga"), b.nova_conversa("Nova"); lista = lambda: [(x["nome"], x["fixada"], x["arquivada"], x["nao_lida"]) for x in self.api("tudo")["conversas"]]
        self.api("conversa/muda", {"id": a, "fixada": True}); self.assertEqual(lista()[0], ("Antiga", 1, 0, 0)); self.api("conversa/muda", {"id": a, "nao_lida": True}); self.assertEqual(lista()[0][3], 1)
        self.api("conversa/muda", {"id": a, "arquivada": True}); self.assertIn(("Antiga", 0, 1, 1), lista()); self.api("conversa/muda", {"id": a, "nome": "Velha", "fixada": "sim"}); self.assertIn(("Velha", 0, 1, 1), lista())
        b.nova_mensagem(a, "eu", "voltei"); self.assertIn(("Velha", 0, 0, 1), lista())  # falou nela: volta pra lista
    def test_arquivada_nao_conta_no_projeto(self):
        b = chat.disco(); p = b.novo_projeto("Obra"); c = b.nova_conversa("Tijolo", p); self.assertEqual(self.api("tudo")["projetos"][0]["n"], 1); self.api("conversa/muda", {"id": c, "arquivada": True}); self.assertEqual(self.api("tudo")["projetos"][0]["n"], 0)
    def test_duplicar(self):
        b = chat.disco(); c = b.nova_conversa("Conversa"); arq = b.novo_arquivo("nota.txt", "TXT", "", "conteúdo raro", conversa=c)
        cs_ = [{"tipo": "confirma", "estado": "aberto", "titulo": "Desligar"}, {"tipo": "confirma", "estado": "feito", "titulo": "x"}, {"tipo": "feito", "titulo": "Lembrete", "desfaz": {"relogio": [1]}}, {"tipo": "memoria", "estado": "guardada", "memoria": 9, "texto": "y"}]
        b.nova_mensagem(c, "eu", "lê isso", json.dumps({"arquivos": [arq]})); b.nova_mensagem(c, "jarvis", "li abacaxi", json.dumps({"cartoes": cs_})); n = self.api("conversa/duplica", {"id": c})["id"]
        d = self.api(f"conversa?id={n}"); self.assertEqual(d["nome"], "Conversa (cópia)"); self.assertEqual([m["texto"] for m in d["mensagens"]], ["lê isso", "li abacaxi"]); self.assertEqual(d["mensagens"][0]["extra"]["arquivos"], [d["arquivos"][0]["id"]]); self.assertNotEqual(d["arquivos"][0]["id"], arq)
        self.assertEqual(d["mensagens"][1]["extra"]["cartoes"], [{"tipo": "confirma", "estado": "feito", "titulo": "x"}, {"tipo": "feito", "titulo": "Lembrete"}])  # nada que ainda agisse
        self.api("conversa/apaga", {"id": n}); self.assertEqual(len(self.api(f"conversa?id={c}")["arquivos"]), 1); self.assertEqual(len(self.api("busca?q=abacaxi")["achados"]), 1); self.assertEqual(self.pede("POST", "/api/conversa/duplica", {"id": 999})[0].status, 404)
    def test_ramificar_leva_so_o_que_veio_antes(self):
        """"Seguir daqui em outra conversa": tudo que veio ANTES da mensagem. O texto dela volta pro campo, com os arquivos."""
        b = chat.disco(); c = b.nova_conversa("Viagem"); a1, a2, a3 = (b.novo_arquivo(n, "TXT", "", n, conversa=c) for n in ("um.txt", "dois.txt", "tres.txt"))
        b.nova_mensagem(c, "eu", "lê o um", json.dumps({"arquivos": [a1]})); r1 = b.nova_mensagem(c, "jarvis", "li"); m = b.nova_mensagem(c, "eu", "lê o dois", json.dumps({"arquivos": [a2]})); b.nova_mensagem(c, "jarvis", "li também"); b.nova_mensagem(c, "eu", "e o três", json.dumps({"arquivos": [a3]}))
        r = self.api("conversa/ramifica", {"id": c, "ate": m}); d = self.api(f"conversa?id={r['id']}"); self.assertEqual([x["texto"] for x in d["mensagens"]], ["lê o um", "li"]); self.assertEqual(d["nome"], "Viagem (outro caminho)")
        self.assertEqual(sorted(x["nome"] for x in d["arquivos"]), ["dois.txt", "um.txt"]); self.assertEqual([x["nome"] for x in r["arquivos"]], ["dois.txt"]); self.assertNotEqual(r["arquivos"][0]["id"], a2)  # cópia: apagar uma não mexe na outra
        self.assertEqual(len(self.api(f"conversa?id={c}")["mensagens"]), 5)
        for ruim in ({"id": c, "ate": r1}, {"id": c, "ate": 9999}, {"id": r["id"], "ate": m}): self.assertEqual(self.pede("POST", "/api/conversa/ramifica", ruim)[0].status, 404)
    def test_voltar_pra_uma_mensagem_troca_dela_em_diante(self):
        b = chat.disco(); c = b.nova_conversa("Viagem"); b.nova_mensagem(c, "eu", "oi"); r1 = b.nova_mensagem(c, "jarvis", "olá"); m = b.nova_mensagem(c, "eu", "fala do abacaxi"); b.nova_mensagem(c, "jarvis", "é uma fruta"); textos = lambda: [x["texto"] for x in b.mensagens(c)]
        for ruim in (r1, 9999): self.assertEqual(self.pede("POST", "/api/manda", {"conversa": c, "texto": "valeu", "desde": ruim})[0].status, 404); self.assertEqual(len(textos()), 4)
        self.manda(conversa=c, texto="beleza então", desde=m); self.assertEqual(textos()[:3], ["oi", "olá", "beleza então"]); self.assertEqual(len(textos()), 4); self.assertEqual(self.api("busca?q=abacaxi")["achados"], [])
    def test_banco_de_versao_velha_ganha_as_colunas(self):
        import conversas, sqlite3; f = self.p / "velho.db"; k = sqlite3.connect(f); k.execute("create table conversas(id integer primary key, nome text not null, projeto integer, voz integer not null default 0, batizada integer not null default 0, criada real not null, mexida real not null)"); k.execute("insert into conversas values(1,'Antes',null,0,0,1,1)"); k.commit(); k.close()
        for _ in range(2): b = conversas.Banco(f); self.assertEqual([(x["nome"], x["fixada"], x["arquivada"], x["nao_lida"], x["agente"]) for x in b.conversas()], [("Antes", 0, 0, 0, None)]); b.fecha()
    def test_colar_so_texto(self):
        import acoes
        for tem, q in (("oi\nvocê", "oi\nvocê"), (None, "")):
            with mock.patch.object(acoes, "colado", lambda: tem): self.assertEqual(self.api("cola", {})["texto"], q)
        self.assertEqual(self.pede("POST", "/api/cola", {}, cookie=False)[0].status, 403); self.assertEqual(self.pede("POST", "/api/cola", {}, Origin="https://malvado.com")[0].status, 403)

    # ---------- a janela ----------
    def test_janela_propria_e_o_plano_b(self):
        """Com o launcher do lado, a janela é a do Jarvis. Sem WebView2 (código 3) ou sem launcher, abre a do Edge."""
        import os, subprocess
        for tem, cod, edge in ((True, None, 0), (True, 3, 1), (True, 0, 0), (False, None, 1)):
            lanc = self.p / "Jarvis-Launcher.exe"; lanc.write_bytes(b"x") if tem else lanc.unlink(missing_ok=True); velho = chat._PASTA[0] / "janela"; velho.mkdir(parents=True, exist_ok=True); proc = mock.Mock()
            proc.wait.side_effect = subprocess.TimeoutExpired("x", 20) if cod is None else None; proc.wait.return_value = cod
            with mock.patch.dict(os.environ, {"JARVIS_LAUNCHER": str(lanc)}), mock.patch.object(cs, "_janelas", return_value=(0, False, 0)), mock.patch.object(cs, "_pelo_edge") as e, mock.patch.object(cs.subprocess, "Popen", return_value=proc) as po:
                cs.abrir("c1"); fim = time.time() + 2
                while time.time() < fim and (e.call_count < edge or (tem and cod is None and velho.exists())): time.sleep(0.02)
                self.assertEqual(e.call_count, edge, (tem, cod)); self.assertEqual(po.call_count, int(tem)); self.assertEqual(velho.exists(), not (tem and cod is None))
                if tem: self.assertEqual(po.call_args[0][0][1:], ["/chat"]); self.assertIn("ir=c1", po.call_args[1]["env"]["JARVIS_CHAT"])
    def test_uma_janela_so(self):
        """Com o Jarvis aberto, o chat entra na janela dele: nunca nasce outra. Já carregado, nem gasta convite: só troca de conversa."""
        for tem, respostas, enviados, edge in ((True, [1], [""], 0), (False, [1], ["conv"], 0), (False, [3], ["conv"], 1), (True, [0, 1], ["", "conv"], 0), (True, [0, 3], ["", "conv"], 1)):
            cs._E["abrir"] = None
            with mock.patch.object(cs, "_janelas", return_value=(77, tem, 0)), mock.patch.object(cs, "_entrega", side_effect=respostas) as en, mock.patch.object(cs, "_pelo_edge") as e, mock.patch.object(cs.subprocess, "Popen") as po, mock.patch.object(cs, "endereco", return_value="conv"):
                cs.abrir("c1")
            self.assertEqual([c[0] for c in en.call_args_list], [(77, x) for x in enviados]); po.assert_not_called(); self.assertEqual(e.call_count, edge); self.assertEqual(cs._E["abrir"], "c1" if enviados == [""] else None, (tem, respostas))

    # ---------- quem fica de fora ----------
    def test_sem_convite_nao_entra(self):
        for rota in ("/", "/chat.js", "/api/tudo", "/api/conversa?id=1", "/api/pulso"): self.assertEqual(self.pede("GET", rota, cookie=False)[0].status, 403, rota)
        self.assertEqual(self.pede("POST", "/api/projeto/novo", {"nome": "x"}, cookie=False)[0].status, 403); self.assertEqual(self.pede("GET", "/api/tudo", cookie=False, Cookie="jarvis_chat=ção".encode().decode("latin1"))[0].status, 403)
    def test_convite_vale_uma_vez_e_vence(self):
        e = cs.endereco().split(str(self.porta), 1)[1]; self.assertEqual(self.pede("GET", e, cookie=False)[0].status, 303); self.assertEqual(self.pede("GET", e, cookie=False)[0].status, 403)
        e = cs.endereco().split(str(self.porta), 1)[1]; cs._E["bilhetes"] = {k: time.time() - 1 for k in cs._E["bilhetes"]}; self.assertEqual(self.pede("GET", e, cookie=False)[0].status, 403); self.assertEqual(self.pede("GET", "/entrar", cookie=False)[0].status, 403)
        self.assertIn("HttpOnly", self.bruto); self.assertIn("SameSite=Strict", self.bruto)
    def test_site_aberto_no_navegador_nao_consegue_nada(self):
        for cab in ({"Origin": "https://malvado.com"}, {"Origin": "null"}, {"Sec_Fetch_Site": "cross-site"}, {"Host": "malvado.com"}, {"Host": f"localhost:{self.porta}"}, {"X_Jarvis": None}):
            self.assertEqual(self.pede("POST", "/api/projeto/novo", {"nome": "x"}, **cab)[0].status, 403, cab)
        for cab in ({"Host": f"malvado.com:{self.porta}"}, {"Origin": "https://malvado.com"}, {"Sec_Fetch_Site": "same-site"}): self.assertEqual(self.pede("GET", "/api/tudo", **cab)[0].status, 403, cab)
        self.assertEqual(self.api("tudo")["projetos"], [])
    def test_nao_sai_da_pasta(self):
        for rota in ("/../chat.py", "/..%2fchat.py", "/chat.py", "/porta.json", "/chat.db", "//etc/passwd", "/icone.svg/..", "/api/nada", "/%00"): self.assertIn(self.pede("GET", rota)[0].status, (400, 404), rota)
    def test_cabecalhos(self):
        r, d = self.pede("GET", "/"); self.assertIn("default-src 'none'", r.getheader("Content-Security-Policy")); self.assertNotIn("unsafe", r.getheader("Content-Security-Policy")); self.assertEqual(r.getheader("X-Frame-Options"), "DENY"); self.assertNotIn("Python", str(r.getheaders())); self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))
        js = "".join(a.read_text("utf-8") for a in cs.AQUI.glob("*.js"))
        for ruim in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"): self.assertNotIn(ruim, js)
        self.assertNotRegex((cs.AQUI / "index.html").read_text("utf-8"), r"https?://|style=|onclick=")
        for a in cs.AQUI.glob("*.js"): self.assertIn(f'<script src="/{a.name}"></script>', (cs.AQUI / "index.html").read_text("utf-8"), "arquivo da tela que ninguém carrega")
    def test_pedido_torto_nao_derruba(self):
        for rota, corpo in (("manda", b"{"), ("manda", b"[]"), ("manda", {"texto": ""}), ("manda", {"texto": "oi", "conversa": 999}), ("manda", {"texto": "oi", "conversa": "abc"}), ("cartao", {}), ("cartao", {"mensagem": 9, "i": 0, "faz": "sim"}), ("projeto/muda", {}), ("ajuste", {"chave": "acoes_perigosas", "valor": True}), ("link", {"url": "file:///c:/windows/system32/calc.exe"}), ("link", {"url": "javascript:alert(1)"}), ("memoria/nova", {"texto": "minha senha é 123"})):
            self.assertIn(self.pede("POST", "/api/" + rota, corpo)[0].status, (400, 404), (rota, corpo))
        self.assertEqual(self.links, []); self.assertEqual(self.salvo, {}); self.assertEqual(self.pede("POST", "/api/manda", None, Content_Length="99999999")[0].status, 413)
    def test_chave_de_buscador(self):
        import web
        d = self.api("ferramentas")["buscadores"]; self.assertEqual({x["id"] for x in d["lista"]}, set(web.CHAVEIROS)); self.assertFalse(any(x["tem"] for x in d["lista"]))
        r, d = self.pede("POST", "/api/buscador/poe", {"id": "tavily", "chave": "curta"}); self.assertEqual(r.status, 400); self.assertIn("não parece uma chave", d.decode())
        with mock.patch.object(web, "_com_chave", lambda *a: []): self.api("buscador/poe", {"id": "tavily", "chave": "tvly-zzz-teste-123"})
        r, d = self.pede("GET", "/api/ferramentas"); self.assertNotIn(b"zzz", d); self.assertNotIn(b"dpapi", d); self.assertEqual([x["id"] for x in json.loads(d)["buscadores"]["lista"] if x["tem"]], ["tavily"])
        self.api("buscador/tira", {"id": "tavily"}); self.api("buscador/esquece", {}); self.assertFalse(any(x["tem"] for x in self.api("ferramentas")["buscadores"]["lista"]))
    def test_agente_skill_e_mcp(self):
        import mcp_cliente as mcp
        d = self.api("ferramentas"); self.assertGreaterEqual(len(d["skills"]), 6); a = self.api("agente/grava", {"nome": "Meu", "instrucoes": "faz", "ferramentas": ["conta", "nao_existe", "mcp:nada"], "metodo": "hacker"})["id"]; x = next(y for y in self.api("ferramentas")["agentes"] if y["id"] == a); self.assertEqual((x["ferramentas"], x["metodo"]), (["conta"], "agir"))
        for rota, corpo in (("agente/grava", {"nome": "x"}), ("agente/grava", {"nome": "x", "instrucoes": "y", "ferramentas": []}), ("agente/apaga", {"id": 1}), ("decide", {"id": "x", "r": "sim"}), ("skill/muda", {"id": "../x"}), ("skill/apaga", {"id": "email-direto"}), ("skill/grava", {"nome": "x"}), ("mcp/le", {"texto": "oi"}), ("mcp/poe", {"nome": "t", "servidor": {"command": "calc"}, "visto": "outro"}), ("mcp/muda", {"nome": "t"})): self.assertIn(self.pede("POST", "/api/" + rota, corpo)[0].status, (400, 404, 422), rota)
        self.assertEqual(mcp.servidores(), {}); self.api("agente/apaga", {"id": a}); r, d = self.pede("POST", "/api/skill/importa?nome=x.md", "---\nname: nova\ndescription: teste\n---\noi".encode()); self.assertEqual(json.loads(d)["id"], "nova"); self.api("skill/muda", {"id": "nova", "ligada": False}); self.assertNotIn("nova", [s["id"] for s in self.api("tudo")["skills"]]); self.api("skill/apaga", {"id": "nova"})
        s = self.api("mcp/le", {"texto": json.dumps({"mcpServers": {"t": {"command": sys.executable, "args": [str(pathlib.Path(__file__).parent / "mcp_falso.py")], "env": {"MINHA_CHAVE": "zzz"}}}})})["servidores"][0]; self.assertEqual(mcp.servidores(), {}); self.assertEqual(self.api("mcp/poe", {"nome": "t", "servidor": s["servidor"], "visto": s["comando"]}), {"n": 5, "erro": ""})
        r, d = self.pede("GET", "/api/ferramentas"); self.assertNotIn(b"zzz", d); self.assertNotIn(b"dpapi", d); self.api("mcp/tira", {"nome": "t"}); self.assertEqual(self.api("ferramentas")["mcp"], [])
    def test_permissao_no_meio_da_tarefa(self):
        """A janela recebe a pergunta, responde por outra porta, e só aí a ação roda. Sem dizer que é a janela, nem pergunta."""
        ag = next(a for a in self.api("tudo")["agentes"] if a["chave"] == "ajudante")["id"]; pedido = lambda **k: {"texto": "resolve minhas coisas de amanhã por favor", "agente": ag, **k}; ch = {"tool_calls": [{"function": {"name": "pedir_ao_jarvis", "arguments": {"comando": "me lembra amanhã às 9 de ligar pro banco"}}}]}
        def ferr(d): return ch if d["messages"][-1]["role"] == "user" else {"content": "Marquei."}
        self.q.ferramenta = ferr; self.manda(**pedido()); self.assertEqual(self.feito, [])
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=10); c.request("POST", "/api/manda", json.dumps(pedido(janela=True)), {"X-Jarvis": "1", "Cookie": self.cookie}); r = c.getresponse(); m = None
        for l in r:
            d = json.loads(l)
            if d["t"] == "pede": self.assertEqual(self.feito, []); self.api("decide", {"id": d["id"], "r": "sim"})
            if d["t"] == "fim": m = d["m"]
        c.close(); self.assertEqual(len(self.feito), 1); self.assertEqual(m["extra"]["fez"], 1)
    def test_so_escuta_neste_pc(self): self.assertEqual(cs._E["srv"].server_address[0], "127.0.0.1")

    # ---------- o que a janela faz ----------
    def test_conversa_inteira(self):
        i, m = self.manda(texto="eu vou viajar"); self.assertEqual(m["texto"], "Beleza."); d = self.api(f"conversa?id={i}"); self.assertEqual([x["papel"] for x in d["mensagens"]], ["eu", "jarvis"]); self.assertEqual(self.api("tudo")["conversas"][0]["nome"], "Eu vou viajar")
        p = self.api("projeto/novo", {"nome": "Viagem"})["id"]; self.api("conversa/muda", {"id": i, "nome": "Férias", "projeto": str(p)}); d = self.api(f"projeto?id={p}"); self.assertEqual(d["conversas"][0]["nome"], "Férias"); self.assertEqual(self.api("busca?q=viaj")["achados"][0]["id"], i)
        r, d = self.pede("POST", "/api/refaz", {"conversa": i}); self.assertEqual(r.status, 200); self.assertEqual(len(self.api(f"conversa?id={i}")["mensagens"]), 2); self.api("conversa/apaga", {"id": i}); self.assertEqual(self.pede("GET", f"/api/conversa?id={i}")[0].status, 404)
    def test_botao_perigoso_so_roda_no_clique_e_uma_vez(self):
        i, m = self.manda(texto="desliga o pc"); self.assertEqual([f[2] for f in self.feito], [False]); c = {"mensagem": m["id"], "i": 0, "faz": "sim", "acao": "esvaziar_lixeira", "args": {"x": 1}}; self.assertEqual(self.api("cartao", c)["c"]["estado"], "feito"); self.api("cartao", c); self.assertEqual([(f[0], f[2]) for f in self.feito], [("desligar", False), ("desligar", True)])
        self.assertEqual(self.pede("POST", "/api/refaz", {"conversa": i})[0].status, 400)
    def test_desfazer_e_memoria(self):
        _, m = self.manda(texto="me lembra amanhã às 9 de pagar a luz"); self.assertEqual(self.api("cartao", {"mensagem": m["id"], "i": 0, "faz": "desfaz"})["c"]["estado"], "desfeito"); self.assertEqual(self.feito[-1][:2], ("_desfaz", {"relogio": [7]}))
        _, m = self.manda(texto="sou diabético"); self.assertEqual(self.api("memorias")["memorias"], []); c = {"mensagem": m["id"], "i": 0}; self.api("cartao", {**c, "faz": "sim"}); self.assertEqual(len(self.api("memorias")["memorias"]), 1); self.api("cartao", {**c, "faz": "desfaz"}); self.assertEqual(self.api("memorias")["memorias"], [])
    def test_importancia_na_tela(self):
        _, m = self.manda(texto="eu moro em Curitiba"); l = self.api("memorias")["memorias"]; self.assertEqual((l[0]["nota"], l[0]["nivel"], l[0]["assunto"]), (4, "Alta", "Quem você é")); self.assertIn("ainda não usei", l[0]["porque"])
        self.api("memoria/muda", {"id": l[0]["id"], "fixo": 2}); l = self.api("memorias")["memorias"]; self.assertEqual((l[0]["nota"], l[0]["texto"]), (2, "Você mora em Curitiba")); self.api("memoria/muda", {"id": l[0]["id"], "fixo": 99}); self.assertEqual(self.api("memorias")["memorias"][0]["nota"], 5)
        _, m = self.manda(texto="eu moro em Recife"); self.api("cartao", {"mensagem": m["id"], "i": 0, "faz": "desfaz"}); self.assertEqual([x["texto"] for x in self.api("memorias")["memorias"]], ["Você mora em Curitiba"])
        i = self.api("memoria/nova", {"texto": "Você detesta fila"})["id"]; self.assertEqual(next(x["nota"] for x in self.api("memorias")["memorias"] if x["id"] == i), 5)
    def test_temporaria_nao_deixa_rastro(self):
        i, m = self.manda(texto="eu detesto abobrinhasecreta", temp=True); self.assertTrue(str(i).startswith("t")); self.assertEqual(m["extra"].get("cartoes"), None); self.assertEqual(self.api("tudo")["conversas"], []); self.assertEqual(self.api(f"conversa?id={i}")["mensagens"][0]["papel"], "eu"); self.api("temp/some", {}); self.assertEqual(self.pede("GET", f"/api/conversa?id={i}")[0].status, 404)
        for f in self.p.iterdir(): self.assertNotIn(b"abobrinhasecreta", f.read_bytes()) if f.is_file() else None
    def test_arquivos(self):
        r, d = self.pede("POST", "/api/arquivo/novo?nome=a.txt", b"conteudo legal"); a = json.loads(d)["arquivo"]; self.assertEqual(a["tipo"], "TXT"); self.assertNotIn("texto", a); png = b"\x89PNG\r\n\x1a\n" + b"0" * 50; b = json.loads(self.pede("POST", "/api/arquivo/novo?nome=b.png", png)[1])["arquivo"]
        r, d = self.pede("GET", f"/api/imagem?id={b['id']}"); self.assertEqual((r.getheader("Content-Type"), d), ("image/png", png)); self.assertEqual(self.pede("POST", "/api/arquivo/novo?nome=x.exe", b"MZ\x00\x00" * 9)[0].status, 422); self.assertEqual(self.pede("POST", "/api/arquivo/novo?nome=v.svg", b"<svg onload=alert(1)>")[0].status in (200, 422), True)
    def test_ajuste_mic_link_e_pulso(self):
        self.api("ajuste", {"chave": "chat_voz", "valor": False}); self.assertEqual(self.salvo, {"chat_voz": False}); self.assertEqual(self.api("ouve", {})["texto"], "falei isso"); self.api("link", {"url": "https://pt.wikipedia.org/wiki/A"}); self.assertEqual(self.links, ["https://pt.wikipedia.org/wiki/A"]); a = self.api("pulso")["mudou"]; self.api("projeto/novo", {"nome": "x"}); self.assertNotEqual(self.api("pulso")["mudou"], a)
    def test_volta_na_mesma_porta_depois_de_reiniciar(self):
        cs.desligar(); cs._E.update(segredo="", porta=0); self.assertEqual(cs.ligar(), self.porta); self.api("tudo")
    def test_porta_ocupada_escolhe_outra(self):
        import socket
        cs.desligar(); s = socket.socket(); s.bind(("127.0.0.1", self.porta)); s.listen(1)
        try: self.assertNotEqual(cs.ligar(), self.porta)
        finally: s.close()

if __name__ == "__main__": unittest.main()
