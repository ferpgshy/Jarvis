"""Refaz TODOS os prints do launcher do site (e os dos tutoriais) com a versão atual. Nada aparece na tela e nenhum dado seu entra: a instalação é de mentira.
Uso: python ferramentas/prints_launcher.py (o publicar.py já chama)."""
import json, math, pathlib, re, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
RAIZ = pathlib.Path(__file__).resolve().parent.parent; SITE = RAIZ / "site"; COR = (255, 122, 24); K = 4

def marca(arq, nome, corte, marcas, u=0.85):
    """Print de tutorial: quadrado no lugar certo, número e seta. marcas: (número, alvo, de onde sai a seta)."""
    g = Image.open(arq).convert("RGB").crop(corte); W, H = g.size; g = g.resize((W * K, H * K), Image.LANCZOS); d = ImageDraw.Draw(g); X, Y = corte[:2]; F = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", round(23 * u * K))
    for n, (x0, y0, x1, y1), (bx, by) in marcas:
        x0, x1, bx = [(v - X) * K for v in (x0, x1, bx)]; y0, y1, by = [(v - Y) * K for v in (y0, y1, by)]; R = 19 * u * K
        d.rounded_rectangle((x0, y0, x1, y1), 12 * u * K, outline=COR, width=round(3.2 * u * K)); px = bx if x0 < bx < x1 else min(max(bx, x0 + 14 * u * K), x1 - 14 * u * K); py = min(max(by, y0), y1)
        dx, dy = px - bx, py - by; L = math.hypot(dx, dy) or 1; fx, fy = px - dx / L * 5 * u * K, py - dy / L * 5 * u * K; cx, cy = (bx + fx) / 2 - dy * .16, (by + fy) / 2 + dx * .16; s = 17 * u * K; a = math.atan2(fy - cy, fx - cx)
        pts = [((1 - t) ** 2 * bx + 2 * (1 - t) * t * cx + t * t * fx, (1 - t) ** 2 * by + 2 * (1 - t) * t * cy + t * t * fy) for t in (i / 40 for i in range(41))]
        d.line([p for p in pts if math.hypot(p[0] - fx, p[1] - fy) > s * .7], fill=COR, width=round(5 * u * K), joint="curve"); d.polygon([(fx, fy), (fx - s * math.cos(a - .5), fy - s * math.sin(a - .5)), (fx - s * math.cos(a + .5), fy - s * math.sin(a + .5))], fill=COR)
        d.ellipse((bx - R, by - R, bx + R, by + R), fill=COR, outline=(255, 255, 255), width=round(2.5 * u * K)); d.text((bx, by), str(n), font=F, fill=(255, 255, 255), anchor="mm")
    w = min(1600, W * 2); g.resize((w, round(H * w / W)), Image.LANCZOS).save(SITE / "tuto" / f"{nome}.webp", quality=86, method=6)

def main():
    v = re.search(r'VERSAO\s*=\s*"([\d.]+)"', (RAIZ / "versao.py").read_text("utf-8")).group(1); T = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_prints_")); raiz, out = T / "Jarvis", T / "png"; out.mkdir(); (raiz / "dados" / "icones_clipe").mkdir(parents=True)
    for a in ("medal", "nvidia", "amd", "xbox", "steam"): Image.open(SITE / "ilha" / f"clipe-{a}.webp").convert("RGBA").save(raiz / "dados" / "icones_clipe" / f"{a}.png")
    (raiz / "dados" / "config.json").write_text(json.dumps({"voz_na_placa": False, "processamento": "misto", "nome_usuario": "Ana", "cerebro": "local", "discord_client_id": "123456789012345678", "spotify_client_id": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "clipe_app": "medal", "cidade": "Curitiba", "cidade_ponto": "-25.43,-49.27"}), "utf-8")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RAIZ / "ferramentas" / "prints_launcher.ps1"), "-Raiz", str(raiz), "-Saida", str(out), "-Versao", v, "-Projeto", str(RAIZ)], check=True, capture_output=True)
    falta = [p for p in ("inicio", "conexoes", "discord", "clipes", "config", "spotify", "ar", "conta", "ia") if not (out / f"{p}.png").exists()]
    if falta: sys.exit("faltou print de: " + ", ".join(falta))
    for p, n in (("inicio", "launcher"), ("conexoes", "launcher-conexoes"), ("discord", "launcher-discord"), ("clipes", "launcher-clipes"), ("conta", "launcher-conta"), ("config", "launcher-config"), ("ia", "launcher-ia")): Image.open(out / f"{p}.png").convert("RGB").save(SITE / f"{n}.webp", quality=90, method=6)
    marca(out / "discord.png", "discord/6", (92, 40, 1160, 640), [(1, (117, 482, 961, 525), (560, 585)), (2, (961, 478, 1134, 530), (1048, 585))])
    marca(out / "spotify.png", "spotify/6", (92, 60, 1160, 560), [(1, (117, 253, 1134, 296), (620, 350)), (2, (117, 427, 550, 493), (700, 460))])
    marca(out / "ar.png", "lg/5", (92, 40, 1160, 560), [(1, (117, 281, 1134, 321), (620, 375)), (2, (117, 431, 550, 493), (700, 462))])
    shutil.rmtree(T, ignore_errors=True); print(f"prints do launcher refeitos na {v}")

if __name__ == "__main__": main()
