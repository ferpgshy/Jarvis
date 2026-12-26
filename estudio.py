"""O estúdio: imagem e vídeo criados na placa de vídeo da própria pessoa, sem site nenhum no meio. O motor é o stable-diffusion.cpp (um programa só, aberto),
a imagem é do Z-Image Turbo e o vídeo é do FastWan 2.2, que dá movimento à imagem. Nada vem com o Jarvis: a pessoa clica em baixar, e cada arquivo é de uma versão
fixa e só vale se o SHA-256 bater com o do que foi testado."""
import base64, hashlib, json, os, pathlib, re, shutil, subprocess, threading, time, uuid, zipfile, zlib
import requests
import caminhos, placa


class NaoDeu(Exception): "O motivo, já em português pra pessoa."
class Parou(Exception): "Ela clicou em parar."

_SD = "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1307-0a45f1e/"
def _hf(dono, rev, arq): return f"https://huggingface.co/{dono}/resolve/{rev}/{arq}"
# nome -> (de onde, bytes, SHA-256). Os .zip são o motor: abrem na pasta "motor" e o .zip sai
PECAS = {
    "motor-cuda.zip": (_SD + "sd-master-0a45f1e-bin-win-cuda12-x64.zip", 450331959, "b5af0f0f6ef5e758646ff217bada1ac2a922890c9ffab1871120efcd1a9f51c7"),
    "cuda.zip": (_SD + "cudart-sd-bin-win-cu12-x64.zip", 563452046, "fe20366827d357c00797eebb58244dddab7fd9a348d70090c3871004c320f38d"),
    "motor-vulkan.zip": (_SD + "sd-master-0a45f1e-bin-win-vulkan-x64.zip", 32977078, "c5243240d92027d2b59e835e8e863d83bfad5494b2ba551707189767ef56b8f8"),
    "imagem.gguf": (_hf("leejet/Z-Image-Turbo-GGUF", "c61c0e422dc8b541b7548cf33a4ef8302b0f8085", "z_image_turbo-Q4_K.gguf"), 3864250304, "14b375ab4f226bc5378f68f37e899ef3c2242b8541e61e2bc1aff40976086fbd"),
    "imagem-leitor.gguf": (_hf("unsloth/Qwen3-4B-Instruct-2507-GGUF", "a06e946bb6b655725eafa393f4a9745d460374c9", "Qwen3-4B-Instruct-2507-Q4_K_M.gguf"), 2497281120, "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"),
    "imagem-revela.safetensors": (_hf("Tongyi-MAI/Z-Image-Turbo", "f332072aa78be7aecdf3ee76d5c247082da564a6", "vae/diffusion_pytorch_model.safetensors"), 167666902, "f5b59a26851551b67ae1fe58d32e76486e1e812def4696a4bea97f16604d40a3"),
    "video.gguf": (_hf("Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF", "3e8fe5537b1200654868aa24ea8d0f4012fb3a1e", "FastWan2.2-TI2V-5B-q6_k.gguf"), 4210247200, "416a87e30f2328dbefd7666ac90b395ead74f443748ff31c83483ac4ac6121cc"),
    "video-leitor.gguf": (_hf("city96/umt5-xxl-encoder-gguf", "b535255bee98c2b0a59ea7c0ae2dcd0c6657b3b7", "umt5-xxl-encoder-Q5_K_M.gguf"), 4145878880, "eaea358bb438c5d211721a4feecc162000e3636e9cb96f51e216f1f44ebd12ce"),
    "video-revela.safetensors": (_hf("QuantStack/Wan2.2-TI2V-5B-GGUF", "57437632ddd08bdcbd1508c866aa22e126ed51d2", "VAE/Wan2.2_VAE.safetensors"), 1409400960, "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156"),
    "video-rapido.safetensors": (_hf("Kijai/WanVideo_comfy", "8260d429d19fd7a72304cad059160b95d843913f", "taew2_2.safetensors"), 22848080, "885f67667e7d8838340d0c9ce03dd3f2da73bc2b44e3eda6e41ec1d0f725f97e"),
}
_IMAGEM = ["imagem-revela.safetensors", "imagem-leitor.gguf", "imagem.gguf"]; _VIDEO = ["video-rapido.safetensors", "video-revela.safetensors", "video-leitor.gguf", "video.gguf"]
FOLGA = 3e9  # GB de disco que ficam livres mesmo depois de baixar
TAMANHOS = {"quadrada": (1024, 1024), "deitada": (1216, 832), "em_pe": (832, 1216), "tela": (1920, 1088)}; DO_VIDEO = {"quadrada": (640, 640), "deitada": (832, 480), "em_pe": (480, 832)}
QUADROS, POR_SEGUNDO = 81, 16


