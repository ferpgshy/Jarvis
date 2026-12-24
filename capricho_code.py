"""Code: "tá feio", "não parece shadcn", "deixa mais profissional". Redesenha as telas de React com Tailwind por regra: cabeçalho, chamada, grade, cartão, formulário, painel do carrinho e rodapé.
A IA pequena não vê a tela, e pra "feio" ela colava CSS solto que deixava pior. Aqui cada regra só mexe no que reconhece, e quem usa (codigo.py) tira print antes e depois: se piorou, volta.
Nada daqui inventa conteúdo: muda classe, arruma a ordem e tira emoji de título, botão e nome de campo. O único texto novo é o botão da chamada, que usa o nome que já está no menu."""
import re
import estilo_code as E, fontes

# ---------- o que a pessoa quis ----------
# palavra que aponta uma coisa certa pra mudar: aí não é só "tá feio", e o resto do pedido é com a IA
_ALVO = re.compile(r"\b(?:bot(?:ao|oes)|cabecalho|header|menu|nav\w*|rodape|footer|titulos?|cor(?:es)?|azul|verde|vermelh\w+|pret[oa]|branc[oa]|rox[oa]|rosa|laranja|amarel\w+|cinza|escur[oa]|clar[oa]|dark|fonte|letras?|imagens?|imagem|fotos?|formulario|campos?|carrinho|cart(?:ao|oes)|cards?|precos?|animac\w+|banner|hero|logo|icones?|grid|grade|colunas?|espacamento|margem|borda|sombra|modal|lista|tabela|busca|filtro|login|animad\w+)\b")
_FAZ = re.compile(r"\b(?:adicion\w+|acrescent\w+|cri[ae]r?|inclu\w+|coloc\w+|bot[ae]r?|ponha|poe|remov\w+|tir[ae]r?|apag\w+|implement\w+|troc\w+|integr\w+|separ\w+|renome\w+|traduz\w*)\b")
def so_a_cara(texto):
    """Reclamou do visual e não apontou nada certo: "tá feio", "não parece shadcn", "deixa mais bonito"."""
    t = re.sub(r"\s+", " ", fontes.sa(re.sub(r"https?://\S+", " ", texto))); return not _ALVO.search(t) and not _FAZ.search(t)

# ---------- ler a tela ----------
_EMO = "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\u200D\uFE0F\U0001F1E6-\U0001F1FF]"
class No:
    """Uma tag do JSX, com quem está dentro dela. cl: as classes escritas, ou None quando dependem de uma conta."""
    def __init__(s, g): s.nome, s.de, s.i, s.so, s.tem, s.f, s.fim, s.pai, s.filhos = g["nome"], g["de"], g["ate"], g["so"], g["tem"], g["ate"], g["ate"], None, []; s.cl = _le_cl(g)
    def dentro(s):
        for x in s.filhos: yield x; yield from x.dentro()
    def acima(s):
        while s.pai: s = s.pai; yield s
    def tem_cl(s, r): return any(re.fullmatch(r, c) for c in s.cl or [])
def _le_cl(g):
    v = g["tem"].get("className")
    if not v: return []
    m = re.fullmatch(r"""\{?\s*(["'`])([^"'`{}$]*)\1\s*\}?""", v[2] or ""); return m.group(2).split() if m else None
def arvore(t):
    """-> as tags na ordem em que aparecem. ValueError se o arquivo não fecha direito."""
    x = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group()), t, flags=re.S); nos = [No(g) for g in E.tags(x)]
    evs = sorted([(n.de, 0, n) for n in nos] + [(m.start(), 1, m) for m in re.finditer(r"</([A-Za-z][\w.]*)\s*>", x)], key=lambda e: e[0]); pilha = []
    for _, fecha, n in evs:
        if not fecha:
            n.pai = pilha[-1] if pilha else None
            if n.pai: n.pai.filhos.append(n)
            if not n.so: pilha.append(n)
        else:
            if not any(p.nome == n.group(1) for p in pilha): raise ValueError("fecha o que não abriu")
            while pilha[-1].nome != n.group(1): raise ValueError(f"<{pilha[-1].nome}> não fecha")
            p = pilha.pop(); p.f, p.fim = n.start(), n.end()
    if pilha: raise ValueError(f"<{pilha[-1].nome}> não fecha")
    return nos
