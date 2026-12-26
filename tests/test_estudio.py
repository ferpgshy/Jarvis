"""O gerador de imagem e vídeo: baixar, conferir, continuar, parar, tirar, e o motor. Um servidor de mentira entrega arquivos pequenos: nada sai pra internet e nada é gerado de verdade."""
import hashlib, http.server, io, pathlib, shutil, sys, tempfile, threading, time, unittest, zipfile, zlib
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import caminhos, estudio, placa


def _zip(**f):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for k, v in f.items(): z.writestr(k.replace("__", "/").replace("_exe", ".exe").replace("_dll", ".dll").replace("_sh", ".sh"), v)
    return b.getvalue()
def png(w=8, a=8, recado=b""):
    def p(t, d): return len(d).to_bytes(4, "big") + t + d + zlib.crc32(t + d).to_bytes(4, "big")
    return b"\x89PNG\r\n\x1a\n" + p(b"IHDR", w.to_bytes(4, "big") + a.to_bytes(4, "big") + b"\x08\x02\0\0\0") + (p(b"iTXt", b"parameters\0\0\0\0\0" + recado) if recado else b"") + p(b"IDAT", zlib.compress(b"".join(b"\0" + b"\x20\x40\x60" * w for _ in range(a)))) + p(b"IEND", b"")


class Site:
    """Entrega os arquivos, com ou sem continuar do meio. corta: derruba a conexão depois de tantos bytes. devagar: segundos por pedaço."""
    def __init__(s, arquivos):
        s.a, s.pedidos, s.corta, s.devagar, s.continua, s.status = arquivos, [], 0, 0, True, 0; eu = s
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                b = eu.a[self.path[1:]]; de = int((self.headers.get("Range") or "bytes=0-")[6:].split("-")[0]); eu.pedidos.append((self.path[1:], de))
                if eu.status: self.send_response(eu.status); self.end_headers(); return
                if not eu.continua: de = 0
                self.send_response(206 if de else 200); self.send_header("Content-Length", str(len(b) - de)); self.end_headers(); b = b[de:]
                if 0 < eu.corta < len(b): b, eu.corta = b[:eu.corta], 0; self.wfile.write(b); self.close_connection = True; return
                for i in range(0, len(b), 65536):
                    try: self.wfile.write(b[i:i + 65536])
                    except OSError: return
                    if eu.devagar: time.sleep(eu.devagar)
        s.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.s.serve_forever, daemon=True).start(); s.url = f"http://127.0.0.1:{s.s.server_port}/"
    def fecha(s): s.s.shutdown(); s.s.server_close()


class Base(unittest.TestCase):
    NV = 12.8
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp(prefix="joão é ")); self.arq = {"motor-cuda.zip": _zip(sd__sd_cli_exe=b"motor", sd__sd_server_exe=b"nao", stable_dll=b"dll", fora_sh=b"x").replace(b"sd_cli", b"sd-cli").replace(b"sd_server", b"sd-server"), "cuda.zip": _zip(cublas_dll=b"cu"), "motor-vulkan.zip": _zip(vk_dll=b"v")}
        self.arq.update({n: (n.encode() * 40000)[:300000 + 7 * k] for k, n in enumerate(estudio._IMAGEM + estudio._VIDEO)}); self.site = Site(self.arq)
        pecas = {n: (self.site.url + n, len(b), hashlib.sha256(b).hexdigest()) for n, b in self.arq.items()}
        self.ps = [mock.patch.object(caminhos, "MODELOS", self.p), mock.patch.dict(estudio.PECAS, pecas, clear=True), mock.patch.object(placa, "tamanho", lambda: self.NV), mock.patch.object(estudio, "_placa_sem_nvidia", lambda: 0.0), mock.patch("psutil.virtual_memory", return_value=mock.Mock(total=32 * 2 ** 30)), mock.patch.object(estudio, "FOLGA", 1000)]; [x.start() for x in self.ps]
        estudio.B.update(qual="", erro="", pct=0, feito=0, total=0); self.ps.append(mock.patch.object(estudio, "PRONTO", [None])); self.ps[-1].start()
    def tearDown(self): estudio.para_de_baixar(); self.espera(); [x.stop() for x in self.ps]; self.site.fecha(); shutil.rmtree(self.p, ignore_errors=True)
    def espera(self, seg=15):
        fim = time.time() + seg
        while estudio.B["qual"] and time.time() < fim: time.sleep(0.02)
        self.assertEqual(estudio.B["qual"], "")
    def baixa(self, q): estudio.baixa(q); self.espera()


