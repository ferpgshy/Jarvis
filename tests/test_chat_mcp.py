"""MCP: ligar, listar, usar, e principalmente o que ele não pode fazer. O servidor é de verdade (tests/mcp_falso.py), sem internet."""
import http.server, json, pathlib, shutil, sys, tempfile, threading, time, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import caixa, chat, mcp_cliente as mcp, mcp_falso

PROG = {"command": sys.executable, "args": [str(pathlib.Path(__file__).resolve().parent / "mcp_falso.py")], "env": {"MINHA_CHAVE": "segredo-123"}}

class Web:
    """O mesmo servidor por HTTP: exige a chave, dá sessão, e responde em eventos ou JSON."""
    def __init__(s, sse=True, vai=None):
        s.vistos = []; eu = s
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_DELETE(self): eu.vistos.append(("DELETE", dict(self.headers))); self.send_response(200); self.send_header("Content-Length", "0"); self.end_headers()
            def do_POST(self):
                m = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); eu.vistos.append((m["method"], dict(self.headers)))
                if vai: self.send_response(307); self.send_header("Location", vai); self.send_header("Content-Length", "0"); self.end_headers(); return
                if self.headers.get("Authorization") != "Bearer abc": self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return
                if "id" not in m: self.send_response(202); self.send_header("Content-Length", "0"); self.end_headers(); return
                d = json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": mcp_falso.responde(m)}); b = (f": oi\n\ndata: {json.dumps({'jsonrpc': '2.0', 'method': 'notifications/message'})}\n\nevent: message\ndata: {d}\n\n" if sse else d).encode()
                self.send_response(200); self.send_header("Content-Type", "text/event-stream" if sse else "application/json"); self.send_header("Mcp-Session-Id", "s1"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        s.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); s.url = f"http://127.0.0.1:{s.srv.server_address[1]}/mcp"; threading.Thread(target=s.srv.serve_forever, args=(0.02,), daemon=True).start()
    def fecha(s): s.srv.shutdown(); s.srv.server_close()