def _troca(t, xs):
    """xs: [(de, até, novo)], sem um em cima do outro."""
    for a, b, n in sorted(xs, key=lambda x: (x[0], x[1]), reverse=True): t = t[:a] + n + t[b:]
    return t

# ---------- classe ----------
_G = [(n, re.compile(r)) for n, r in (("tela", r"(?:flex|grid|block|hidden|inline(?:-\w+)?)$"), ("dir", r"flex-(?:row|col)"), ("quebra", r"flex-(?:wrap|nowrap)"), ("cresce", r"(?:flex-(?:1|auto|none)|grow\S*)$"), ("just", r"justify-"), ("items", r"items-"), ("vao", r"(?:gap|space)-"), ("cols", r"grid-cols-"), ("p", r"p-"), ("px", r"px-"), ("py", r"py-"),
        ("mt", r"-?mt-"), ("mb", r"-?mb-"), ("mx", r"-?mx-"), ("my", r"-?my-"), ("lugar", r"(?:static|fixed|absolute|relative|sticky)$"), ("letra", r"text-(?:xs|sm|base|lg|\d?xl|\[\d.*)$"), ("lado", r"text-(?:left|center|right|justify)$"), ("quebrat", r"text-(?:balance|pretty|wrap|nowrap)$"), ("cor", r"text-"), ("peso", r"font-(?!sans|serif|mono)"), ("junto", r"tracking-"), ("linha", r"leading-"),
        ("fundo", r"bg-(?!gradient|clip)"), ("canto", r"rounded"), ("sombra", r"shadow"), ("w", r"w-"), ("h", r"h-"), ("maxw", r"max-w-"), ("maxh", r"max-h-"), ("minh", r"min-h-"), ("z", r"z-"), ("top", r"top-"), ("dirx", r"right-"), ("risco", r"(?:underline|no-underline)$"), ("rolay", r"overflow-y-"))]
def _grupo(c):
    v, _, b = c.rpartition(":"); return next(((v, n) for n, r in _G if r.match(b)), None)
def mistura(tem, novas, tira=""):
    """As classes de antes com as novas por cima: a que diz a mesma coisa sai. "p-6" novo leva o px e o py; "px-6" novo com "p-4" antigo convive, porque o Tailwind já dá a vez pro mais certo."""
    g = {_grupo(c) for c in novas} - {None}; g |= {(v, y) for v, x in g if x == "p" for y in ("px", "py")}
    fica = [c for c in tem if c not in novas and _grupo(c) not in g and not (tira and re.fullmatch(tira, c))]; return tem if sorted([*fica, *novas]) == sorted(tem) else [*fica, *novas]  # já estava assim, em outra ordem: não mexe
def _attr(n, cl):
    """-> a troca que deixa estas classes nesta tag"""
    v = n.tem.get("className"); novo = f'className="{" ".join(cl)}"'
    if v: return (v[0], v[1], novo) if cl else (v[0], v[1], "")
    return (n.de + 1 + len(n.nome),) * 2 + (" " + novo if cl else "",)
def _poe(t, pares): return _troca(t, [_attr(n, cl) for n, cl in pares if n.cl is not None and cl != n.cl])

# ---------- as regras: cada uma recebe o texto e devolve o texto ----------
def _recuo(t, i): return re.match(r"[ \t]*", t[t.rfind("\n", 0, i) + 1:]).group()
def _traz(t, nomes, de, c):
    """Garante o import do shadcn: soma no que já existe, ou escreve um novo do jeito que o projeto importa. ValueError se não dá: aí a regra não vale nesta tela."""
    if not set(nomes) <= c["of"]: raise ValueError("o projeto não tem")
    m = re.search(rf"""(?m)^(\s*import\s*\{{)([^}}]*)(\}}\s*from\s*["'][^"']*/ui/{de}(?:\.\w+)?["'])""", t); tem = re.findall(r"\w+", m.group(2)) if m else []; falta = [n for n in nomes if n not in tem]
    if not falta: return t
    if m:
        if " as " in m.group(2): raise ValueError("nome trocado no import")
        return t[:m.start(2)] + " " + ", ".join([*tem, *falta]) + " " + t[m.end(2):]
    aqui = _DE.search(t); casa = aqui.groups() if aqui else c["de"]
    if not casa: raise ValueError("não sei de onde importar")
    fins = [x.end() for x in re.finditer(r"""(?m)^import\b[^;'"]*(?:from\s*)?["'][^"']+["'][ \t]*;?[ \t]*$""", t)]; i = fins[-1] if fins else 0
    return t[:i] + ("\n" if i else "") + f"import {{ {', '.join(falta)} }} from '{casa[0]}/ui/{de}{casa[1] or ''}';" + ("" if i else "\n") + t[i:]
