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
VENTOS = {"LOW": "baixa", "MID": "média", "HIGH": "alta", "AUTO": "automática", "NATURE": "natural", "LOW_MID": "baixa pra média", "MID_HIGH": "média pra alta"}
ERROS = {"2201": "O seu ar não tem essa função.", "2207": "A LG não aceitou esse comando desse jeito.", "2302": "Com o ar ligado, a LG não deixa fazer isso.",
         "2305": "Nesse modo o ar não aceita esse comando.", "2304": "O ar está desligado, e desligado ele não aceita esse comando. Fala 'liga o ar' antes.", "1222": "O ar-condicionado não está conectado no wi-fi.", "1306": "A LG limitou os pedidos por agora. Tenta de novo daqui a pouco.",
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

_PERFIS = {}
def _perfil(dev):
    if dev not in _PERFIS: _PERFIS[dev] = ((_pede("GET", f"devices/{dev}/profile") or {}).get("property")) or {}  # não muda: 1 pedido por sessão
    return _PERFIS[dev]

def _aceita(dev, grupo, chave):
    """O que o perfil do aparelho deixa escrever: lista (enum), dict (faixa), True (sem detalhe) ou None (não tem)."""
    p = (_perfil(dev).get(grupo) or {})
    if isinstance(p, list): p = p[0] if p else {}
    v = p.get(chave)
    if not isinstance(v, dict) or "w" not in (v.get("mode") or []): return None
    w = (v.get("value") or {}).get("w"); return w if w is not None else True

def _lista(valores, nomes): return ", ".join(nomes.get(v, v.lower()) for v in valores[:-1]) + (" e " if len(valores) > 1 else "") + nomes.get(valores[-1], valores[-1].lower())

def _espera(): import time; time.sleep(1.2)  # o ar leva um instante pra aceitar o próximo comando

def _liga_se_desligado(dev):
    """Pediu modo, ventilação ou temperatura com o ar desligado: liga antes. Devolve True se ligou."""
    if (estado(dev).get("operation") or {}).get("airConOperationMode") == "POWER_ON": return False
    _manda(dev, {"operation": {"airConOperationMode": "POWER_ON"}}); _espera(); return True

def _hm(minutos): h, m = divmod(int(minutos) % 1440, 60); return f"{h}h" + (f"{m:02d}" if m else "")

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
            ok = _aceita(dev, "airConJobMode", "currentJobMode")
            if isinstance(ok, list) and valor not in ok: return f"O seu ar não tem o modo {MODOS.get(valor, valor.lower())}. Ele tem: {_lista(ok, MODOS)}."
            liguei = _liga_se_desligado(dev)
            _manda(dev, {"airConJobMode": {"currentJobMode": valor}}); return ("Liguei o ar no" if liguei else "Ar no") + f" modo {MODOS.get(valor, valor.lower())}."
        if cmd in ("vento", "vento_detalhe"):
            chave = "windStrength" if cmd == "vento" else "windStrengthDetail"; ok = _aceita(dev, "airFlow", chave)
            if ok is None or (isinstance(ok, list) and valor not in ok): return f"O seu ar não tem ventilação {VENTOS.get(valor, valor.lower())}."
            liguei = _liga_se_desligado(dev)
            _manda(dev, {"airFlow": {chave: valor}}); return ("Liguei o ar com ventilação " if liguei else "Ventilação ") + f"{VENTOS.get(valor, valor.lower())}."
        if cmd in ("vento_mais", "vento_menos"):
            ok = _aceita(dev, "airFlow", "windStrength"); ordem = [x for x in ("LOW", "MID", "HIGH") if not isinstance(ok, list) or x in ok]
            if ok is None or len(ordem) < 2: return "O seu ar não deixa mexer na ventilação."
            liguei = _liga_se_desligado(dev); tem = (estado(dev).get("airFlow") or {}).get("windStrength"); i = ordem.index(tem) if tem in ordem else len(ordem) // 2; j = i + (1 if cmd == "vento_mais" else -1)
            if not 0 <= j < len(ordem): return f"A ventilação já está {'no máximo' if j > 0 else 'no mínimo'}."
            _manda(dev, {"airFlow": {"windStrength": ordem[j]}}); return ("Liguei o ar com ventilação " if liguei else "Ventilação ") + f"{VENTOS.get(ordem[j], ordem[j].lower())}."
        if cmd == "vento_nivel":
            ok = _aceita(dev, "airFlow", "windStep")
            if not isinstance(ok, dict): return "O seu ar não tem níveis de ventilação."
            if not ok.get("min", 1) <= valor <= ok.get("max", 5): return f"A ventilação vai do nível {ok.get('min', 1)} ao {ok.get('max', 5)}."
            _manda(dev, {"airFlow": {"windStep": int(valor)}}); return f"Ventilação no nível {int(valor)}."
        if cmd == "swing":
            corpo = {k: bool(valor) for k in ("rotateUpDown", "rotateLeftRight") if _aceita(dev, "windDirection", k) is not None}
            if not corpo: return "O seu ar não tem aleta automática."
            _manda(dev, {"windDirection": corpo}); return "Aleta se movimentando." if valor else "Aleta parada."
        if cmd == "luz":
            if _aceita(dev, "display", "light") is None: return "O seu ar não deixa mexer na luz do painel."
            _manda(dev, {"display": {"light": valor}}); return "Luz do ar acesa." if valor == "ON" else "Luz do ar apagada."
        if cmd in ("ligar_as", "desligar_as", "ligar_em", "desligar_em"):
            import time as _t
            agora = _t.localtime(); daqui = cmd.endswith("_em")
            minutos = (agora.tm_hour * 60 + agora.tm_min + max(1, round(valor / 60))) % 1440 if daqui else int(valor) % 1440
            qual = "Stop" if cmd.startswith("desligar") else "Start"
            if _aceita(dev, "timer", f"absoluteHourTo{qual}") is None: return "O seu ar não tem timer por horário."
            ligado = ((estado(dev).get("operation") or {}).get("airConOperationMode") == "POWER_ON")
            if qual == "Start" and ligado: return "O ar já está ligado, e a LG só deixa programar pra ligar com ele desligado."
            if qual == "Stop" and not ligado: return "O ar já está desligado."
            h, m = divmod(minutos, 60)
            _manda(dev, {"timer": {f"absoluteHourTo{qual}": h, f"absoluteMinuteTo{qual}": m}})
            if daqui:
                hh, mm = divmod(max(1, round(valor / 60)), 60)
                quando = "daqui a " + (f"{hh} hora{'s' if hh > 1 else ''}" if hh else "") + (" e " if hh and mm else "") + (f"{mm} minuto{'s' if mm > 1 else ''}" if mm else "")
                return f"{'Desligo' if qual == 'Stop' else 'Ligo'} o ar {quando}, às {_hm(minutos)}."
            return f"{'Desligo' if qual == 'Stop' else 'Ligo'} o ar às {_hm(minutos)}."
        if cmd == "cancelar_timer":
            e = estado(dev); feito = False
            for grupo, chaves in (("timer", ("absoluteStartTimer", "absoluteStopTimer")), ("sleepTimer", ("relativeStopTimer",))):
                for k in chaves:
                    if (e.get(grupo) or {}).get(k) == "SET": _manda(dev, {grupo: {k: "UNSET"}}); feito = True
            return "Timer do ar cancelado." if feito else "O ar não tinha timer."
        e = estado(dev); t = _temp_atual(e); modo = (e.get("airConJobMode") or {}).get("currentJobMode")
        ligado = (e.get("operation") or {}).get("airConOperationMode") == "POWER_ON"
        alvo = t.get("coolTargetTemperature") or t.get("targetTemperature") or t.get("heatTargetTemperature")
        if cmd == "status":
            if not ligado: return "O ar está desligado." + (f" O ambiente está em {t['currentTemperature']:.0f} graus." if t.get("currentTemperature") else "")
            return f"O ar está ligado no modo {MODOS.get(modo, 'atual')}" + (f", em {alvo:.0f} graus" if modo != "FAN" and alvo else "") + (f", e o ambiente está em {t['currentTemperature']:.0f}." if t.get("currentTemperature") else ".")
        if cmd in ("temp", "mais", "menos"):
            novo = float(valor) if cmd == "temp" else float(round((alvo or 23) + (1 if cmd == "mais" else -1) * int(valor or 1)))
            novo = int(novo) if novo == int(novo) else round(novo * 2) / 2  # o ar aceita meio grau
            minimo, maximo = int(t.get("minTargetTemperature") or 16), int(t.get("maxTargetTemperature") or 30)
            if not minimo <= novo <= maximo: return f"Essa temperatura não dá. O seu ar aceita de {minimo} a {maximo} graus."
            antes = []
            if not ligado: _liga_se_desligado(dev); antes.append("Liguei o ar")
            if modo == "FAN":  # no ventilar não existe temperatura (a LG responde 2305): vai pro frio
                _manda(dev, {"airConJobMode": {"currentJobMode": "COOL"}}); modo = "COOL"; antes.append("coloquei no modo frio"); _espera()
            _manda(dev, {"temperature": {_chave_temperatura(dev, modo, t): novo, "unit": "C"}})
            graus = f"{novo} graus" if novo == int(novo) else f"{int(novo)} e meio graus"
            return (", ".join(antes) + f" e deixei em {graus}.") if antes else f"Ar em {graus}."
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
