"""Tira o texto dos arquivos que a pessoa solta no chat: PDF, Word, Excel, PowerPoint, texto, tabela e código. Tudo dentro do PC.
O arquivo nunca é aberto por programa nenhum nem executado: só lido como dado. Imagem não passa por aqui (quem olha é o Qwen)."""
import io, json, re, subprocess, sys, time, zipfile
import xml.etree.ElementTree as ET

LIMITE = 25 * 1024 * 1024; MAX_LETRAS = 1_500_000; MAX_ABERTO = 120 * 1024 * 1024; MAX_XML = 60 * 1024 * 1024; MAX_PAGINAS = 600; MAX_SEGUNDOS = 45; MAX_RAM = 1_500_000_000
TEXTO = set("txt md markdown csv tsv json jsonl xml html htm css js ts jsx tsx py java c h cpp hpp cs go rs rb php sql sh ps1 bat cmd ini cfg conf toml yaml yml log srt vtt tex lua kt swift r dart vue svelte gd env".split())
SENHA = "Esse arquivo tem senha. Salve uma cópia sem senha e solte aqui de novo."


class NaoDeu(Exception):
    """O motivo já vem pronto pra mostrar pra pessoa."""


def ler(nome, dado):
    """(nome, bytes) -> {"tipo", "texto", "detalhe"}. NaoDeu com o motivo em português se não der."""
    if not dado: raise NaoDeu("Esse arquivo está vazio.")
    if len(dado) > LIMITE: raise NaoDeu("Esse arquivo passa de 25 MB. Divide ele e manda a parte que importa.")
    ext = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if dado[:5] == b"%PDF-" or ext == "pdf": tipo, (texto, det) = "PDF", _a_parte("pdf", dado)
    elif dado[:4] == b"PK\x03\x04":
        if ext not in FORMATOS: raise NaoDeu("Esse tipo eu ainda não leio. Vai PDF, Word, Excel, PowerPoint, texto, código e imagem.")
        tipo = {"docx": "DOC", "pptx": "PPT"}.get(ext, "XLS")
        texto, det = _a_parte(ext, dado)
    elif ext in ("doc", "xls", "ppt"): raise NaoDeu(f"Esse é o formato antigo do Office (.{ext}). Abre ele e salva como .{ext}x que eu leio.")
    elif ext in TEXTO or _parece_texto(dado): tipo, (texto, det) = {"csv": "CSV", "md": "MD"}.get(ext, "TXT" if ext in ("txt", "log", "") else ext.upper()[:4]), _texto(dado)
    else: raise NaoDeu("Esse tipo eu ainda não leio. Vai PDF, Word, Excel, PowerPoint, texto, código e imagem.")
    demais = len(texto) > MAX_LETRAS * 2; texto = texto[:MAX_LETRAS * 2]  # corta antes de arrumar
    texto = re.sub(r"\n{4,}", "\n\n\n", "\n".join(l.rstrip() for l in texto.replace("\r\n", "\n").replace("\x00", "").split("\n"))).strip()
    if not texto: raise NaoDeu("Não achei texto nesse arquivo." if tipo != "PDF" else "Esse PDF é só imagem (foi escaneado), não tem texto pra ler. Tira um print da página e manda a imagem.")
    if demais or len(texto) > MAX_LETRAS: texto = texto[:MAX_LETRAS]; det += ", li só o começo"
    return {"tipo": tipo, "texto": texto, "detalhe": det}


def _a_parte(tipo, dado):
    """PDF e Office são lidos por outro processo, com hora e memória contadas: arquivo feito pra travar derruba só ele, não o Jarvis."""
    p = subprocess.Popen([sys.executable, "-X", "utf8", __file__, tipo], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=0x08000000 | 0x00004000 if sys.platform == "win32" else 0)
    import psutil, threading
    cx = []; t = threading.Thread(target=lambda: cx.append(p.communicate(dado)[0]), daemon=True); t.start(); fim = time.time() + MAX_SEGUNDOS + 15; motivo = ""
    while t.is_alive():
        t.join(0.2)
        try: ram = psutil.Process(p.pid).memory_info().rss
        except psutil.Error: ram = 0
        if ram > MAX_RAM: motivo = "Esse arquivo gasta memória demais pra ler. Divide ele e manda a parte que importa."
        elif time.time() > fim: motivo = "Esse arquivo demorou demais pra ler. Divide ele e manda a parte que importa."
        if motivo: p.kill(); t.join(5); raise NaoDeu(motivo)
    try: d = json.loads(cx[0])
    except (IndexError, ValueError): raise NaoDeu("Esse arquivo parece estragado: não consegui abrir.")
    if "erro" in d: raise NaoDeu(d["erro"])
    return d["texto"], d["det"]

def _filho(tipo):
    try: texto, det = FORMATOS[tipo](sys.stdin.buffer.read()); d = {"texto": texto[:MAX_LETRAS * 2 + 1], "det": det}
    except NaoDeu as e: d = {"erro": str(e)}
    except Exception: d = {"erro": "Esse arquivo parece estragado: não consegui abrir."}
    sys.stdout.buffer.write(json.dumps(d).encode()); sys.stdout.buffer.flush()


def _n(n, um, varios): return f"{n} {um if n == 1 else varios}"

def _parece_texto(d):
    a = d[:4000]
    return b"\x00" not in a and sum(c < 9 or 13 < c < 32 for c in a) <= len(a) * 0.01