_DE = re.compile(r"""(?m)^\s*import\s*\{[^}]*\}\s*from\s*["']([^"']+)/ui/[\w-]+(\.\w+)?["']""")
def _texto(t, n): return re.sub(r"\s+", " ", re.sub(r"<[^>]*>|\{[^{}]*\}", " ", t[n.i:n.f])).strip()

def cabecalho(t, c):
    ns = arvore(t); h = next((n for n in ns if n.nome == "header"), None)
    if not h or h.cl is None or h.so or h.tem_cl(r"fixed|absolute|sticky") or c.get("fixo"): return t
    if "flex" not in h.cl or not h.filhos: return t
    dentro = ["mx-auto", "flex", "min-h-16", "w-full", *([c["largura"]] if c["largura"] else []), "flex-wrap", "items-center", "justify-between", "gap-x-6", "gap-y-2", "px-" + c["lado"], "py-3"]; pinta = [x for x in h.cl if re.match(r"(?:bg|from|via|to|text|dark|shadow)[-:]", x) and not re.match(r"text-(?:left|center|right|\w*xl|sm|lg|base)$", x)]
    fica = ["sticky", "top-0", "z-40", "w-full", *([] if any(x.startswith("bg-") for x in pinta) else ["bg-background/80", "backdrop-blur"]), "border-b", *pinta]; r = _recuo(t, h.de); miolo = "\n".join("  " + l if l.strip() else l for l in t[h.i:h.f].strip("\n").rstrip().split("\n"))
    c["fiz"].append("o cabeçalho fica preso no topo, alinhado com o resto da página"); return t[:h.de] + f'<header className="{" ".join(fica)}">\n{r}  <div className="{" ".join(dentro)}">\n{miolo}\n{r}  </div>\n{r}</header>' + t[h.fim:]
def menu(t, c):
    ps = []
    for n in (n for n in arvore(t) if n.nome == "nav" and n.cl and "flex" in n.cl):
        ps.append((n, mistura(n.cl, ["flex", "flex-wrap", "items-center", "gap-x-6", "gap-y-2"])))
        for a in n.filhos:
            if a.nome in ("a", "Link", "NavLink") and a.cl is not None and not a.filhos and not a.tem_cl(r"(?:bg|border|p[xy]?|rounded)-?.*"): ps.append((a, mistura(a.cl, ["text-sm", "font-medium", "text-muted-foreground", "transition-colors", "hover:text-foreground"], r"(?:hover:)?(?:underline|no-underline)|hover:text-.*")))
    x = _poe(t, ps)
    if x != t: c["fiz"].append("os links do menu não têm mais sublinhado e ficam na mesma linha do botão")
    return x
_COM_EMOJI = {"h1", "h2", "h3", "h4", "label", "Label", "button", "Button", "CardTitle", "a", "Link", "th"}
def emoji(t, c):
    """Emoji na frente (ou no fim) de título, botão, link e nome de campo. O que está sozinho é desenho, e fica."""
    xs = []
    for n in arvore(t):
        logo = n.nome in ("div", "span", "a") and not n.filhos and any(p.nome == "header" for p in n.acima())
        if n.so or n.nome not in _COM_EMOJI and not logo: continue
        a = n.i; b = n.filhos[0].de if n.filhos else n.f
        if m := re.match(rf"(\s*){_EMO}+[ \t]*(?=[^\s<{{]|\{{)", t[a:b]):
            if re.search(r"[\w{]", t[a + m.end():n.f]): xs.append((a, a + m.end(), m.group(1)))
        elif not n.filhos and (m := re.search(rf"(?<=[\w)!?.])\s*{_EMO}+(?=\s*$)", t[a:b])): xs.append((a + m.start(), a + m.end(), ""))
    if xs: c["fiz"].append("título, botão e nome de campo sem emoji")
    return _troca(t, xs)
