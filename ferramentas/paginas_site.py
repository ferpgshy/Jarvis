"""Monta as páginas do site: cada uma é um pedaço em ferramentas/site/, e a barra, o rodapé e o cabeçalho do HTML saem daqui, iguais em todas.
Mudou um pedaço, o CHANGELOG.md, a versão ou o resolvidos.json? Rode: python ferramentas/paginas_site.py (o publicar.py já roda; tests/test_site_paginas.py confere).
/entrar e /privacidade são da conta e ficam prontas em site/."""
import ast, datetime, html, json, pathlib, re
RAIZ = pathlib.Path(__file__).resolve().parent.parent; SITE = RAIZ / "site"; PEDACOS = RAIZ / "ferramentas" / "site"
URL = "https://ei-jarvis.vercel.app"; BAIXAR = "https://github.com/ferpgshy/Jarvis/releases/latest/download/Jarvis-Launcher.exe"
# pedaço, endereço, nome na barra, item aceso no menu, cor, scripts além dos comuns, título, descrição
PAGINAS = [
    ("inicio", "", "Início", "", "", "mundo secoes", "Jarvis · assistente de voz para Windows", "Assistente de voz em português pro Windows. Fala e ele faz: abre programas, toca música, clipa o jogo, cuida da call do Discord e responde. Em português, rodando no seu computador."),
    ("recursos", "recursos", "Recursos", "Recursos", "", "secoes", "Recursos · Jarvis", "O que o Jarvis faz, separado pelo que você está usando: clipes, Spotify, Discord, WhatsApp, Valorant e o dia a dia no PC."),
    ("chat", "chat", "Chat", "Chat", "#7dd3fc", "", "Chat com IA no seu PC · Jarvis", "Conversas, projetos, arquivos, memória e agentes com uma IA que roda no seu computador, pesquisa e mostra a fonte de cada resposta."),
    ("code", "code", "Code", "Code", "#ffb454", "", "Code: um programador no seu PC · Jarvis", "Escolhe uma pasta e pede: ele lê o projeto, muda os arquivos, roda os testes e mostra a página do lado. A IA roda no seu computador e o código não sai dele."),
    ("clipes", "recursos/clipes", "Clipes", "Recursos", "", "secoes", "Clipes por voz · Jarvis", "Fala “clipa isso” e o Jarvis aperta a tecla do Medal, NVIDIA App, AMD Software, Xbox Game Bar ou Steam. Só diz que salvou se o vídeo existe."),
    ("spotify", "recursos/spotify", "Spotify", "Recursos", "#1ed760", "secoes", "Spotify por voz · Jarvis", "Pede a música e ela toca. A ilha pega a cor da capa, e dá pra curtir, pular e mexer só no volume do Spotify."),
    ("discord", "recursos/discord", "Discord", "Recursos", "#949cf7", "secoes", "Discord por voz · Jarvis", "Entra e sai de call, muta você e abaixa uma pessoa só, falando, sem abrir janela e no meio do jogo."),
    ("whatsapp", "recursos/whatsapp", "WhatsApp", "Recursos", "#25d366", "", "WhatsApp por voz · Jarvis", "Fala pra quem e o quê. O Jarvis escreve na conversa, lê em voz alta e só manda depois do seu “sim”."),
    ("valorant", "recursos/valorant", "Valorant", "Recursos", "#ff5c69", "", "Jarvis no Valorant", "O tempo da spike na ilha, com a voz dizendo se ainda dá pra desarmar. Só olha a imagem, não toca no jogo."),
    ("comandos", "comandos", "Comandos", "Comandos", "", "secoes", "Comandos do Jarvis", "Tudo que dá pra pedir pro Jarvis, com exemplos que respondem aqui mesmo no site. Procure por música, clipe, clima, janela, ar-condicionado."),
    ("como-funciona", "como-funciona", "Como funciona", "", "", "secoes", "Como o Jarvis funciona", "Do “Ei Jarvis” até a resposta: ouve o chamado, entende por regra, pensa só quando precisa e responde. Tudo no seu PC."),
    ("desempenho", "desempenho", "Desempenho", "Desempenho", "", "secoes", "Desempenho medido · Jarvis", "56 MB de memória esperando o “Ei Jarvis”, medido ao lado de WhatsApp, Steam, Discord, Spotify e Brave no mesmo PC."),
    ("baixar", "baixar", "Baixar", "", "", "secoes", "Baixar o Jarvis para Windows", "Um arquivo só, de graça, pro Windows 10 ou 11. Sem administrador e sem criar conta."),
    ("ajuda", "ajuda", "Ajuda", "Ajuda", "", "", "Ajuda do Jarvis", "Dúvidas de quem está instalando, passo a passo com print pra conectar Discord, Spotify e ar LG, e um canal direto pra contar um problema."),
    ("novidades", "novidades", "Novidades", "Novidades", "", "", "Novidades do Jarvis", "O que mudou em cada versão e o que foi resolvido porque alguém contou."),
    ("conta", "conta", "Minha conta", "", "", "", "Minha conta · Jarvis", "A conta opcional do Jarvis: o que ela guarda, o que nunca vai pra ela e como ligar o seu PC com um código."),
    ("404", "404", "Página 404", "", "", "", "Página não encontrada · Jarvis", "Esse endereço não existe no site do Jarvis."),
]
MENU = [("Recursos", "/recursos/"), ("Chat", "/chat/"), ("Code", "/code/"), ("Acesso remoto", "/app/"), ("Comandos", "/comandos/"), ("Desempenho", "/desempenho/"), ("Novidades", "/novidades/"), ("Ajuda", "/ajuda/")]
# a última prova do chat (ferramentas/medir_chat.py): só muda depois de rodar de novo e ler as respostas uma por uma
FORA_DA_BUSCA = ("404", "conta")
ACERTO = "A prova mais recente, em 22/12/2026, foi a primeira com a pesquisa aberta: 75 perguntas, com a IA leve na placa de vídeo, misturando coisa recente e pegadinha sem resposta. Foram 69 certas e 6 erradas. Uma das 6 era defeito do Jarvis, já corrigido. Ainda não são os 99% que a gente quer. Por isso a fonte fica sempre ali pra você abrir."
APPS = [("Chat", "chat", "#7dd3fc"), ("Code", "code", "#ffb454"), ("Clipes", "clipes", "#22d3ee"), ("Spotify", "spotify", "#1ed760"), ("Discord", "discord", "#949cf7"), ("WhatsApp", "whatsapp", "#25d366"), ("Valorant", "valorant", "#ff5c69")]
# endereços de quando o site era uma página só: o launcher, o README e links já mandados por aí usam
ANTIGOS = {"chat": "/chat/", "clipes": "/recursos/clipes/", "musica": "/recursos/spotify/", "discord": "/recursos/discord/", "whatsapp": "/recursos/whatsapp/", "valorant": "/recursos/valorant/", "leve": "/desempenho/#leve", "desempenho": "/desempenho/",
    "launcher": "/baixar/#launcher", "comandos": "/comandos/", "nucleo": "/como-funciona/#nucleo", "como": "/como-funciona/", "voces": "/novidades/#voces", "contar": "/ajuda/#contar", "ajuda": "/ajuda/", "tutoriais": "/ajuda/#tutoriais",
    "spotify": "/ajuda/#spotify", "discord-tutorial": "/ajuda/#discord-tutorial", "ar": "/ajuda/#ar", "telemetria": "/ajuda/#telemetria"}

