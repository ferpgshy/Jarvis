"""Separa um arquivo grande de React em pastas de verdade (components, pages, hooks, data, lib), sem IA: cada pedaço muda de lugar igualzinho, só com os imports acertados.
Na dúvida ele não mexe: diz o motivo e o arquivo continua como estava. Quem grava e confere se a página ainda abre é o codigo.py."""
import json, os, pathlib, posixpath, re
import pasta_code as pasta

EXT = (".jsx", ".tsx", ".js", ".ts")
_ID = re.compile(r"(?<![\w$.])[A-Za-z_$][\w$]*|(?<=\.\.\.)[A-Za-z_$][\w$]*")
_DECL = re.compile(r"(export\s+)?(default\s+)?(?:(async\s+)?function\b\s*\*?\s*([A-Za-z_$][\w$]*)|class\s+([A-Za-z_$][\w$]*)|(const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=]+?)?=(?!=)|(interface|type|enum)\s+([A-Za-z_$][\w$]*))")
_IMP = re.compile(r"""import\s+(?:type\s+)?(?:([^"';]*?)\s*\bfrom\s*)?(["'])([^"'\n]+)\2\s*;?\s*$""", re.S)
_UI = ("Accordion", "Alert", "Avatar", "Badge", "Breadcrumb", "Button", "Calendar", "Card", "Checkbox", "Dialog", "Drawer", "Dropdown", "Input", "Label", "Modal", "Pagination", "Popover", "Progress", "Radio", "Select", "Separator", "Sheet", "Skeleton", "Slider", "Spinner", "Switch", "Table", "Tabs", "Textarea", "Toast", "Toggle", "Tooltip")
_PAG = re.compile(r"^(?:Pagina|Tela|Page)[A-Z]|(?:Page|Pagina|Screen|View|Tela)$|^(?:Home|Inicio)$"); _TEMA = re.compile(r"(?i)tema|theme|token|config|cor(?:es)?$|color|estilo|style|constant")

class _Bloco:
    def __init__(s, ini, fim, texto, limpo):
        s.ini, s.fim, s.texto, s.limpo = ini, fim, texto, limpo.strip(); s.nomes, s.tipo, s.exporta, s.padrao, s.para, s.preso = [], "solto", False, False, None, False
        c = s.limpo; m = _DECL.match(c)
        if re.match(r"import\b(?!\s*\()", c): s.tipo = "import"
        elif re.match(r"export\s+default\s+[A-Za-z_$][\w$]*\s*;?$", c): s.tipo = "padrao"; s.nomes = [re.match(r"export\s+default\s+([\w$]+)", c).group(1)]
        elif re.match(r"export\s*\{", c): s.tipo = "lista"
        elif m:
            s.exporta, s.padrao = bool(m.group(1)) and not m.group(2), bool(m.group(2)); s.nome = m.group(4) or m.group(5) or m.group(7) or m.group(9); s.nomes = [s.nome]; s.tipo = "tipo" if m.group(8) else "funcao" if m.group(4) or m.group(5) or re.match(r"\s*(?:async\b\s*)?(?:\([^;]*?\)|[\w$]+)\s*(?::[^=]+)?=>|\s*(?:async\s+)?function\b|\s*(?:React\.)?(?:memo|forwardRef|lazy)\s*\(", c[m.end():]) else "valor"
            if m.group(6):
                f, topo = 0, []
                for x in c[m.end():]:
                    f += (x in "([{") - (x in ")]}"); topo.append(x if f == 0 else " ")
                outros = re.findall(r",\s*([A-Za-z_$][\w$]*)\s*=(?!=)", "".join(topo))
                if outros: s.nomes += outros; s.preso = True  # const a = 1, b = 2: fica onde está
        elif re.match(r"(?:export\s+)?(?:const|let|var)\s*[\[{]", c): s.nomes = _ID.findall(re.split(r"=(?!=)", c, maxsplit=1)[0])[1:]; s.preso = True
        s.jsx = pasta._tem_jsx(s.texto) or "createElement(" in c; s.usa = set(_ID.findall(re.sub(r"([\w$]+)\s*:(?!:)(?=\s)", lambda x: " ", c) if s.tipo == "valor" and not s.jsx else c)) | set(re.findall(r"</?([A-Z][\w$]*)", c)); s.usa -= set(s.nomes)

