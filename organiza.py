"""Organizar pasta por voz: "organiza a minha pasta downloads". Separa os arquivos SOLTOS em pastas por tipo (Imagens, Vídeos, Documentos...).
Nunca apaga, nunca troca um arquivo por outro de mesmo nome, não mexe nas pastas que já existiam nem em download pela metade.
Sempre pergunta antes, e "desfaz a organização" põe tudo de volta no lugar."""
import json, os, pathlib, re, time
import arquivos, caminhos

TIPOS = (("Imagens", "imagem", "imagens", "jpg jpeg png gif webp bmp svg heic heif tif tiff ico psd ai avif raw cr2 nef dng"),
         ("Vídeos", "vídeo", "vídeos", "mp4 mkv avi mov wmv webm m4v flv mpg mpeg 3gp ts"),
         ("Músicas", "áudio", "áudios", "mp3 wav flac ogg m4a aac wma opus mid midi"),
         ("Documentos", "documento", "documentos", "pdf doc docx odt rtf txt md xls xlsx xlsm ods csv ppt pptx odp epub mobi pages numbers key ofx xml"),
         ("Compactados", "compactado", "compactados", "zip rar 7z tar gz bz2 xz iso cab"),
         ("Programas", "programa", "programas", "exe msi msix msixbundle appx appxbundle bat cmd ps1 apk jar reg vbs"))
OUTROS = ("Outros", "de outro tipo", "de outros tipos")
DE_QUEM = {e: t[:3] for t in TIPOS for e in t[3].split()}
FICA = {".lnk", ".url"}  # atalho solto na Área de Trabalho é pra ficar onde está
PASTAS = {"downloads": ("Downloads", arquivos.DOWNLOADS), "desktop": ("Área de Trabalho", arquivos.DESKTOP), "documentos": ("Documentos", arquivos.DOCUMENTOS),
          "imagens": ("Imagens", arquivos.IMAGENS), "videos": ("Vídeos", arquivos.VIDEOS), "musicas": ("Músicas", arquivos.MUSICAS)}
ARQ = [caminhos.DADOS / "organizado.json"]

def onde(qual):
    nome, guid = PASTAS[qual]; return nome, (arquivos.downloads() if qual == "downloads" else arquivos.pasta(guid))

def soltos(base):
    """Os arquivos soltos na pasta, com a pasta em que cada um vai cair. Escondido, do sistema, atalho e download pela metade ficam de fora."""
    out = []
    for e in os.scandir(base):
        try:
            if not e.is_file(follow_symlinks=False) or e.name.startswith((".", "~$")) or e.stat(follow_symlinks=False).st_file_attributes & 0x6: continue  # 2 = escondido, 4 = do sistema
        except OSError: continue
        ext = os.path.splitext(e.name)[1].lower()
        if ext in FICA or ext in arquivos.INCOMPLETOS or e.name.lower() == "desktop.ini": continue
        out.append((pathlib.Path(e.path), DE_QUEM.get(ext[1:], OUTROS)))
    return out

def _conta(itens):
    """"30 imagens, 12 documentos e 4 programas", do que tem mais pro que tem menos."""
    n = {}; ordem = [t[0] for t in TIPOS]
    for _, t in itens: n[t] = n.get(t, 0) + 1
    ps = [f"{q} {t[1] if q == 1 else t[2]}" for t, q in sorted(n.items(), key=lambda x: (-x[1], ordem.index(x[0][0]) if x[0][0] in ordem else 99))]
    return ps[0] if len(ps) == 1 else ", ".join(ps[:-1]) + " e " + ps[-1]

def pergunta(qual):
    """O que ele pergunta antes. None: não tem o que organizar (a resposta vem direto)."""
    if qual not in PASTAS: return None
    nome, base = onde(qual)
    try: s = soltos(base) if base else []
    except OSError: return None
    if not s: return None
    q = f"{len(s)} arquivos soltos" if len(s) > 1 else "1 arquivo solto"
    return f"Tem {q} na {nome}: {_conta(s)}. Separo em pastas por tipo, sem apagar nada?" if nome in ("Downloads", "Área de Trabalho") else f"Tem {q} em {nome}: {_conta(s)}. Separo em pastas por tipo, sem apagar nada?"

def _livre(p):
    """Um nome que ainda não existe: "foto (2).png". Nunca passa por cima de arquivo nenhum."""
    if not p.exists(): return p
    for i in range(2, 10_000):
        q = p.with_name(f"{p.stem} ({i}){p.suffix}")
        if not q.exists(): return q
    raise OSError("nome")

def organizar(qual):
    if qual not in PASTAS: return "Organizar qual pasta?"
    nome, base = onde(qual); na = f"na {nome}" if nome in ("Downloads", "Área de Trabalho") else f"em {nome}"
    if not base or not base.is_dir(): return f"Não achei a pasta {nome}."
    itens = soltos(base)
    if not itens: return f"Não tem arquivo solto {na}, já está tudo em pastas."
    feitos, presos, criadas = [], 0, []
    try:
        for p, t in itens:
            d = base / t[0]
            try:
                if not d.exists(): d.mkdir(); criadas.append(str(d))
                q = _livre(d / p.name); os.rename(p, q); feitos.append([str(p), str(q)])  # rename no Windows recusa se o nome já existe: não tem como passar por cima
            except OSError: presos += 1  # aberto em algum programa, ou sem permissão: fica onde está
    finally:
        if feitos: _guarda({"pasta": nome, "quando": time.time(), "feitos": feitos, "criadas": criadas})
    for d in criadas:  # pasta que nasceu e não recebeu nada não fica lá vazia
        try: os.rmdir(d)
        except OSError: pass
    if not feitos: return f"Não consegui mover nenhum arquivo {na}, estão abertos em outro programa ou sem permissão."
    em = len({pathlib.Path(q).parent for _, q in feitos})
    r = f"Pronto, separei {len(feitos)} arquivo{'s' if len(feitos) > 1 else ''} em {em} pasta{'s' if em > 1 else ''}."
    if presos: r += f" {presos} {'ficaram' if presos > 1 else 'ficou'} no lugar, porque {'estão abertos' if presos > 1 else 'está aberto'} ou sem permissão."
    return r + " Se não gostar, fala: desfaz a organização."