def dia(t): return datetime.datetime.strptime(t, "%d/%m/%Y").date()
def resolvidos(l):
    li = []
    for d in l:
        n = (dia(d["resolvido"]) - dia(d["contado"])).days; quando = "no mesmo dia" if n == 0 else "no dia seguinte" if n == 1 else f"em {n} dias"
        li.append(f'<li><p class="era">{html.escape(d["era"], quote=False)}</p><p class="agora">{html.escape(d["agora"], quote=False)}</p><small>Resolvido {quando}, na {d["versao"]}</small></li>')
    return '<ol class="resolvidos">' + "".join(li) + "</ol>"
def ias(fonte):
    """As IAs que a pessoa pode escolher, com as notas da prova: sai do modelos_ia.py, a mesma lista do chat e do launcher."""
    l = next(ast.literal_eval(n.value) for n in ast.parse(fonte).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "MODELOS"); e = lambda x: html.escape(x, quote=False)
    quatro = {0: 0, 1: 4, 2: 8}[len(l) % 3]  # 7 IAs são 3 e 4 por linha, 8 são 4 e 4: nenhuma linha termina com espaço vazio
    return f'<dl class="dia-a-dia ias q{quatro}">' + "".join(f'<div><dt>{e(m["nome"])}</dt><dd>{e(m["feita"])}, baixa {str(m["gb"]).replace(".", ",")} GB.<br><b>Ganha:</b> {e(m["ganha"])}<br><b>Perde:</b> {e(m["perde"])}<br><small>{e(m["notas"])}</small></dd></div>' for m in l) + "</dl>"
