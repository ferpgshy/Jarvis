"""As páginas do site: iguais ao que o gerador monta, sem link, arquivo ou âncora quebrados, e os endereços antigos (launcher, README) ainda chegam no lugar certo."""
import collections, html.parser, importlib.util, json, pathlib, re, shutil, subprocess, unittest
R = pathlib.Path(__file__).resolve().parent.parent; SITE = R / "site"
class Le(html.parser.HTMLParser):
    def __init__(s, t): super().__init__(); s.ids, s.links, s.arqs, s.tags, s.metas = [], [], [], collections.Counter(), {}; s.feed(t)
    def handle_starttag(s, tag, at):
        a = dict(at); s.tags[tag] += 1
        if a.get("id"): s.ids.append(a["id"])
        if tag == "a" and a.get("href"): s.links.append(a["href"])
        for k in ("src", "poster", "data-src"):
            if a.get(k): s.arqs.append(a[k])
        if tag == "link": s.metas[a.get("rel")] = a.get("href"); s.arqs += [a["href"]] if a.get("rel") in ("stylesheet", "icon", "preload") else []
        if tag == "meta" and a.get("name"): s.metas[a["name"]] = a.get("content")
        if tag == "img" and a.get("alt") is None: s.metas["img sem alt"] = a.get("src")

@unittest.skipUnless(SITE.exists() and (R / "ferramentas" / "paginas_site.py").exists(), "precisa das pastas site e ferramentas")
class Paginas(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        e = importlib.util.spec_from_file_location("ps", R / "ferramentas" / "paginas_site.py"); c.m = importlib.util.module_from_spec(e); e.loader.exec_module(c.m)
        c.p = {("/" if str(a) == "." else f"/{a.as_posix()}/"): Le((SITE / a / "index.html").read_text("utf-8")) for a in (x.parent.relative_to(SITE) for x in SITE.rglob("index.html"))}; c.p["/404.html"] = Le((SITE / "404.html").read_text("utf-8"))
    def leva(s, u, de):
        cam, _, anc = u.partition("#"); cam = cam.split("?")[0] or de
        if cam.startswith("/api/"): return
        s.assertTrue(cam in s.p or (SITE / cam.lstrip("/")).is_file(), f"{de}: {u} não existe")
        if anc: s.assertIn(anc, s.p[cam].ids, f"{de}: {u} aponta pra um lugar que não existe")
    def test_iguais_ao_gerador(s):
        for n, t in s.m.tudo().items(): s.assertEqual((SITE / n).read_bytes(), t.encode("utf-8"), f"{n}: rode python ferramentas/paginas_site.py")
    def test_links_e_arquivos_existem(s):
        for de, p in s.p.items():
            for u in p.links + p.arqs:
                if not re.match(r"https?:|mailto:|data:", u): s.assertTrue(u[0] in "/#", f"{de}: {u} é relativo"); s.leva(u, de)
    def test_enderecos_antigos(s):
        for k, u in s.m.ANTIGOS.items(): s.leva(u, k); s.assertNotIn(k, s.p["/"].ids, f"#{k} existe na inicial e o redirecionamento passaria por cima")
        fora = (R / "README.md").read_text("utf-8") + "".join(a.read_text("utf-8-sig") for a in (R / "launcher").glob("*.cs"))
        for c, k in re.findall(r"https://ei-jarvis\.vercel\.app(/[\w/-]*)?(?:#([\w-]+))?", fora):
            if k and c in ("", "/"): s.assertIn(k, s.m.ANTIGOS)
            else: s.leva((c or "/") + ("#" + k if k else ""), "README ou launcher")
    def test_navegador_antigo(s):
        """Object.hasOwn só existe do Chrome 93 pra cima: num navegador sem ela, os endereços antigos ainda levam pro lugar certo."""
        for a in SITE.glob("*.js"): s.assertNotIn("Object.hasOwn(", a.read_text("utf-8"), a.name)
        if not shutil.which("node"): s.skipTest("sem node")
        js = "delete Object.hasOwn;const r={};for(const h of ['#clipes','#constructor','#toString','#nada','']){let foi='';global.window=global;global.location={hash:h,replace:u=>foi=u};(0,eval)(require('fs').readFileSync(process.argv[1],'utf8'));r[h]=foi}console.log(JSON.stringify(r))"
        r = subprocess.run(["node", "-e", js, str(SITE / "antigos.js")], capture_output=True, text=True, encoding="utf-8"); s.assertEqual(r.returncode, 0, r.stderr)
        s.assertEqual(json.loads(r.stdout), {"#clipes": s.m.ANTIGOS["clipes"], "#constructor": "", "#toString": "", "#nada": "", "": ""})
    def test_cabecalho_de_cada_pagina(s):
        ts = []
        for de, p in s.p.items():
            if de != "/entrar/": s.assertEqual(p.tags["h1"], 1, de)  # lá são dois passos, um escondido por vez
            s.assertEqual([i for i, n in collections.Counter(p.ids).items() if n > 1], [], f"{de}: id repetido"); s.assertNotIn("img sem alt", p.metas, de)
            if p.metas.get("robots") != "noindex": s.assertTrue(40 <= len(p.metas.get("description") or "") <= 200, de); s.assertEqual(p.metas.get("canonical") or "https://ei-jarvis.vercel.app" + de, "https://ei-jarvis.vercel.app" + de); ts.append(p.metas["description"])
        s.assertEqual(len(ts), len(set(ts)))
    def test_so_roda_script_que_e_arquivo_do_site(s):
        cab = {c["key"]: c["value"] for c in json.loads((SITE / "vercel.json").read_text("utf-8"))["headers"][0]["headers"]}; regra = dict(x.strip().split(" ", 1) for x in cab["Content-Security-Policy"].split(";"))
        s.assertEqual(regra["script-src"], "'self'"); s.assertEqual(regra["frame-ancestors"], "'none'"); s.assertEqual(cab["X-Content-Type-Options"], "nosniff")
        for a in SITE.rglob("*.html"):
            t = a.read_text("utf-8"); s.assertEqual(re.findall(r"<script(?![^>]*src=)|\son[a-z]+=[\"']|href=[\"']javascript:|<script[^>]*src=[\"']https?:", t), [], f"{a.name}: a proteção do site bloqueia isso")
    def test_falas_e_marcas_do_changelog(s):
        t = s.m.versoes("## 9.9.9\n\n- **Oi**: `<b>` & tal\n- dois\n\n## 9.9.8\n- x\n"); s.assertEqual(t.count("<article"), 2); s.assertIn("<b>Oi</b>: <code>&lt;b&gt;</code> &amp; tal", t)
if __name__ == "__main__": unittest.main()
