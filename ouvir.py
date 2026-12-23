"""Ouvido: wake word sempre ligada (bem leve) e fala->texto carregada só quando chamado. Tudo na CPU, menos a voz perfeita do Jarvis
(na placa de vídeo, quando ela está livre)."""
import json, os, pathlib, re, struct, threading, time
import numpy as np, onnxruntime as ort
import caminhos
M = caminhos.MODELOS; BLOCO = 1280  # 80 ms a 16 kHz

class Wake:
    """"Ei Jarvis" (modelo em inglês) e, junto, o detector próprio de "Jarvis" falado em português (jarvis_pt.npz: Olá/Fala/Eaê
    Jarvis, Djárvis, Járvis, Jarvis?...). O português reaproveita o mesmo resumo de som do principal: custa quase nada a mais."""
    PT = pathlib.Path(__file__).with_name("jarvis_pt.npz")
    def __init__(s, limite_pt=0.95, seguidas_pt=2):
        o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1; o.add_session_config_entry("session.intra_op.allow_spinning", "0")
        f = lambda n: ort.InferenceSession(str(M / "wake" / n), o, providers=["CPUExecutionProvider"])
        s.m, s.e, s.k = f("melspectrogram.onnx"), f("embedding_model.onnx"), f("hey_jarvis_v0.1.onnx"); s.n = s.k.get_inputs()[0].name
        s.pt = {k: v.astype(np.float32) for k, v in np.load(s.PT).items() if k != "teste"} if s.PT.exists() else None
        s.limite_pt, s.seguidas_pt = limite_pt, seguidas_pt; s.reset()
    def reset(s):
        s.raw = np.zeros(480, np.float32); s.mel = np.ones((76, 32), np.float32); s.emb = np.zeros((16, 96), np.float32); s.nota_pt = 0.0; s.seguidas = 0; s.espera = 0
    def _pt(s):
        p = s.pt; x = (s.emb.reshape(-1) - p["mu"]) / p["sd"]
        z = float((np.maximum(0, x @ p["W1"] + p["b1"]) @ p["W2"] + p["b2"])[0]); return 1 / (1 + np.exp(-max(-30.0, min(30.0, z))))
    def passo(s, bloco):
        x = np.concatenate([s.raw, bloco.astype(np.float32)]); s.raw = x[-480:]
        s.mel = np.concatenate([s.mel, s.m.run(None, {"input": x[None]})[0].reshape(-1, 32) / 10 + 2])[-76:]
        s.emb = np.concatenate([s.emb, s.e.run(None, {"input_1": s.mel[None, :, :, None]})[0].reshape(1, 96)])[-16:]
        if s.pt is not None:
            s.nota_pt = s._pt(); s.espera = max(0, s.espera - 1)
            s.seguidas = s.seguidas + 1 if s.nota_pt >= s.limite_pt else 0
        return float(s.k.run(None, {s.n: s.emb[None]})[0].ravel()[0])
    def ouviu_pt(s):
        """True uma vez quando o "Jarvis" em português passou do limite em `seguidas_pt` blocos seguidos (depois, 2 s de folga)."""
        if s.pt is None or s.espera or s.seguidas < s.seguidas_pt: return False
        s.seguidas = 0; s.espera = 25; return True

# o detector de "Jarvis" em português dispara fácil; a transcrição do último ~2 s confirma (jarvis, jaravis, garavis, djárvis, jervis...)
PARECE_JARVIS = re.compile(r"\b(?:d?j|g)(?:a?r?[ae]?|er)[vb][iey][sz]\w*|\bjarv\w*")

def parece_jarvis(texto):
    import unicodedata
    t = "".join(c for c in unicodedata.normalize("NFD", (texto or "").lower()) if not unicodedata.combining(c))
    return bool(PARECE_JARVIS.search(t))

class Chamado:
    """"Jarvis" em QUALQUER frase ("Eaê Jarvis", "Olá Jarvis", "Fala Jarvis"), além do "Ei Jarvis" de sempre.
    Detector de palavra do sherpa-onnx (3,3 M parâmetros): ~1% de um núcleo ouvindo. Medido com 6 vozes: "Olá Jarvis" 5/6, "Bom dia Jarvis" 4/6
    (o "Ei Jarvis" sozinho dava 0/6 nelas), e nenhum disparo à toa em 198 frases sem "Jarvis" no limite usado."""
    PASTA = M / "kws"
    PALAVRAS = ["▁JA R VI S @JARVIS", "▁JA R VE S @JARVIS", "▁JA VI S @JARVIS", "▁JA R VI @JARVIS"]  # jeitos de falar "Jarvis"
    def __init__(s, limite=0.2):
        import sherpa_onnx as so
        p = s.PASTA; kw = p / "jarvis.txt"; kw.write_text("\n".join(s.PALAVRAS) + "\n", encoding="utf-8")
        nome = lambda parte: str(next(p.glob(f"{parte}*.int8.onnx")))
        s.kws = so.KeywordSpotter(tokens=str(p / "tokens.txt"), encoder=nome("encoder"), decoder=nome("decoder"), joiner=nome("joiner"), num_threads=1,
                                  keywords_file=str(kw), keywords_score=1.5, keywords_threshold=limite, max_active_paths=4, provider="cpu")
        s.st = s.kws.create_stream()
    @classmethod
    def disponivel(cls): return (cls.PASTA / "tokens.txt").exists() and any(cls.PASTA.glob("encoder*.int8.onnx"))
    def passo(s, bloco):
        """bloco int16 de 80 ms. True se ouviu "Jarvis"."""
        s.st.accept_waveform(16000, bloco.astype(np.float32) / 32768); achou = False
        while s.kws.is_ready(s.st):
            s.kws.decode_stream(s.st)
            if s.kws.get_result(s.st): achou = True; s.kws.reset_stream(s.st)
        return achou
    def reset(s): s.st = s.kws.create_stream()

