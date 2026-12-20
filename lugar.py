"""Em que cidade o PC está, pro clima. Acha sozinho pela internet (aproximado, sem GPS) e acompanha se você mudar de lugar."""
import re, threading, time

DE_NOVO, SEM_REDE = 3 * 3600, 120  # confere a cada 3 h; sem internet, tenta de novo em 2 min
FONTES = ("https://get.geojs.io/v1/ip/geo.json", "https://ipwho.is/?fields=success,city,latitude,longitude&lang=pt-BR")

def _limpa(nome):
    return re.sub(r"^(?:Região|Regiao|Grande Região) Metropolitana d[eoa]s? ", "", str(nome or "").strip())

def onde(pega=None):
    """{"cidade": nome, "cidade_ponto": "lat,lon"} ou {} se nenhuma fonte respondeu direito."""
    if pega is None:
        import requests
        def pega(u): r = requests.get(u, timeout=8); r.raise_for_status(); return r.json()
    for u in FONTES:
        try:
            d = pega(u); nome = _limpa(d.get("city")); la, lo = float(d["latitude"]), float(d["longitude"])
            if nome and -90 <= la <= 90 and -180 <= lo <= 180 and (la or lo): return {"cidade": nome, "cidade_ponto": f"{la:.2f},{lo:.2f}"}
        except Exception as e: print(f"[lugar] {u.split('/')[2]} não respondeu: {type(e).__name__}")
    return {}

def atualiza(cfg, salva, pega=None):
    """Acha a cidade e guarda se mudou. Sem resposta, fica a última que ele sabia. Devolve se achou."""
    novo = onde(pega)
    if novo and any(cfg.get(k) != v for k, v in novo.items()):
        print("[lugar] cidade do clima atualizada"); cfg.update(novo); salva(**novo)
    return bool(novo)

def comeca(cfg, salva):
    def laco():
        prox = 0.0
        while True:
            if time.time() >= prox:  # relógio de parede: notebook que dormiu confere assim que acorda
                try: prox = time.time() + (DE_NOVO if atualiza(cfg, salva) else SEM_REDE)
                except Exception as e: print("[lugar] erro:", repr(e)); prox = time.time() + SEM_REDE
            time.sleep(30)
    threading.Thread(target=laco, daemon=True, name="lugar").start()