def chamada(t, c):
    ns = arvore(t); h1 = next((n for n in ns if n.nome == "h1" and n.cl is not None), None); s = next((p for p in h1.acima() if p.nome in ("section", "div")), None) if h1 else None
    if not s or s.cl is None or any(p.nome == "header" for p in h1.acima()) or s.tem_cl(r"min-h-screen"): return t
    ps = [(h1, mistura(h1.cl, ["text-4xl", "font-bold", "tracking-tight", "text-balance", "sm:text-5xl"], r"(?:sm|md|lg|xl):text-\d?xl"))]; pinta = s.tem_cl(r"bg-.*")
    ps.append((s, mistura(s.cl, ["rounded-3xl", "px-6", "py-16", "sm:py-24"] if pinta else ["py-10", "sm:py-16"], r"(?:sm|md|lg|xl):py?-.*|p-.*|mb-.*|my-.*")))  # sem fundo, ela fica na mesma linha do resto da página
    if h1.pai is s:
        depois = s.filhos[s.filhos.index(h1) + 1:]; folga = h1.tem_cl(r"m[by]-.*") or s.tem_cl(r"(?:gap|space-y)-.*")
        for k, p in enumerate(depois):
            if p.cl is None: continue
            if p.nome == "p": ps.append((p, mistura(p.cl, [*(["mt-4"] if not folga and not k else []), *(["mx-auto"] if s.tem_cl("text-center") else []), "max-w-2xl", "text-lg", "text-pretty"])))
            elif not s.tem_cl(r"(?:gap|space-y)-.*") and (p.nome in ("Button", "a", "Link") and not any(x.nome in ("Button", "a", "Link") for x in depois[:k]) and len([x for x in depois if x.nome in ("Button", "a", "Link")]) == 1 or p.nome == "div" and any(x.nome in ("Button", "a") for x in p.dentro())): ps.append((p, mistura(p.cl, ["mt-8"])))
    entra = ""
    if "Button" in c["of"] and not any(n.nome in ("a", "Button", "button", "form", "Input", "Link") for n in s.dentro()):
        alvo = next(((i, x) for i, x in c["ancoras"].items() if (q := next((n for n in ns if (n.tem.get("id") or (0, 0, ""))[2] in (f'"{i}"', f"'{i}'")), None)) and q is not s and ".map(" in t[q.i:q.f]), None)
        if alvo:
            r = _recuo(t, h1.de); f = lambda x: re.fullmatch(r"""["']default["']""", x or ""); cor = ' variant="secondary"' if s.tem_cl(r"(?:from|bg)-primary") else ""
            entra = f'{r}<div className="mt-8 flex{" justify-center" if s.tem_cl("text-center") else ""}">\n{r}  <Button asChild size="lg"{cor}>\n{r}    <a href="#{alvo[0]}">Ver {alvo[1][:1].lower() + alvo[1][1:]}</a>\n{r}  </Button>\n{r}</div>\n'
    fim = t.rfind("\n", 0, s.f) + 1; xs = [_attr(n, cl) for n, cl in ps if cl != n.cl] + ([(fim, fim, entra)] if entra and not t[fim:s.f].strip() else []); x = _troca(t, xs)
    if entra and len(xs) and "asChild" in x: x = _traz(x, ["Button"], "button", c); c["fiz"].append(f'a chamada do topo ganhou espaço, título maior e o botão "Ver {alvo[1][:1].lower() + alvo[1][1:]}"')
    elif x != t: c["fiz"].append("a chamada do topo ganhou espaço e título maior")
    return x
def secoes(t, c):
    ns = arvore(t); m = next((n for n in ns if n.nome == "main" and n.cl is not None), None)
    if not m: return t
    ps, vao = [], m.tem_cl(r"(?:space-y|gap)-.*"); fs = [n for n in m.filhos if n.nome in ("section", "article") or n.nome == "div" and any(x.nome in ("h2", "form") for x in n.dentro())]
    if p := next((x for x in m.cl if re.fullmatch(r"p-(?:4|5|6|8)", x)), ""): ps.append((m, mistura(m.cl, ["w-full", "p" + "x" + p[1:], "py-10"], re.escape(p))))
    for n in fs:
        if n.cl is None: continue
        novas = [*(["mt-16"] if n is not m.filhos[0] and not vao else []), *(["scroll-mt-24"] if "id" in n.tem else [])]
        if novas: ps.append((n, mistura(n.cl, novas, r"(?:mt|my|mb)-.*" if not vao else "")))
    for h in (h for n in [m, *fs] for h in n.filhos):
        if h.nome == "h2" and h.cl is not None: ps.append((h, mistura(h.cl, [*(["mb-6"] if not h.tem_cl(r"m[by]-.*") and not h.pai.tem_cl(r"(?:gap|space-y)-.*") and h is not h.pai.filhos[-1] else []), "text-2xl", "font-semibold", "tracking-tight"])))
    x = _poe(t, ps)
    if x != t: c["fiz"].append("mais espaço entre as partes da página")
    return x