class Locutor:
    """Só a voz do dono ativa: a calibração guarda a impressão de voz (vários "Ei Jarvis") e cada disparo é comparado com ela.
    Medido em 21 vozes: a mesma voz dá de 0,78 a 1; outra voz pela call, no máximo 0,48. Cada comparação leva uns 20 ms.
    No uso real (log de 47 recusas, jogo e call ligados) o dono deu de 0,30 pra cima e as outras vozes no máximo 0,25."""
    MODELO = M / "locutor" / "wespeaker_en_voxceleb_resnet34_LM.onnx"
    TETO = 0.28  # era 0,40 e recusava o dono de 0,30 a 0,40 (ele tinha que repetir); outras vozes no uso real: até 0,25
    QUASE_VOZ = 0.40  # "Ei Jarvis" que ficou logo abaixo da sensibilidade só vale se a voz parecer bem com a do dono
    ARQ = caminhos.DADOS / "voz_dono.npz"; NOVO = caminhos.DADOS / "voz_dono.novo.npz"  # o novo só vale quando o launcher salva a calibração
    def __init__(s): s.ex = None; s.usado = 0.0; s.dono = s.limite = None; s.trava = threading.Lock(); s.recarregar()
    def descarregar_se_parado(s, minutos):
        """O modelo ocupa uns 85 MB: carrega no "Ei Jarvis" (0,13 s) e sai depois de um tempo parado, como a voz."""
        if s.ex is not None and time.time() - s.usado > minutos * 60:
            with s.trava: s.ex = None
    def recarregar(s):
        try: d = np.load(s.ARQ); s.dono, s.limite = d["media"], min(float(d["limite"]), s.TETO)  # calibração antiga guardou até 0,45
        except Exception: s.dono = s.limite = None
    def pronto(s): return s.dono is not None and s.MODELO.exists()
    def impressao(s, a):
        """a: float32 16 kHz. Devolve o vetor da voz, normalizado."""
        with s.trava:
            if s.ex is None:
                import sherpa_onnx as so
                s.ex = so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=str(s.MODELO), num_threads=1))
            s.usado = time.time(); st = s.ex.create_stream(); st.accept_waveform(16000, np.concatenate([np.zeros(1600, np.float32), a / (np.abs(a).max() + 1e-9) * 0.5]).astype(np.float32)); st.input_finished()
            e = np.array(s.ex.compute(st)); return e / (np.linalg.norm(e) + 1e-9)
    def parecido(s, a): return float(s.dono @ s.impressao(a))
    @classmethod
    def guardar(cls, impressoes, arq=None):
        """Média das impressões; limite = a pior delas contra a média das outras, menos uma folga (entre 0,25 e o TETO)."""
        E = np.array(impressoes); m = E.mean(0); m /= np.linalg.norm(m)
        loo = [float(E[i] @ (lambda x: x / np.linalg.norm(x))(np.delete(E, i, 0).mean(0))) for i in range(len(E))]
        limite = float(np.clip(min(loo) - 0.15, 0.25, cls.TETO)); arq = pathlib.Path(arq or cls.NOVO); tmp = arq.with_name(arq.stem + ".tmp.npz"); np.savez(tmp, media=m, limite=limite, n=len(E)); os.replace(tmp, arq); return limite  # troca de uma vez: o launcher pode fechar este processo no meio da gravação