def versoes(log, quantas=10):
    t = lambda x: re.sub(r"`([^`]+)`", r"<code>\1</code>", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(x, quote=False)))
    blocos = re.findall(r"^## ([\d.]+)[^\n]*\n(.*?)(?=^## |\Z)", log.replace("\r\n", "\n"), re.M | re.S)[:quantas]
    return "".join(f'<article class="versao" id="v{v.replace(".", "-")}"><h3>{v}</h3><ul>' + "".join(f"<li>{t(i.strip())}</li>" for i in re.findall(r"^- (.+)$", c, re.M)) + "</ul></article>" for v, c in blocos)

ICONES = '<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" href="/icone.png"><link rel="apple-touch-icon" href="/icone.png"><meta name="theme-color" content="#0b0b0d">'
SETA = '<svg viewBox="0 0 12 8" width="11" height="8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
def barra(nome, aceso, cor):
    links = "".join(f'<a href="{u}"{" aria-current=" + chr(34) + "page" + chr(34) if n == aceso else ""}>{n}</a>' for n, u in MENU); estilo = f' style="--ac:{cor}"' if cor else ""
    return (f'<nav class="barra{" casa" if nome == "Início" else ""}" id="barra" aria-label="Principal"{estilo}><a class="marca" href="/"><i class="orb"></i><b>Jarvis</b></a><button class="aqui" id="aqui" type="button" aria-expanded="false" aria-controls="barra-links"><span>{nome}</span>{SETA}</button>'
            f'<div class="links" id="barra-links"><i class="pilula"></i>{links}</div><a class="entrar" href="/entrar/">Entrar</a><a class="baixar" href="/baixar/">Baixar</a><i class="fio"></i></nav>')
def do_app(u): return f"/{u}/" if u in ("chat", "code") else f"/recursos/{u}/"
def rodape():
    col = lambda t, l: f'<div><h2>{t}</h2>' + "".join(f'<a href="{u}">{n}</a>' for n, u in l) + "</div>"
    return ('<footer class="rodape"><div class="wrap"><div class="rod-topo"><div class="rod-marca"><p class="frase">O SEU PC OBEDECE</p><a class="btn" href="/baixar/">Baixar para Windows</a></div><nav aria-label="Rodapé">'
            + col("Recursos", [(n, do_app(u)) for n, u, _ in APPS]) + col("Produto", [("Tudo que ele faz", "/recursos/"), ("Comandos", "/comandos/"), ("Como funciona", "/como-funciona/"), ("Desempenho", "/desempenho/"), ("Novidades", "/novidades/")])
            + col("Suporte", [("Acesso remoto", "/app/"), ("Ajuda", "/ajuda/"), ("Contar um problema", "/ajuda/#contar"), ("Minha conta", "/conta/")]) + col("Projeto", [("Código no GitHub", "https://github.com/ferpgshy/Jarvis"), ("Privacidade", "/privacidade/"), ("Feito por ferpgshy", "https://github.com/ferpgshy")])
            + '</nav></div><p class="legal">Projeto independente, sem ligação com Microsoft, Spotify, Discord, WhatsApp, Riot Games, LG, Marvel ou os outros programas citados aqui. As marcas são dos seus donos.</p></div></footer>')
def outros(este):
    return '<nav class="wrap outros-apps" aria-label="Outros recursos"><h2>Ele também faz</h2><div>' + "".join(f'<a href="{do_app(u)}" style="--ac:{c}">{n}</a>' for n, u, c in APPS if u != este) + '<a href="/comandos/">Todos os comandos</a></div></nav>'

