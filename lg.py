"""Ar-condicionado LG pela API oficial ThinQ Connect (a mesma do app ThinQ e do Home Assistant).
Precisa de um token pessoal (PAT) que a pessoa gera em https://connect-pat.lgthinq.com e cola no Jarvis-Launcher.
Os pedidos seguem o SDK oficial da LG (github.com/thinq-connect/pythinqconnect). Tudo passa pela nuvem da LG; não existe controle local."""
import base64, json, uuid
import requests
import caminhos

ARQ = caminhos.DADOS / "lg.json"
API_KEY = "v6GFvkweNo7DK7yD3ylIZ9w52aKBU0eJ7wLXkSR3"  # chave pública fixa do SDK oficial (thinqconnect/const.py), igual pra todo mundo
REGIAO = {"BR": "aic", "US": "aic", "CA": "aic", "MX": "aic", "AR": "aic", "CL": "aic", "CO": "aic", "PE": "aic", "PT": "eic", "ES": "eic", "KR": "kic"}
MODOS = {"COOL": "frio", "HEAT": "quente", "FAN": "ventilar", "AIR_DRY": "secar", "AUTO": "automático", "AIR_CLEAN": "purificar"}
VENTOS = {"LOW": "baixa", "MID": "média", "HIGH": "alta", "AUTO": "automática"}
ERROS = {"2304": "O ar está desligado, e desligado ele não aceita esse comando. Fala 'liga o ar' antes.", "1222": "O ar-condicionado não está conectado no wi-fi.", "1306": "A LG limitou os pedidos por agora. Tenta de novo daqui a pouco.",
         "1218": "O token da LG não vale mais. Gere outro no site da LG e cole no Jarvis-Launcher.", "1219": "O token da LG não vale mais. Gere outro no site da LG e cole no Jarvis-Launcher."}

class ErroLG(Exception): pass

def config():
    try: return json.loads(ARQ.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError): return {}

def configurado(): return bool(config().get("token"))

def _pede(metodo, caminho, corpo=None, controle=False):
    c = config()
    if not c.get("token"): raise ErroLG("O ar-condicionado LG ainda não foi configurado. É só abrir o Jarvis-Launcher, na parte do ar.")
    pais = (c.get("pais") or "BR").upper()
    cab = {"Authorization": "Bearer " + c["token"], "x-country": pais, "x-message-id": base64.urlsafe_b64encode(uuid.uuid4().bytes)[:-2].decode(),
           "x-client-id": c.get("client_id") or "jarvis-" + str(uuid.uuid4()), "x-api-key": API_KEY, "x-service-phase": "OP"}
    if controle: cab["x-conditional-control"] = "true"
    try: r = requests.request(metodo, f"https://api-{REGIAO.get(pais, 'aic')}.lgthinq.com/{caminho}", headers=cab, json=corpo, timeout=12)
    except requests.RequestException: raise ErroLG("Não consegui falar com a LG. Confere a internet.")
    try: j = r.json()
    except ValueError: j = {}
    if r.ok: return j.get("response")
    err = (j.get("error") or {}); cod = str(err.get("code", r.status_code))
    print(f"[lg] erro {cod}: {err.get('message', '')[:200]}")
    if r.status_code in (401, 403) and cod not in ERROS: raise ErroLG("A LG recusou o token. Confere se ele foi colado inteiro, ou gere outro no site da LG.")
    raise ErroLG(ERROS.get(cod, f"A LG respondeu com erro {cod}."))

def aparelhos():
    """[(id, nome)] dos ar-condicionados da conta."""
    lista = _pede("GET", "devices") or []
    return [(d.get("deviceId"), (d.get("deviceInfo") or {}).get("alias") or "Ar-condicionado") for d in lista
            if (d.get("deviceInfo") or {}).get("deviceType") == "DEVICE_AIR_CONDITIONER"]

def _aparelho():
    c = config()
    if c.get("aparelho"): return c["aparelho"]
    a = aparelhos()
    if not a: raise ErroLG("Não achei nenhum ar-condicionado na sua conta LG.")
    return a[0][0]