class Microfone:
    """O microfone do laço que ouve. Antes era aberto uma vez só: se o Windows parasse de mandar som (fone desconectado, driver que
    travou, PC que voltou da suspensão), o Jarvis ficava surdo até alguém reiniciar. Agora, 3 s sem nenhum bloco, ele fecha e abre de novo;
    se não voltar, relê a lista de microfones do Windows (o fone pode ter voltado com outro número) e tenta a cada 5 s."""
    SEM_SOM, ENTRE = 3.0, 5.0
    def __init__(s, sd, nome_cfg, entrega, relogio=time.time):
        s.sd, s.cfg, s.entrega, s.agora = sd, nome_cfg or "", entrega, relogio
        s.stream = None; s.ultimo = s.tentou = 0.0; s.vezes = 0; s.caido = False; s.nome = "não achei"
    def _bloco(s, d, *_): s.ultimo = s.agora(); s.entrega(d[:, 0].copy())
    def acha(s):
        """(número do dispositivo ou None pro padrão do Windows, nome pra mostrar)."""
        ds = list(s.sd.query_devices()); alvo = s.cfg.lower()
        if not alvo: return None, s.sd.query_devices(kind="input")["name"]
        achados = [(i, d["name"]) for i, d in enumerate(ds) if d["max_input_channels"] and alvo in d["name"].lower()]
        if not achados: return None, "não achei"
        cheio = max((n for _, n in achados), key=len)  # o MME corta o nome em 31 letras: o nome inteiro vem de outra API
        m = re.search(r"\((?:\d+- )?([^)]+)\)?$", cheio); return achados[0][0], m.group(1) if m else cheio
    def abrir(s):
        mic, s.nome = s.acha()
        s.stream = s.sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=BLOCO, device=mic, callback=s._bloco); s.stream.start()
        s.ultimo = s.agora(); return s.nome
    def fechar(s):
        st, s.stream = s.stream, None
        if st is not None:
            try: st.abort(); st.close()
            except Exception: pass
    def __enter__(s):
        try: s.abrir()
        except Exception as e: print("[mic] não abriu:", repr(e)); s.ultimo = 0.0; s.caido = True  # antes o Jarvis caía aqui; agora tenta de novo sozinho
        return s
    def __exit__(s, *a): s.fechar()
    def cuida(s, pode_reiniciar=True):
        """Chamado quando não chegou bloco. Devolve "voltou", "tentando" ou None (ainda é cedo)."""
        t = s.agora()
        if t - s.ultimo < s.SEM_SOM or t - s.tentou < s.ENTRE: return None
        s.tentou = t; s.vezes += 1; s.caido = True; s.fechar()
        try:
            if s.vezes > 1 and pode_reiniciar: s.sd._terminate(); s.sd._initialize()  # relê os microfones do Windows (corta o som que estiver tocando: só fora da fala)
            print(f"[mic] sem som há {t - s.ultimo:.0f} s: reabri o microfone ({s.abrir()})"); return "tentando"
        except Exception as e: print("[mic] não consegui reabrir:", repr(e)); return "tentando"
    def chegou(s):
        """Chegou bloco: se estava caído, voltou."""
        if not s.caido: return False
        s.caido = False; s.vezes = 0; print(f"[mic] voltou ({s.nome})"); return True

class Insistindo:
    """Chamou 3 vezes em 1 minuto e a voz foi recusada em todas: a pessoa está tentando e ele parece surdo. Avisa uma vez (até ele atender de novo)."""
    VEZES, JANELA = 3, 60
    def __init__(s): s.quando = []; s.avisou = False; s.ate = 0
    def atendeu(s): s.quando.clear(); s.avisou = False
    def folga(s, t, segundos=600): s.quando.clear(); s.avisou = False; s.ate = t + segundos  # era conversa em volta: não confere de novo por um tempo
    def recusou(s, t):
        """True quando é hora de avisar."""
        if t < s.ate: return False
        s.quando = [x for x in s.quando if t - x < s.JANELA] + [t]
        if s.avisou or len(s.quando) < s.VEZES: return False
        s.avisou = True; return True

class Quase:
    """"Ei Jarvis" que ficou logo abaixo da sensibilidade. Guarda o áudio do pico da nota e, quando o pico passa
    (0,24 s sem subir), devolve esse áudio uma vez pra conferir se é a voz do dono. Também diz quando mostrar o "quase ouvi"."""
    def __init__(s, minimo=0.24): s.minimo = minimo; s.zera()
    def zera(s): s.nota = s.hora = s.pico = 0.0; s.audio = None; s.conferido = False
    def passo(s, nota, janela, t):
        """Devolve (nota pra mostrar o "quase ouvi" ou None, áudio pra conferir a voz ou None)."""
        mostrar = conferir = None
        if nota > 0.12:
            if nota > s.nota: s.pico, s.audio = t, list(janela)
            s.nota, s.hora = max(s.nota, nota), t
        elif s.nota and t - s.hora > 0.6: mostrar = s.nota; s.zera(); return mostrar, None  # a fala acabou
        if s.minimo and s.nota >= s.minimo and not s.conferido and t - s.pico >= 0.24: s.conferido = True; conferir = s.audio
        return mostrar, conferir

