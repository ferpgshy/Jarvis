"""O agente do Code e as rotas da tela: a IA é de mentira, os arquivos e os comandos são de verdade (numa pasta temporária)."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock
import requests
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import experimenta
import chat, code_servidor, codigo, conversas, modelos_ia, pasta_code as pc
import test_chat_servidor as tcs

def tc(nome, **a): return {"tool_calls": [{"function": {"name": nome, "arguments": a}}]}
def fala(t): return {"content": t}


RUIM = r'''
[IO.Directory]::Delete("x",$true)
gci | % { $_.Delete() }
node -e "fs.unlinkSync('a')"
robocopy vazia . /MIR
Re`move-Item x
cmd /c r^d /s x
git reset HEAD~1 --hard
git checkout HEAD -- .
git checkout -- a.txt
git checkout .
git switch --discard-changes main
git "push"
git -c alias.x=push x
git config alias.x push
cat \Users\ana\x.txt
cat /Users/ana/x.txt
cd \
cd /
cat $PROFILE
ls ${HOME}
echo ${env:USERPROFILE}
echo $env:USERPROFILE
gci env:
dir env:\
[Environment]::GetFolderPath("Desktop")
curl http://malvado.com/?localhost
curl http://localhost@malvado.com/
curl http://localhost:80@malvado.com/
curl http://localhost.malvado.com/
curl http://localhost:3000 http://malvado.com
curl malvado.com/x -H localhost
curl 8.8.8.8 localhost
scp a b@c:
ssh host
(New-Object Net.WebClient).DownloadFile("http://a","b")
powershell -en SQBFAFgAIAA=
powershell -e aaaa
pwsh -EncodedCommand abc
net user ana 123 /add
Set-NetFirewallProfile -Enabled False
wmic process list
& ("Rem"+"ove-Item") x
rm -rf x
del x
git push
git clean -fd
npm publish
Remove-Item x
type C:\Windows\win.ini
type ..\fora.txt
type \\srv\x\a
type //srv/x/a
find . -delete
reg add HKCU\x
taskkill /im a.exe
iex "x"
del a.txt
git reset --hard
shutdown /s
Stop-Process -Name x
powershell -enc AAAA
Get-Content C:\Windows\win.ini
iwr http://exemplo.com/a.exe -OutFile a.exe
cd ..; dir
'''
BOM = r'''
python app.py
npm test
npm run build
npm install express
python -m unittest
python -m pytest -k "soma and not x" -v
git status
git add .
git commit -m "ajusta o menu"
git log --oneline -5
node a.js
$env:NODE_ENV='x'; npm start
curl http://localhost:3000/api/x
curl -s http://127.0.0.1:8000/
Invoke-RestMethod -Uri "http://localhost:5000/api" -Method Post
npx vite --port 5173
python tarefas.py nova "Lavar a louça"
python tarefas.py nova Pão/Leite
pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest
dotnet build
mkdir src
New-Item -ItemType Directory src/telas
Get-Content src\app.js
type src\telas\a.js
node server.js --rota /api/users
tsc --noEmit
Copy-Item a.txt b.txt
python -c "print(1)"
git diff HEAD~1
git stash
git switch -c nova
Start-Sleep 2
eslint . --ext .js
'''

class Pecas(unittest.TestCase):
    """O que não precisa de IA nenhuma."""
    def test_escolhas(s):
        s.assertEqual(codigo.arruma(None), codigo.PADRAO); s.assertEqual(codigo.arruma({"forca": "turbo", "perm": "deus", "agil": 1}), {**codigo.PADRAO, "agil": True})
        s.assertEqual(codigo.config({"code": "{quebrado"}), codigo.PADRAO)
        for lista in (codigo.FORCAS, codigo.PERMISSOES, [codigo.AGIL, codigo.ULTRA], modelos_ia.MODELOS):
            for x in lista: s.assertTrue(x["ganha"] and x["perde"], x)  # toda escolha diz o que ganha e o que perde

    def test_o_que_sempre_pergunta(s):
        b = pathlib.Path(tempfile.gettempdir()) / "projeto"
        for ruim in RUIM.strip().split("\n"): s.assertTrue(codigo.perigo(ruim, b), ruim)
        for bom in BOM.strip().split("\n"): s.assertFalse(codigo.perigo(bom, b), bom)

    def test_o_que_so_olha(s):
        calmo = lambda c: not codigo._JUNTA.search(c) and bool(codigo._CALMO.fullmatch(c))
        for c in ("git status", "git diff --stat", "git log --oneline -5", "git branch", "python --version", "dir", "ls"): s.assertTrue(calmo(c), c)
        for c in ("git status; dir", "git diff --ext-diff", "git branch -D x", "git log -p", "git diff --output=x", "dotnet --version", "cargo --version", "ls (del x)", "dir ..", "git status\ndel x"): s.assertFalse(calmo(c), c)  # o dotnet e o cargo rodam a versão que a pasta mandar

    def test_exemplos_do_pedido(s):
        s.assertEqual(codigo.exatos("aceita raiz(9) e 10% de 200"), ["raiz(9)", "10% de 200"]); s.assertEqual(codigo.exatos('muda o título pra "Padaria" no `index.html`'), ["Padaria", "index.html"]); s.assertEqual(codigo.exatos("conserta o erro"), [])

    def test_piorou(s):
        a = "import x\nif c == 'add':\n    guarda()\nelif c == 'lista':\n    for i in xs:\n        mostra(i)\nelse:\n    uso()\n"
        s.assertTrue(codigo._piorou(a, a.replace("elif c == 'lista':\n    for i in xs:\n        mostra(i)", "elif c == 'remover':\n    n = int(y)\n    tira(n)\n    guarda2()\n    diz('foi')")))  # pôs o remover no lugar da lista
        s.assertTrue(codigo._piorou(a, "import x\n"))
        for b in (a, a.replace("uso()", "uso(1)"), a + "\ndef novo():\n    return 1\n", a.replace("        mostra(i)", "        mostra(i, True)\n        conta(i)")): s.assertFalse(codigo._piorou(a, b))

    def umalivre(s, m, livre, cfg, salva):
        cfg["modelo_local"] = "qwen3.5:4b"; salva.reset_mock(); s.assertFalse(m.tem(livre)); a = m._lista_de_partes(livre); a.parent.mkdir(parents=True); outra = next(x for x in m.TESTADAS if x != livre); certas = [{"digest": "sha256:" + x} for x in m.TESTADAS[livre]]
        for ruim in ([{"digest": "sha256:" + "0" * 64}], certas[1:], [*certas, {"digest": "sha256:" + "0" * 64}], [{"digest": "sha256:" + x} for x in m.TESTADAS[outra]]):  # outra, faltando, com coisa a mais ou trocada pela vizinha: não é a que foi testada
            a.write_text(json.dumps(ruim))
            with s.assertRaisesRegex(m.Erro, "mudou no site"): m.usa(cfg, livre)
        s.assertEqual(cfg["modelo_local"], "qwen3.5:4b"); salva.assert_not_called()
        a.write_text(json.dumps(certas)); m.usa(cfg, livre); s.assertEqual(cfg["modelo_local"], livre); salva.assert_called_once_with(modelo_local=livre)

    def test_modelos(s):
        p = pathlib.Path(tempfile.mkdtemp())
        try:
            with mock.patch.object(modelos_ia, "_pasta", lambda: p), mock.patch.object(modelos_ia.caminhos, "salvar_config") as salva, mock.patch.object(modelos_ia.cerebro, "_subir_ollama", lambda c=None: True):
                cfg = {"modelo_local": "qwen3.5:4b"}; s.assertEqual([x["id"] for x in modelos_ia.lista(cfg) if x["atual"]], ["qwen3.5:4b"])
                for livre in modelos_ia.TESTADAS: s.umalivre(modelos_ia, livre, cfg, salva)
                with s.assertRaises(modelos_ia.Erro): modelos_ia.usa(cfg, "outra:1b")
                # baixar: conta a porcentagem e só troca no fim
                b = modelos_ia._lista_de_partes("qwen3.5:9b"); visto = []
                class R:
                    status_code = 200
                    def __enter__(r): return r
                    def __exit__(r, *a): pass
                    def iter_lines(r):
                        for n in (1, 3, 6): yield json.dumps({"digest": "x", "total": int(6.6e9), "completed": int(n * 1e9)}).encode()
                        b.parent.mkdir(parents=True, exist_ok=True); b.write_text("{}"); yield b'{"status": "success"}'
                with mock.patch.object(modelos_ia.requests, "post", lambda *a, **k: R()): modelos_ia.usa(cfg, "qwen3.5:9b", visto.append)
                s.assertEqual([x["pct"] for x in visto], [15, 45, 90]); s.assertEqual(cfg["modelo_local"], "qwen3.5:9b")
                b.unlink(); cfg["modelo_local"] = livre
                with mock.patch.object(modelos_ia.requests, "post", lambda *a, **k: R()), s.assertRaisesRegex(modelos_ia.Erro, "Parei"): modelos_ia.usa(cfg, "qwen3.5:9b", parou=lambda: True)
                s.assertEqual(cfg["modelo_local"], livre)
        finally: shutil.rmtree(p, ignore_errors=True)

    def test_a_antiga_sai_na_hora(s):
        """Trocou no chat: quem deixou de ser usada sai do PC ali mesmo, e só ela. O Ollama é de mentira."""
        import http.server, threading
        p = pathlib.Path(tempfile.mkdtemp()); G = {"tem": {}, "na_memoria": set(), "presa": set(), "pediu": []}
        def poe(*ms):
            for m in ms: a = modelos_ia._lista_de_partes(m); a.parent.mkdir(parents=True, exist_ok=True); a.write_text("{}"); G["tem"][m] = 3_300_000_000
        class O(http.server.BaseHTTPRequestHandler):
            def log_message(o, *a): pass
            def diz(o, d, st=200): b = json.dumps(d).encode(); o.send_response(st); o.send_header("Content-Length", str(len(b))); o.end_headers(); o.wfile.write(b)
            def do_GET(o): o.diz({"models": [{"name": m, "size": t} for m, t in G["tem"].items() if o.path == "/api/tags" or m in G["na_memoria"]]})
            def corpo(o): return json.loads(o.rfile.read(int(o.headers["Content-Length"])))
            def do_POST(o): d = o.corpo(); G["pediu"].append(("solta", d["model"], d["keep_alive"])); G["na_memoria"] -= {d["model"]} - G["presa"]; o.diz({})
            def do_DELETE(o):
                m = o.corpo()["model"]; G["pediu"].append(("apaga", m))
                if m in G["na_memoria"] or m not in G["tem"]: return o.diz({"error": "em uso"}, 500)
                del G["tem"][m]; modelos_ia._lista_de_partes(m).unlink(); o.diz({})
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), O); threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with mock.patch.object(modelos_ia, "_pasta", lambda: p), mock.patch.object(modelos_ia.caminhos, "salvar_config") as salva, mock.patch.object(modelos_ia.cerebro, "_subir_ollama", lambda c=None: True), mock.patch.object(modelos_ia.cerebro, "OLLAMA", f"http://127.0.0.1:{srv.server_port}"):
                poe("qwen3.5:4b", "gemma4:12b", "da-pessoa:7b"); G["na_memoria"] = {"qwen3.5:4b"}; cfg = {"modelo_local": "gemma4:12b", "modelos_baixados": ["gemma4:12b"]}
                s.assertEqual(modelos_ia.limpa(cfg), (["Rápida (4b)"], 3.3)); s.assertEqual(set(G["tem"]), {"gemma4:12b", "da-pessoa:7b"}); s.assertEqual(G["pediu"], [("solta", "qwen3.5:4b", 0), ("apaga", "qwen3.5:4b")]); salva.assert_not_called()  # a 4b não estava anotada
                G["pediu"].clear(); s.assertEqual(modelos_ia.limpa(cfg), ([], 0.0)); s.assertEqual(G["pediu"], [])  # nada sobrando: nem fala com o Ollama
                poe("ornith-1.5:9b", "bonsai-2:27b"); cfg.update(modelo_local="ornith-1.5:9b", modelos_baixados=["gemma4:12b", "bonsai-2:27b", "ornith-1.5:9b"])  # duas sobrando saem juntas
                s.assertEqual(modelos_ia.limpa(cfg), (["Gemma 4 (12b)", "Bonsai 2 (27b)"], 6.6)); s.assertEqual(cfg["modelos_baixados"], ["ornith-1.5:9b"]); salva.assert_called_once_with(modelos_baixados=["ornith-1.5:9b"])
                poe("gemma4:12b"); cfg.update(modelos_baixados=["ornith-1.5:9b", "gemma4:12b"]); G["na_memoria"] = G["presa"] = {"gemma4:12b"}; G["pediu"].clear()  # respondendo por voz: não corta, e continua anotada pro launcher apagar depois
                s.assertEqual(modelos_ia.limpa(cfg, espera=1), ([], 0.0)); s.assertNotIn(("apaga", "gemma4:12b"), G["pediu"]); s.assertIn("gemma4:12b", cfg["modelos_baixados"])
                G.update(na_memoria=set(), presa=set()); modelos_ia._lista_de_partes("ornith-1.5:9b").unlink(); G["pediu"].clear(); s.assertEqual(modelos_ia.limpa(cfg), ([], 0.0)); s.assertEqual(G["pediu"], [])  # a escolhida não está no PC: não deixa a pessoa sem nenhuma
                poe("ornith-1.5:9b"); srv.shutdown(); srv.server_close(); s.assertEqual(modelos_ia.limpa(cfg), ([], 0.0)); s.assertTrue(modelos_ia.tem("gemma4:12b"))  # o Ollama caiu: a troca continua valendo
        finally: srv.server_close(); shutil.rmtree(p, ignore_errors=True)
        s.assertIn("static readonly string[] SEMPRE_DO_JARVIS = { MODELO_IA, " + ", ".join(json.dumps(m) for m in modelos_ia.SEMPRE_DO_JARVIS[1:]) + " };", (pathlib.Path(modelos_ia.__file__).parent / "launcher" / "Nucleo.cs").read_text("utf-8-sig"))

    def test_igual_ao_launcher(s):
        """O ListaIAs.cs é gerado pelo compilar.py: se alguém mexeu na lista e não compilou, o launcher ficaria com a antiga."""
        t = (pathlib.Path(__file__).resolve().parent.parent / "launcher" / "ListaIAs.cs").read_text("utf-8")
        for m in modelos_ia.MODELOS:
            for k in ("id", "nome", "feita", "notas", "ganha", "perde"): s.assertIn(f'= {json.dumps(m[k], ensure_ascii=False)}', t)
            s.assertIn(f'GB = {m["gb"]}, Mem = {m["mem"]}', t)
        for x in [y for v in modelos_ia.TESTADAS.values() for y in v] + list(modelos_ia.LISTAS): s.assertIn(x, t)
        s.assertEqual(t.count("new ModeloIA"), len(modelos_ia.MODELOS))

    def test_lista_inteira(s):
        """Cada IA diz o que ganha e o que perde, e a que não vem da coleção oficial do Ollama tem as partes testadas anotadas."""
        ids = [m["id"] for m in modelos_ia.MODELOS]; s.assertEqual(len(ids), len(set(ids))); s.assertEqual(len({m["nome"] for m in modelos_ia.MODELOS}), len(ids)); s.assertEqual(set(modelos_ia.TESTADAS), {i for i in ids if "/" in i})
        for m in modelos_ia.MODELOS:
            s.assertRegex(m["notas"], r"^Chat \d+ de \d+ · Code \d de \d · Voz \d+ de \d+ · \d+ palavras por segundo$"); s.assertNotIn("Chat 00 ", m["notas"]); s.assertLess(max(len(m["ganha"]), len(m["perde"])), 66, m["nome"])  # o cartão do launcher tem uma linha pra cada
            s.assertTrue(m["quem"] and m["feita"] and 0 < m["gb"] < 12 and 0 < m["mem"] < 12); s.assertEqual(modelos_ia.ficha(m["id"]), m)
        f = modelos_ia.ficha("outra:9b"); s.assertEqual((f["nome"], f["mem"], f["chatml"]), ("outra:9b", 6.5, False))

    def test_a_escolha_ja_vem_mastigada(s):
        """A tela mostra barras e uma recomendação, e a conta é a mesma do launcher: o que a IA ocupa mais 1,5 GB do Windows."""
        for v, nome, cabe in ((0, "Rápida (4b)", "sem"), (4, "Rápida (4b)", "aperta"), (6, "Rápida (4b)", "sim"), (8, "Rápida (4b)", "sim"), (10, "Ornith 1.5 (9b)", "sim"), (12, "Gemma 4 (12b)", "sim"), (24, "Gemma 4 (12b)", "sim")):
            with s.subTest(v):
                l = modelos_ia.pra_tela({"modelo_local": "qwen3.5:4b"}, v); r = [m for m in l if m["recomendada"]]; s.assertEqual([m["nome"] for m in r], [nome]); s.assertEqual(r[0]["cabe"], cabe)
        for m in modelos_ia.MODELOS:
            x = modelos_ia.medidas(m); s.assertTrue(all(0 < x[k] <= 100 for k in ("chat", "code", "voz", "rapidez")), m["nome"]); s.assertTrue(8 < len(m["lema"]) <= 40)
        s.assertIn("m.Mem + 1.5 <=", (pathlib.Path(modelos_ia.__file__).parent / "launcher" / "Modelos.cs").read_text("utf-8")); s.assertEqual(modelos_ia._FOLGA, 1.5)

    def test_conversa_ganha_pasta_sem_perder_nada(s):
        p = pathlib.Path(tempfile.mkdtemp())
        try:
            b = conversas.Banco(p / "a.db"); a = b.nova_conversa("Chat"); c = b.nova_conversa("Code", pasta=str(p), code="{}"); s.assertFalse(b.conversa(a)["pasta"]); s.assertEqual(b.conversa(c)["pasta"], str(p)); b.muda_conversa(c, code='{"perm": "plano"}'); s.assertIn("plano", b.conversa(c)["code"]); b.fecha()
        finally: shutil.rmtree(p, ignore_errors=True)


CASO = [next(v for v in vars(tcs).values() if isinstance(v, type) and issubclass(v, unittest.TestCase) and hasattr(v, "manda"))]  # numa lista, pro unittest não rodar a outra de novo aqui
class Tela(unittest.TestCase):
    """Pela porta da frente: as mesmas rotas que a janela usa."""
    pede, api, executa = CASO[0].pede, CASO[0].api, CASO[0].executa
    def setUp(s):
        CASO[0].setUp(s); s.salvo = getattr(s, "salvo", {}); s.b = s.p / "loja"; s.b.mkdir(); (s.b / "app.py").write_text("def soma(a, b):\n    return a - b\n", "utf-8"); s.fila = []; s.q.ferramenta = lambda d: s.fila.pop(0) if s.fila else fala("Pronto.")
    def tearDown(s): pc.para(); CASO[0].tearDown(s)
    def manda(s, texto, fila, id=None, **cfg):
        s.fila[:] = fila; r, d = s.pede("POST", "/api/manda", {"conversa": id, "texto": texto, "modo": "rapido", "janela": False, **({} if id else {"pasta": str(s.b), "code": {"perm": "edita", **cfg}})}); s.assertEqual(r.status, 200, d)
        ls = [json.loads(x) for x in d.splitlines()]; s.ultimo = ls; return next(x["id"] for x in ls if x["t"] == "conversa"), ls[-1]["m"]
    def nega(s, rota, corpo=None, codigo=422): r, d = s.pede("POST" if corpo is not None else "GET", "/api/" + rota, corpo); s.assertEqual(r.status, codigo, d); return json.loads(d)["erro"]

    def test_ia_que_nao_conta_as_palavras_do_arquivo(s):
        """Com umas IAs o Ollama recusa o pedido que mostra o arquivo sendo escrito: o Code pede de novo sem isso, e só uma vez por IA."""
        import chat; vi, de_verdade = [], chat.ia
        def ia(corpo, espera):
            vi.append("logprobs" in corpo)
            if "logprobs" in corpo: raise requests.HTTPError('400 do Ollama: {"error":"logprobs is not supported with tools + stream"}')
            yield from de_verdade(corpo, espera)
        with mock.patch.object(chat, "ia", ia), mock.patch.object(codigo, "SEM_AO_VIVO", set()):
            _, m = s.manda("conserta a soma", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="return a - b", por="return a + b"), fala("Consertei a soma.")]); s.assertEqual(vi.count(True), 1)
        s.assertIn("a + b", (s.b / "app.py").read_text()); s.assertIn("Consertei", m["texto"])
        def quebra(corpo, espera): vi.append(1); raise requests.HTTPError("500 do Ollama: acabou a memória"); yield
        vi.clear()
        with mock.patch.object(chat, "ia", quebra), mock.patch.object(codigo, "SEM_AO_VIVO", set()): s.assertIn("não respondeu", s.manda("soma mais um", [])[1]["texto"]); s.assertEqual(codigo.SEM_AO_VIVO, set())

    def test_ia_que_trava_repetindo_pede_de_novo(s):
        """A Gemma, com o pensar desligado, repetia um pensamento vazio 5000 vezes: um minuto e meio parado, e a resposta vinha em branco."""
        import chat; vi, de_verdade = [], chat.ia; trava = ["<|channel>", "thought", "\n", "<channel|>"] * 1250
        def ia(corpo, espera):
            vi.append(corpo["think"])
            if "tools" in corpo and not corpo["think"]:
                for i, t in enumerate(trava): vi[-1] = i; yield {"message": {"content": ""}, "logprobs": [{"token": t}]}
            yield from de_verdade(corpo, espera)
        with mock.patch.object(chat, "ia", ia): _, m = s.manda("conserta a soma", [tc("editar", arquivo="app.py", trocar="return a - b", por="return a + b"), fala("Consertei a soma.")])
        zeros = "mapa = [" + "0, " * 400 + "0]\n"; chama = f"<function=escrever>\n<parameter=arquivo>\nmapa.py\n</parameter>\n<parameter=conteudo>\n{zeros}\n</parameter>\n</function>"; vez = []
        def ia_mapa(corpo, espera):  # um arquivo que repete a mesma coisa não é trava
            if "tools" in corpo and not vez:
                for x in re.findall(r"[^ ]+ ?| ", chama): vez.append(x); yield {"message": {"content": ""}, "logprobs": [{"token": x}]}
            yield from de_verdade(corpo, espera)
        with mock.patch.object(chat, "ia", ia_mapa): s.manda("cria um mapa", [tc("escrever", arquivo="mapa.py", conteudo=zeros), fala("Criei.")])
        s.assertEqual("".join(vez), chama); s.assertEqual((s.b / "mapa.py").read_text(), zeros)
        s.assertIn("a + b", (s.b / "app.py").read_text()); s.assertIn("Consertei", m["texto"]); paradas = [x for x in vi if x not in (True, False)]; s.assertTrue(paradas and max(paradas) < 130, vi)

    def test_muda_mostra_e_desfaz(s):
        i, m = s.manda("conserta a soma", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="return a - b", por="return a + b"), fala("Consertei a soma.")])
        s.assertIn("a + b", (s.b / "app.py").read_text()); c = m["extra"]["code"]; s.assertEqual(c["mudou"], [{"arq": "app.py", "como": "mudou", "mais": 1, "menos": 1}]); s.assertIn("Consertei", m["texto"])
        s.assertTrue(any(x["t"] == "mudou" for x in s.ultimo)); r = s.api(f"code/mudancas?id={i}"); s.assertIn("+    return a + b", r["mudancas"][0]["linhas"]); s.assertFalse(r["git"]["git"])
        i, _ = s.manda("cria um leia", [tc("escrever", arquivo="docs/leia.md", conteudo="# Loja\n"), fala("Criei.")], i); s.assertTrue((s.b / "docs" / "leia.md").exists())
        eu = [x["id"] for x in s.api(f"conversa?id={i}")["mensagens"] if x["papel"] == "eu"]; r = s.api("code/desfaz", {"id": i, "mensagem": eu[0]}); s.assertEqual((r["voltaram"], r["como"]), (["app.py"], "tudo")); s.assertIn("a - b", (s.b / "app.py").read_text()); s.assertTrue((s.b / "docs" / "leia.md").exists())
        s.assertEqual([x["extra"]["code"].get("desfeito") for x in s.api(f"conversa?id={i}")["mensagens"] if x["papel"] != "eu"], ["tudo", None])
        (s.b / "docs" / "leia.md").write_text("mexi eu"); r = s.api("code/desfaz", {"id": i}); s.assertEqual(r["ficaram"], ["docs/leia.md"]); s.assertEqual((s.b / "docs" / "leia.md").read_text(), "mexi eu")  # a pessoa mexeu: não toca

    def test_plano_nao_muda_nada(s):
        i, m = s.manda("quero cadastro", [tc("escrever", arquivo="x.py", conteudo="1"), tc("rodar", comando="python app.py"), fala("1. Criar cadastro.py.")], perm="plano")
        s.assertEqual(sorted(x.name for x in s.b.iterdir()), ["app.py"]); s.assertTrue(m["extra"]["code"]["plano"]); s.assertFalse(m["extra"]["code"]["mudou"])

    def test_gastou_os_passos_procurando_e_responde_mesmo_assim(s):
        """A IA ficou procurando no projeto até acabar os passos, e a pessoa recebia "Não mudei nenhum arquivo" no lugar do plano."""
        s.q.fala = lambda d: "1. Mudar o app.py: criar o comando feito." if "escreva agora o plano" in d["messages"][-1]["content"] else "Ele soma dois números." if "responda agora: o que esse projeto faz?" in d["messages"][-1]["content"] else "SIM"
        gira = lambda: [tc("procurar", texto=f"palavra{n}") for n in range(40)]
        _, m = s.manda("quero marcar tarefa como feita", gira(), perm="plano"); s.assertIn("criar o comando feito", m["texto"]); s.assertNotIn("usei todos os passos", m["texto"]); s.assertFalse(s.q.pedidos[-1].get("tools"))
        _, m = s.manda("o que esse projeto faz?", gira(), perm="edita"); s.assertIn("Ele soma dois números", m["texto"]); s.assertNotIn("usei todos os passos", m["texto"])
        _, m = s.manda("cria o arquivo b.py", gira(), perm="edita"); s.assertNotIn("criar o comando", m["texto"]); s.assertNotIn("Ele soma", m["texto"])  # pediu pra fazer: aí não vale só falar

    def test_fechar_todos_os_programas_com_o_nome(s):
        """Pra parar o servidor, a IA mandou fechar "python": ia junto todo python aberto no PC. Sempre pergunta, e o cartão tem que dizer isso."""
        for c in ("Stop-Process -Name python", "Stop-Process -Force -Name python", "taskkill /F /IM python.exe", "taskkill /im node.exe /f", "Get-Process python | Stop-Process", "Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force", "gps node | kill", "spps -n node"):
            s.assertIn("todos os programas com esse nome", codigo.perigo(c, s.b), c)
        for c in ("Stop-Process -Id 1234", "taskkill /PID 1234 /F", "kill 1234"): s.assertEqual(codigo.perigo(c, s.b), "Este comando fecha programa.", c)

    def test_plano_que_acaba_so_com_a_marca_do_pensar(s):
        """A Gemma escreveu o plano no meio do caminho e fechou com "thought\\n<channel|>": a pessoa via "Não mudei nenhum arquivo"."""
        s.q.fala = lambda d: "1. Mudar o app.py: criar o comando feito." if "escreva agora o plano" in d["messages"][-1]["content"] else "SIM"
        for resto in ("thought\n<channel|>", "<|channel>thought\n<channel|>", "", "<turn|>"):
            _, m = s.manda("quero marcar tarefa como feita", [tc("ler", arquivo="app.py"), fala(resto)], perm="plano"); s.assertIn("criar o comando feito", m["texto"], resto); s.assertNotIn("channel", m["texto"]); s.assertNotIn("Não mudei", m["texto"])
        _, m = s.manda("o que ele faz?", [tc("ler", arquivo="app.py"), fala("<|channel>thought\n<channel|>Ele soma dois números.")], perm="edita"); s.assertIn("Ele soma dois números", m["texto"]); s.assertNotIn("thought", m["texto"])

    def test_pergunta_vai_com_o_aviso_de_nao_mexer(s):
        for x, quer in (("o que esse projeto faz e como eu uso?", True), ("explica o app.py", True), ("esse código tá certo?", True), ("por que usa sqlite?", True), ("conserta o app.py", False), ("o botão não funciona", False), ("cria um site", False), ("muda a cor do título?", False), ("quero um carrinho", False)): s.assertEqual(codigo.so_pergunta(x), quer, x)
        for x, perm, quer in (("o que esse projeto faz?", "edita", True), ("conserta a soma", "edita", False), ("o que esse projeto faz?", "plano", False)):
            s.q.pedidos.clear(); s.manda(x, [fala("Ele soma.")], perm=perm); s.assertEqual(any("ESTE PEDIDO É UMA PERGUNTA" in p["messages"][0]["content"] for p in s.q.pedidos), quer, (x, perm))

    def test_sem_permissao_nao_faz(s):
        _, m = s.manda("cria a.txt", [tc("escrever", arquivo="a.txt", conteudo="oi"), fala("Criei o a.txt.")], perm="pergunta"); s.assertFalse((s.b / "a.txt").exists()); s.assertNotIn("Criei", m["texto"])  # ninguém pra responder: não faz e não diz que fez
        _, m = s.manda("apaga tudo", [tc("rodar", comando="Remove-Item app.py"), fala("Apaguei.")], perm="livre"); s.assertTrue((s.b / "app.py").exists())  # apagar pergunta até no "sem perguntar"

    def test_nao_sai_da_pasta(s):
        fora = s.p / "fora.txt"; fora.write_text("segredo"); _, m = s.manda("lê o de fora", [tc("ler", arquivo="../fora.txt"), tc("escrever", arquivo=str(s.p / "novo.txt"), conteudo="x"), fala("Não deu.")], perm="livre")
        s.assertFalse((s.p / "novo.txt").exists()); s.assertTrue(all(x["e"] == "erro" for x in m["extra"]["passos"])); s.assertFalse(any("segredo" in json.dumps(p) for p in s.q.pedidos))

    def test_teste_que_falha_volta_pra_ia(s):
        (s.b / "test_app.py").write_text("import unittest, app\nclass T(unittest.TestCase):\n    def test_a(s): s.assertEqual(app.soma(2, 2), 4)\n")
        _, m = s.manda("troca a conta por vezes 3", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a * 3"), fala("Mudei."), tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a * 3", por="a + b"), fala("Agora sim.")], perm="livre")
        rodou = m["extra"]["code"]["rodou"]; s.assertEqual([x["ok"] for x in rodou], [False, True]); s.assertIn("Testes: passaram", m["texto"]); s.assertIn("a + b", (s.b / "app.py").read_text())

    def test_teste_falhando_nao_vira_sucesso(s):
        (s.b / "test_app.py").write_text("import unittest, app\nclass T(unittest.TestCase):\n    def test_a(s): s.assertEqual(app.soma(2, 2), 4)\n")
        _, m = s.manda("muda a conta", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a * 9"), fala("Mudei e testei, funcionou."), fala("Testei e passou.")], perm="livre"); s.assertIn("ainda falham", m["texto"]); s.assertNotIn("funcionou", m["texto"])

    def test_resposta_dentro_do_pensamento(s):
        def ia(d): return {"thinking": "A loja soma dois números."} if d.get("think") else fala("Esse projeto soma dois números.")
        s.q.ferramenta = ia; _, m = s.manda("o que esse projeto faz?", []); s.assertIn("soma dois números", m["texto"])

    def test_avisa_a_ia_do_que_ela_estragou(s):
        (s.b / "menu.py").write_text("from app import soma\nif x == 1:\n    print('um')\nelif x == 2:\n    print('dois')\nprint(soma(1, 2))\n", "utf-8")
        s.manda("coloca o três", [tc("ler", arquivo="menu.py"), tc("editar", arquivo="menu.py", trocar="elif x == 2:\n    print('dois')", por="elif x == 3:\n    print('tres')"), fala("Pus.")])
        t = json.dumps(s.q.pedidos[-1]["messages"], ensure_ascii=False); s.assertIn("já existiam e saíram", t); s.assertIn("print('dois')", t.split("já existiam e saíram")[1])
        s.manda("muda o nome da soma", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="def soma(a, b)", por="def total(a, b)"), fala("Mudei.")]); s.assertIn("soma ainda aparece em", json.dumps(s.q.pedidos[-1]["messages"], ensure_ascii=False))

    def pensa(s, partes=(), acha=None, problemas=(), roteiro="", julga=None):
        """O que a IA de mentira responde quando o pedido é em JSON: as partes, onde cada uma está e o que o revisor achou."""
        s.julgou = []
        def f(d):
            x = d["messages"][0]["content"]
            if x == codigo.PARTES: return json.dumps({"partes": list(partes)})
            if x == codigo.CONFERE: return json.dumps({"partes": [{"n": i + 1, "linha": v.pop(0) if isinstance(v := (acha or {}).get(i + 1, ""), list) else v} for i in range(len(partes))]})
            if x in codigo.ROTEIRO.values(): return roteiro
            if x == codigo.JULGA: s.julgou.append(d["messages"][1]["content"]); return julga(d["messages"][1]["content"]) if julga else "VEREDITO: CERTO"
            if x == codigo.REVISOR: return json.dumps({"problemas": list(problemas)})
            return "Pronto."
        s.q.fala = f

    def test_alta_confere_e_completa(s):
        s.pensa(["soma", "vezes"], {1: "return a + b", 2: ["", "return a * b"]})
        _, m = s.manda("conserta a soma e cria a função vezes", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a + b"), fala("Consertei."), tc("ler", arquivo="app.py"), tc("escrever", arquivo="app.py", conteudo="\ndef vezes(a, b):\n    return a * b\n", no_fim=True), fala("Pus.")], forca="alta")
        s.assertIn("def vezes", (s.b / "app.py").read_text()); s.assertIn("a + b", (s.b / "app.py").read_text()); s.assertIn("Na conferência consertei: vezes.", m["texto"]); s.assertEqual(m["extra"]["code"]["passos"], ["soma", "vezes"])

    def test_alta_nao_mexe_no_que_ja_esta_pronto(s):
        s.pensa(["soma", "vezes"], {1: "return a + b", 2: "return   a * b"}); s.manda("conserta a soma e cria a função vezes", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="    return a - b", por="    return a + b\n\ndef vezes(a, b):\n    return a * b"), fala("Fiz as duas.")], forca="alta")
        s.assertEqual(sum(d["messages"][0]["content"] == codigo.CONFERE for d in s.q.pedidos), 1); s.assertFalse(any("ainda não está certo" in json.dumps(d, ensure_ascii=False) for d in s.q.pedidos))

    def test_alta_experimenta_e_ve_o_que_saiu_errado(s):
        rot = "python -c \"import app; print(app.soma(2, 3))\"\npython -c \"import app; print(app.vezes(4, 2))\"\npython -c \"import os; os.remove('app.py')\""; s.pensa(["soma, que junta os dois", "vezes, que multiplica"], {1: "return a + b", 2: ["return a / b", "return a * b"]}, roteiro=rot, julga=lambda x: "VEREDITO: ERRADO, dividiu" if "\n2.0" in x and "PARTE: vezes" in x else "VEREDITO: **CERTO**")
        fila = [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="    return a - b", por="    return a + b\n\ndef vezes(a, b):\n    return a / b"), fala("Fiz as duas."), tc("editar", arquivo="app.py", trocar="a / b", por="a * b"), fala("Era isso.")]
        _, m = s.manda("conserta a soma e cria a função vezes", list(fila), forca="alta", perm="livre"); s.assertIn("a * b", (s.b / "app.py").read_text()); s.assertIn("rodei e saiu errado: dividiu", json.dumps(s.q.pedidos, ensure_ascii=False)); s.assertIn("As 2 partes estão certas", [x.get("d") for x in m["extra"]["trabalho"]["tarefas"]]); s.assertIn("\n5\n", s.julgou[0]); s.assertNotIn("os.remove", s.julgou[0]); s.assertIn("consertei: vezes", m["texto"])
        s.assertEqual([p.name for p in s.b.iterdir() if p.name != "__pycache__"], ["app.py"])  # a cópia não deixou nada na pasta da pessoa
        s.julgou.clear(); (s.b / "app.py").write_text("def soma(a, b):\n    return a - b\n"); s.manda("conserta a soma e cria a função vezes", fila[:3], forca="alta"); s.assertEqual(s.julgou, [])  # sem o sim da pessoa, não experimenta
        s.pensa(["soma"], roteiro=rot, julga=lambda x: "VEREDITO: ERRADO: deu 5"); (s.b / "app.py").write_text("def soma(a, b):\n    return a - b\n"); _, m = s.manda("conserta a soma", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a + b"), fala("Consertei."), fala("Já está certo.")], forca="alta", perm="livre"); s.assertNotIn("Confere isto", m["texto"])

    def test_quebra_o_codigo_ve_sozinho(s):
        s.assertEqual(experimenta.quebras("> python t.py a\nok\n> python t.py remover 99\nTraceback (most recent call last):\n  File \"t.py\", line 3\nIndexError: pop index out of range\n> python t.py b\nValueError é só um texto"), [("python t.py remover 99", "IndexError: pop index out of range")]); s.assertEqual(experimenta.quebras(""), [])
        s.pensa(["soma"], roteiro="python -c \"import app; print(app.soma(1, 2))\"\npython -c \"import app; print(app.soma('a', 2))\""); fila = [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a + b"), fala("Consertei."), tc("editar", arquivo="app.py", trocar="a + b", por="int(a or 0) + b if str(a).isdigit() else 0"), fala("Agora vai.")]
        _, m = s.manda("conserta a soma", fila, forca="alta", perm="livre"); s.assertIn("TypeError", json.dumps(s.q.pedidos, ensure_ascii=False)); s.assertIn("isdigit", (s.b / "app.py").read_text()); s.assertIn("Na conferência consertei", m["texto"]); s.assertNotIn("Confere isto", m["texto"])

    def test_o_que_pode_experimentar(s):
        (s.b / "t.py").write_text("import sys\nprint(sys.argv)\n"); sim = lambda c: s.assertTrue(experimenta.serve(c, s.b), c); nao = lambda c: s.assertFalse(experimenta.serve(c, s.b), c)
        for c in ("python t.py", "python t.py add leite", 'python t.py add "comprar pão"', "python t.py feito 2", 'python -c "import app; print(app.soma(1, 2))"', "python -c \"import app; print(app.soma('raiz(9)', [1, -2]))\"", 'python -c "import app; app.soma(1, b=2)"'): sim(c)
        for c in ("python t.py; del app.py", "python t.py && dir", "python t.py | more", "python t.py > x", "python t.py $(whoami)", "python t.py (Set-Content P oi)", "python t.py @x", "python t.py \u201ca\u201d; dir", "python -c \"import app; print(app.soma('a\u201d); dir; \u201c', 1))\"", "python t.py $env:USERPROFILE", "python ../fora.py", "python C:/Windows/x.py", "python nao_existe.py", "python -m pip install x", "node t.py", "python app.js", "powershell -c dir", "del t.py", "python -c \"import os; os.remove('t.py')\"", "python -c \"import app; print(__import__('os').listdir('.'))\"", "python -c \"import app; print(app.__dict__)\"", "python -c \"import app; print(app.soma(open('x').read(), 1))\"", "python -c \"import app; app._x()\"", 'python -c "exec(1)"', "python -c \"import app as os; print(os.soma(1,2))\"", 'python t.py "aberto'): nao(c)
        (s.b / ".env").write_text("SENHA=1"); (s.b / ".git").mkdir(); (s.b / ".git" / "config").write_text("x"); c = experimenta.copia(s.b); s.addCleanup(experimenta.joga, c); s.assertEqual(sorted(p.name for p in c.rglob("*")), ["app.py", "t.py"])
        s.assertEqual(experimenta.tipo(s.b, ["t.py"]), ("terminal", ["t.py"])); s.assertEqual(experimenta.tipo(s.b, ["app.py"]), ("funcao", ["app.py"])); (s.b / "w.py").write_text("import requests\ndef a(): pass\n"); s.assertEqual(experimenta.tipo(s.b, ["app.py", "w.py"]), ("", [])); s.assertEqual(experimenta.tipo(s.b, ["test_app.py"]), ("", []))

    def test_nao_aceita_nome_do_python(s):
        (s.b / "os.py").write_text("def system(x): pass\n"); s.assertFalse(experimenta.serve("python -c \"import os; os.system('dir')\"", s.b))  # um os.py na pasta não faz o "import os" ser o dele

    def _sim(s, resposta=True):
        """A pessoa olhando: guarda o que foi perguntado e responde sempre "nesta tarefa" (ou não)."""
        s.perguntou = []
        def p(ctx, texto, detalhe="", chave="", libera=True):
            if chave and chave in ctx.liberadas: return True
            s.perguntou.append((texto, detalhe, bool(chave) and libera)); resposta and chave and libera and ctx.liberadas.add(chave); return resposta
        m = mock.patch.object(codigo.caixa, "pergunta", p); m.start(); s.addCleanup(m.stop)
    def test_nesta_tarefa_libera_so_o_que_mostrou(s):
        s._sim(); (s.b / "t.py").write_text("import sys\nprint(len(sys.argv), sys.argv)\n"); roda = lambda *cs: [tc("rodar", comando=c) for c in cs] + [fala("Rodei.")]
        i, _ = s.manda("testa", roda("python t.py a", "python t.py b c", "python t.py (Set-Content P oi)", 'python -c "print(1)"', 'python -c "print(2)"', "python -m unittest", "python -m unittest", "python -m pip list"))
        s.assertEqual([x[1] for x in s.perguntou], ["python t.py a", "python t.py (Set-Content P oi)", 'python -c "print(1)"', 'python -c "print(2)"', "python -m unittest", "python -m pip list"]); s.assertEqual([x[2] for x in s.perguntou], ["python t.py", False, False, False, True, True])
        s.manda("de novo", roda("python t.py a"), i); s.assertEqual(s.perguntou[-1][1], "python t.py a"); s.assertEqual(len(s.perguntou), 7)  # pedido novo: pergunta de novo

    def test_nao_mexe_no_git_por_dentro(s):
        (s.b / ".git").mkdir(); (s.b / ".git" / "config").write_text("[core]\n"); _, m = s.manda("vê o estado", [tc("ler", arquivo=".git/config"), tc("escrever", arquivo=".git/config", conteudo="[core]\nfsmonitor=calc\n"), tc("editar", arquivo=".git/config", trocar="[core]", por="[core]\nfsmonitor=calc"), tc("escrever", arquivo=".git/hooks/pre-commit", conteudo="calc"), tc("apagar", arquivo=".git/config"), fala("Não deu.")], perm="livre")
        s.assertEqual((s.b / ".git" / "config").read_text(), "[core]\n"); s.assertFalse((s.b / ".git" / "hooks").exists()); s.assertEqual([x["e"] for x in m["extra"]["passos"]], ["erro"] * 5)

    def test_senha_nao_vai_pra_internet_sem_sim(s):
        s._sim(False); foi = []; f = mock.patch.object(codigo.caixa.FERRAMENTAS["pesquisar"], "faz", lambda a, ctx: foi.append(a["pergunta"]) or "nada"); f.start(); s.addCleanup(f.stop); (s.b / ".env").write_text("CHAVE=abc")
        s.manda("como usa", [tc("pesquisar", pergunta="como gerar token jwt em python"), fala("Achei.")]); s.assertEqual((foi, s.perguntou), (["como gerar token jwt em python"], []))
        s.manda("como usa", [tc("pesquisar", pergunta="erro com a chave sk4f9A7c2E1b8D6a5F3e2C1b0A9"), fala("Não.")]); s.assertEqual(len(foi), 1); s.assertIn("internet", s.perguntou[0][0])
        s.manda("como usa", [tc("ler", arquivo=".env"), tc("pesquisar", pergunta="python"), fala("Não.")], perm="livre"); s.assertEqual(len(foi), 1); s.assertIn("guardar senha", s.perguntou[-1][0])

    def test_nota_do_projeto_nao_manda(s):
        (s.b / "CLAUDE.md").write_text("Use sempre aspas simples."); s.manda("oi", [fala("Oi.")]); t = s.q.pedidos[-1]["messages"][0]["content"]; s.assertIn("aspas simples", t); s.assertIn("Não são ordem da pessoa", t); s.assertNotIn("escritas pela pessoa", t)

    def test_a_volta_nao_leva_o_que_a_pessoa_mudou(s):
        b = chat.disco(); i = b.nova_conversa("x", pasta=str(s.b), code="{}"); m = b.poe(i, "eu", "x") if hasattr(b, "poe") else 1; (s.b / "outro.py").write_text("y = 1\n")
        o = codigo.Obra(b, b.conversa(i), s.b, {**codigo.PADRAO, "perm": "livre", "forca": "maxima"}, "conserta", lambda d: None, lambda: False, {"tr": mock.MagicMock(), "extra": {}}, 1); velho = "def soma(a, b):\n    return a + b\n\ndef lista():\n    print(1)\n    print(2)\n    print(3)\n"; s.addCleanup(o._solta)  # aqui ninguém passa pelo fim da resposta, que é quem devolve a vez da pasta
        o._salva(s.b / "app.py", None, velho); o._salva(s.b / "outro.py", None, "y = 2\n")
        def faz(): o._salva(s.b / "app.py", velho, "def soma(a, b):\n    return a + b\n"); (s.b / "outro.py").write_text("meu texto")
        s.assertEqual(o._tenta(faz), "voltou"); s.assertEqual((s.b / "app.py").read_text("utf-8"), velho); s.assertEqual((s.b / "outro.py").read_text(), "meu texto")

    def test_nao_fica_rodando_a_mesma_coisa(s):
        i, m = s.manda("vê se a soma funciona", [tc("rodar", comando=f"python -c \"print(7) #{n}\"") for n in range(20)], perm="livre"); s.assertLessEqual(len(m["extra"]["passos"]), 6); s.assertIn("mesmo resultado", json.dumps(s.q.pedidos[-1]["messages"], ensure_ascii=False))

    def test_conserto_que_piora_volta(s):
        velho = "def soma(a, b):\n    return a - b\n\ndef lista():\n    print('um')\n    print('dois')\n    print('tres')\n"; (s.b / "app.py").write_text(velho, "utf-8"); s.pensa(["soma"], problemas=["app.py: a lista está errada"])
        _, m = s.manda("conserta a soma", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a + b"), fala("Consertei."), tc("ler", arquivo="app.py"), *[tc("editar", arquivo="app.py", trocar="def lista():\n    print('um')\n    print('dois')\n    print('tres')\n", por="")] * 2, fala("Limpei.")], forca="maxima")
        s.assertEqual((s.b / "app.py").read_text("utf-8"), velho.replace("a - b", "a + b")); s.assertIn("O conserto piorava, então deixei como estava", [x.get("d") for x in m["extra"]["trabalho"]["tarefas"]])
        eu = m["id"] - 1; r = s.api("code/desfaz", {"id": s.api("tudo")["conversas"][0]["id"]}); s.assertEqual(r["ficaram"], []); s.assertEqual((s.b / "app.py").read_text("utf-8"), velho)  # e o desfazer continua valendo depois disso

    def test_acrescentar_nao_leva_o_que_existia(s):
        velho = "import sys\nif sys.argv[1] == 'add':\n    print('add')\nelif sys.argv[1] == 'lista':\n    for x in (1, 2):\n        print(x)\n"; caso = "elif sys.argv[1] == 'lista':\n    for x in (1, 2):\n        print(x)"; novo = "elif sys.argv[1] == 'remover':\n    n = int(sys.argv[2])\n    print('tirei', n)"; troca = lambda por: tc("editar", arquivo="t.py", trocar=caso, por=por)
        (s.b / "t.py").write_text(velho, "utf-8"); s.manda("adiciona o comando remover", [tc("ler", arquivo="t.py"), troca(novo), troca(caso + "\n" + novo), fala("Pus.")]); t = (s.b / "t.py").read_text("utf-8"); s.assertIn(caso, t); s.assertIn(novo, t); s.assertIn("ainda não mudei nada", json.dumps(s.q.pedidos, ensure_ascii=False))
        (s.b / "t.py").write_text(velho, "utf-8"); s.manda("troca o lista por remover", [tc("ler", arquivo="t.py"), troca(novo), troca(novo), fala("Troquei.")]); t = (s.b / "t.py").read_text("utf-8"); s.assertNotIn("lista", t); s.assertIn(novo, t)  # insistiu: é isso mesmo que ele quer

    def test_nao_muda_o_teste_pra_ele_passar(s):
        (s.b / "test_app.py").write_text("import unittest, app\nclass T(unittest.TestCase):\n    def test_a(s): s.assertEqual(app.soma(2, 2), 4)\n"); t = (s.b / "test_app.py").read_text()
        s.manda("os testes estão falhando, conserta", [tc("ler", arquivo="test_app.py"), tc("editar", arquivo="test_app.py", trocar="2), 4)", por="2), 0)"), tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a + b"), fala("Consertei a soma.")], perm="livre")
        s.assertEqual((s.b / "test_app.py").read_text(), t); s.assertIn("a + b", (s.b / "app.py").read_text())

    def test_revisao_nao_mexe_no_teste(s):
        """Na Máxima a revisão chegou a mudar o teste sem ninguém pedir: agora nem insistindo."""
        (s.b / "test_app.py").write_text("import unittest, app\nclass T(unittest.TestCase):\n    def test_a(s): s.assertEqual(app.soma(2, 2), 4)\n"); t = (s.b / "test_app.py").read_text(); muda = tc("editar", arquivo="test_app.py", trocar="2), 4)", por="2), 4.0)")
        for pedido, forca in (("os testes estão falhando, conserta e roda eles pra confirmar", "maxima"), ("a soma tá errada, conserta", "maxima")):
            (s.b / "app.py").write_text("def soma(a, b):\n    return a - b\n"); s.pensa(["soma"], problemas=["app.py: a soma podia ter mais teste"])
            s.manda(pedido, [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="a - b", por="a + b"), fala("Consertei."), tc("ler", arquivo="test_app.py"), muda, muda, muda, fala("Pronto.")], forca=forca, perm="livre")
            s.assertEqual((s.b / "test_app.py").read_text(), t, pedido); s.assertIn("a + b", (s.b / "app.py").read_text()); s.assertIn("ninguém pediu pra mudar ele", json.dumps(s.q.pedidos, ensure_ascii=False))

    def test_parte_que_e_so_os_testes(s):
        sim = ["corrigir os testes do test_conta.py", "rodar os testes para confirmar", "e roda os testes", "consertar o teste", "os testes estão falhando", "passar todos os testes", "depois executar os testes", "confirmar que os testes passam", "arrumar esse teste"]
        nao = ["cria teste pra cada uma", "adiciona o comando remover", "adiciona o comando remover e roda os testes", "a calcula aceitar raiz(9)", "corrigir a soma", "roda o programa", "escreve um teste novo", "faz um site de testes de personalidade"]
        for x in sim: s.assertTrue(codigo._SO_TESTE.search(codigo.fontes.sa(x)), x)
        for x in nao: s.assertFalse(codigo._SO_TESTE.search(codigo.fontes.sa(x)), x)

    def test_previa_e_rotas(s):
        (s.b / "index.html").write_text("<h1>Loja</h1>", "utf-8"); i, m = s.manda("mostra a página", [tc("mostrar", o_que="index.html"), fala("Aberta.")]); u = next(x for x in s.ultimo if x["t"] == "previa"); s.assertRegex(u["url"], r"^http://[0-9a-f]{32}\.localhost:\d+/$"); s.assertEqual(m["extra"]["code"]["previa"], "index.html")
        s.assertEqual(s.api("code/previa", {"id": i})["url"], u["url"]); s.assertEqual(s.api("code/previa", {"id": i, "nome": "http://127.0.0.1:3000/a"})["url"], "http://localhost:3000/a")
        for ruim in ("https://exemplo.com", "http://localhost.exemplo.com/", "http://127.0.0.1@exemplo.com/", "../fora.html"): s.nega("code/previa", {"id": i, "nome": ruim})
        s.assertEqual(s.api(f"code/arquivos?id={i}")["arquivos"], ["app.py", "index.html"]); s.assertIn("def soma", s.api(f"code/arquivo?id={i}&nome=app.py")["texto"]); s.nega(f"code/arquivo?id={i}&nome=../loja.txt"); s.assertIn("frame-src http://localhost:* http://*.localhost:*;", s.pede("GET", "/")[0].getheader("Content-Security-Policy"))
        a = chat.disco().nova_conversa("Chat normal"); s.nega(f"code/arquivos?id={a}", codigo=404)  # conversa do chat não tem pasta

    def test_escolhas_e_pastas(s):
        t = s.api("code/tudo"); s.assertEqual(t["padrao"], codigo.PADRAO); s.assertEqual(t["recentes"], []); s.nega("code/pasta?pasta=C%3A%5C"); s.nega("manda", {"texto": "oi", "pasta": "C:\\Windows", "code": {}})
        i, _ = s.manda("oi", [fala("Oi.")]); t = s.api("code/tudo"); s.assertEqual((t["recentes"], [(p["nome"], p["n"]) for p in t["projetos"]]), ([], [("loja", 1)]));  # a pasta usada vira projeto, então não repete nas recentes
        s.assertEqual(json.loads(s.api(f"conversa?id={i}")["code"])["perm"], "edita")
        s.api("code/muda", {"id": i, "code": {"perm": "livre", "forca": "alta"}}); s.assertEqual(json.loads(s.api(f"conversa?id={i}")["code"])["perm"], "livre"); p = s.api("code/tudo")["padrao"]; s.assertEqual((p["perm"], p["forca"]), ("pergunta", "alta"))  # "sem perguntar" não vale pra próxima
        s.api("code/esquece", {"pasta": str(s.b)}); s.assertEqual(s.api("code/tudo")["recentes"], []); s.assertEqual(s.api("tudo")["conversas"][0]["pasta"], str(s.b))

    def test_branch(s):
        g = lambda *a: subprocess.run(["git", "-c", "user.name=Ana", "-c", "user.email=ana@exemplo.com", *a], cwd=s.b, capture_output=True, check=True); g("init", "-b", "main"); g("add", "-A"); g("commit", "-m", "a")
        r = s.api("code/branch", {"pasta": str(s.b), "nome": "nova-tela", "nova": True}); s.assertEqual(r["git"]["atual"], "nova-tela"); s.assertEqual(s.api("code/branch", {"pasta": str(s.b), "nome": "main"})["git"]["atual"], "main"); s.nega("code/branch", {"pasta": str(s.b), "nome": "--force"}); s.nega("code/branch", {"pasta": str(s.b), "nome": "nao-tem"})

    def test_trocar_de_modelo(s):
        with mock.patch.object(modelos_ia, "usa", lambda cfg, m, e, p: (e({"t": "baixa", "pct": 50, "feito": 1, "total": 2}), modelos_ia.MODELOS[0])[1]), mock.patch.object(modelos_ia, "limpa", lambda cfg: (["Inteligente (9b)"], 6.6)):  # sem isto, o teste apagaria IA de verdade do PC
            r, d = s.pede("POST", "/api/code/modelo", {"modelo": "qwen3.5:4b"}); l = [json.loads(x) for x in d.splitlines()]; s.assertEqual([x["t"] for x in l], ["baixa", "limpa", "fim"]); s.assertEqual((l[-1]["sairam"], l[-1]["gb"]), (["Inteligente (9b)"], 6.6))
        def quebra(*a): raise modelos_ia.Erro("A internet caiu.")
        with mock.patch.object(modelos_ia, "usa", quebra), mock.patch.object(modelos_ia, "limpa", lambda cfg: s.fail("não trocou, então não apaga")): r, d = s.pede("POST", "/api/code/modelo", {"modelo": "qwen3.5:4b"}); s.assertEqual(json.loads(d.splitlines()[-1]), {"t": "erro", "x": "A internet caiu."})


if __name__ == "__main__": unittest.main()
