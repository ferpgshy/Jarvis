"""Baixa os modelos de voz (uns 560 MB, tudo do GitHub). Pode rodar de novo, ele pula o que já tem."""
import pathlib, shutil, tarfile, tempfile, urllib.request
M = pathlib.Path(__file__).parent / "modelos"
SH = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"; OW = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/"
SOLTOS = {M / "wake" / n: OW + n for n in ("hey_jarvis_v0.1.onnx", "melspectrogram.onnx", "embedding_model.onnx")} | {M / "vad" / "silero_vad.onnx": SH + "asr-models/silero_vad.onnx"}
PACOTES = {M / "parakeet": (SH + "asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2", (".int8.onnx", "tokens.txt")),
           M / "voz": (SH + "tts-models/vits-piper-pt_BR-faber-medium.tar.bz2", ("faber-medium.onnx", "faber-medium.onnx.json"))}
def baixar(url, destino):
    print("Baixando", url.rsplit("/", 1)[1]); parcial = destino.with_name(destino.name + ".parcial"); parcial.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as r, open(parcial, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
    parcial.replace(destino)
for d, u in SOLTOS.items():
    if not d.exists(): baixar(u, d)
for pasta, (u, quer) in PACOTES.items():
    if (pasta / "ok").exists(): continue
    with tempfile.TemporaryDirectory() as t:
        a = pathlib.Path(t) / "m.tar.bz2"; baixar(u, a); pasta.mkdir(parents=True, exist_ok=True); print("Extraindo...")
        with tarfile.open(a) as tar:
            for m in tar:
                if m.isfile() and m.name.endswith(quer) and "espeak" not in m.name: open(pasta / m.name.rsplit("/", 1)[1], "wb").write(tar.extractfile(m).read())
    (pasta / "ok").touch()
print("Modelos prontos.")
