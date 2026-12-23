"""Onde ficam código, dados do usuário e modelos.
Instalado pelo Jarvis-Launcher: código em %LOCALAPPDATA%\\Jarvis\\app e dados em %LOCALAPPDATA%\\Jarvis\\dados (JARVIS_DADOS).
Rodando da pasta do projeto (desenvolvimento): dados e modelos em ./dados (fora do git).
A config é a padrão (config.padrao.json, vai no GitHub) com as mudanças do usuário por cima (dados/config.json, nunca vai)."""
import json, os, pathlib
CODIGO = pathlib.Path(__file__).resolve().parent
DADOS = pathlib.Path(os.environ.get("JARVIS_DADOS") or (CODIGO / "dados"))
MODELOS = pathlib.Path(os.environ.get("JARVIS_MODELOS") or (DADOS / "modelos"))
DADOS.mkdir(parents=True, exist_ok=True)
CONFIG_USUARIO = DADOS / "config.json"
REPO = os.environ.get("JARVIS_REPO_BASE", "https://github.com/ferpgshy/Jarvis")  # testes apontam pra um GitHub de mentira

def casa_do_modelo(nome):
    """A pasta em que o Ollama anota o modelo: "nome" é dele, "dono/nome" é de terceiros, e "site/dono/nome" veio de outro site (hf.co)."""
    p = nome.split("/"); return nome if len(p) > 2 and "." in p[0] else "registry.ollama.ai/" + (nome if len(p) > 1 else "library/" + nome)

def ia_local_instalada(modelo):
    """O Ollama e o modelo já estão no PC (o botão IA do launcher instala os dois)?"""
    import shutil
    exe = shutil.which("ollama") or os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe")
    nome, _, tag = str(modelo).partition(":")
    manifesto = pathlib.Path.home() / ".ollama" / "models" / "manifests" / casa_do_modelo(nome) / (tag or "latest")
    return pathlib.Path(exe).exists() and manifesto.exists()

def config():
    base = _config()
    if base.get("cerebro") == "auto":  # padrão: com a IA local instalada, o cérebro já vem ligado (desligar no launcher grava "nenhum")
        base["cerebro"] = "local" if ia_local_instalada(base.get("modelo_local", "")) else "nenhum"
    return base

def _config():
    base = json.loads((CODIGO / "config.padrao.json").read_text(encoding="utf-8"))
    if CONFIG_USUARIO.exists():
        try: meu = json.loads(CONFIG_USUARIO.read_text(encoding="utf-8-sig"))  # aceita arquivo salvo com BOM (Bloco de Notas antigo, PowerShell)
        except (ValueError, OSError) as e: print(f"[config] {CONFIG_USUARIO} está com erro ({e}); usando a configuração padrão."); meu = {}
        VELHOS = {"minutos_para_descarregar_voz": 5, "minutos_ia_carregada": 10}  # padrões antigos (mais lentos): quem nunca mudou ganha o novo
        for k, v in VELHOS.items():
            if meu.get(k) == v: meu.pop(k)
        for k, v in meu.items():
            base[k] = {**base[k], **v} if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return base

def salvar_config(**mudancas):
    """Grava só o que o usuário mudou (o resto continua vindo da config padrão)."""
    try: atual = json.loads(CONFIG_USUARIO.read_text(encoding="utf-8-sig")) if CONFIG_USUARIO.exists() else {}
    except (ValueError, OSError): atual = {}
    atual.update(mudancas); CONFIG_USUARIO.write_text(json.dumps(atual, ensure_ascii=False, indent=2), encoding="utf-8")