def _guarda(d):
    ARQ[0].parent.mkdir(parents=True, exist_ok=True); tmp = ARQ[0].with_suffix(".tmp"); tmp.write_text(json.dumps(d, ensure_ascii=False), "utf-8"); os.replace(tmp, ARQ[0])

def desfazer():
    try: d = json.loads(ARQ[0].read_text("utf-8"))
    except (OSError, ValueError): return "Não tem organização minha pra desfazer."
    voltou, ficou = 0, []
    for de, para in d.get("feitos") or []:
        try:
            if not os.path.exists(para) or os.path.exists(de): raise OSError
            os.rename(para, de); voltou += 1
        except OSError: ficou.append([de, para])  # apagado, movido ou renomeado depois: não mexe
    for c in d.get("criadas") or []:
        try: os.rmdir(c)  # só sai se estiver vazia
        except OSError: pass
    if voltou and not ficou or not voltou: ARQ[0].unlink(missing_ok=True)
    else: _guarda({**d, "feitos": ficou})
    if not voltou: return "Não achei os arquivos onde eu tinha deixado, então não mexi em nada."
    r = f"Pronto, {voltou} arquivo{'s voltaram' if voltou > 1 else ' voltou'} pro lugar."
    return r + (f" {len(ficou)} eu não achei mais onde tinha deixado." if len(ficou) > 1 else " Um eu não achei mais onde tinha deixado." if ficou else "")

def comando(cmd="organizar", pasta=""): return desfazer() if cmd == "desfazer" else organizar(pasta)

# ---------- entender a fala ----------
_VERBO = (r"(?:(?:re)?organiz\w*|arrum\w*|ajeit\w*|orden\w*|separ\w*|classific\w*|categoriz\w*|(?:poe|ponh\w*|bot\w*|coloc\w*|coloq\w*|deix\w*) (?:em |uma |a |um pouco de )?(?:ordem|organizad\w*|arrumad\w*|ajeitad\w*)|"
          r"(?:da|de|dar|faz|faca|fazer) (?:uma |um |aquela )?(?:boa |bela )?(?:organiz\w*|arrum\w*|ajeit\w*|geral|limpa|faxina|limpeza)|limp\w*|faxin\w*)")
_QUAIS = (("downloads", r"(?:downloads?|dow?n?loads?|daun?lou?ds?|transferencias|baixad[oa]s|baixados|(?:que|q) (?:eu )?(?:baixei|baixo))"),
          ("desktop", r"(?:area de trabalho|desktop|desk top)"))
_SO_PASTA = (("documentos", r"documentos?"), ("imagens", r"(?:imagens|imagem|fotos?)"), ("videos", r"videos?"), ("musicas", r"(?:musicas?|audios?)"))
_FORA = re.compile(r"\b(?:lixeira|playlists?|spotify|navegador|youtube|google|email|emails|janelas?|agenda|dia|semana|ideias?|lista|texto|codigo|projeto|historico|cache|discord|abr\w*|toc\w*|quant\w*|ultim[oa]s?)\b")

def regra(t):
    t = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()
    if re.search(r"\b(?:desfa[zc]\w*|desfazer|cancel\w*|revert\w*|volt\w*|desorganiz\w*|devolv\w*)\b", t):
        org = re.search(r"\b(?:organiza\w*|arrumacao|desorganiz\w*)\b", t)
        if org and not re.search(r"\b(?:agenda|dia|janelas?)\b", t): return ("organizar", {"cmd": "desfazer"})
        if re.search(r"\b(?:arquivos?|pasta|downloads?|area de trabalho|desktop)\b", t) and re.search(r"\b(?:como (?:estava\w*|era\w*|tava\w*)|pro lugar|para o lugar|de volta|onde (?:estava\w*|tava\w*)|lugar de antes)\b", t): return ("organizar", {"cmd": "desfazer"})
        return None
    if not re.search(rf"\b{_VERBO}\b", t) or _FORA.search(re.sub(r"\barea de trabalho\b|\bem dia\b", " ", t)): return None
    if re.search(r"\b(?:como|por que|porque|porq|qual|quais|quando|melhor jeito|dicas?)\b", t): return None  # "como organizar a pasta downloads?" é pergunta
    if re.search(r"\bsepar\w* (?:um|uma)\b|\bapag\w*|\bdelet\w*|\bexclu\w*", t): return None  # apagar não é organizar
    for q, r in _QUAIS:
        if re.search(rf"\b{r}\b", t): return ("organizar", {"pasta": q})
    if not re.search(r"\b(?:pastas?|arquivos?)\b", t): return None  # "arruma minhas músicas" pode ser outra coisa: só com "pasta" ou "arquivos"
    for q, r in _SO_PASTA:
        if re.search(rf"\b{r}\b", t): return ("organizar", {"pasta": q})
    if re.fullmatch(rf"(?:\w+ ){{0,4}}?{_VERBO}(?: (?:a|as|os|o|minha|minhas|meu|meus|essa|uma|na|nas|nos|em|pra mim|ai|aqui|por favor|do pc|do computador|no pc))* (?:pastas?|arquivos?)(?: (?:pra mim|ai|aqui|por favor|do pc|do computador|do meu pc|do meu computador|no pc|soltos))*", t): return ("organizar", {"pasta": ""})
    return None