class Ouvido:
    """Fala -> texto (Parakeet v3 int8) e detecção de fim de frase (Silero VAD)."""
    def __init__(s): s.rec = None; s.usado = 0; s.trava = threading.Lock(); s.prefixo = None
    def carregar(s):
        with s.trava:
            if s.rec is None:
                import sherpa_onnx as so
                d = M / "parakeet"; s.rec = so.OfflineRecognizer.from_transducer(encoder=str(d / "encoder.int8.onnx"), decoder=str(d / "decoder.int8.onnx"), joiner=str(d / "joiner.int8.onnx"), tokens=str(d / "tokens.txt"), num_threads=2, model_type="nemo_transducer")
            if s.prefixo is None: s.prefixo = _prefixo_pt()
            s.usado = time.time()
    def gravar(s, ler, espera=5.0, silencio=0.9, maximo=15.0, cedo=None):
        """Grava até a pessoa parar de falar. `ler()` devolve um bloco int16 de 80 ms.
        cedo(audio): chamado no primeiro respiro de ~0,3 s; se devolver True, já termina (comando fechado como "pausa"), sem esperar o silêncio todo."""
        import sherpa_onnx as so
        c = so.VadModelConfig(); c.silero_vad.model = str(M / "vad" / "silero_vad.onnx"); c.silero_vad.threshold = 0.4; c.silero_vad.min_silence_duration = 0.1; c.sample_rate = 16000
        vad = so.VoiceActivityDetector(c, buffer_size_in_seconds=30); tudo = []; falou = False; quieto = 0.0; tentou = False
        while len(tudo) * 0.08 < maximo + (0 if falou else espera):
            b = ler().astype(np.float32) / 32768; tudo.append(b); vad.accept_waveform(b)
            if vad.is_speech_detected(): falou = True; quieto = 0.0; tentou = False
            elif falou: quieto += 0.08
            if falou and quieto >= silencio: break
            if cedo and falou and not tentou and quieto >= 0.3 and quieto < silencio:
                tentou = True
                if cedo(np.concatenate(tudo)): break
            if not falou and len(tudo) * 0.08 >= espera: return None
        return np.concatenate(tudo)
    def _monta(s, a, cola=False):
        """O que o reconhecedor recebe: o "Por favor," e a fala. cola (conversa ao vivo): a fala entra sem o silêncio de antes e com o volume do "Por favor,".
        Palavra solta depois de uma pausa perdia o começo ("falta muito" virava "alto muito"). Medido em 23/12/2026 com três vozes: 15 certas de 30 antes, 22 assim."""
        som = np.abs(a); topo = float(som.max()) if len(a) else 0.0
        if not cola or topo < 1e-4: return np.concatenate([np.zeros(3200, np.float32), s.prefixo, a, np.zeros(4800, np.float32)])
        p = s.prefixo; p = p[:np.flatnonzero(np.abs(p) > 0.02)[-1] + 800]; i = np.flatnonzero(som > topo * 0.02); a = a[max(0, i[0] - 800):i[-1] + 1600]
        forca = lambda x: float(np.sqrt(np.mean(x[np.abs(x) > np.abs(x).max() * 0.05] ** 2)))
        return np.concatenate([np.zeros(3200, np.float32), p, np.zeros(1280, np.float32), np.clip(a * (forca(p) / forca(a)), -1, 1), np.zeros(9600, np.float32)]).astype(np.float32)
    def textos(s, audios, cola=False):
        """Várias transcrições de uma vez (o Parakeet faz em lote: quase o tempo de uma só)."""
        s.carregar(); sts = []
        for audio in audios:
            st = s.rec.create_stream(); st.accept_waveform(16000, s._monta(audio, cola)); sts.append(st)
        s.rec.decode_streams(sts)
        return [re.sub(r"^\W*p\w{0,2}r?\W*f[ao]vou?r\W*", "", st.result.text.strip(), flags=re.I).strip() for st in sts]

    def texto(s, audio, cola=False):
        """O Parakeet v3 adivinha o idioma; em comando curto ele erra ("pausa" vira "Thousand"). Um "por favor" falado antes puxa pro português e depois é tirado do texto."""
        s.carregar(); st = s.rec.create_stream()
        st.accept_waveform(16000, s._monta(audio, cola)); s.rec.decode_stream(st)
        return re.sub(r"^\W*p\w{0,2}r?\W*f[ao]vou?r\W*", "", st.result.text.strip(), flags=re.I).strip()

def _prefixo_pt():
    """Áudio de "Por favor," em português (gerado uma vez com a voz do Piper e guardado em modelos/prefixo_pt.npy)."""
    arq = M / "prefixo_pt.npy"
    if not arq.exists():
        from piper_tts import PiperVoice
        voz = PiperVoice.load(str(next((M / "voz").glob("pt_BR-cadu*.onnx"), None) or next((M / "voz").glob("*.onnx"))))
        ch = list(voz.synthesize("Por favor,")); a = np.concatenate([c.audio_float_array for c in ch]); sr = ch[0].sample_rate
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / sr)), np.arange(len(a)), a).astype(np.float32)
        np.save(arq, np.concatenate([a * 0.8, np.zeros(4000, np.float32)]))
    return np.load(arq)

FECHADOS = {"midia", "volume", "mudo", "parar", "ar", "janela", "print", "atalho", "clima", "hora", "data", "spotify", "bloquear", "nucleo", "tocando_agora", "status_pc"}
RELOGIO_FECHADO = {"crono", "falta", "lista", "silenciar", "pausar", "continuar", "soneca"}  # criar timer/alarme não: "às 7"... "e meia"
def _fechado(txt, dado):
    """O que já foi dito é um comando completo que não costuma continuar ("pausa", "volume em 30", "clipa")? Música, busca e texto livre não:
    a pessoa pode estar só respirando no meio ("toca... Numb")."""
    if not txt: return False
    if dado.get("sim_nao") and re.search(r"(?i)\b(?:sim|n[aã]o|pode|cancela|manda|claro|confirmo)\b", txt): return True  # resposta de confirmação
    import comandos
    at = comandos.atalho_de_voz(txt, dado.get("atalhos"))
    if at: return True
    r = comandos.interpretar(txt, dado.get("correcoes"))
    return bool(r) and all(a in FECHADOS or (a == "relogio" and g.get("cmd") in RELOGIO_FECHADO) for a, g in r)

