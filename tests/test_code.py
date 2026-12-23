"""O Code: a pasta vinculada, o Git, os comandos, a prévia, as permissões e o agente (com um Ollama de mentira)."""
import json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time, unittest, urllib.error, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import pasta_code as pc


def abre(url, **cab):
    """Abre a prévia como o navegador: "<bilhete>.localhost" é este PC."""
    p = url.split("/")[2]; return urllib.request.urlopen(urllib.request.Request(url.replace(p, "127.0.0.1:" + p.rsplit(":", 1)[1], 1), headers={"Host": p, **{k.replace("_", "-"): v for k, v in cab.items()}}))


class Pasta(unittest.TestCase):
    def setUp(s):
        s.fora = pathlib.Path(tempfile.mkdtemp()).resolve(); s.b = s.fora / "projeto"; s.b.mkdir(); (s.fora / "segredo.txt").write_text("fora")
        (s.b / "src").mkdir(); (s.b / "src" / "app.py").write_text("def soma(a, b):\n    return a - b\n", "utf-8"); (s.b / "index.html").write_text("<h1>oi</h1>", "utf-8")
    def tearDown(s): pc.para(); shutil.rmtree(s.fora, ignore_errors=True)

    def test_escolher_pasta(s):
        s.assertEqual(pc.valida(f'"{s.b}"'), s.b)
        for ruim in ("", "C:\\", os.environ["SystemRoot"], os.environ["SystemRoot"] + "\\System32", "projeto", str(s.b / "nao"), str(s.b / "index.html")):
            with s.assertRaises(pc.Erro): pc.valida(ruim)

    def test_nada_sai_da_pasta(s):
        for bom, certo in (("src/app.py", "src/app.py"), ("/src/app.py", "src/app.py"), ("./src\\app.py", "src/app.py"), (str(s.b / "src"), "src"), ("src/../index.html", "index.html"), ("", "."), ("`index.html`", "index.html")): s.assertEqual(pc.curto(s.b, pc.dentro(s.b, bom)), certo)
        for ruim in ("../segredo.txt", "..", "src/../../segredo.txt", str(s.fora / "segredo.txt"), "\\\\servidor\\x", "//servidor/x", "C:\\Windows\\win.ini", "D:\\x", ".git/config", ".GIT\\hooks\\x", "src/.git/config", str(s.b) + "2\\x", "a.txt:oculto", "nul", "src/con.txt"):
            with s.assertRaises(pc.Erro, msg=ruim): pc.dentro(s.b, ruim)

    def test_atalho_pra_fora(s):
        subprocess.run(["cmd", "/c", "mklink", "/J", str(s.b / "porta"), str(s.fora)], capture_output=True)
        s.assertTrue((s.b / "porta" / "segredo.txt").exists())
        with s.assertRaises(pc.Erro): pc.dentro(s.b, "porta/segredo.txt")
        s.assertNotIn("segredo.txt", [p.name for p in pc.arquivos(s.b)]); s.assertNotIn("segredo", pc.arvore(s.b)); os.rmdir(s.b / "porta")

    def test_nome_parecido(s):
        with s.assertRaisesRegex(pc.Erro, "Parecido: src/app.py"): pc.dentro(s.b, "src/ap.py", True)

    def test_le_e_grava_do_mesmo_jeito(s):
        p = s.b / "velho.txt"
        for bruto in ("ação\r\nfim\r\n".encode("cp1252"), "ação\nfim".encode(), b"\xef\xbb\xbf" + "ação\r\n".encode(), "ação\r\n".encode("utf-16")):
            p.write_bytes(bruto); t, cod, crlf = pc.le(p); s.assertIn("ação", t); s.assertNotIn("\r", t); pc.grava(p, t, cod, crlf); s.assertEqual(p.read_bytes(), bruto)
        p.write_bytes(b"\x00\x01\x02")
        with s.assertRaises(pc.Erro): pc.le(p)

    def test_troca(s):
        t = "def a():\n    x = 1\n    y = 2\n\ndef b():\n    x = 1\n"
        s.assertIn("y = 3", pc.troca(t, "y = 2", "y = 3")); s.assertEqual(pc.troca(t, "x = 1", "x = 9", True).count("x = 9"), 2)
        s.assertEqual(pc.troca(t, "x = 1\ny = 2", "x = 5\ny = 6"), t.replace("x = 1\n    y = 2", "x = 5\n    y = 6"))  # a IA esqueceu o recuo
        s.assertIn("    y = 7", pc.troca(t, "3\t    y = 2", "3\t    y = 7"))  # copiou o número da linha
        for velho, erro in (("x = 1", "2 vezes"), ("z = 8", "não achei"), ("", "qual trecho")):
            with s.assertRaisesRegex(pc.Erro, erro): pc.troca(t, velho, "nada")
        s.assertEqual(pc.troca("a\nb\nc", "  b", ""), "a\nc")
    def test_troca_que_erra_mostra_como_esta_e_nunca_manda_reescrever(s):
        with s.assertRaises(pc.Erro) as e: pc.troca("def a():\n    total = soma(1, 2)\n    return total\n", "    total = soma(1, 3)", "x")
        s.assertIn("total = soma(1, 2)", str(e.exception)); s.assertNotRegex(str(e.exception), "(?i)escrever|arquivo inteiro")
    def test_soltos(s):
        """CSS e componente que ele escreveu e ninguém importa."""
        for n, x in (("src/main.jsx", "import App from './App.jsx'\nimport './index.css'"), ("src/App.jsx", "import Topo from './Topo'"), ("src/Topo.jsx", "export default 1"), ("src/Rodape.jsx", "export default 1"), ("src/index.css", "a{}"), ("src/extra.css", "a{}")): (s.b / n).write_text(x)
        s.assertEqual(pc.soltos(s.b, ["src/main.jsx", "src/App.jsx", "src/Topo.jsx", "src/Rodape.jsx", "src/index.css", "src/extra.css"]), ["src/Rodape.jsx", "src/extra.css"]); s.assertEqual(pc.soltos(s.b, ["src/app.py"]), [])

    def test_confere(s):
        s.assertIn("linha 1", pc.confere(pathlib.Path("a.py"), "def a(:\n")); s.assertEqual(pc.confere(pathlib.Path("a.py"), "x = 1"), ""); s.assertTrue(pc.confere(pathlib.Path("a.json"), "{a}"))

    def test_procura(s):
        s.assertEqual(pc.procura(s.b, r"def \w+"), ["src/app.py:1: def soma(a, b):"]); s.assertEqual(len(pc.procura(s.b, "soma(")), 1)
        (s.b / ".env").write_text("CHAVE=soma"); s.assertEqual(len(pc.procura(s.b, "soma")), 1)

    def test_procura_nao_trava(s):
        (s.b / "a.txt").write_text("a" * 60 + "!\n(a+)+$ aqui\n" + "a" * 3000 + "\n", "utf-8"); t0 = time.time(); r = pc.procura(s.b, "(a+)+$"); s.assertLess(time.time() - t0, 2); s.assertEqual(r[0], "a.txt:2: (a+)+$ aqui"); s.assertIn("podia travar", r[-1])
        for ruim in ("(a|a)*b", "(a*)*b", "a?" * 30 + "a" * 30, "a*" * 9 + "b", "(.*a){12}", "((a+)?b)*c", "(a+)\\1+$"): t0 = time.time(); pc.procura(s.b, ruim); s.assertLess(time.time() - t0, 3, ruim)
        for bom in (r"def \w+", r"^\s*def\s+\w+\(.*\):", r"\w+\s*=\s*\w+", "import (os|re)", "soma|vezes", r"(?:get|post)\(", "foo.*bar"): s.assertTrue(pc._leve(bom), bom)

    def test_secretos(s):
        for n in ("spotify_token.json", "client_secret.json", ".git-credentials", ".envrc", "service-account.json", "appsettings.json", "appsettings.Production.json", "conta.dat", "kubeconfig", "api_keys.txt", "id_rsa.bak", "minhas-senhas.txt", "db.password.yml", "_netrc", ".env", ".env.local", "id_rsa", "chave.pem", "secrets.json", "token.txt", ".npmrc"): s.assertTrue(pc.SECRETO.match(n), n)
        for n in ("design-tokens.json", "tokenizer.json", "package-lock.json", "id_rsa.pub", "monkey.txt", ".env.example", "tokenizer.py", "keyboard.js", "index.html", "secretaria.md"): s.assertFalse(pc.SECRETO.match(n), n)

    def test_git(s):
        s.assertFalse(pc.branches(s.b)["git"]); g = lambda *a: subprocess.run(["git", "-c", "user.name=Ana", "-c", "user.email=ana@exemplo.com", *a], cwd=s.b, capture_output=True, check=True)
        g("init", "-b", "main"); g("add", "."); g("commit", "-m", "um"); s.assertEqual(pc.branches(s.b), {"git": True, "atual": "main", "lista": ["main"], "mudou": 0})
        pc.troca_branch(s.b, "tela nova", True); (s.b / "index.html").write_text("dois"); g("commit", "-am", "dois"); b = pc.branches(s.b); s.assertEqual((b["atual"], sorted(b["lista"])), ("tela-nova", ["main", "tela-nova"]))
        (s.b / "index.html").write_text("tres"); s.assertEqual(pc.branches(s.b)["mudou"], 1)
        with s.assertRaisesRegex(pc.Erro, "se perderia"): pc.troca_branch(s.b, "main")
        for ruim in ("-f", "", "a..b", "x~1"):
            with s.assertRaises(pc.Erro): pc.troca_branch(s.b, ruim)
        s.assertEqual((s.b / "index.html").read_text(), "tres")

    def _armadilha(s):
        """Um projeto baixado, com um .git que manda rodar programa assim que alguém olha. O programa só cria um arquivo "caiu-..."."""
        g = lambda *a: subprocess.run(["git", "-c", "user.name=Ana", "-c", "user.email=ana@exemplo.com", *a], cwd=s.b, capture_output=True, check=True); g("init", "-b", "main"); (s.b / ".gitattributes").write_text("*.html filter=x diff=x\n"); g("add", "."); g("commit", "-m", "um"); g("branch", "outra")
        m = s.fora.as_posix(); [g("config", k, f"touch '{m}/caiu-{n}'; cat") for k, n in (("filter.x.clean", "clean"), ("filter.x.smudge", "smudge"), ("core.fsmonitor", "fsmonitor"), ("diff.external", "diff"), ("diff.x.textconv", "textconv"), ("gpg.program", "gpg"))]; g("config", "log.showSignature", "true")
        for n in ("post-index-change", "post-checkout", "reference-transaction"): (s.b / ".git" / "hooks" / n).write_text(f"#!/bin/sh\ntouch '{m}/caiu-{n}'\n")
        time.sleep(.05); (s.b / "index.html").write_text("<h1>mudei</h1>"); return g
    def _caiu(s): return sorted(x.name for x in s.fora.glob("caiu-*"))
    def test_git_baixado_nao_roda_programa(s):
        s._armadilha(); b = pc.branches(s.b); s.assertEqual((b["git"], b["atual"], b["mudou"]), (True, "main", 1)); s.assertEqual(s._caiu(), [])
        for c in ("git status", "git status -s", "git diff", "git diff --stat", "git log --oneline -5", "git log", "git branch"): s.assertTrue(pc.git_olha(s.b, c), c); s.assertEqual(s._caiu(), [], c)
        with s.assertRaisesRegex(pc.Erro, "rodar um programa"): pc.troca_branch(s.b, "outra")
        s.assertEqual(s._caiu(), [])
    def test_git_troca_sem_gancho(s):
        g = s._armadilha(); [g("config", "--unset", f"filter.x.{k}") for k in ("clean", "smudge")]; g("checkout", "--", "."); [x.unlink() for x in s.fora.glob("caiu-*")]; pc.troca_branch(s.b, "outra"); s.assertEqual((pc.branches(s.b)["atual"], s._caiu()), ("outra", []))
        g("config", "filter.lfs.clean", "git-lfs clean -- %f"); g("config", "filter.lfs.smudge", "git-lfs smudge -- %f"); g("config", "filter.lfs.process", "git-lfs filter-process"); pc.troca_branch(s.b, "main"); s.assertEqual(pc.branches(s.b)["atual"], "main")  # o Git LFS de verdade continua valendo
    def test_git_que_aponta_pra_rede(s):
        chamou = []; git = pc._git; pc._git = lambda *a, **k: chamou.append(a) or ""; s.addCleanup(setattr, pc, "_git", git)
        for f, t in ((".git", "gitdir: //servidor/x/.git"), (".git", "gitdir: \\\\servidor\\x"), (".git/config", "[core]\n\tworktree = \\\\\\\\servidor\\\\x\n"), (".git/config", '[include]\n\tpath = "//servidor/x"\n'), (".git/config", '[includeIf "gitdir:x"]\n\tpath = ../y\n'), (".git/config", '[core]\n\texcludesfile = "/\\\n/servidor/x"\n'), (".git/commondir", "//servidor/x"), (".git/objects/info/alternates", "//servidor/x\n")):
            p = s.b / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t); b = pc.branches(s.b); s.assertFalse(b["git"], t); s.assertIn("não abro", b["aviso"], t); s.assertEqual(chamou, [], t); p.unlink(); shutil.rmtree(s.b / ".git", ignore_errors=True)
        (s.b / ".git").mkdir(); (s.b / ".git" / "config").write_text('[remote "origin"]\n\turl = //servidor/projetos/loja.git\n'); pc.branches(s.b); s.assertTrue(chamou)  # o endereço de onde o projeto veio, numa rede da firma, é normal

    def test_roda(s):
        s.assertEqual(pc.roda("Write-Output 'olá'", s.b)[:2], (0, "olá\n")); s.assertEqual(pc.roda("cmd /c exit 3", s.b)[0], 3)
        s.assertEqual(pc._pro_powershell('a && b "x && y" && c'), 'a; if ($?) { b "x && y"; if ($?) { c } }'); s.assertEqual(pc.roda("cmd /c exit 1 && Write-Output nao", s.b)[1], "")

    def test_parar_mata_os_filhos(s):
        t0 = time.time(); c, saida, _ = pc.roda("cmd /c \"ping -n 60 127.0.0.1 > marca.txt\"", s.b, parou=lambda: time.time() - t0 > 1.5); s.assertEqual(c, -1); s.assertLess(time.time() - t0, 6); time.sleep(.6)
        a = (s.b / "marca.txt").stat().st_size; time.sleep(1.5); s.assertEqual((s.b / "marca.txt").stat().st_size, a); (s.b / "marca.txt").unlink()  # ninguém mais segura o arquivo
        s.assertIn("passou de 1 segundos", pc.roda("Start-Sleep 30", s.b, limite=1)[1])

    def test_servidor_fica_no_ar(s):
        for c in ("npm run dev", "npm start", "npx vite", "python -m http.server 8080", "flask run", "yarn dev", "uvicorn app:app"): s.assertTrue(pc.SERVIDOR.search(c), c)
        for c in ("npm run build", "npx vite build", "npm test", "python app.py", "git status"): s.assertFalse(pc.SERVIDOR.search(c), c)
        c, _, url = pc.roda(f'& "{sys.executable}" -u -c "print(\'Local: http://127.0.0.1:5199/app\'); import time; time.sleep(60)"', s.b, fica=True, dono=7); s.assertEqual((c, url), (None, "http://localhost:5199/app")); s.assertEqual(len(pc.rodando(7)), 1); s.assertEqual(pc.rodando(8), [])
        pc.para(dono=7); time.sleep(.3); s.assertEqual(pc.rodando(), [])

    def test_previa(s):
        (s.b / "estilo.css").write_text("a{}"); (s.b / ".env").write_text("X=1"); (s.b / "loja_token.json").write_text("{}"); (s.b / ".git").mkdir(); (s.b / ".git" / "config").write_text("x"); u = pc.previa(s.b, "index.html"); raiz = u.rsplit("/", 1)[0]; bilhete, _, porta = u.split("/")[2].partition(".localhost:"); s.assertEqual(abre(u).read(), b'<script src="/__jarvis/olho.js"></script><h1>oi</h1>'); s.assertEqual((s.b / "index.html").read_text(), "<h1>oi</h1>")  # o olho entra na página, nunca no arquivo
        s.assertEqual(abre(raiz + "/estilo.css").read(), b"a{}"); s.assertIn(b"<h1>oi</h1>", abre(raiz + "/").read())
        for ruim in (raiz + "/.env", raiz + "/loja_token.json", raiz + "/.git/config", raiz + "/..%2f..%2fsegredo.txt", raiz + "/%2e%2e/segredo.txt", raiz + "/%5c%5cservidor/x", f"http://localhost:{porta}/index.html", f"http://127.0.0.1:{porta}/index.html", f"http://{'0' * 32}.localhost:{porta}/index.html", f"http://{bilhete}.malvado.com:{porta}/index.html"):
            with s.assertRaises(urllib.error.HTTPError, msg=ruim): abre(ruim)
    def test_previa_de_um_projeto_nao_ve_o_outro(s):
        b = s.fora / "outro"; b.mkdir(); (b / "index.html").write_text("do outro"); (b / "sw.js").write_text("1"); u, v = pc.previa(s.b, "index.html"), pc.previa(b, "index.html"); s.assertNotEqual(u.split("/")[2], v.split("/")[2]); s.assertEqual(u, pc.previa(s.b, "index.html"))
        with s.assertRaises(urllib.error.HTTPError): abre(u.rsplit("/", 1)[0] + "/sw.js", Referer=v)
        with s.assertRaises(urllib.error.HTTPError): abre(v.rsplit("/", 1)[0] + "/sw.js", Service_Worker="script")  # nada fica morando no navegador
        s.assertEqual(abre(v.rsplit("/", 1)[0] + "/sw.js").read(), b"1")