def _texto(d):
    if d[:2] in (b"\xff\xfe", b"\xfe\xff"): t = d.decode("utf-16", "replace")
    else:
        try: t = d.decode("utf-8-sig")
        except UnicodeDecodeError: t = d.decode("cp1252", "replace")
    return t, _n(t.count("\n") + 1, "linha", "linhas")

def _pdf(d):
    try: from pypdf import PdfReader
    except ImportError: raise NaoDeu("Falta a parte que lê PDF. Abre o launcher do Jarvis e atualiza que ele instala.")
    try:
        r = PdfReader(io.BytesIO(d))
        if r.is_encrypted and not r.decrypt(""): raise NaoDeu(SENHA)
        n, partes, t0, li = len(r.pages), [], time.time(), 0
        for i, p in enumerate(r.pages, 1):
            if li >= MAX_PAGINAS or time.time() - t0 > MAX_SEGUNDOS: break
            try: x = (p.extract_text() or "").strip()
            except Exception: x = ""  # uma página estragada não derruba as outras
            if x: partes.append(f"[Página {i}]\n{x}")
            li += 1
        return "\n\n".join(partes), _n(n, "página", "páginas") + (f", li {li}" if li < n else "")
    except NaoDeu: raise
    except Exception as e: print("[leitura] pdf:", type(e).__name__); raise NaoDeu("Não consegui abrir esse PDF. Ele pode estar estragado ou protegido.")

def _abre(d):
    z = zipfile.ZipFile(io.BytesIO(d))
    if sum(i.file_size for i in z.infolist()) > MAX_ABERTO: raise NaoDeu("Esse arquivo aberto fica grande demais pra ler.")
    return z

def _xml(z, nome):
    if z.getinfo(nome).file_size > MAX_XML: raise NaoDeu("Esse arquivo aberto fica grande demais pra ler.")
    b = z.read(nome)
    if b"<!DOCTYPE" in b[:2000] or b"<!ENTITY" in b: raise NaoDeu("Esse arquivo tem um conteúdo estranho e eu não abri.")
    return ET.fromstring(b)

def _tag(e): return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""
def _ps(e):
    """Os parágrafos de dentro, sem entrar em parágrafo dentro de parágrafo: senão o mesmo texto sai repetido sem fim."""
    fila = list(e)[::-1]
    while fila:
        x = fila.pop()
        if _tag(x) == "p": yield x
        else: fila.extend(list(x)[::-1])

def _word(d):
    corpo = _xml(_abre(d), "word/document.xml"); linhas = []; soma = 0
    def texto(p): return "".join((x.text or "") if _tag(x) == "t" else "\t" if _tag(x) == "tab" else "\n" if _tag(x) == "br" else "" for x in p.iter())
    fila = list(corpo)[::-1]
    while fila and soma <= MAX_LETRAS:
        x = fila.pop()
        if _tag(x) == "p": linhas.append(texto(x))
        elif _tag(x) == "tr": linhas.append(" | ".join(" ".join(texto(p) for p in _ps(c)).strip() for c in x if _tag(c) == "tc"))
        else: fila.extend(list(x)[::-1]); continue
        soma += len(linhas[-1])
    n = sum(bool(x.strip()) for x in linhas)
    return "\n\n".join(linhas), _n(n, "parágrafo", "parágrafos")

def _excel(d):
    z = _abre(d); nomes = z.namelist(); juntas = []
    if "xl/sharedStrings.xml" in nomes: juntas = ["".join(t.text or "" for t in s.iter() if _tag(t) == "t") for s in _xml(z, "xl/sharedStrings.xml")]
    abas = [x.get("name") for x in _xml(z, "xl/workbook.xml").iter() if _tag(x) == "sheet"]
    folhas = sorted((n for n in nomes if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n).group()))
    saida, linhas, letras = [], 0, 0
    for i, f in enumerate(folhas):
        if letras > MAX_LETRAS: break
        saida.append(f"[Aba {abas[i] if i < len(abas) else i + 1}]")
        for l in _xml(z, f).iter():
            if _tag(l) != "row": continue
            cel = []
            for c in l:
                v = next((x.text or "" for x in c if _tag(x) == "v"), "")
                if c.get("t") == "s" and v.isdigit() and int(v) < len(juntas): v = juntas[int(v)]
                elif c.get("t") == "inlineStr": v = "".join(x.text or "" for x in c.iter() if _tag(x) == "t")
                cel.append(v.strip()); letras += len(cel[-1]) + 3
                if letras > MAX_LETRAS: break  # conta por célula: uma linha só pode repetir o mesmo texto enorme mil vezes
            if any(cel): saida.append(" | ".join(cel)); linhas += 1
            if letras > MAX_LETRAS: break
    return "\n".join(saida), f"{_n(len(folhas), 'aba', 'abas')}, {_n(linhas, 'linha', 'linhas')}"

def _slides(d):
    z = _abre(d); ns = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n).group())); saida = []
    for i, n in enumerate(ns, 1):
        ps = ["".join(t.text or "" for t in p.iter() if _tag(t) == "t") for p in _ps(_xml(z, n))]
        saida.append(f"[Slide {i}]\n" + "\n".join(x for x in ps if x.strip()))
    return "\n\n".join(saida), _n(len(ns), "slide", "slides")

FORMATOS = {"pdf": _pdf, "docx": _word, "xlsx": _excel, "xlsm": _excel, "pptx": _slides}
if __name__ == "__main__": _filho(sys.argv[1])