def _vigia_placa(f, intervalo=10, parado=None):
    """Dentro do processo da voz: com jogo aberto (ou outra IA, se a opção pede), fecha a voz da placa e devolve a memória dela.
    Fica aqui dentro de propósito: uma ordem pelo canal das falas, se a resposta atrasasse, desencontrava as falas e travava o Jarvis."""
    parado = parado or threading.Event()
    while not parado.wait(intervalo):
        try:
            if f.placa.ativa() and not _placa_livre(ja_ligada=True):
                print("[voz] jogo aberto: fechei a voz da placa (as próximas frases saem na leve)", flush=True); f.placa.parar()
        except Exception as e: print("[voz] vigia da placa:", repr(e), flush=True)

def _trabalhador(tubo):
    """Processo separado com os modelos pesados. Quando fica parado ele é encerrado e devolve toda a RAM (e a placa de vídeo)."""
    o = Ouvido(); f = Falante()
    threading.Thread(target=_vigia_placa, args=(f,), daemon=True, name="vigia-placa-voz").start()
    threading.Thread(target=o.carregar, daemon=True).start()  # já começa a carregar ao ligar (o "Ei Jarvis" liga este processo)
    while True:
        try: ordem, dado = tubo.recv()
        except (EOFError, KeyboardInterrupt): return
        try:
            if ordem == "ouvir":
                threading.Thread(target=o.carregar, daemon=True).start()  # carrega enquanto a pessoa fala
                dado = dado if isinstance(dado, dict) else {"silencio": dado}
                cedo_txt = [None]
                def cedo(audio):
                    if dado.get("cedo") is False or o.rec is None: return False
                    t = o.texto(audio)
                    if _fechado(t, dado): cedo_txt[0] = (len(audio), t); return True
                    return False
                a = o.gravar(lambda: np.frombuffer(tubo.recv_bytes(), np.int16), espera=dado.get("espera") or 5.0, silencio=dado.get("silencio") or 0.9, maximo=dado.get("maximo") or 15.0, cedo=cedo); tubo.send(("parou", None)); fim = None
                while fim != b"fim": fim = tubo.recv_bytes()
                pre = np.frombuffer(dado.get("pre") or b"", np.int16).astype(np.float32) / 32768
                ja = cedo_txt[0][1] if cedo_txt[0] and a is not None and cedo_txt[0][0] == len(a) else None  # terminou cedo: esse texto já está pronto
                # duas versões: sem e com o áudio de antes do disparo (o começo do comando às vezes sai junto com o "Jarvis"), transcritas juntas
                if a is None: r = ""
                elif len(pre): r = [ja, o.texto(np.concatenate([pre, a]))] if ja else o.textos([a, np.concatenate([pre, a])], bool(dado.get("cola")))
                else: r = ja or o.texto(a, bool(dado.get("cola")))
                tubo.send(("texto", r))
            elif ordem == "transcrever":  # conferência do "Jarvis" em português: só o texto de um trecho curto
                tubo.send(("texto", o.texto(np.frombuffer(dado, np.int16).astype(np.float32) / 32768)))
            elif ordem == "preparar_voz":  # carrega a voz em paralelo enquanto a pessoa ainda fala: a resposta sai sem esperar o modelo
                threading.Thread(target=f.preparar, daemon=True).start()
            elif ordem == "falar":
                r, definitiva = f.falar(dado); tubo.send(("audio", _volume(r), definitiva))
        except Exception as e: tubo.send(("erro", repr(e)))

def ambiente_da_voz(cfg):
    """Passa pro processo de voz o que ele lê da config (o Jarvis e a prévia do launcher usam isto): o volume e se a voz perfeita
    pode usar a placa de vídeo (modo Só CPU: nunca)."""
    os.environ.update({"JARVIS_VOZ_VOLUME": str(cfg.get("volume_voz", 100)), "JARVIS_VOZ_PLACA": "0" if __import__("placa").modo(cfg) == "cpu" else "1"})

def _volume(r):
    """Volume da voz (config "volume_voz", 10 a 100%) sobre o áudio já normalizado."""
    if not r: return r
    try: v = max(5, min(100, float(os.environ.get("JARVIS_VOZ_VOLUME", "100")))) / 100
    except ValueError: v = 1.0
    return (r[0] * v).astype(np.float32), r[1]

# A voz do Jarvis é uma só, a criada pra ele, em duas versões: a perfeita (OmniVoice com a gravação de referência, na placa de vídeo
# NVIDIA, num processo à parte: voz_placa.py) e a leve (Piper treinado com a perfeita, na CPU). Sem as duas, a padrão (Kokoro ou Piper).
PLACA = M / "voz_placa"; LEVE = "pt_BR-jarvis-medium.onnx"; TAXA_PLACA = 24000
VOZ_APP = pathlib.Path(__file__).with_name("voz_jarvis")  # a voz leve do Jarvis vem junto do app

