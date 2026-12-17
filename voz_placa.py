"""Voz do Jarvis na placa de vídeo (modo Só placa ou Misto, com NVIDIA): OmniVoice BR com a voz de referência do Jarvis.
Roda num processo separado, com as bibliotecas da placa (PyTorch) numa pasta só dela; o Jarvis manda o texto e recebe o áudio.
Protocolo (stdin/stdout, binário): pedido = 4 bytes de tamanho + JSON {"texto": "..."}; resposta = 4 bytes + áudio float32 24 kHz
(tamanho 0 = erro, que vai pro stderr). A primeira linha do stderr "pronto" avisa que carregou.
Uso: python voz_placa.py <pasta do modelo> (as bibliotecas vêm de <modelos>/voz_placa/libs, ao lado do modelo). O log fica na pasta do modelo."""
import json, os, struct, sys, pathlib

AQUI = pathlib.Path(__file__).parent
REF_WAV = AQUI / "jarvis_voz.wav"
REF_TXT = "Fala, parceiro! Tudo certo por aí? Hmm... deixa eu ver aqui. Pronto: abri o Discord, coloquei aquela playlist de sempre e baixei o volume pra trinta."  # 10 s: referência longa gasta o dobro de memória da placa e piora a cópia
PASSOS = 16  # testado: ~2 s por frase numa RTX 5070, qualidade aprovada


def _le(n):
    b = b""
    while len(b) < n:
        c = sys.stdin.buffer.read(n - len(b))
        if not c: raise EOFError
        b += c
    return b


def _manda(dados):
    sys.stdout.buffer.write(struct.pack("<I", len(dados)) + dados); sys.stdout.buffer.flush()


def _usa_libs(modelo):
    """Põe as bibliotecas da placa (<modelos>/voz_placa/libs, ao lado da pasta do modelo) na busca de módulos. O Python embutido
    do Jarvis ignora PYTHONPATH (o arquivo ._pth manda nele), então isso tem de ser feito aqui, antes de importar o torch."""
    import site
    for libs in (os.environ.get("PYTHONPATH", ""), str(pathlib.Path(modelo).parent / "libs")):
        if libs and os.path.isdir(libs) and libs not in sys.path: site.addsitedir(libs); sys.path.remove(libs); sys.path.insert(0, libs)


def main(modelo):
    _usa_libs(modelo)
    os.environ.setdefault("USE_HUB_KERNELS", "0"); os.environ["HF_HUB_OFFLINE"] = "1"  # tudo local: nada de baixar nem de cache espalhado
    os.environ["TQDM_DISABLE"] = "1"; os.environ["TRANSFORMERS_VERBOSITY"] = "error"
    import warnings; warnings.filterwarnings("ignore")
    import numpy as np, torch
    from omnivoice import OmniVoice
    from omnivoice.models.omnivoice import OmniVoiceGenerationConfig as G
    m = OmniVoice.from_pretrained(str(modelo), device_map="cuda:0", dtype=torch.bfloat16)
    voz = m.create_voice_clone_prompt(str(REF_WAV), ref_text=REF_TXT)
    cfg = G(num_step=PASSOS, guidance_scale=3.0)
    m.generate(text="Oi.", language="pt", voice_clone_prompt=voz, generation_config=cfg)  # aquece
    print("pronto", flush=True, file=sys.stderr)
    # depois de pronto, os avisos das bibliotecas vão pra um log: se ninguém lesse o stderr, o canal enchia e a voz travava
    log = open(pathlib.Path(modelo) / "voz_placa.log", "a", encoding="utf-8", buffering=1); os.dup2(log.fileno(), 2); sys.stderr = log
    while True:
        try: pedido = json.loads(_le(struct.unpack("<I", _le(4))[0]).decode("utf-8"))
        except EOFError: return
        try:
            a = m.generate(text=pedido["texto"], language="pt", voice_clone_prompt=voz, generation_config=cfg)[0]
            _manda(np.asarray(a, np.float32).tobytes())
        except Exception as e:
            print("erro:", repr(e), flush=True, file=sys.stderr); _manda(b"")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