_COLS = {4: ["gap-6", "sm:grid-cols-2", "lg:grid-cols-4"], 3: ["gap-6", "sm:grid-cols-2", "lg:grid-cols-3"], 2: ["gap-6", "sm:grid-cols-2"]}
def grade(t, c):
    if not c["cols"]: return t
    ps = [(n, mistura(n.cl, ["grid", *_COLS[c["cols"]]], r"(?:\w+:)?grid-cols-.*")) for n in arvore(t) if n.cl and "grid" in n.cl and re.match(r"\s*\{[\w.?]+\.map\(", t[n.i:n.f])]; x = _poe(t, ps)
    if x != t: c["fiz"].append(f"a grade tem {c['cols']} por linha, sem cartão sobrando sozinho")
    return x
def _desenho(t, n):
    """Caixa que só tem a imagem ou o emoji do produto?"""
    if n.nome not in ("div", "figure") or n.cl is None or len(n.filhos) != 1 or re.sub(r"\s+", "", t[n.i:n.filhos[0].de] + t[n.filhos[0].fim:n.f]): return False
    x = n.filhos[0]; return x.nome == "img" or x.nome in ("span", "div") and not x.filhos and bool(x.tem_cl(r"text-(?:[4-9]xl|\[\d.*)")) and len(_texto(t, x)) < 5
def cartao(t, c):
    """O cartão que se repete na grade: a imagem em cima num fundo suave, todos da mesma altura e o botão no pé."""
    if "Card" not in c["of"]: return t
    ns = arvore(t); meu = [m.start() for x in c["itens"] for m in re.finditer(rf"\b(?:function|const|let|var)\s+{re.escape(x)}\b", t)]
    k = next((n for n in ns if n.nome == "Card" and n.cl is not None and not n.so and (any(n.de > i for i in meu) and not any(p.nome == "Card" for p in n.acima()) or any("grid" in (p.cl or []) for p in n.acima())) and not any(x.nome == "form" for x in n.dentro())), None)
    if not k: return t
    ps = [(k, mistura(k.cl, ["h-full", "w-full", "transition-shadow", "hover:shadow-lg"], r"max-w-.*"))]; cab = next((n for n in k.filhos if n.nome == "CardHeader"), None); cont = next((n for n in k.filhos if n.nome == "CardContent" and n.cl is not None), None); pe = next((n for n in k.filhos if n.nome == "CardFooter"), None); xs = []
    for n in k.dentro():
        if n.nome == "CardTitle" and n.cl is not None: ps.append((n, mistura(n.cl, ["leading-snug"])))
    img = next((n for n in (cont.filhos if cont else []) if _desenho(t, n)), None) or next((n for n in k.filhos if _desenho(t, n)), None)
    if img:
        caixa = mistura(img.cl, ["flex", "aspect-[4/3]", "items-center", "justify-center", "overflow-hidden", "rounded-lg", "bg-muted"], r"m[tby]?-.*|h-.*"); sobe = cont and img in cont.filhos and cab and cont.filhos[0] is img and k.filhos[0] is cab and len(cont.filhos) > 1
        if img.filhos[0].nome == "img" and img.filhos[0].cl is not None: ps.append((img.filhos[0], mistura(img.filhos[0].cl, ["h-full", "w-full", "object-cover"])))
        if sobe and img.filhos[0].nome != "img":  # a imagem vem antes do nome, como em toda loja
            r = _recuo(t, cab.de); corpo = t[img.filhos[0].de:img.filhos[0].fim]; a = t.rfind("\n", 0, img.de) + 1; b = t.find("\n", img.fim) + 1; b = b + len(re.match(r"(?:[ \t]*\n)*", t[b:]).group())
            if not t[a:img.de].strip() and not t[img.fim:b].strip(): xs += [(a, b, ""), (cab.de, cab.de, f'<div className="mx-6 {" ".join(x for x in caixa if x)}">\n{r}  {corpo}\n{r}</div>\n{r}')]
            else: ps.append((img, caixa))
        else: ps.append((img, caixa))
    bs = [n for n in k.dentro() if n.nome == "Button" and n.cl is not None and n.pai in (cont, pe)]
    if cont and any(b.pai is cont for b in bs): ps.append((cont, mistura(cont.cl, ["mt-auto", "flex", "flex-col", "gap-4"])))
    elif pe and pe.cl is not None and bs: ps.append((pe, mistura(pe.cl, ["mt-auto"])))
    for b in bs: ps.append((b, mistura(b.cl, ["w-full"])))
    fora = [(a, b) for a, b, _ in xs if b > a]; x = _troca(t, [_attr(n, cl) for n, cl in ps if cl != n.cl and not any(a <= n.de < b for a, b in fora)] + xs)
    if x != t: c["fiz"].append("os cartões têm a mesma altura" + (", com a imagem em cima num fundo suave" if img else "") + (" e o botão no pé" if bs else ""))
    return x