def _quadro(dados):
    """Protocolo com o voz_placa.py: 4 bytes de tamanho (little-endian) + os dados."""
    return struct.pack("<I", len(dados)) + dados

def _le_quadro(ler):
    """Lê um quadro com ler(n) (o stdout do servidor). None se o canal fechou no meio; b"" = erro naquela frase."""
    def tudo(n):
        b = b""
        while len(b) < n:
            c = ler(n - len(b))
            if not c: return None
            b += c
        return b
    t = tudo(4)
    return None if t is None else tudo(struct.unpack("<I", t)[0])

def _placa_instalada(): return (PLACA / "libs").is_dir() and (PLACA / "modelo" / "model.safetensors").exists()

def _placa_livre(ja_ligada=False):
    """Dá pra usar a placa agora (modo, NVIDIA, sem jogo nem outra IA)? Lê a config de novo: muda na hora que a pessoa troca.
    ja_ligada: com a voz já carregada, a memória e o uso da placa são dela mesma: só jogo ou outra IA fazem ela sair (senão liga e desliga em loop)."""
    try:
        import placa
        cfg = caminhos.config()
        if not ja_ligada: return placa.usar(cfg)
        m = placa.modo(cfg)
        if m == "gpu": return True
        if m != "misto": return False
        import acoes
        return not (acoes.em_jogo() or placa.jogo_aberto(cfg) or placa.outra_ia(cfg))
    except Exception: return False