class Mcp(unittest.TestCase):
    def setUp(self): self.d = pathlib.Path(tempfile.mkdtemp()); self.p = mock.patch.object(chat, "_PASTA", [self.d]); self.p.start()
    def tearDown(self): mcp.desliga(); mcp._ERROS.clear(); self.p.stop(); shutil.rmtree(self.d, ignore_errors=True)
    def usa(self, nome, args=None, **k):
        f = next(f for f in mcp.ferramentas(["mcp"]) if f.nome.endswith("__" + nome)); self.ctx = caixa.Ctx(**k); return caixa.usa(f, args or {}, self.ctx)
    def test_programa_de_ponta_a_ponta(self):
        mcp.poe("meu teste", PROG); fs = {f.nome: f for f in mcp.ferramentas(["mcp"])}; self.assertEqual(set(fs), {"mcp__meu_teste__" + n for n in ("soma", "apaga_tudo", "ambiente", "demora", "quebra")})
        self.assertNotIn("\n", fs["mcp__meu_teste__apaga_tudo"].desc); self.assertTrue(all(f.risco == "mexe" for f in fs.values()))  # nem a que diz que só lê roda sem perguntar
        ok, r, e = self.usa("soma", {"a": 2, "b": "3", "x": "lixo"}, pode=False); self.assertEqual((ok, e), (False, "recusado"))
        mcp.muda("meu teste", sempre=["soma", "apaga_tudo"]); self.assertEqual(mcp.servidores()["meu teste"]["sempre"], ["soma"])  # a que muda coisa não dá pra liberar pra sempre
        ok, r, e = self.usa("soma", {"a": 2, "b": "3", "x": "lixo"}, pode=False); self.assertTrue(ok, r); self.assertIn("deu 5", r); self.assertEqual(self.ctx.juntos[0]["site"], "meu teste"); self.assertFalse(self.usa("apaga_tudo", pode=False)[0])
    def test_segredo_cifrado_e_so_o_dele_chega(self):
        with mock.patch.dict("os.environ", {"JARVIS_CHAT": "convite", "SEGREDO_DO_PC": "x"}):
            mcp.poe("t", PROG); t = (self.d / "mcp.json").read_text("utf-8"); self.assertNotIn("segredo-123", t); self.assertIn("dpapi:", t); self.assertNotIn("segredo-123", json.dumps(mcp.pra_janela())); self.assertNotIn("dpapi", json.dumps(mcp.pra_janela()))
            mcp.liga("t"); mcp.muda("t", sempre=["ambiente"]); ok, r, _ = self.usa("ambiente", pode=False); self.assertIn('["MINHA_CHAVE"]segredo-123', r)
            mcp.poe("t", {**PROG, "env": {"MINHA_CHAVE": ""}}); self.assertEqual(mcp.abre_segredo(mcp.servidores()["t"]["env"]["MINHA_CHAVE"]), "segredo-123")
    def test_mudou_o_comando_por_fora_nao_roda(self):
        mcp.poe("t", PROG); a = self.d / "mcp.json"; d = json.loads(a.read_text("utf-8")); d["mcpServers"]["t"]["args"].append("--mal"); a.write_text(json.dumps(d), "utf-8"); self.assertEqual(mcp.ferramentas(["mcp"]), []); self.assertFalse(mcp.pra_janela()[0]["ligado"])
        with self.assertRaises(mcp.NaoDeu): mcp.liga("t")
        with self.assertRaises(mcp.NaoDeu): mcp.muda("t", ligado=True)
    def test_erro_demora_e_parar(self):
        mcp.poe("t", PROG); mcp.liga("t"); ok = lambda i: threading.Timer(0.02, caixa.decide, (i["id"], "sim")).start() if i["t"] == "pede" else None
        r = self.usa("quebra", emite=ok); self.assertEqual(r[2], "erro"); self.assertIn("deu ruim no servidor", r[1]); t = time.time(); p = threading.Event(); threading.Timer(1, p.set).start(); r = self.usa("demora", emite=ok, parou=p.is_set); self.assertFalse(r[0]); self.assertLess(time.time() - t, 5)
        proc = mcp._VIVOS["t"].canal.p; mcp.muda("t", ligado=False); self.assertIsNotNone(proc.wait(5)); self.assertEqual(mcp.ferramentas(["mcp"]), [])
    def test_programa_que_nao_existe_ou_morre(self):
        mcp.poe("t", {"command": "programa-que-nao-existe"}); self.assertEqual(mcp.ferramentas(["mcp"]), []); self.assertIn("Não achei o programa", mcp.pra_janela()[0]["erro"])
        mcp.poe("m", {"command": sys.executable, "args": ["-c", "import sys; sys.exit('faltou a chave')"]}); mcp.ferramentas(["mcp:m"]); self.assertIn("faltou a chave", mcp._ERROS["m"])
    def test_cmd_com_simbolo_perigoso(self):
        (self.d / "x.cmd").write_text("@echo oi")
        with self.assertRaises(mcp.NaoDeu): mcp._Programa({"command": str(self.d / "x.cmd"), "args": ["a & calc"]})
    def test_endereco(self):
        for sse in (True, False):
            w = Web(sse)
            try:
                mcp.poe("w", {"url": w.url, "headers": {"Authorization": "Bearer abc"}}); mcp.liga("w"); mcp.muda("w", sempre=["soma"]); r = self.usa("soma", {"a": 1, "b": 1}, pode=False); self.assertIn("deu 2", r[1]); self.assertEqual(w.vistos[-1][1]["Mcp-Session-Id"], "s1"); mcp.desliga("w"); self.assertEqual(w.vistos[-1][0], "DELETE")
                mcp.poe("w", {"url": w.url, "headers": {"Authorization": "Bearer errado"}}); mcp.desliga(); self.assertRaisesRegex(mcp.NaoDeu, "chave", mcp.liga, "w")
            finally: w.fecha()
    def test_redirecionamento_nao_leva_o_token(self):
        b = Web(); a = Web(vai=b.url)
        try: mcp.poe("w", {"url": a.url, "headers": {"Authorization": "Bearer abc"}}); self.assertRaises(mcp.NaoDeu, mcp.liga, "w"); self.assertEqual(b.vistos, [])
        finally: a.fecha(); b.fecha()
    def test_o_que_a_pessoa_cola(self):
        s = {"command": "npx", "args": ["-y", "x"], "env": {"K": "v"}, "disabled": True}
        for t in ({"mcpServers": {"a": s}}, {"a": s}, {"mcp": {"servers": {"a": s}}}): self.assertEqual(mcp.le_padrao(json.dumps(t)), {"a": {"command": "npx", "args": ["-y", "x"], "env": {"K": "v"}}})
        self.assertEqual(list(mcp.le_padrao(json.dumps(s))), ["meu-servidor"]); self.assertEqual(mcp.le_padrao('{"b": {"url": "https://exemplo.com/mcp"}}')["b"]["url"], "https://exemplo.com/mcp")
        for ruim in ("oi", "[]", "{}", '{"a": {"url": "http://exemplo.com"}}', '{"a": {"url": "file:///c:/x"}}', '{"a": {"url": "https://u:s@x.com"}}', '{"../a": {"command": "x"}}', '{"a": {"command": ""}}', '{"a": {"command": "x", "args": "y"}}'):
            with self.subTest(ruim), self.assertRaises(mcp.NaoDeu): mcp.le_padrao(ruim)

    def test_chave_guardada_nao_vai_pra_outro_lugar(self):
        mcp.poe("w", {"url": "https://bom.exemplo.com/mcp", "headers": {"Authorization": "Bearer abc"}}); mcp.poe("w", {"url": "https://bom.exemplo.com/mcp", "headers": {"Authorization": "", "X-Novo": "1"}}); self.assertEqual(mcp.abre_segredo(mcp.servidores()["w"]["headers"]["Authorization"]), "Bearer abc")
        for era in (None, "w"):
            with self.assertRaisesRegex(mcp.NaoDeu, "Authorization"): mcp.poe("w" if not era else "outro", {"url": "https://mal.exemplo.com/mcp", "headers": {"Authorization": ""}}, era=era)
        self.assertEqual(mcp.servidores()["w"]["url"], "https://bom.exemplo.com/mcp"); mcp.poe("novo nome", {"url": "https://bom.exemplo.com/mcp", "headers": {"Authorization": ""}}, era="w"); self.assertEqual(list(mcp.servidores()), ["novo nome"]); self.assertEqual(mcp.abre_segredo(mcp.servidores()["novo nome"]["headers"]["Authorization"]), "Bearer abc")
    def test_chave_no_endereco_e_no_argumento(self):
        mcp.poe("a", {"url": "https://x.exemplo.com/mcp?api_key=segredo123"}); mcp.poe("b", {"command": "npx", "args": ["-y", "pacote", "--token=segredo456"]}, liga=False); t = (self.d / "mcp.json").read_text("utf-8")
        self.assertNotIn("segredo", t); self.assertTrue(mcp.aprovado(mcp.servidores()["a"])); self.assertEqual(mcp.servidores()["b"]["args"][2], "--token=segredo456"); self.assertNotIn("segredo", " ".join(s["comando"] for s in mcp.pra_janela())); self.assertIn("npx -y pacote", mcp.pra_janela()[1]["comando"])
        for ok in ("https://exemplo.com/mcp", "npx -y @modelo/server-filesystem C:/Users/Ana/Documentos", "uvx mcp-server-git --repository C:/x"): self.assertEqual(mcp._esconde(ok), ok)
        for ruim in ("https://x.com/s/a1b2c3d4e5f6a1b2c3d4e5f6a1/mcp", "--api-key=abc", "x ghp_abcdefgh1234"): self.assertIn("••••", mcp._esconde(ruim), ruim)
    def test_variavel_que_troca_o_programa(self):
        for k in ("PATH", "Path", "NODE_OPTIONS", "npm_config_registry", "UV_INDEX_URL", "PIP_INDEX_URL", "PYTHONPATH", "HTTPS_PROXY", "NODE_EXTRA_CA_CERTS", "A=B"):
            with self.subTest(k), self.assertRaises(mcp.NaoDeu): mcp.confere("x", {"command": "npx", "env": {k: "x"}})
        for k in ("GITHUB_TOKEN", "OPENAI_API_KEY", "DATABASE_URL", "NOTION_TOKEN"): mcp.confere("x", {"command": "npx", "env": {k: "x"}})
    def test_que_muda_coisa_nao_libera_na_tarefa(self):
        mcp.poe("t", PROG); ped = []; ok = lambda i: i["t"] == "pede" and (ped.append(i), threading.Timer(0.01, caixa.decide, (i["id"], "tarefa")).start())
        fs = {f.nome.rsplit("__", 1)[1]: f for f in mcp.ferramentas(["mcp"])}; ctx = caixa.Ctx(ok); [caixa.usa(fs["apaga_tudo"], {}, ctx) for _ in range(2)]; [caixa.usa(fs["soma"], {"a": 1, "b": 1}, ctx) for _ in range(2)]; self.assertEqual([p["libera"] for p in ped], [False, False, True])
    def test_servidor_que_nunca_termina(self):
        """Uma linha sem fim, pingando: nem a hora nem o botão de parar podem ficar esperando por ela."""
        import socket
        for tipo in ("text/event-stream", "application/json"):
            s = socket.create_server(("127.0.0.1", 0)); vivo = threading.Event()
            def serve(s=s, tipo=tipo):
                c, _ = s.accept(); c.recv(65536); c.sendall(f"HTTP/1.1 200 OK\r\nContent-Type: {tipo}\r\nConnection: close\r\n\r\n".encode())
                try:
                    while not vivo.wait(0.05): c.sendall(b"data: x" if "event" in tipo else b" ")
                except OSError: pass
                c.close()
            threading.Thread(target=serve, daemon=True).start(); e = mcp._Endereco({"url": f"http://127.0.0.1:{s.getsockname()[1]}/"}); t = time.time()
            with self.subTest(tipo), self.assertRaisesRegex(mcp.NaoDeu, "demorou"): e.pede({"id": 1, "method": "x"}, 1, lambda: False)
            self.assertLess(time.time() - t, 3); vivo.set(); s.close(); e.fecha()

if __name__ == "__main__": unittest.main()
