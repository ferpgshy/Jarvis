"""Provoca um defeito de cada tipo e deixa o Jarvis perceber sozinho, pra ver se tudo chega como issue.
python ferramentas/simula_defeitos.py [--mandar]   (sem --mandar, só mostra). JARVIS_TELEMETRIA_URL muda o destino. Instalação de teste: 7e57..."""
import json, os, pathlib, subprocess, sys, tempfile, threading, time
from unittest import mock
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R)); os.chdir(R); sys.argv, MANDAR = ["jarvis.py", "--texto"], "--mandar" in sys.argv; sys.stdout.reconfigure(encoding="utf-8")
import jarvis as J, ilha, telemetria as T, vigia
from comandos import interpretar as I, norm
D = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_defeitos_")); (D / "telemetria.json").write_text(json.dumps({"id": "7e57" + "0" * 28}), "utf-8")
T._E.update(ligada=True, frases=True, arq=D / "telemetria.json", versao=J.VERSAO, fila=[], vistos=set())
SIT = {"modo": "misto", "jogo": False, "vram": 0.0}
def novo(**k): return vigia.Vigia(T.sinal, norm, lambda: {**SIT, **k}, le=lambda: {})
G = 1e9

def travou_laco():
    v = novo(); solta = threading.Event()
    class VozPresa:  # o ouvido para de responder no meio da fala: o laço principal fica esperando pra sempre
        def ouvir(s, ler, *a): solta.wait(20); return ""
    def laco():
        v.pulsos.registra("o laço que ouve", 45); J.escutar.__globals__["voz"] = VozPresa()
        with mock.patch.object(J, "TEXTO", False): J.escutar()
    threading.Thread(target=laco, daemon=True).start(); time.sleep(0.4); t = time.time(); v.fazendo = "ouvindo um pedido"; v.pulsos.visto = t + 50; v.passa(t + 60); solta.set()
def travou_ilha():
    v = novo(); solta = threading.Event()
    class F(ilha.Ilha):
        def _mostra(s, x): s.visivel = x
        def _envia(s): solta.wait(20)  # o Windows não devolve a janela
    def bate():
        if "a ilha" not in v.pulsos.p: v.pulsos.registra("a ilha", 20)
        v.pulsos.bate("a ilha")
    with mock.patch.object(ilha, "PULSO", [bate]): i = F(); i.resposta("Oi", "check"); time.sleep(0.8); t = time.time(); v.pulsos.visto = t + 25; v.passa(t + 30); solta.set(); time.sleep(0.1)
def cartao_preso():
    class F(ilha.Ilha):
        def _mostra(s, x): s.visivel = x
        def _envia(s): pass
    with mock.patch.object(ilha, "PRESO", [lambda e: T.sinal("Cartão preso na ilha", e, area="travou", causa="o pedido morreu no meio e ninguém mandou o cartão sair")]):
        i = F(); i.cartao("som", fase="achando"); time.sleep(0.5); i.t0 = i.novidade = time.time() - 500; time.sleep(0.5)
def fechou_sozinho():
    a = D / "sessao.json"; subprocess.run([sys.executable, "-c", f"import sys,os,time; sys.path.insert(0,r'{R}'); import vigia; x=vigia.Sessao(r'{a}'); x.abre('{J.VERSAO}',0,time.time()-2820); x.vivo('atendendo um pedido'); os._exit(1)"])
    c = vigia.Sessao(a).abre(J.VERSAO, 0); T.sinal("Fechou sozinho", c["fazendo"], area="travou", causa="morreu sem se despedir (queda do processo ou alguém forçou)", numeros={"Ficou aberto": f"{c['min']:.0f} min", "Versão que caiu": c["versao"]})
def lento(fases, total, pc=24, meu=6, ia="cpu", acao="pergunta", **sit):
    def f():
        v = novo(**sit); v.comeca(); v.pc, v.meu, v.pedido.acao = pc, meu, acao
        for k, x in fases.items(): v.pedido.soma(k, x)
        v.pedido.ini -= total; v.respondeu(ia)
    return f
def consumo(seq, parado=900, **sit):
    def f(): v = novo(**sit); v.ultimo = -parado; v.recursos = vigia.Recursos(12); [v.gasto(300.0 * i, p) for i, p in enumerate(seq, 1)]
    return f
def errado(*frases):
    def f():
        v = novo(); t = [1000.0]
        with mock.patch.object(vigia.time, "time", lambda: t[0]):
            for x, d, *errado in frases: t[0] += d; v.entendeu(x, errado or I(x), 0.01)
    return f
def mic_parou(): v = novo(); v.microfone(False); v.vazio -= 20; v.microfone(False)
def nada(): v = novo(); [v.nao_ouviu() for _ in range(3)]
def a_toa(): v = novo(); [v.disparou_a_toa() for _ in range(40)]
def falhou(acao, resposta, **g):
    def f():
        with mock.patch.object(J, "falar"), mock.patch.object(J, "ilha", None, create=True), mock.patch.dict(J.acoes.FUNCOES, {acao: lambda **k: resposta}): J.executar(acao, g)
    return f