def formulario(t, c):
    ns = arvore(t); fs = [n for n in ns if n.nome == "form"]; ps, xs, tit = [], [], False
    for f in fs:
        k = next((p for p in f.acima() if p.nome == "Card" and p.cl is not None), None) if {"Card", "CardHeader", "CardTitle"} <= c["of"] else None; cont = next((p for p in f.acima() if p.nome == "CardContent"), None)
        if k and not k.tem_cl(r"max-w-.*|w-(?!full).*"): ps.append((k, mistura(k.cl, ["mx-auto", "w-full", "max-w-xl"])))
        if k and cont and cont.pai is k and cont.filhos and cont.filhos[0].nome in ("h1", "h2", "h3", "h4") and not any(x.nome == "CardHeader" for x in k.filhos) and not t[cont.i:cont.filhos[0].de].strip():
            h = cont.filhos[0]; r = _recuo(t, cont.de); xs.append((cont.de, h.fim, f'<CardHeader>\n{r}  <CardTitle className="text-xl">{t[h.i:h.f].strip()}</CardTitle>\n{r}</CardHeader>\n{r}' + t[cont.de:cont.i])); tit = True
        if f.cl is not None and not f.tem_cl(r"(?:flex|grid|space-y-.*|gap-.*)"): ps.append((f, mistura(f.cl, ["grid", "gap-5"])))
        for d in f.dentro():
            if d.nome in ("div", "fieldset") and d.cl is not None and any(x.nome in ("Label", "label") for x in d.filhos) and any(x.nome in ("Input", "Textarea", "Select", "input", "textarea", "select") for x in d.filhos) and not d.tem_cl(r"flex|grid|col-.*"):
                ps.append((d, mistura(d.cl, ["grid", "gap-2"], r"m[tby]-.*|space-y-.*")))
                for x in d.filhos:
                    if x.nome == "Label" and x.cl: ps.append((x, [y for y in x.cl if not re.fullmatch(r"block|m[tby]-.*|font-medium|text-sm", y)]))
            if d.nome == "Button" and d.cl is not None and d.pai is f and not d.tem_cl(r"w-.*"): ps.append((d, mistura(d.cl, ["w-full"])))
    x = _troca(t, [_attr(n, cl) for n, cl in ps if cl != n.cl and not any(a <= n.de < b for a, b, _ in xs)] + xs)
    if tit: x = _traz(x, ["CardHeader", "CardTitle"], "card", c)
    if x != t: c["fiz"].append("o formulário fica no meio, com largura de formulário e campos no mesmo espaçamento")
    return x
def painel(t, c):
    """O que abre por cima, na direita (o carrinho): cabe no celular, e o botão do pé não fica colado na borda."""
    ns = arvore(t); ps, xs = [], []
    for n in ns:
        if n.nome not in ("div", "aside", "section") or not n.tem_cl("fixed") or not n.tem_cl(r"right-.*") or not n.tem_cl(r"bg-.*") or n.tem_cl(r"inset-.*|bottom-0"): continue
        if n.tem_cl(r"w-\[\d+px\]|w-(?:80|96)"): ps.append((n, mistura(n.cl, ["right-4", "top-20", "z-50", "flex", "max-h-[calc(100dvh-6rem)]", "w-[min(24rem,calc(100vw-2rem))]", "flex-col", "overflow-y-auto", "rounded-xl", "border", "shadow-xl"])))
        com = [f for f in n.filhos if f.tem_cl(r"p[xy]?-.*")]
        for b in n.filhos:
            if b.nome == "Button" and b.cl is not None and com and not n.tem_cl(r"p[xy]?-.*"):
                r = _recuo(t, b.de); v = _attr(b, mistura(b.cl, ["w-full"])); corpo = _troca(t, [v])[b.de:b.fim + len(v[2]) - (v[1] - v[0])]
                xs.append((b.de, b.fim, f'<div className="border-t p-4">\n{r}  ' + corpo.replace("\n", "\n  ") + f"\n{r}</div>"))
    x = _troca(t, [_attr(n, cl) for n, cl in ps if cl != n.cl] + xs)
    if x != t: c["fiz"].append("o painel do carrinho cabe em qualquer tela, com o botão no pé dele")
    return x