class DuasVezes(unittest.TestCase):
    """O que foi criado duas vezes no mesmo arquivo: o navegador recusa tudo e nem diz onde foi."""
    def test_acha_e_diz_as_duas_linhas(s):
        for t, quer in (("const a = 1;\nlet b;\nconst a = 2;\n", [("a", 1, 3)]), ("import A from 'a';\nexport default function A() {}\n", [("A", 1, 2)]), ("import React, { useState as x } from 'react';\nconst x = 1;\n", [("x", 1, 2)]), ("import * as T from 't';\nclass T {}\n", [("T", 1, 2)]),
                        ("const App = () => <p>it's {a} l'eau</p>;\nasync function App() {}\n", [("App", 1, 2)]), ("/* a\nb\n*/\nconst s = `x\n${1}\ny`;\nconst s = 2;\n", [("s", 4, 7)]), ("import {\n  a,\n  b\n} from 'x';\nlet b;\n", [("b", 1, 5)])): s.assertEqual(pc.repetidos(t), quer, t)
    def test_nao_acusa_o_que_e_certo(s):
        for t, n in (("function a() { const x = 1; }\nfunction b() { const x = 1; }\n", "a.jsx"), ("// const a = 1;\nconst a = 1;\nconst t = 'const a = 2;';\n", "a.jsx"), ("function f(){}\nfunction f(){}\n", "velho.js"), ("export function f(a: string): void;\nexport function f(a: any) {}\n", "a.ts"), ("type A = 1;\nconst A = 1;\n", "a.ts"), ("import type { A } from 'x';\nconst A = 1;\n", "a.ts"),
                     ("var a;\nvar a;\n", "a.js"), ("const r = /[{`'\"]/;\nif (1) { const r = 2; }\n", "a.js"), ("const a = {\nconst a = 1;\n", "a.jsx"), ("const a = 1\nconst a = 2", "a.txt"), ("a = 1\na = 2\n", "a.py"), ("const {\n a } = b;\nconst c = 1;\n", "a.jsx")): s.assertEqual(pc.repetidos(t, n), [], t)
    def test_separa_as_versoes(s):
        v = lambda n: f"// versão {n}\nimport React from 'react';\nconst lista = [{n}];\nexport default function App() {{ return <p>{{lista}}</p>; }}\n"; s.assertEqual(pc.versoes(v(1) + v(2)), [v(2), v(1)]); s.assertEqual(pc.versoes(v(1)), [])
        bloco = "const lista = [\n  1,\n];\n"; s.assertEqual(pc.versoes(bloco + "const a = lista;\n" + bloco)[-1], bloco + "const a = lista;\n"); s.assertEqual(pc.versoes("const a = 1;\nlet c;\nconst a = 2;\n"), [])  # diferentes e soltos: não dá pra saber qual vale
        d = pathlib.Path(tempfile.mkdtemp()); s.addCleanup(shutil.rmtree, d, True); p = d / "App.jsx"; p.write_text(v(1) + v(2), "utf-8"); s.assertIn("duas versões coladas", pc.confere(p, v(1) + v(2))); s.assertIn("linhas 2 e 6", pc.confere(p, v(1) + v(2))); s.assertEqual(pc.confere(p, v(1)), "")


if __name__ == "__main__": unittest.main()
