"""Baixa os modelos de voz (uns 700 MB, das fontes oficiais). Pode rodar de novo: pula o que já tem.
Usado pelo Jarvis-Launcher, que lê as linhas "ETAPA ..." e "PROGRESSO feito total" pra mostrar a barra."""
import pathlib, shutil, sys, tarfile, tempfile, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from caminhos import MODELOS as M
SH = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"; OW = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/"
HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/medium/"  # voz inglesa (oficial do Piper): nomes e títulos em inglês
SOLTOS = {M / "wake" / n: OW + n for n in ("hey_jarvis_v0.1.onnx", "melspectrogram.onnx", "embedding_model.onnx")} | {M / "vad" / "silero_vad.onnx": SH + "asr-models/silero_vad.onnx"} \
       | {M / "voz_en" / n: HF + n for n in ("en_US-ryan-medium.onnx", "en_US-ryan-medium.onnx.json")} \
       | {M / "kokoro" / n: "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/" + n for n in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")} \
       | {M / "locutor" / "wespeaker_en_voxceleb_resnet34_LM.onnx": SH + "speaker-recongition-models/wespeaker_en_voxceleb_resnet34_LM.onnx"}  # "só a minha voz" (o nome da pasta no GitHub é assim mesmo)
PACOTES = {M / "parakeet": (SH + "asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2", (".int8.onnx", "tokens.txt")),
           M / "voz": (SH + "tts-models/vits-piper-pt_BR-faber-medium.tar.bz2", ("faber-medium.onnx", "faber-medium.onnx.json")),
           M / "kws": (SH + "kws-models/sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01.tar.bz2", (".int8.onnx", "tokens.txt"))}  # "Jarvis" em qualquer frase

def diz(*a): print(*a, flush=True)

def baixar(url, destino, nome):
    """Baixa num arquivo .parcial e só troca no fim: nunca deixa um modelo pela metade."""
    parcial = destino.with_name(destino.name + ".parcial"); parcial.parent.mkdir(parents=True, exist_ok=True); diz("ETAPA Baixando", nome)
    with urllib.request.urlopen(url, timeout=60) as r, open(parcial, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0); feito = 0
        while bloco := r.read(1 << 20):
            f.write(bloco); feito += len(bloco); diz("PROGRESSO", feito, total)
    parcial.replace(destino)

if __name__ == "__main__":
    for d, u in SOLTOS.items():
        if not d.exists(): baixar(u, d, d.name)
    for pasta, (u, quer) in PACOTES.items():
        if (pasta / "ok").exists(): continue
        with tempfile.TemporaryDirectory() as t:
            a = pathlib.Path(t) / "m.tar.bz2"; baixar(u, a, {"voz": "voz", "kws": "detector de Jarvis"}.get(pasta.name, "reconhecimento de fala"))
            pasta.mkdir(parents=True, exist_ok=True); diz("ETAPA Descompactando", pasta.name)
            with tarfile.open(a) as tar:
                for m in tar:
                    if m.isfile() and m.name.endswith(quer) and "espeak" not in m.name:
                        with tar.extractfile(m) as src, open(pasta / m.name.rsplit("/", 1)[1], "wb") as dst: shutil.copyfileobj(src, dst, 1 << 20)
        (pasta / "ok").touch()
    diz("ETAPA Modelos prontos"); diz("PRONTO")