def caixas(t, c):
    """Fundo colorido com o texto encostado na borda."""
    ps = []
    for n in arvore(t):
        if n.nome not in ("div", "p", "li") or not n.cl or not n.tem_cl(r"bg-(?!gradient|clip|transparent|background).*") or n.tem_cl(r"(?:\w+:)?p[xytblr]?-.*|(?:aspect|size|h|inset)-.*|fixed|absolute"): continue
        if re.search(r"\w", _texto(t, n)) and all(f.nome in ("strong", "span", "b", "p", "em") for f in n.filhos): ps.append((n, mistura(n.cl, ["p-4"])))
    return _poe(t, ps)
def rodape(t, c):
    f = next((n for n in arvore(t) if n.nome == "footer" and n.cl is not None), None)
    if not f or f.tem_cl(r"(?:\w+:)?(?:p|py|pt)-.*"): return t
    so = not f.filhos and not f.tem_cl(r"flex|grid"); c["fiz"].append("o rodapé respira"); return _poe(t, [(f, mistura(f.cl, ["mt-20", "border-t", "px-6", "py-8", "text-sm", *(["text-center"] if so and not f.tem_cl(r"text-(?:left|center|right)") else []), *(["text-muted-foreground"] if so and not f.tem_cl(r"(?:text|bg)-(?!left|center|right|xs|sm|base|lg).*") else [])], r"mt-auto"))])
def mortas(t, c):
    """Nome de classe que nenhum CSS define mais."""
    return _poe(t, [(n, [x for x in n.cl if x not in c["mortas"]]) for n in arvore(t) if n.cl and set(n.cl) & c["mortas"]]) if c["mortas"] else t
REGRAS = (mortas, emoji, cabecalho, menu, chamada, secoes, grade, cartao, formulario, painel, caixas, rodape)
CALMAS = (mortas, emoji, menu, secoes, grade, caixas, rodape)  # se o redesenho inteiro deixou a tela pior, estas ainda valem sozinhas

def contexto(ts, of=(), cols=0, mortas=()):
    """O que uma tela precisa saber das outras. ts: {arquivo: texto}; of: o que os oficiais do projeto exportam."""
    c = {"largura": "", "lado": "6", "ancoras": {}, "itens": set(), "of": set(of), "cols": cols, "mortas": set(mortas), "fiz": [], "de": None}
    for t in ts.values():
        try: ns = arvore(t)
        except ValueError: continue
        if (m := _DE.search(t)) and not m.group(1).startswith("."): c["de"] = m.groups()  # "@/components": vale em qualquer arquivo
        for n in ns:
            if n.nome == "main" and n.cl:
                c["largura"] = next((x for x in n.cl if re.fullmatch(r"max-w-\S+", x)), c["largura"]); c["lado"] = next((m.group(1) for x in n.cl if (m := re.fullmatch(r"px?-(\d+)", x))), c["lado"])
            if n.nome == "a" and (h := re.fullmatch(r"""["']#([\w-]+)["']""", (n.tem.get("href") or (0, 0, ""))[2] or "")) and any(p.nome == "nav" for p in n.acima()): c["ancoras"].setdefault(h.group(1), re.sub(rf"{_EMO}+\s*", "", _texto(t, n)))
            if n.cl and "grid" in n.cl and (m := re.search(r"\.map\((?:[^<]|<(?=[\s=\d]))*<([A-Z]\w*)", t[n.i:n.f])) and m.group(1) != "Card": c["itens"].add(m.group(1))
    c["ancoras"] = {k: v for k, v in c["ancoras"].items() if v}
    if c["cols"] == 4 and c["largura"] and not re.fullmatch(r"max-w-(?:[5-9]xl|full|none|screen-(?:lg|xl|2xl)|\[(?:[89]\d|1\d\d)(?:rem|%)\]|\[\d{4}px\])", c["largura"]): c["cols"] = 2  # página estreita: quatro ficariam espremidos
    return c