def _blocos(texto):
    limpo = pasta._so_codigo(texto, True).split("\n"); ls = texto.split("\n")
    if len(limpo) != len(ls): raise pasta.Erro("não consegui ler esse arquivo linha por linha, então não separei")
    ini, fundo = [], 0
    for i, l in enumerate(limpo):
        if fundo == 0 and re.match(r"[A-Za-z_$(\[;]|\"\"", l): ini.append(i)
        fundo += sum(l.count(c) for c in "{[(") - sum(l.count(c) for c in "}])")
        if fundo < 0: raise pasta.Erro("tem chave ou parêntese sobrando nesse arquivo. Conserte isso antes de separar")
    if fundo: raise pasta.Erro("tem chave ou parêntese sem fechar nesse arquivo. Conserte isso antes de separar")
    saida, sobe = [], []
    for i in ini:  # o comentário colado em cima é do bloco de baixo
        while i > 0 and ls[i - 1].strip() and not limpo[i - 1].strip(): i -= 1
        sobe.append(i)
    for k, i in enumerate(sobe): f = sobe[k + 1] if k + 1 < len(sobe) else len(ls); saida.append(_Bloco(i, f, "\n".join(ls[i:f]).rstrip(), "\n".join(limpo[i:f])))
    return "\n".join(ls[:sobe[0]]).strip() if sobe else "", saida

def _le_import(b):
    """import A, { b as c } from "x" -> {de, padrao, tudo, nomes: {local: escrito}, tipo}"""
    m = _IMP.search(re.sub(r"(?m)^\s*//.*$", "", b.texto).strip())
    if not m: raise pasta.Erro("tem um import que eu não entendi nesse arquivo, então não separei")
    q = m.group(1) or ""; d = {"de": m.group(3), "padrao": None, "tudo": None, "nomes": {}, "tipo": bool(re.match(r"import\s+type\b", b.limpo)), "b": b}; ch = re.search(r"\{(.*?)\}", q, re.S)
    for x in (ch.group(1).split(",") if ch else []):
        if x.strip(): d["nomes"][x.split()[-1]] = " ".join(x.split())
    for x in re.sub(r"\{.*?\}", "", q, flags=re.S).split(","):
        x = x.strip()
        if x.startswith("*"): d["tudo"] = x.split()[-1]
        elif x: d["padrao"] = x
    return d
def _escreve_import(d, usa, de, para, jsx=False):
    """Só os nomes que este arquivo usa, com o caminho contado da pasta nova."""
    p = d["padrao"] if d["padrao"] and (d["padrao"] in usa or jsx and d["de"] == "react") else None; t = d["tudo"] if d["tudo"] and (d["tudo"] in usa or jsx and d["de"] == "react") else None; ns = [v for k, v in d["nomes"].items() if k in usa]
    if not (p or t or ns): return ""
    return f"import {'type ' if d['tipo'] else ''}{', '.join(x for x in (p, f'* as {t}' if t else '', '{ ' + ', '.join(ns) + ' }' if ns else '') if x)} from '{_caminho(d['de'], de, para)}';"
def _caminho(q, de, para):
    if not re.match(r"\.{1,2}/", q): return q
    return _rel(posixpath.normpath(posixpath.join(posixpath.dirname(de), q)), para)
def _rel(alvo, de): r = posixpath.relpath(alvo, posixpath.dirname(de) or "."); return r if r.startswith(".") else "./" + r