def estado(dev=None): return _pede("GET", f"devices/{dev or _aparelho()}/state") or {}

def _perfil(dev):
    return ((_pede("GET", f"devices/{dev}/profile") or {}).get("property")) or {}

def _manda(dev, corpo): return _pede("POST", f"devices/{dev}/control", corpo, controle=True)

def _chave_temperatura(dev, modo, atual=None):
    """Qual chave de temperatura esse modelo aceita. Primeiro a que o próprio ar informa no estado (ex.: targetTemperature);
    senão, a do perfil pro modo atual (muda de modelo pra modelo)."""
    if atual:
        for k in ({"COOL": "coolTargetTemperature", "HEAT": "heatTargetTemperature", "AUTO": "autoTargetTemperature"}.get(modo), "targetTemperature"):
            if k and k in atual: return k
    p = _perfil(dev); t = p.get("temperatureInUnits") or p.get("temperature") or {}
    if isinstance(t, list): t = t[0] if t else {}
    chaves = set(t) if isinstance(t, dict) else set()
    for preferida in ({"COOL": "coolTargetTemperature", "HEAT": "heatTargetTemperature", "AUTO": "autoTargetTemperature"}.get(modo), "targetTemperature"):
        if preferida and (preferida in chaves or preferida + "C" in chaves): return preferida
    return "targetTemperature"

def _temp_atual(e):
    t = e.get("temperatureInUnits") or e.get("temperature") or {}
    if isinstance(t, list): t = next((x for x in t if x.get("unit") == "C"), t[0] if t else {})
    return t

def controle(cmd, valor=None):
    """Executa e devolve a frase falada."""
    try:
        dev = _aparelho()
        if cmd == "ligar": _manda(dev, {"operation": {"airConOperationMode": "POWER_ON"}}); return "Ligando o ar."
        if cmd == "desligar": _manda(dev, {"operation": {"airConOperationMode": "POWER_OFF"}}); return "Desligando o ar."
        if cmd == "modo":
            _manda(dev, {"airConJobMode": {"currentJobMode": valor}}); return f"Ar no modo {MODOS.get(valor, valor.lower())}."
        if cmd == "vento":
            _manda(dev, {"airFlow": {"windStrength": valor}}); return f"Ventilação {VENTOS.get(valor, valor.lower())}."
        e = estado(dev); t = _temp_atual(e); modo = (e.get("airConJobMode") or {}).get("currentJobMode")
        ligado = (e.get("operation") or {}).get("airConOperationMode") == "POWER_ON"
        alvo = t.get("coolTargetTemperature") or t.get("targetTemperature") or t.get("heatTargetTemperature")
        if cmd == "status":
            if not ligado: return "O ar está desligado." + (f" O ambiente está em {t['currentTemperature']:.0f} graus." if t.get("currentTemperature") else "")
            return f"O ar está ligado no modo {MODOS.get(modo, 'atual')}, em {alvo:.0f} graus" + (f", e o ambiente está em {t['currentTemperature']:.0f}." if t.get("currentTemperature") else ".")
        if cmd in ("temp", "mais", "menos"):
            novo = int(valor) if cmd == "temp" else int(round((alvo or 23) + (1 if cmd == "mais" else -1)))
            minimo, maximo = int(t.get("minTargetTemperature") or 16), int(t.get("maxTargetTemperature") or 30)
            if not minimo <= novo <= maximo: return f"Essa temperatura não dá. O seu ar aceita de {minimo} a {maximo} graus."
            if not ligado: return f"O ar está desligado. Fala 'liga o ar' e depois a temperatura que eu mudo pra {novo}."
            _manda(dev, {"temperature": {_chave_temperatura(dev, modo, t): novo, "unit": "C"}})
            return f"Ar em {novo} graus."
        return "Não sei fazer isso com o ar."
    except ErroLG as e: return str(e)

def testar():
    """Pro launcher: lista os aparelhos ou diz o erro."""
    try:
        a = aparelhos()
        return "OK " + " | ".join(n for _, n in a) if a else "Não achei nenhum ar-condicionado nessa conta LG."
    except ErroLG as e: return str(e)

if __name__ == "__main__":
    print(testar())