def colunas(n):
    """Quantos por linha, pra não sobrar um sozinho embaixo."""
    return 0 if n < 2 else n if n < 5 else next((k for k in (4, 3) if n % k == 0), next((k for k in (4, 3) if n % k != 1), 4))
def capricha(ts, of=(), cols=0, mortas=(), regras=REGRAS):
    """-> ({arquivo: texto novo}, [o que mudou, em frases])"""
    c = contexto(ts, of, cols, mortas); novos = {}
    for n, t in ts.items():
        x = t.replace("\r\n", "\n")
        for r in regras:
            fiz = list(c["fiz"])
            try: x = r(x, c); arvore(x)
            except (ValueError, IndexError): c["fiz"] = fiz
        if x != t.replace("\r\n", "\n"): novos[n] = x
    return novos, list(dict.fromkeys(c["fiz"]))

# ---------- CSS solto num projeto de Tailwind ----------
_SO_CLASSE = re.compile(r"(?:\.[A-Za-z][\w-]*(?:\s*>\s*(?:\*|\.[\w-]+))?(?::[\w-]+)?\s*,?\s*)+")
_ARRUMA = re.compile(r"(?:display|grid[\w-]*|flex[\w-]*|(?:row-|column-)?gap|margin[\w-]*|padding[\w-]*|(?:min-|max-)?(?:width|height)|align-[\w-]+|justify-[\w-]+|place-[\w-]+|text-align|box-sizing|order|float)")
def _soltas(t):
    """As regras que só arrumam lugar e tamanho numa classe comum (".hero { margin-top: 40px }"): [(início, fim, {classes})]. Cor, animação e o tema não contam."""
    x = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group()), t, flags=re.S); i, saida = 0, []
    while (a := x.find("{", i)) >= 0:
        try: b = E._fecha(x, a)
        except ValueError: break
        ini = max(x.rfind(c, 0, a) for c in ";}") + 1; cab = x[ini:a].strip(); miolo = x[a + 1:b - 1]; blocos = re.findall(r"([^{};]+)\{([^{}]*)\}", miolo) if re.match(r"@media\b", cab) else [(cab, miolo)]
        ps = [d.split(":")[0].strip().lower() for _, m in blocos for d in m.split(";") if d.strip()]; cls = {m for s, _ in blocos for m in re.findall(r"\.([A-Za-z][\w-]*)", s)}
        if blocos and cls and ps and all(_SO_CLASSE.fullmatch(s.strip()) for s, _ in blocos) and all(_ARRUMA.fullmatch(p) for p in ps): saida.append((ini, b, cls))
        i = b
    return saida
def soltas(t): return {c for _, _, cls in _soltas(t) for c in cls}
def sem_soltas(t, usadas, era=""):
    """Tira as que a IA colou. usadas: as classes que as telas usam. era: como o arquivo estava antes da conversa: o que já era da pessoa fica. -> (texto sem elas, os nomes)"""
    junto = lambda x: re.sub(r"\s+", " ", x).strip(); velho = junto(era); fora = [(a, b, c) for a, b, c in _soltas(t) if c <= set(usadas) and junto(t[a:b]) not in velho]; nomes = {n for _, _, c in fora for n in c}
    for a, b, _ in reversed(fora): t = t[:a] + t[b:]
    if fora: t = re.sub(r"\n{3,}", "\n\n", re.sub(r"(?m)^[ \t]*/\*[^\n]*\*/[ \t]*\n(?=\s*(?:/\*|\Z))", "", t)).rstrip() + "\n"
    return t, nomes
_COMUM = re.compile(r"(?:group|peer|dark|light|not-prose|prose|container|sr-only)$|.*[:/\[\]]")  # não têm CSS próprio e mesmo assim servem pra alguma coisa
def sem_dono(nomes): return {n for n in nomes if not _COMUM.match(n)}
def usadas(ts):
    s = set()
    for t in ts.values():
        try: s |= {c for n in arvore(t) for c in n.cl or []}
        except ValueError: s |= {c for m in re.findall(r"""className=\{?["'`]([^"'`]*)""", t) for c in m.split()}
    return s