class VozPlaca:
    """Cliente do voz_placa.py. Liga em segundo plano (25-70 s pra carregar); até ele mandar "pronto", quem fala é a voz leve."""
    ESPERA_FALHA = 600  # não abriu ou caiu: tenta de novo só depois de 10 min
    def __init__(s): s.proc = None; s.pronto = False; s.falhou = 0.0; s.trava = threading.Lock()
    def ativa(s): return s.proc is not None and s.proc.poll() is None
    def ligar(s):
        with s.trava:
            if s.proc is not None or time.time() - s.falhou < s.ESPERA_FALHA: return
            try: s.proc = s._abre()
            except Exception as e: print("[voz] a voz da placa não abriu:", repr(e), flush=True); s.falhou = time.time(); return
            s.pronto = False; threading.Thread(target=s._espera, args=(s.proc,), daemon=True).start()
    def _abre(s):
        import subprocess, sys
        p = subprocess.Popen([sys.executable, str(caminhos.CODIGO / "voz_placa.py"), str(PLACA / "modelo")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, env={**os.environ, "PYTHONPATH": str(PLACA / "libs")}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            import cerebro
            cerebro._morre_junto(p)  # fecha junto com o Jarvis, de qualquer jeito que ele feche
        except Exception as e: print("[voz] job da voz da placa:", repr(e), flush=True)
        return p
    def _espera(s, p):
        """Lê o stderr até o "pronto" (sem ninguém ler, o canal enche e o servidor trava); depois disso ele escreve num log."""
        ultima = b""
        for linha in p.stderr:
            if linha.strip() == b"pronto":
                with s.trava:
                    if s.proc is p: s.pronto = True
            elif linha.strip(): ultima = linha.strip()
        with s.trava:
            if s.proc is not p or s.pronto: return
            s.proc = None; s.falhou = time.time()
        print("[voz] a voz da placa não abriu:", ultima.decode("utf-8", "replace"), flush=True)
    LIMITE = 8.0  # segundos: se a voz perfeita não responder nisso (placa disputada com um jogo), a frase sai na voz leve
    def falar(s, texto, limite=None):
        """(áudio, taxa) ou None (erro ou demora: a frase sai com a voz leve; se o servidor caiu, ele fecha e tenta de novo depois).
        Nunca deixa o Jarvis mudo esperando: passou do limite, desiste da frase e a resposta atrasada é lida e jogada fora."""
        p = s.proc
        if p is None or not s.pronto or getattr(s, "ocupado", False): return None
        res = {}
        def pede():
            try:
                p.stdin.write(_quadro(json.dumps({"texto": texto}).encode("utf-8"))); p.stdin.flush()
                res["r"] = _le_quadro(p.stdout.read)
            except (OSError, ValueError): res["r"] = None
            finally: s.ocupado = False
        s.ocupado = True; t = threading.Thread(target=pede, daemon=True); t.start(); t.join(limite if limite is not None else s.LIMITE)
        if t.is_alive(): print("[voz] a voz perfeita demorou: essa frase sai na leve", flush=True); return None
        r = res.get("r")
        if r is None: s.parar(); s.falhou = time.time(); return None
        if not r: return None
        a = np.frombuffer(r, np.float32); m = np.abs(a).max() if len(a) else 0
        return np.clip(a / m * 0.95 if m > 1e-8 else a, -1, 1).astype(np.float32), TAXA_PLACA
    def parar(s):
        """Fecha o servidor e devolve a memória da placa (abriu um jogo, por exemplo)."""
        with s.trava: p, s.proc, s.pronto = s.proc, None, False
        if p is None: return
        try: p.terminate()
        except Exception: pass
        def fecha():
            for f in (p.stdin, p.stdout):
                try: f.close()
                except Exception: pass
        threading.Thread(target=fecha, daemon=True).start()

class Falante:
    """Quem fala no processo de voz: a voz perfeita quando a placa está livre e o servidor já carregou; enquanto ele carrega, com jogo
    aberto ou no modo Só CPU, a leve (pt_BR-jarvis-medium.onnx); sem ela, a padrão."""
    def __init__(s, placa=None): s.placa = placa or VozPlaca(); s.leve = s.padrao = None; s.trava = threading.Lock()
    def _quer_placa(s): return os.environ.get("JARVIS_VOZ_PLACA") == "1" and _placa_instalada()
    def _placa_agora(s):
        """A voz perfeita fala agora? Liga o servidor se der; com a placa ocupada (jogo aberto), fecha ele e libera a memória."""
        if not s._quer_placa(): return False
        if not _placa_livre(ja_ligada=s.placa.ativa()): s.placa.parar(); return False
        s.placa.ligar(); return s.placa.pronto
    def preparar(s):
        if not s._placa_agora(): s._carrega()
    def _carrega(s):
        with s.trava:
            if s.leve is not None or s.padrao is not None: return
            # a voz leve vem junto do app (pasta voz_jarvis); a de dados/modelos/voz vale pra testes
            arq = next((p for p in (VOZ_APP / LEVE, M / "voz" / LEVE) if p.exists()), M / "voz" / LEVE)
            if arq.exists():
                try:
                    from piper_tts import PiperVoice
                    s.leve = PiperVoice.load(str(arq)); return
                except Exception as e: print("[voz] a voz leve não abriu, uso a padrão:", repr(e), flush=True)
            s.padrao = _carrega_padrao()
    def falar(s, texto, placa=True):
        """(áudio, taxa) ou None, e se é a voz definitiva (a melhor nesse modo: pode ir pro cache)."""
        if placa and s._placa_agora():
            import placa as onde, pronuncia
            with onde.meu(): r = s.placa.falar(pronuncia.numeros_por_extenso(texto))
            if r: return r, True
        definitiva = not (placa and s._quer_placa()); s._carrega()
        if s.leve is not None: return _sintetiza(s.leve, texto), definitiva
        return (_sintetiza_kokoro(s.padrao[1], texto) if s.padrao[0] == "kokoro" else _sintetiza(s.padrao[1], texto)), definitiva

def fala_audio(texto):
    """Áudio (a, taxa) pra prévia do launcher: a voz leve (ou a padrão), sem esperar a da placa carregar."""
    return _volume(Falante().falar(texto, placa=False)[0])

def _carrega_padrao():
    """Voz padrão (sem a do Jarvis): Kokoro; sem os arquivos dele ou se não abrir, Piper."""
    try:
        k = _carrega_kokoro()
        if k: return "kokoro", k
    except Exception as e: print("[voz] Kokoro não abriu, uso o Piper:", repr(e), flush=True)
    return "piper", _carrega_piper()

def _carrega_piper():
    from piper_tts import PiperVoice
    d = M / "voz"
    return PiperVoice.load(str(next(d.glob("pt_BR-faber*.onnx"), None) or next(d.glob("*.onnx"))))

KOKORO_PT, KOKORO_EN = "kokoro-v1.0.int8.onnx", "voices-v1.0.bin"

def _carrega_kokoro():
    """Kokoro: voz bem mais natural que o Piper, também só na CPU. Sem os arquivos, None (fica o Piper)."""
    d = M / "kokoro"
    if not ((d / KOKORO_PT).exists() and (d / KOKORO_EN).exists()): return None
    from kokoro_onnx import Kokoro
    o = ort.SessionOptions(); o.intra_op_num_threads = 4; o.inter_op_num_threads = 1; o.add_session_config_entry("session.intra_op.allow_spinning", "0")  # 4 núcleos, prioridade abaixo do normal (herdada do Jarvis)
    return Kokoro.from_session(ort.InferenceSession(str(d / KOKORO_PT), o, providers=["CPUExecutionProvider"]), str(d / KOKORO_EN))

def _sintetiza_kokoro(k, texto):
    """Fala com o Kokoro (pm_alex), normalizado."""
    import pronuncia
    texto = pronuncia.numeros_por_extenso(texto)
    if not any(c.isalnum() for c in texto): return None
    a, taxa = k.create(pronuncia.lexico(texto, "kokoro"), voice="pm_alex", speed=1.0, lang="pt-br")
    a = np.asarray(a, np.float32); m = np.abs(a).max() if len(a) else 0
    return np.clip(a / m * 0.95 if m > 1e-8 else a, -1, 1).astype(np.float32), taxa

TROCA_FONEMA = {"ʎ": ["l", "j"]}  # "lh": a voz brasileira engolia o som ("trabalho" -> "trabaho"). Como "l" + "i" curtinho, o
                                 # reconhecimento de voz acertou 24/24 (antes 7/24) nos estilos calmo e natural (trabalho, filho, toalha...)

def _fala_pt(voz, texto):
    """Igual ao voz.synthesize, mas com os fonemas ajustados (TROCA_FONEMA). Uma frase por vez, normalizada."""
    taxa = voz.config.sample_rate; partes = []
    for s in voz.phonemize(texto):
        if not s: continue
        s = [q for p in s for q in TROCA_FONEMA.get(p, [p])]
        a = voz.phoneme_ids_to_audio(voz.phonemes_to_ids(s), None)
        if isinstance(a, tuple): a = a[0]
        m = np.abs(a).max(); partes.append(np.clip(a / m if m > 1e-8 else a, -1, 1).astype(np.float32))
    return (np.concatenate(partes) if partes else None), taxa

def _sintetiza(voz, texto):
    """Fala o texto com uma voz do Piper (a leve do Jarvis ou a padrão). Devolve (áudio, taxa) ou None."""
    import pronuncia
    texto = pronuncia.numeros_por_extenso(texto)  # "24" saía "vintchi-iquatro"
    if not any(c.isalnum() for c in texto): return None
    a, taxa = _fala_pt(voz, pronuncia.lexico(texto))  # nomes estrangeiros com a sílaba forte certa
    return (a, taxa) if a is not None else None

class Voz:
    def __init__(s): s.proc = None; s.usado = 0; s.trava = threading.RLock(); s.conferindo = False
    def _liga(s):
        s.usado = time.time(); s.conferindo = False
        if s.proc is None or not s.proc.is_alive():
            import multiprocessing as mp
            c = mp.get_context("spawn"); s.tubo, filho = c.Pipe(); s.proc = c.Process(target=_trabalhador, args=(filho,), daemon=True); s.proc.start(); filho.close()
    def ouvir(s, ler, silencio=None, pre=None, regras=None, ao_parar=None):
        """pre: blocos int16 de logo antes do "Ei Jarvis" disparar. Devolve texto, ou [sem_pre, com_pre] quando há pre.
        regras: {"correcoes": ..., "atalhos": ...} pra ele saber, no meio da gravação, se o comando já está completo."""
        with s.trava:
            s._liga(); s.tubo.send(("ouvir", {"silencio": silencio, "pre": np.concatenate(pre).tobytes() if pre else b"", **(regras or {})}))
            while not s.tubo.poll(): s.tubo.send_bytes(ler().tobytes())
            r = s.tubo.recv()
            if r[0] == "parou":
                s.tubo.send_bytes(b"fim")
                if ao_parar: ao_parar()
                r = s.tubo.recv()
            s.usado = time.time()
            if r[0] == "erro": s.desligar(); raise RuntimeError(r[1])
            return r[1]
    CONFERE = 5  # min: o ouvido ligado só pra conferir um disparo sai logo (são uns 800 MB)
    def transcrever(s, blocos):
        """Texto de um trecho curto (blocos int16 de 80 ms). É só uma conferência: não conta como uso, senão os disparos à toa
        (uns 30 por hora) renovavam os 30 min pra sempre e o ouvido nunca saía da memória."""
        with s.trava:
            so_confere, antes = s.conferindo or s.proc is None or not s.proc.is_alive(), s.usado
            s._liga(); s.tubo.send(("transcrever", np.concatenate(blocos).tobytes())); r = s.tubo.recv()
            s.conferindo = so_confere
            if not so_confere: s.usado = antes
            if r[0] == "erro": s.desligar(); raise RuntimeError(r[1])
            return r[1]
    CACHE_MAX = 60
    def audio(s, texto, guardar=False):
        """Áudio da frase. Respostas repetidas ("Pausado.", "Próxima.") ficam guardadas: saem na hora. Só guarda a voz definitiva
        (a da placa, quando ela pode ser usada): a leve que saiu enquanto a da placa carregava não fica no lugar dela.
        guardar: frase fixa (as do modo spike) que fica guardada mesmo longa."""
        chave = (texto, os.environ.get("JARVIS_VOZ_VOLUME"))
        cache = s.__dict__.setdefault("cache", {})
        if chave in cache: cache[chave] = cache.pop(chave); return cache[chave]
        with s.trava:
            s._liga(); s.tubo.send(("falar", texto)); r = s.tubo.recv(); s.usado = time.time()
            if r[0] == "erro": raise RuntimeError(r[1])
        if r[1] and (len(texto) <= 40 or guardar) and (len(r) < 3 or r[2]):
            cache[chave] = r[1]
            while len(cache) > s.CACHE_MAX: cache.pop(next(iter(cache)))
        return r[1]
    def preparar(s):
        """Chamado no "Ei Jarvis": liga o processo e carrega a voz enquanto a pessoa fala."""
        with s.trava: s._liga(); s.tubo.send(("preparar_voz", None))
    def desligar(s):
        if s.proc: s.proc.kill(); s.proc.join(); s.tubo.close(); s.proc = None
    def descarregar_se_parado(s, minutos):
        if s.conferindo: minutos = min(minutos, s.CONFERE)
        if s.proc and time.time() - s.usado > minutos * 60 and s.trava.acquire(blocking=False):
            try: s.desligar()
            finally: s.trava.release()