def pagina(p, dados):
    arq, cam, nome, aceso, cor, extra, titulo, desc = p; url = f"{URL}/{cam}/" if cam else URL + "/"; e = html.escape
    corpo = (PEDACOS / f"{arq}.html").read_text("utf-8").replace("\r\n", "\n").strip()
    for k, v in {**dados, "outros": outros(arq)}.items(): corpo = corpo.replace("{{" + k + "}}", v)
    if sobra := re.search(r"\{\{\w+\}\}", corpo): raise SystemExit(f"{arq}.html: não sei preencher {sobra.group()}")
    antigos = "" if cam else '<script src="/antigos.js"></script>\n'
    indice = '<meta name="robots" content="noindex">' if arq in FORA_DA_BUSCA else f'<link rel="canonical" href="{url}">'
    propria = '<meta name="referrer" content="no-referrer">\n<link rel="stylesheet" href="/minha-conta.css"><script src="/conta.js"></script>\n' if arq == "conta" else ""
    scripts = ["contar", "ilha"] + (["mundo"] if "mundo" in extra else []) + ["hud", "falas", "site"] + (["secoes"] if "secoes" in extra else [])
    return f"""<!doctype html>
<!-- Montada por ferramentas/paginas_site.py a partir de ferramentas/site/{arq}.html: mude lá, não aqui. -->
<html lang="pt-BR">
<head>
<meta charset="utf-8">
{antigos}<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
{ICONES}
<meta name="description" content="{e(desc)}">
{indice}
<meta property="og:type" content="website"><meta property="og:site_name" content="Jarvis"><meta property="og:locale" content="pt_BR"><meta property="og:url" content="{url}">
<meta property="og:title" content="{e("Jarvis: o seu PC obedece" if not cam else titulo)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{URL}/banner.jpg"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="O seu PC obedece: letras em pé no mar, com uma galáxia no céu e a ilha do Jarvis ouvindo"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@300&display=swap">
{'<link rel="preload" as="image" href="/mar.webp" fetchpriority="high">' + chr(10) if not cam else ""}<link rel="stylesheet" href="/base.css"><link rel="stylesheet" href="/hud.css"><link rel="stylesheet" href="/paginas.css">
{propria}</head>
<body>
{barra(nome, aceso, cor)}
<div id="ilha-topo" aria-live="polite"></div>
<main>
{corpo}
</main>
{rodape()}
{"".join(f'<script src="/{s}.js"></script>' for s in scripts)}
</body>
</html>
"""
def tudo():
    le = lambda n: (RAIZ / n).read_text("utf-8"); versao = re.search(r'VERSAO\s*=\s*"([\d.]+)"', le("versao.py")).group(1)
    dados = {"acerto": ACERTO, "baixar": BAIXAR, "versao": versao, "resolvidos": resolvidos(json.loads(le("resolvidos.json"))), "versoes": versoes(le("CHANGELOG.md")), "novidade": versoes(le("CHANGELOG.md"), 3), "ias": ias(le("modelos_ia.py"))}
    r = {("404.html" if p[1] == "404" else f"{p[1]}/index.html".lstrip("/")): pagina(p, dados) for p in PAGINAS}
    # em arquivo e não dentro da página: o site só roda script que é arquivo dele (site/vercel.json)
    r["antigos.js"] = "/* Montado por ferramentas/paginas_site.py: leva os endereços de quando o site era uma página só. */\nwindow.mudou=()=>{const l=" + json.dumps(ANTIGOS, separators=(",", ":")) + ",h=location.hash.slice(1),u=l.hasOwnProperty(h)&&l[h];if(u)location.replace(u);return!!u};mudou();\n"
    r["sitemap.xml"] = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{URL}/{p[1] + '/' if p[1] else ''}</loc></url>\n" for p in PAGINAS if p[1] not in FORA_DA_BUSCA) + "</urlset>\n"
    return r
def main():
    for n, t in tudo().items():
        a = SITE / n; a.parent.mkdir(parents=True, exist_ok=True); b = t.encode("utf-8")
        if not a.exists() or a.read_bytes() != b: a.write_bytes(b); print("montei", n)
if __name__ == "__main__": main()