class Baixar(Base):
    def test_imagem_e_depois_so_o_que_falta_do_video(self):
        self.assertFalse(estudio.tem("imagem")); inteiro = estudio.situacao()["inteiro"]; self.assertEqual(estudio.falta("imagem"), inteiro["imagem"]); self.baixa("imagem"); self.assertEqual((estudio.B["erro"], estudio.B["pct"]), ("", 100)); self.assertTrue(estudio.tem("imagem")); self.assertFalse(estudio.tem("video"))
        m = estudio.pasta() / "motor"; self.assertEqual(sorted(x.name for x in m.iterdir()), ["cublas.dll", "sd-cli.exe", "stable.dll"]); self.assertEqual(list(estudio.pasta().glob("*.zip*")) + list(estudio.pasta().glob("*.parte")), [])  # o .zip sai, e do motor só entra programa e biblioteca
        self.assertEqual(estudio.falta("video"), inteiro["video"] - inteiro["imagem"]); self.site.pedidos.clear(); self.baixa("video"); self.assertTrue(estudio.tem("video")); self.assertEqual([n for n, _ in self.site.pedidos], estudio._VIDEO); self.assertEqual(estudio.situacao()["falta"], {"imagem": 0, "video": 0})
    def test_avisa_quando_termina_e_so_quando_termina(self):
        foi = []
        with mock.patch.object(estudio, "PRONTO", [lambda: foi.append((estudio.tem("imagem"), estudio.B["qual"]))]):
            self.site.status = 503; self.baixa("imagem"); self.assertEqual(foi, []); self.site.status = 0; self.baixa("imagem"); fim = time.time() + 3
            while not foi and time.time() < fim: time.sleep(0.01)
        self.assertEqual(foi, [(True, "")])
    def test_a_tela_nunca_ve_parado_e_faltando_ao_mesmo_tempo(self):
        self.baixa("imagem"); estudio.B["qual"] = "imagem"; de = estudio.tem
        def tem(q): r = de(q); estudio.B["qual"] = ""; return r  # terminou bem no meio da leitura
        with mock.patch.object(estudio, "tem", tem): s = estudio.situacao()
        self.assertEqual(s["baixa"]["qual"], "imagem")
    def test_arquivo_trocado_nao_e_usado(self):
        self.arq["imagem.gguf"] = b"x" * len(self.arq["imagem.gguf"]); self.baixa("imagem"); self.assertIn("diferente do que eu testei", estudio.B["erro"]); self.assertFalse(estudio.tem("imagem")); self.assertFalse((estudio.pasta() / "imagem.gguf").exists()); self.assertFalse((estudio.pasta() / "imagem.gguf.parte").exists())
    def test_motor_trocado_nao_e_aberto(self):
        b = bytearray(self.arq["motor-cuda.zip"]); b[40] ^= 1; self.arq["motor-cuda.zip"] = bytes(b); self.baixa("imagem"); self.assertIn("diferente", estudio.B["erro"]); self.assertFalse((estudio.pasta() / "motor" / "sd-cli.exe").exists())
    def test_arquivo_maior_do_que_o_testado_para_na_hora(self):
        self.arq["imagem.gguf"] += b"mais" * 100000; self.baixa("imagem"); self.assertIn("maior do que o testado", estudio.B["erro"]); self.assertFalse(estudio.tem("imagem"))
    def test_caiu_no_meio_continua_dali(self):
        g = bytes(range(256)) * 12000; self.arq["imagem.gguf"] = g; estudio.PECAS["imagem.gguf"] = (self.site.url + "imagem.gguf", len(g), hashlib.sha256(g).hexdigest()); self.site.corta = 2_500_000
        with mock.patch.object(estudio._PARA, "wait", lambda s: False): self.baixa("imagem")
        self.assertEqual(estudio.B["erro"], ""); self.assertTrue(estudio.tem("imagem")); self.assertEqual([de > 0 for n, de in self.site.pedidos if n == "imagem.gguf"], [False, True])
    def test_servidor_que_nao_continua_do_meio_comeca_de_novo_e_fica_certo(self):
        self.site.continua = False; estudio.pasta().mkdir(parents=True); (estudio.pasta() / "imagem.gguf.parte").write_bytes(b"lixo" * 1000); self.baixa("imagem"); self.assertEqual(estudio.B["erro"], ""); self.assertEqual((estudio.pasta() / "imagem.gguf").read_bytes(), self.arq["imagem.gguf"])
    def test_parar_guarda_o_que_veio_e_depois_continua(self):
        g = b"z" * 6_000_000; self.arq["imagem.gguf"] = g; estudio.PECAS["imagem.gguf"] = (self.site.url + "imagem.gguf", len(g), hashlib.sha256(g).hexdigest()); self.site.devagar = 0.01; estudio.baixa("imagem"); fim = time.time() + 10
        while time.time() < fim and estudio._veio("imagem.gguf") < 2_000_000: time.sleep(0.01)
        estudio.para_de_baixar(); self.espera(3); ja = estudio._veio("imagem.gguf"); self.assertTrue(0 < ja < len(g)); self.assertIn("continua daí", estudio.B["erro"]); self.assertLess(estudio.falta("imagem"), estudio.situacao()["inteiro"]["imagem"])
        self.site.devagar = 0; self.site.pedidos.clear(); self.baixa("imagem"); self.assertTrue(estudio.tem("imagem")); self.assertIn(("imagem.gguf", ja), self.site.pedidos)
    def test_site_fora_do_ar_e_sem_espaco(self):
        self.site.status = 503; self.baixa("imagem"); self.assertIn("503", estudio.B["erro"]); self.site.status = 0
        with mock.patch("shutil.disk_usage", return_value=mock.Mock(free=1000)), self.assertRaisesRegex(estudio.NaoDeu, "Falta espaço"): estudio.baixa("imagem")
        self.assertEqual(estudio.B["qual"], "")
    def test_dois_cliques_baixam_uma_vez_so(self):
        self.site.devagar = 0.02; estudio.baixa("imagem"); estudio.baixa("imagem"); estudio.baixa("video"); self.espera(); self.assertEqual(sorted(n for n, _ in self.site.pedidos), sorted(estudio.partes("imagem")))
    def test_nome_estranho_dentro_do_zip_nao_sai_da_pasta(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z: z.writestr("../../fora.dll", b"m"); z.writestr("C:/Windows/x.dll", b"m"); z.writestr("a/b/sd-cli.exe", b"m")
        b = b.getvalue(); self.arq["motor-cuda.zip"] = b; estudio.PECAS["motor-cuda.zip"] = (self.site.url + "motor-cuda.zip", len(b), hashlib.sha256(b).hexdigest()); self.baixa("imagem"); self.assertEqual(sorted(x.name for x in (estudio.pasta() / "motor").iterdir()), ["cublas.dll", "fora.dll", "sd-cli.exe", "x.dll"]); self.assertEqual([x.name for x in self.p.iterdir()], ["estudio"])
    def test_tirar_do_pc(self):
        self.baixa("video"); (estudio.pasta() / "saida-1.png").write_bytes(b"x"); estudio.tira("video"); self.assertTrue(estudio.tem("imagem")); self.assertFalse(estudio.tem("video")); estudio.tira("imagem"); self.assertFalse(estudio.tem("imagem")); self.assertEqual([x.name for x in estudio.pasta().iterdir()], ["pronto.json"])
        self.site.devagar = 0.02; estudio.baixa("imagem")
        with self.assertRaisesRegex(estudio.NaoDeu, "baixando"): estudio.tira("imagem")
    def test_arquivo_apagado_por_fora_volta_a_faltar(self):
        self.baixa("imagem"); (estudio.pasta() / "imagem.gguf").unlink(); self.assertFalse(estudio.tem("imagem")); self.assertEqual(estudio.falta("imagem"), len(self.arq["imagem.gguf"])); (estudio.pasta() / "pronto.json").write_text("{quebrado", "utf-8"); self.assertFalse(estudio.tem("imagem"))


class OQueOPcAguenta(Base):
    def ve(self, nv, outra=0.0, ram=32):
        with mock.patch.object(placa, "tamanho", lambda: nv), mock.patch.object(estudio, "_placa_sem_nvidia", lambda: outra), mock.patch("psutil.virtual_memory", return_value=mock.Mock(total=ram * 2 ** 30)): a = estudio.aguenta(); return a["imagem"], a["video"], a["porque"]
    def test_placas(self):
        self.assertEqual(self.ve(12.8), (True, True, "")); self.assertEqual(self.ve(8.6)[:2], (True, True)); i, v, p = self.ve(6.4); self.assertEqual((i, v), (True, False)); self.assertIn("8 GB ou mais, e a deste PC tem 6", p); i, v, p = self.ve(4.3); self.assertEqual((i, v), (False, False)); self.assertIn("6 GB ou mais, e a deste PC tem 4", p)
        i, v, p = self.ve(0, 17.2); self.assertEqual((i, v), (True, False)); self.assertIn("NVIDIA", p); i, v, p = self.ve(0, 0.5); self.assertEqual((i, v), (False, False)); self.assertIn("não achei uma", p); i, v, p = self.ve(12.8, ram=8); self.assertEqual((i, v), (False, False)); self.assertIn("RAM", p)
    def test_cada_placa_baixa_o_motor_dela(self):
        self.assertEqual(estudio.partes("imagem", True)[:2], ["motor-cuda.zip", "cuda.zip"]); self.assertEqual(estudio.partes("imagem", False)[0], "motor-vulkan.zip"); self.assertNotIn("cuda.zip", estudio.partes("imagem", False))
        with mock.patch.object(estudio, "aguenta", lambda: {"imagem": False, "video": False, "porque": "não dá"}), self.assertRaisesRegex(estudio.NaoDeu, "não dá"): estudio.baixa("imagem")


class Criar(Base):
    """O motor aqui é o próprio Python, fazendo o papel do programa: escreve o andamento e deixa o arquivo."""
    def motor(self, corpo):
        estudio.pasta().mkdir(parents=True, exist_ok=True); s = self.p / "motor.py"; s.write_text("import sys,time,pathlib\na=sys.argv[1:]\ndef v(n): return a[a.index(n)+1]\nd=lambda t:(sys.stdout.write(t),sys.stdout.flush())\n" + corpo, "utf-8"); import subprocess; de_verdade = subprocess.Popen
        self.visto = []
        def abre(args, **k): self.visto.append(args); k["creationflags"] = 0x08000000; return de_verdade([sys.executable, str(s), *args[1:]], **k)
        x = mock.patch.object(estudio.subprocess, "Popen", abre); x.start(); self.addCleanup(x.stop); (self.p / "certa.png").write_bytes(png(recado="o pedido inteiro da pessoa".encode()))
    def test_imagem_com_andamento_previa_e_sem_recado_dentro(self):
        self.motor(f"b=open(r'{self.p / 'certa.png'}','rb').read()\nd('encode_prompt completed\\n')\nfor i in range(1,9):\n  open(v('--preview-path'),'wb').write(b); d(f'\\r  |===>  | {{i}}/8 - 0.9s/it'); time.sleep(.02)\nd('\\nsample completed\\n'); open(v('-o'),'wb').write(b)\n"); ps = []
        b = estudio.imagem("a cat", (1024, 1024), 7, lambda p, pr: ps.append((p, bool(pr)))); self.assertEqual(b[:4], b"\x89PNG"); self.assertNotIn(b"pedido inteiro", b); self.assertIn(b"criada por IA", b); self.assertEqual(b[-8:], b"IEND\xaeB`\x82"); self.assertEqual([p for p, _ in ps], sorted(p for p, _ in ps)); self.assertGreater(ps[-1][0], 0.9); self.assertTrue(ps[-1][1]); self.assertEqual(list(estudio.pasta().glob("saida-*")), [])
        a = self.visto[0]; self.assertEqual(a[a.index("-p") + 1], "a cat"); self.assertTrue(all(".." not in str(x) for x in a[1:]))
    def test_parar_mata_na_hora_e_nao_deixa_sobra(self):
        self.motor("open(v('-o'),'wb').write(b'meio'); d('| 1/8 - 1.0s/it\\n'); time.sleep(30)\n"); t = time.time()
        with self.assertRaises(estudio.Parou): estudio.imagem("x", (64, 64), 1, parou=lambda: time.time() - t > 0.6)
        self.assertLess(time.time() - t, 4); self.assertEqual(list(estudio.pasta().glob("saida-*")), []); self.assertEqual(estudio._CRIANDO[0], 0)
    def test_erros_do_motor_viram_frase_de_gente(self):
        self.motor("d('[E] cuda: out of memory\\n'); sys.exit(1)\n")
        with self.assertRaisesRegex(estudio.NaoDeu, "Faltou memória na placa"): estudio.imagem("x", (64, 64), 1)
        self.motor("d('[E] nada disso\\n'); sys.exit(3)\n")
        with self.assertRaisesRegex(estudio.NaoDeu, "não conseguiu criar"): estudio.imagem("x", (64, 64), 1)
        self.motor("d('acabei\\n')\n")
        with self.assertRaisesRegex(estudio.NaoDeu, "não deixou o arquivo"): estudio.imagem("x", (64, 64), 1)
    def test_motor_mudo_e_cancelado(self):
        self.motor("time.sleep(30)\n"); t = time.time()
        with self.assertRaisesRegex(estudio.NaoDeu, "parou de responder"): estudio._roda(["-o", "x"], lambda *a: None, lambda: False, calado=0.5)
        self.assertLess(time.time() - t, 6)
    def test_video_vira_mp4_e_sem_conversor_fica_o_webm(self):
        self.motor("open(v('-o'),'wb').write(b'\\x1aE\\xdf\\xa3video')\n")
        with mock.patch.object(estudio, "_mp4", lambda de, w, a: b"\0\0\0\x18ftypmp42"): self.assertEqual(estudio.video("move", png(), (832, 480), 1)[4:8], b"ftyp")
        with mock.patch.object(estudio, "_mp4", lambda de, w, a: None): self.assertEqual(estudio.video("move", png(), (832, 480), 1)[:4], b"\x1aE\xdf\xa3")
        self.assertEqual(list(estudio.pasta().glob("saida-*")), [])
    def test_tamanho_do_video_segue_o_da_imagem(self):
        self.assertEqual(estudio.do_quadro(1024, 1024), (640, 640)); self.assertEqual(estudio.do_quadro(832, 1216), (576, 832)); self.assertEqual(estudio.do_quadro(1216, 832), (832, 576)); self.assertEqual(estudio.do_quadro(1920, 1088), (832, 480))


class Lista(unittest.TestCase):
    def test_todo_arquivo_e_https_e_tem_tamanho_e_conferencia(self):
        for n, (u, tam, sha) in estudio.PECAS.items():
            self.assertRegex(u, r"^https://(?:github\.com|huggingface\.co)/", n); self.assertRegex(sha, r"^[0-9a-f]{64}$", n); self.assertGreater(tam, 1_000_000, n)
            if "huggingface" in u: self.assertRegex(u, r"/resolve/[0-9a-f]{40}/", n)  # versão fixa: ninguém troca o arquivo por baixo


if __name__ == "__main__": unittest.main()