def quebrou():
    def explode(**k): return {"estado": "on"}["temperatura"]
    with mock.patch.object(J, "falar"), mock.patch.object(J, "ilha", None, create=True), mock.patch.dict(J.acoes.FUNCOES, {"ar": explode}): J.executar("ar", {"cmd": "status"})
def nao_entendi():
    with mock.patch.object(J, "falar"), mock.patch.object(J, "ilha", None, create=True), mock.patch.dict(J.CFG, {"cerebro": "desligado"}), mock.patch.object(J.cerebro, "pensar"): J.atender("coloca o monitor em 144 hertz")
DEFEITOS = [("o ouvido parou no meio da fala", travou_laco), ("a ilha congelou", travou_ilha), ("um cartão não saiu da tela", cartao_preso), ("o Jarvis morreu no meio de um pedido", fechou_sozinho),
    ("a IA demorou, no processador", lento({"ouvir": 0.6, "ia": 14.2, "voz": 0.4}, 15.4)), ("o PC inteiro estava no limite", lento({"ouvir": 2.1, "agir": 5.8, "voz": 1.9}, 11.2, pc=98, meu=5, acao="abrir", jogo=True)), ("o ouvido demorou", lento({"ouvir": 9.3, "agir": 0.2, "voz": 0.3}, 9.9, acao="volume")), ("a ação demorou", lento({"ouvir": 0.5, "agir": 11.7, "voz": 0.3}, 12.6, acao="tocar")), ("a voz demorou", lento({"ouvir": 0.5, "agir": 0.1, "voz": 8.8}, 9.5, acao="clima")),
    ("RAM presa com jogo aberto", consumo([{"Jarvis": (0.2 * G, 0), "ouvido e voz leve": (0.8 * G, 0), "IA local": (3.7 * G, 0)}] * 3, jogo=True)), ("processador alto sem ninguém pedir", consumo([{"Jarvis": (0.2 * G, 30 * i), "ouvido e voz leve": (0.8 * G, 1100 * i)} for i in range(1, 4)])), ("a IA não saiu da placa com o jogo", consumo([{"Jarvis": (0.2 * G, 0)}] * 2, jogo=True, vram=3.4)), ("memória vazando", consumo([{"Jarvis": (g * G, 0)} for g in (0.21, 0.48, 0.93)])),
    ("foi pro Spotify sem ser música", errado(("bota a ilha embaixo", 0, ("tocar", {"busca": "ilha embaixo"})))), ("pesquisa que não tirou a pergunta", errado(("pesquisa no google me diz quanto custa uma passagem", 0, ("pesquisar", {"texto": "me diz quanto custa uma passagem"})))), ("pesquisa cortada no meio", errado(("pesquisa se dá pra", 0, ("pesquisar", {"texto": "se dá pra"})))), ("tentou abrir uma pergunta", errado(("abre que horas fecha o mercado", 0, ("abrir", {"nome": "que horas fecha o mercado"})))), ("clima de um lugar que não existe", errado(("previsão do tempo pra hoje de noite lá na praia do sul", 0, ("clima", {"cidade": "noite lá na praia do sul"})))),
    ("precisou pedir duas vezes", errado(("abre o discord", 0), ("abra o discord", 12))), ("desfez logo depois", errado(("pesquisa receita de bolo", 0), ("cancela", 4))),
    ("o microfone sumiu", mic_parou), ("acordou e ninguém falou", nada), ("acordando à toa", a_toa), ("não reconheceu a voz", lambda: T.sinal("Não reconheceu a voz", "3 chamados seguidos recusados em 1 minuto", area="microfone", causa="calibragem fraca, outro microfone ou outra pessoa chamando", numeros={"Parecida com a do dono": "0.17 (precisa 0.28)"})),
    ("o Spotify recusou", falhou("tocar", "O Spotify recusou o pedido.", busca="x", tipo="track")), ("não conseguiu abrir", falhou("fechar", "Não consegui fechar isso.", nome="x")), ("erro no código", quebrou), ("não entendeu o pedido", nao_entendi)]

if __name__ == "__main__":
    n = 0
    for nome, f in DEFEITOS:
        antes = len(T._E["fila"])
        try: f()
        except Exception as e: print("  !!", nome, repr(e))
        novos = T._E["fila"][antes:]; n += len(novos); print(("ok  " if len(novos) == 1 else f"{len(novos)} sinais ") + nome + " -> " + "; ".join(e.get("nome") or e.get("texto") or e.get("onde") or "?" for e in novos))
    print(n, "sinais de", len(DEFEITOS), "defeitos")
    if MANDAR:
        fila, T._E["fila"] = T._E["fila"], []
        for i in range(0, len(fila), 3): T._E["fila"] = fila[i:i + 3]; print("mandados", i + T.enviar_agora(), "de", len(fila), flush=True)
    os._exit(0)