def do_quadro(w, a):
    """O tamanho do vídeo que mais parece com a imagem de partida: o motor corta a sobra pelo meio."""
    return min([*DO_VIDEO.values(), (832, 576), (576, 832)], key=lambda x: abs(x[0] / x[1] - w / max(1, a)))
def pasta(): return caminhos.MODELOS / "estudio"
def _anotado():
    try: d = json.loads((pasta() / "pronto.json").read_text("utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def _anota(**k):
    d = _anotado(); d.update(k); d = {a: b for a, b in d.items() if b}; p = pasta() / "pronto.json"; t = p.with_suffix(".novo"); t.write_text(json.dumps(d), encoding="utf-8"); os.replace(t, p)
def _tem(n, anotado=None):
    """Está no PC, inteiro e conferido? O motor vale pelo programa aberto, porque o .zip sai depois."""
    if (_anotado() if anotado is None else anotado).get(n) != PECAS[n][2]: return False
    if n.endswith(".zip"): return (pasta() / "motor" / "sd-cli.exe").is_file()
    try: return (pasta() / n).stat().st_size == PECAS[n][1]
    except OSError: return False


# ---------- o que este PC aguenta ----------
_OUTRA = [None]
def _placa_sem_nvidia():
    """GB da maior placa que não é NVIDIA, pelo que o Windows anotou dela. A do processador usa a RAM e aparece com quase nada."""
    if _OUTRA[0] is None:
        import winreg
        raiz, m = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}", 0
        for i in range(8):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{raiz}\{i:04}") as k: v = winreg.QueryValueEx(k, "HardwareInformation.qwMemorySize")[0]; m = max(m, v if isinstance(v, int) else int.from_bytes(v, "little"))
            except (OSError, TypeError): pass
        _OUTRA[0] = m / 1e9
    return _OUTRA[0]
def aguenta():
    """{"imagem": bool, "video": bool, "nvidia": bool, "gb": GB da placa, "porque": o que falta}"""
    import psutil
    nv = placa.tamanho(); g = nv or _placa_sem_nvidia(); ram = psutil.virtual_memory().total / 2 ** 30; r = {"nvidia": bool(nv), "gb": round(g, 1), "imagem": g >= 5.9 and ram >= 14, "video": nv >= 7.9 and ram >= 14, "porque": ""}
    if ram < 14: r["porque"] = f"Criar imagem precisa de 16 GB de RAM, e este PC tem {ram:.0f}."
    elif g < 5.9: r["porque"] = "Criar imagem precisa de uma placa de vídeo com 6 GB ou mais" + (f", e a deste PC tem {g * 1e9 / 2 ** 30:.0f}." if g >= 1 else ", e não achei uma neste PC.")
    elif not nv: r["porque"] = "Vídeo, por enquanto, só em placa NVIDIA com 8 GB ou mais."
    elif nv < 7.9: r["porque"] = f"Vídeo precisa de uma placa com 8 GB ou mais, e a deste PC tem {nv * 1e9 / 2 ** 30:.0f}."
    return r
def partes(qual, nvidia=None):
    nvidia = bool(placa.tamanho()) if nvidia is None else nvidia; return (["motor-cuda.zip", "cuda.zip"] if nvidia else ["motor-vulkan.zip"]) + _IMAGEM + (_VIDEO if qual == "video" else [])
def tem(qual): a = _anotado(); return all(_tem(n, a) for n in partes(qual))
def falta(qual):
    """bytes que ainda faltam baixar"""
    a = _anotado(); return sum(PECAS[n][1] - _veio(n) for n in partes(qual) if not _tem(n, a))
def _veio(n):
    try: return min((pasta() / (n + ".parte")).stat().st_size, PECAS[n][1])
    except OSError: return 0
def ocupa():
    try: return sum(x.stat().st_size for x in pasta().rglob("*") if x.is_file())
    except OSError: return 0


# ---------- baixar ----------
B = {"qual": "", "pct": 0, "feito": 0, "total": 0, "fase": "", "erro": "", "vel": 0.0}; _PARA, _TB = threading.Event(), threading.Lock()
def situacao():
    """O que a tela mostra."""
    b = dict(B); a = aguenta(); return {"aguenta": a, "tem": {q: tem(q) for q in ("imagem", "video")}, "falta": {q: falta(q) for q in ("imagem", "video")}, "inteiro": {q: sum(PECAS[n][1] for n in partes(q)) for q in ("imagem", "video")}, "ocupa": ocupa(), "baixa": b, "criando": bool(_CRIANDO[0])}
def baixa(qual):
    """Começa a baixar em segundo plano e volta na hora. Fechar a janela não para."""
    if qual not in ("imagem", "video"): raise NaoDeu("Não conheço isso.")
    a = aguenta()
    if not a[qual]: raise NaoDeu(a["porque"])
    with _TB:
        if B["qual"]: return
        f = falta(qual); casa = pasta(); casa.mkdir(parents=True, exist_ok=True); livre = shutil.disk_usage(casa).free
        if livre < f + FOLGA: raise NaoDeu(f"Falta espaço no disco: preciso de {(f + FOLGA) / 1e9:.0f} GB livres, e tem {livre / 1e9:.0f}.")
        _PARA.clear(); ns = partes(qual); B.update(qual=qual, pct=0, feito=0, total=sum(PECAS[n][1] for n in ns), fase="Começando", erro="", vel=0.0); threading.Thread(target=_baixa, args=(ns,), daemon=True, name="estudio-baixa").start()
def para_de_baixar(): _PARA.set()
PRONTO = [None]  # o que fazer quando um gerador termina de baixar (chat_servidor.py põe aqui)
def _baixa(ns):
    deu = False
    try:
        for n in ns:
            if _tem(n): _conta(PECAS[n][1]); continue
            _uma(n)
        B.update(pct=100, fase="Pronto"); deu = True
    except Parou: B["erro"] = "Parei de baixar. O que já veio fica guardado, e continua daí."
    except NaoDeu as e: B["erro"] = str(e)
    except requests.RequestException: B["erro"] = "A internet caiu no meio. O que já veio fica guardado: clica de novo que continua daí."
    except (OSError, zipfile.BadZipFile) as e: print("[estudio] baixar:", repr(e)); B["erro"] = "Não consegui guardar os arquivos no disco. Confere o espaço livre e tenta de novo."
    finally: B["qual"] = ""
    if deu and PRONTO[0]: PRONTO[0]()
def _conta(n): B["feito"] += n; B["pct"] = min(99, int(B["feito"] * 100 / max(1, B["total"])))
def _uma(n):
    url, tam, sha = PECAS[n]; casa = pasta(); parte = casa / (n + ".parte"); tenta = 0
    B["fase"] = "Baixando"; _conta(_veio(n))
    while (ja := _veio(n)) < tam:
        try:
            with requests.get(url, headers={"Range": f"bytes={ja}-", "User-Agent": "Jarvis", "Accept-Encoding": "identity"}, stream=True, timeout=(15, 45)) as r:
                if r.status_code not in (200, 206): raise NaoDeu(f"O site dos arquivos não respondeu direito ({r.status_code}). Tenta de novo daqui a pouco.")
                if r.status_code == 200 and ja: _conta(-ja); ja = 0  # não aceitou continuar do meio: volta do começo
                t0, n0 = time.monotonic(), 0
                with open(parte, "ab" if ja else "wb") as f:
                    for b in r.iter_content(1 << 20):
                        if _PARA.is_set(): raise Parou
                        if f.tell() + len(b) > tam: raise NaoDeu("O arquivo que veio é maior do que o testado, então não vou usar.")
                        f.write(b); _conta(len(b)); n0 += len(b); s = time.monotonic() - t0
                        if s > 1: B["vel"] = round(n0 / s / 1e6, 1); t0, n0 = time.monotonic(), 0
            tenta = 0 if _veio(n) > ja else tenta + 1
        except requests.RequestException:
            tenta += 1
            if tenta > 5: raise
        if tenta and _veio(n) < tam and _PARA.wait(min(20, 2 ** tenta)): raise Parou
    B.update(fase="Conferindo", vel=0.0); h = hashlib.sha256()
    with open(parte, "rb") as f:
        while b := f.read(1 << 22):
            if _PARA.is_set(): raise Parou
            h.update(b)
    if h.hexdigest() != sha: parte.unlink(missing_ok=True); raise NaoDeu("Um arquivo veio diferente do que eu testei, então apaguei e não usei. Tenta de novo.")
    if n.endswith(".zip"):
        B["fase"] = "Preparando"; m = casa / "motor"; m.mkdir(exist_ok=True)
        with zipfile.ZipFile(parte) as z:
            for i in z.infolist():
                nome = pathlib.PurePosixPath(i.filename).name  # só o nome: nada sai da pasta do motor
                if nome and not i.is_dir() and pathlib.Path(nome).suffix.lower() in (".dll", ".exe", ".txt") and nome != "sd-server.exe":
                    with z.open(i) as de, open(m / nome, "wb") as pra: shutil.copyfileobj(de, pra, 1 << 20)
        parte.unlink(missing_ok=True)
    else: os.replace(parte, casa / n)
    _anota(**{n: sha})
def tira(qual):
    """Apaga do PC. "video" deixa a imagem; "imagem" leva tudo, porque o vídeo parte dela."""
    if B["qual"]: raise NaoDeu("Estou baixando agora. Para de baixar primeiro.")
    if _CRIANDO[0]: raise NaoDeu("Estou criando uma agora. Espera ela sair.")
    casa = pasta(); vai = _VIDEO if qual == "video" else list(PECAS)
    if not casa.is_dir(): return
    try:
        _anota(**{n: "" for n in vai})
        for n in vai: (casa / n).unlink(missing_ok=True); (casa / (n + ".parte")).unlink(missing_ok=True)
        if qual != "video":
            for x in [*(casa / "motor").glob("*"), *casa.glob("saida-*")]: x.unlink(missing_ok=True) if x.is_file() else None
            (casa / "motor").rmdir() if (casa / "motor").is_dir() else None
    except OSError as e: print("[estudio] tirar:", repr(e)); raise NaoDeu("O Windows não deixou apagar tudo agora. Tenta de novo daqui a pouco.")


# ---------- criar ----------
_CRIANDO = [0]; _PASSO = re.compile(rb"\|\s*(\d+)/(\d+)\s*-\s*[\d.]+\s*(?:s/it|it/s)"); _MEMORIA = re.compile(r"out of memory|OutOfDeviceMemory|ErrorDeviceLost|failed to allocate|alloc\w* failed|insufficient memory", re.I)
def _orcamento(menos, minimo):
    """GB que o motor pode usar da placa. O resto do modelo espera na RAM e entra por partes: cabe em placa menor, um pouco mais devagar."""
    e = placa.estado(); livre = e[1] if e else _placa_sem_nvidia() - 1.5; return round(max(minimo, livre - menos), 1)
def _roda(args, passo, parou, previa=None, calado=90, maximo=600):
    """Roda o motor até o fim. passo(feitos, total, fase). Lê o que ele escreve na hora, e o Parar mata na hora."""
    casa = pasta(); exe = casa / "motor" / "sd-cli.exe"
    p = subprocess.Popen([str(exe), *map(str, args)], cwd=casa, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000 | 0x00004000)  # sem janela, prioridade abaixo do normal
    fim, visto, fila, t0 = [], [time.monotonic()], b"", time.monotonic(); acabou = threading.Event(); motivo = [""]
    def vigia():
        while not acabou.wait(0.1):
            agora = time.monotonic(); motivo[0] = "parou" if parou() else "travou" if agora - visto[0] > calado or agora - t0 > maximo else ""
            if motivo[0]:
                try: p.kill()
                except OSError: pass
                return
    threading.Thread(target=vigia, daemon=True, name="estudio-vigia").start(); _CRIANDO[0] += 1
    try:
        while b := p.stdout.read1(8192):
            visto[0] = time.monotonic(); fila += b; *ls, fila = re.split(rb"[\r\n]", fila)
            for l in ls:
                if m := _PASSO.search(l):
                    if previa: previa()
                    passo(int(m[1]), int(m[2]), "pintando")
                elif b"encode_prompt completed" in l: passo(0, 1, "lido")
                elif b"sample completed" in l: passo(1, 1, "revelando")
                if l.strip() and not l.lstrip().startswith(b"|"): fim.append(l.decode("utf-8", "replace").strip()[:300]); del fim[:-30]
        c = p.wait(20)
    finally: acabou.set(); p.stdout.close(); p.poll() is None and p.kill(); _CRIANDO[0] -= 1
    if motivo[0] == "parou" or parou(): raise Parou
    if motivo[0] == "travou": raise NaoDeu("O gerador parou de responder, então cancelei. Tenta de novo.")
    if c:
        t = "\n".join(fim); print("[estudio] motor saiu com", c, "|", " | ".join(x for x in fim if re.search(r"error|fail|\[E\]", x, re.I))[-600:])
        raise NaoDeu("Faltou memória na placa de vídeo. Fecha o que estiver usando ela (jogo, editor de vídeo, outra IA) e tenta de novo." if _MEMORIA.search(t) else "O gerador não conseguiu criar desta vez. Tenta de novo.")
def _saida(fim): return f"saida-{uuid.uuid4().hex[:12]}{fim}"
def _pega(nome):
    p = pasta() / nome
    try: return p.read_bytes()
    except OSError: raise NaoDeu("O gerador terminou e não deixou o arquivo. Tenta de novo.") from None
def _varre():
    for x in pasta().glob("saida-*"):
        try: x.unlink()
        except OSError: pass

def _sem_recado(b):
    """O motor escreve o pedido inteiro dentro do PNG, e quem recebesse a imagem lia. Sai tudo; fica só que foi criada por IA."""
    r, i = [b[:8]], 8
    while i + 12 <= len(b):
        n, tipo = int.from_bytes(b[i:i + 4], "big"), b[i + 4:i + 8]
        if tipo not in (b"tEXt", b"iTXt", b"zTXt", b"eXIf"): r.append(b[i:i + 12 + n])
        if tipo == b"IHDR": d = b"tEXtSoftware\0Jarvis (imagem criada por IA)"; r.append((len(d) - 4).to_bytes(4, "big") + d + zlib.crc32(d).to_bytes(4, "big"))
        i += 12 + n
    return b"".join(r)
def imagem(en, tamanho, semente, passo=lambda p, previa: None, parou=lambda: False):
    """A imagem em PNG. en: a descrição em inglês. passo(0 a 1, prévia em PNG ou None)"""
    w, a = tamanho; sai, pre = _saida(".png"), _saida(".png"); ult = [None]
    def olha():
        try: b = (pasta() / pre).read_bytes()
        except OSError: return
        if b[-8:] == b"IEND\xaeB`\x82" and b != ult[0]: ult[0] = b
    def conta(f, t, fase): passo({"lido": 0.12, "revelando": 0.94}.get(fase, 0.15 + 0.77 * f / max(1, t)), ult[0])
    try:
        _roda(["--diffusion-model", "imagem.gguf", "--vae", "imagem-revela.safetensors", "--llm", "imagem-leitor.gguf", "-p", en, "--cfg-scale", "1.0", "--steps", "8", "-W", w, "-H", a, "-s", semente, "--diffusion-fa", "--max-vram", _orcamento(1.5, 4),
               "--preview", "proj", "--preview-path", pre, "--preview-interval", "1", "-o", sai], conta, parou, olha)
        b = _pega(sai)
        if b[:4] != b"\x89PNG": raise NaoDeu("O gerador terminou e a imagem veio quebrada. Tenta de novo.")
        return _sem_recado(b)
    finally: _varre()

def video(en, quadro, tamanho, semente, passo=lambda p, previa: None, parou=lambda: False):
    """Dá movimento à imagem: 5 segundos em MP4 (ou WebM, se este Windows não tiver o conversor). quadro: a imagem em PNG, do tamanho do vídeo."""
    w, a = tamanho; de, sai = _saida(".png"), _saida(".webm")
    try:
        (pasta() / de).write_bytes(quadro)
        _roda(["-M", "vid_gen", "--diffusion-model", "video.gguf", "--t5xxl", "video-leitor.gguf", "--vae", "video-revela.safetensors", "--tae", "video-rapido.safetensors", "-i", de, "-p", en, "--sampling-method", "lcm", "--steps", "3", "--cfg-scale", "1",
               "--sigmas", "1,0.757,0.522,0", "--video-frames", QUADROS, "--fps", POR_SEGUNDO, "-W", w, "-H", a, "--diffusion-fa", "-s", semente, "--max-vram", _orcamento(1.5, 5), "-o", sai], lambda f, t, fase: passo({"lido": 0.2, "revelando": 0.85}.get(fase, 0.25 + 0.58 * f / max(1, t)), None), parou)
        b = _pega(sai); passo(0.95, None); return _mp4(sai, w, a) or b
    finally: _varre()

# O WebM toca aqui, mas o WhatsApp e o celular querem MP4. Quem converte é o próprio Windows (o mesmo do app Vídeos), sem baixar mais nada
_CONVERTE = r"""$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Runtime.WindowsRuntime
$ops=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$op=($ops | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; $ac=($ops | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1' })[0]
function Espera($o,$t){ $x=$op.MakeGenericMethod($t).Invoke($null,@($o)); $x.Wait(); $x.Result }
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]|Out-Null; [Windows.Media.Transcoding.MediaTranscoder,Windows.Media.Transcoding,ContentType=WindowsRuntime]|Out-Null; [Windows.Media.MediaProperties.MediaEncodingProfile,Windows.Media.MediaProperties,ContentType=WindowsRuntime]|Out-Null
$f=Espera ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:ESTUDIO_DE)) ([Windows.Storage.StorageFile]); $d=Espera ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path $env:ESTUDIO_PRA))) ([Windows.Storage.StorageFolder])
$s=Espera ($d.CreateFileAsync((Split-Path $env:ESTUDIO_PRA -Leaf),[Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
$p=[Windows.Media.MediaProperties.MediaEncodingProfile]::CreateMp4([Windows.Media.MediaProperties.VideoEncodingQuality]::HD720p); $p.Audio=$null; $p.Video.Width=[int]$env:ESTUDIO_W; $p.Video.Height=[int]$env:ESTUDIO_H; $p.Video.FrameRate.Numerator=[int]$env:ESTUDIO_FPS; $p.Video.FrameRate.Denominator=1; $p.Video.Bitrate=5000000
$t=New-Object Windows.Media.Transcoding.MediaTranscoder; $r=Espera ($t.PrepareFileTranscodeAsync($f,$s,$p)) ([Windows.Media.Transcoding.PrepareTranscodeResult]); if(-not $r.CanTranscode){ exit 2 }
$x=$ac.MakeGenericMethod([double]).Invoke($null,@($r.TranscodeAsync())); $x.Wait()"""
def _mp4(de, w, a):
    pra = _saida(".mp4"); casa = pasta().resolve(); ps = os.path.expandvars(r"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe")
    try:
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-EncodedCommand", base64.b64encode(_CONVERTE.encode("utf-16-le")).decode()], env={**os.environ, "ESTUDIO_DE": str(casa / de), "ESTUDIO_PRA": str(casa / pra), "ESTUDIO_W": str(w), "ESTUDIO_H": str(a), "ESTUDIO_FPS": str(POR_SEGUNDO)},
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=60, creationflags=0x08000000 | 0x00004000)
        b = (casa / pra).read_bytes() if r.returncode == 0 else b""
        return b if b[4:8] == b"ftyp" and b"moov" in b else b""
    except (OSError, subprocess.SubprocessError) as e: print("[estudio] mp4:", type(e).__name__); return b""
