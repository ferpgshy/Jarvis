"""Toda frase clicável do site responde certo e com voz (20/12/2026: 38 não clicavam e 80 respondiam mudo ou errado)."""
import html, json, pathlib, re, shutil, subprocess, unittest
R = pathlib.Path(__file__).resolve().parent.parent; SITE = R / "site"
JS = r"""
const fs=require('fs'),vm=require('vm'),h=fs.readFileSync('site.js','utf8'),i=h.indexOf('const MUS=['),j=h.indexOf('/* mostra uma resposta na ilha');
const ctx={HUD:{M:[{s:''},{s:''},{s:''}]},console,esc:t=>String(t)};vm.createContext(ctx);vm.runInContext(h.slice(i,j)+fs.readFileSync('falas.js','utf8')+';globalThis.entender=entender;globalThis.som_=som',ctx);
const VOZ=new Set(JSON.parse(h.match(/const VOZ=new Set\((\[.*?\])\)/)[1])),slug=t=>t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const out=[];for(const t of JSON.parse(process.argv[2])){let x;try{x=ctx.entender(t)}catch(e){out.push([t,'erro '+e]);continue}
 if(/Pergunta livre/.test(x.texto||''))out.push([t,'sem resposta']);if(!x.passos&&!x.texto&&!x.som&&!x.clipe&&!x.call)out.push([t,'vazia']);
 for(const p of x.passos||[x]){if(x.vozes){for(const k of x.vozes)if(!VOZ.has(k))out.push([t,'sem voz '+k])}else if(p.texto&&!p.mudo&&!VOZ.has(slug(p.fala||p.texto)))out.push([t,'sem voz: '+(p.fala||p.texto)])}}
console.log(JSON.stringify(out));
"""
@unittest.skipUnless(shutil.which("node") and SITE.exists(), "precisa do node e da pasta site")
class Falas(unittest.TestCase):
    def test_todas_respondem_com_voz(s):
        fs = sorted({html.unescape(re.sub(r"<[^>]+>", "", f)) for p in SITE.rglob("*.html") for f in re.findall(r'<span class="fala">(.*?)</span>', p.read_text(encoding="utf-8"))}); s.assertGreater(len(fs), 150)
        fs += ["toca Numb", "vai chover amanhã?", "deixa o ar em 18", "clipa isso", "abre o Discord", "modo valorant", "volume em 5", "bom dia, Jarvis"]
        p = subprocess.run(["node", "-e", JS.replace("process.argv[2]", "process.argv[1]"), json.dumps(fs)], cwd=SITE, capture_output=True, text=True, encoding="utf-8"); s.assertEqual(p.returncode, 0, p.stderr[:600]); s.assertEqual(json.loads(p.stdout), [])
    def test_todo_audio_existe(s):
        js = (SITE / "site.js").read_text(encoding="utf-8"); v = json.loads(re.search(r"const VOZ=new Set\((\[.*?\])\)", js).group(1)); s.assertEqual([k for k in v if not (SITE / "voz" / f"{k}.wav").exists()], [])
if __name__ == "__main__": unittest.main()