def planeja(texto, nome, existe=lambda n: False):
    """nome: o caminho do arquivo no projeto, com /. -> ({caminho novo: conteúdo}, o arquivo como fica). Não grava nada."""
    texto = texto.replace("\r\n", "\n"); ext = pathlib.PurePosixPath(nome).suffix
    if ext not in EXT: raise pasta.Erro("eu separo arquivo .jsx, .tsx, .js e .ts")
    if r := pasta.repetidos(texto, nome): raise pasta.Erro(f"não separei porque tem coisa repetida: {pasta._diz_repetidos(r)}")
    topo, bs = _blocos(texto); imps = [_le_import(b) for b in bs if b.tipo == "import"]; ds = [b for b in bs if b.tipo in ("funcao", "valor", "tipo")]; dono = {n: b for b in bs if b.tipo != "padrao" for n in b.nomes}
    raiz = {n for b in bs if b.tipo == "padrao" for n in b.nomes} | {b.nome for b in ds if b.padrao} | {pathlib.PurePosixPath(nome).stem}; casa = posixpath.dirname(nome); ts = ext in (".ts", ".tsx"); cx, cj = (".tsx", ".ts") if ts else (".jsx", ".js")
    while posixpath.basename(casa) in ("components", "pages", "ui"): casa = posixpath.dirname(casa)  # de components/ui sobe dois: senão nasce um components/components
    j = lambda *a: posixpath.normpath(posixpath.join(casa, *a)); movo = [b for b in ds if not b.preso and not (set(b.nomes) & raiz)]
    for b in bs:  # quem é trocado por outro pedaço (total = 0) não pode ir embora: um import não deixa trocar o valor
        for n in b.usa & set(dono):
            if re.search(rf"(?<![\w$.]){re.escape(n)}\s*(?:=(?![=>])|\+\+|--|[-+*/%|&?]{{1,2}}=(?!=))|(?:\+\+|--){re.escape(n)}\b", b.limpo) and not re.search(rf"\b(?:const|let|var)\s+(?:[\[{{][^=]*)?{re.escape(n)}\b", b.limpo): dono[n].preso = True
        if b.tipo != "import" and re.search(r"\bimport\s*\(\s*[\"'`]\.|\brequire\s*\(|new URL\(\s*[\"']\.", b.texto): b.preso = True
    fica = {b for b in bs if b.preso or b not in movo}; mudou = True
    while mudou:  # quem usa o que ficou, fica também: senão um arquivo novo teria que importar do de cima
        mudou = False
        for b in movo:
            if b not in fica and any(dono[n] in fica for n in b.usa if n in dono): fica.add(b); mudou = True
    movo = [b for b in movo if b not in fica]; comps = [b for b in movo if b.tipo == "funcao" and b.nome[0].isupper() and b.jsx]
    for b in comps:
        ui = next((u for u in sorted(_UI, key=len, reverse=True) if re.match(rf"{u}(?![a-z])", b.nome)), "")
        b.para = j("components/ui", (ui if any(o.nome == ui for o in comps) else b.nome) + cx) if ui and (b.nome == ui or any(o.nome == ui for o in comps)) else j("pages" if _PAG.search(b.nome) else "components", b.nome + cx)
    peca = pathlib.PurePosixPath(nome).stem.replace("-", "").lower()
    if re.search(r"(?:^|/)ui/[^/]+$", nome) and all(b.nome.lower().startswith(peca) for b in comps): raise pasta.Erro(f"{nome} é uma peça só: no shadcn/ui, {pathlib.PurePosixPath(nome).stem} e as partes dela ficam juntas, no mesmo arquivo")
    if not comps: raise pasta.Erro(f"{nome} já é um componente só" if not movo else f"{nome} não tem componente pra separar")
    ajuda = j("lib", "utils" + cj); ajuda = j("lib", "ajuda" + cj) if existe(ajuda) else ajuda
    for b in movo:
        if b.para: continue
        quem = {o.para or nome for o in bs if o is not b and o.tipo not in ("import",) and set(b.nomes) & o.usa and (o.para or o in fica)}; linhas = b.texto.count("\n") + 1
        dado = b.tipo == "valor" and linhas >= 4 and re.search(r"=\s*(?:Object\.freeze\()?[\[{]", b.limpo) and "=>" not in b.limpo and not b.jsx
        b.para = j("hooks", b.nome + (cx if b.jsx else cj)) if re.match(r"use[A-Z]", b.nome) else j("context", b.nome + (cx if b.jsx else cj)) if re.search(r"\bcreateContext\s*[(<]", b.limpo) else j("lib" if _TEMA.search(b.nome) else "data", b.nome + cj) if dado else next(iter(quem)) if len(quem) == 1 and not b.exporta and next(iter(quem)) != nome else ajuda if not b.jsx else j("components", b.nome + cx)
    for b in movo:  # não passa por cima de arquivo que já existe
        if b.para != nome and existe(b.para): raise pasta.Erro(f"{b.para} já existe. Use o que já está lá, ou diga outro arquivo pra separar")
    onde = {n: b.para for b in movo for n in b.nomes}; grupos = {}
    for b in movo: grupos.setdefault(b.para, []).append(b)
    soz = {p for p, g in grupos.items() if len([b for b in g if b in comps]) == 1 and "/ui/" not in "/" + p and all(b in comps or not any(set(b.nomes) & o.usa for o in bs if (o.para or nome) != p) for b in g)}
    padrao = {p: next(b.nome for b in grupos[p] if b in comps) for p in soz}
    def dos_outros(usa, eu):
        de = {}
        for n in sorted(usa):
            if n in onde and onde[n] != eu: de.setdefault(onde[n], []).append(n)
        return [f"import {', '.join(x for x in (padrao[p] if padrao.get(p) in ns else '', '{ ' + ', '.join(n for n in ns if n != padrao.get(p)) + ' }' if any(n != padrao.get(p) for n in ns) else '') if x)} from '{_rel(p, eu)}';" for p, ns in sorted(de.items())]
    novos = {}
    for p, g in grupos.items():
        usa = set().union(*(b.usa for b in g)); jsx = any(b.jsx for b in g); cab = [x for d in imps if (x := _escreve_import(d, usa, nome, p, jsx))] + dos_outros(usa, p); corpo = []
        fora_ = {n for b in g for n in b.nomes if any(n in o.usa for o in bs if (o.para or nome) != p) or b.exporta}
        for b in g:
            t = b.texto; i = next(k for k, l in enumerate(t.split("\n")) if re.match(r"(?:export\b|async\b|function\b|class\b|const\b|let\b|var\b|interface\b|type\b|enum\b)", l)); ls = t.split("\n"); ls[i] = re.sub(r"^export\s+(?:default\s+)?", "", ls[i])
            if p not in soz and (b in comps or b.nome in fora_): ls[i] = "export " + ls[i]
            corpo.append("\n".join(ls))
        novos[p] = "\n".join(cab) + ("\n\n" if cab else "") + "\n\n".join(corpo) + (f"\n\nexport default {padrao[p]};\n" if p in soz else "\n")
    resto = [b for b in bs if b.tipo != "import" and b not in movo]; usa = set().union(*(b.usa | (set(b.nomes) if b.tipo in ("padrao",) else set()) for b in resto)) if resto else set(); jsx = any(b.jsx for b in resto)
    cab = [x for d in imps if (x := d["b"].texto if not (d["padrao"] or d["tudo"] or d["nomes"]) else _escreve_import(d, usa, nome, nome, jsx))] + dos_outros(usa, nome)
    volta = [f"export {{ {'default as ' + b.nome if padrao.get(b.para) == b.nome else b.nome} }} from '{_rel(b.para, nome)}';" for b in movo if b.exporta]
    return novos, (topo + "\n" if topo else "") + "\n".join(cab) + "\n\n" + "\n\n".join(b.texto for b in resto) + ("\n\n" + "\n".join(volta) if volta else "") + "\n"

def grandes(base, limite=6):
    """Os arquivos do projeto que juntam mais de um componente: [(caminho, quantos)], do maior pro menor."""
    saida = []
    for p in pasta.arquivos(base, 2000):
        if p.suffix.lower() not in (".jsx", ".tsx", ".js") or pathlib.PurePosixPath(pasta.curto(base, p)).parts[0] in ("dist", "build"): continue
        try: t = pasta.le(p)[0]
        except (OSError, pasta.Erro): continue
        if "return" not in t or not pasta._tem_jsx(t): continue
        try: novos, _ = planeja(t, pasta.curto(base, p), lambda n: (base / n).exists())
        except pasta.Erro: continue
        saida.append((pasta.curto(base, p), len(novos)))
    return sorted(saida, key=lambda x: -x[1])[:limite]
