"""Discord pelo canal local: um Discord de mentira (um pipe de verdade, com o mesmo protocolo) responde aos comandos."""
import _winapi, json, os, pathlib, struct, sys, tempfile, threading, time, unittest, uuid
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import comandos, discord_local as d

CFG = {"discord_client_id": "123"}
PESSOA = lambda i, nome, vol=100: {"nick": nome, "volume": vol, "user": {"id": i, "username": nome.lower()}, "voice_state": {}}


class Falso(threading.Thread):
    """Servidores: "The shy" (casa, 🔴 LIVE, call vip) e "Outro" (casa). Guarda tudo que pediram."""
    def __init__(s, mudo=False):
        super().__init__(daemon=True); s.nome = rf"\\.\pipe\jarvis-teste-{uuid.uuid4().hex}-"; s.pedidos, s.na, s.calado = [], None, mudo
        s.h = _winapi.CreateNamedPipe(s.nome + "0", 3, 0, 255, 65536, 65536, 0, 0)
        s.canais = {"g1": [("1", "casa", 2), ("2", "🔴 LIVE", 2), ("3", "call vip", 2), ("9", "chat-geral", 0)], "g2": [("7", "casa", 2)]}
        s.gente = [PESSOA("eu", "Dono"), PESSOA("55", "Jeremias", 80), PESSOA("66", "vic🌙")]
    def _le(s, n):
        b = b""
        while len(b) < n: b += _winapi.ReadFile(s.h, n - len(b))[0]
        return b
    def _manda(s, op, o): b = json.dumps(o).encode(); _winapi.WriteFile(s.h, struct.pack("<II", op, len(b)) + b)
    def run(s):
        try:
            try: _winapi.ConnectNamedPipe(s.h)
            except OSError as e:
                if e.winerror != 535: raise
            while True:
                op, n = struct.unpack("<II", s._le(8)); m = json.loads(s._le(n))
                if op == 0: s._manda(1, {"cmd": "DISPATCH", "evt": "READY", "data": {}}); continue
                c, a = m["cmd"], m["args"]; s.pedidos.append((c, a))
                if s.calado and c != "AUTHENTICATE": continue
                r = None
                if c == "AUTHENTICATE": r = {"user": {"id": "eu", "username": "dono"}}
                elif c == "GET_GUILDS": r = {"guilds": [{"id": "g1", "name": "The shy"}, {"id": "g2", "name": "Outro"}]}
                elif c == "GET_CHANNELS": r = {"channels": [{"id": i, "name": x, "type": t} for i, x, t in s.canais[a["guild_id"]]]}
                elif c == "SELECT_VOICE_CHANNEL":
                    if a["channel_id"] and s.na and not a.get("force"): s._manda(1, {"cmd": c, "evt": "ERROR", "nonce": m["nonce"], "data": {"code": 5003, "message": "já está em call"}}); continue
                    s.na = a["channel_id"]
                if c in ("SELECT_VOICE_CHANNEL", "GET_SELECTED_VOICE_CHANNEL") and s.na:
                    r = {"id": s.na, "name": next(x for l in s.canais.values() for i, x, _ in l if i == s.na), "voice_states": s.gente}
                s._manda(1, {"cmd": "DISPATCH", "evt": "VOICE_STATE_UPDATE", "data": {}})  # um aviso no meio não pode confundir a resposta
                s._manda(1, {"cmd": c, "nonce": m["nonce"], "data": r})
        except OSError: pass


class Base(unittest.TestCase):
    mudo = False
    def setUp(s):
        s.f = Falso(s.mudo); s.f.start(); arq = pathlib.Path(tempfile.mkdtemp()) / "t.json"
        arq.write_text(json.dumps({"cid": "123", "access_token": "x", "exp": time.time() + 999}))
        for alvo, nome, v in ((d, "PIPE", s.f.nome), (d, "ARQ", arq), (d, "D", d.Discord()), (d.caminhos, "config", lambda: CFG)):
            p = mock.patch.object(alvo, nome, v); p.start(); s.addCleanup(p.stop)
        s.addCleanup(lambda: d.D.fecha())
    def ult(s, c): return [a for n, a in s.f.pedidos if n == c][-1]


class Call(Base):
    def test_entra_troca_e_sai(s):
        s.assertEqual(d.comando(CFG, "entrar", "casa", "the shy"), "Entrei na casa."); s.assertEqual(s.ult("SELECT_VOICE_CHANNEL")["channel_id"], "1")
        s.assertEqual(d.comando(CFG, "entrar", "live"), "Entrei na 🔴 LIVE."); s.assertTrue(s.ult("SELECT_VOICE_CHANNEL")["force"])
        s.assertEqual(d.comando(CFG, "sair"), "Saí da 🔴 LIVE."); s.assertIsNone(s.ult("SELECT_VOICE_CHANNEL")["channel_id"])
        s.assertEqual(d.comando(CFG, "sair"), "Você não está em nenhuma call.")
    def test_cartao_espera_voce_aparecer_e_guarda_o_servidor(s):
        todos = s.f.gente; s.f.gente = []  # o Discord responde "entrou" antes de pôr você na lista
        threading.Timer(0.25, lambda: setattr(s.f, "gente", todos)).start()
        d.comando(CFG, "entrar", "casa", "the shy"); s.assertEqual([p["nome"] for p in d.CARTAO["gente"]][-1], "Dono"); s.assertEqual(d.CARTAO["servidor"], "The shy")
        d.comando(CFG, "mudo", valor=True); s.assertEqual(d.CARTAO["servidor"], "The shy")
    def test_call_que_nao_existe(s):
        s.assertEqual(d.comando(CFG, "entrar", "churrasco"), "Não achei a call churrasco."); s.assertNotIn("SELECT_VOICE_CHANNEL", [c for c, _ in s.f.pedidos])
    def test_canal_de_texto_nao_conta(s): s.assertIn("Não achei", d.comando(CFG, "entrar", "chat geral"))
    def test_pessoas(s):
        s.f.na = "1"; s.assertEqual(d.comando(CFG, "quem"), "Na casa: Jeremias e vic🌙.")
        s.assertEqual(d.comando(CFG, "pessoa_volume", "geremias", delta=-30), "Jeremias em 50 por cento."); s.assertEqual(s.ult("SET_USER_VOICE_SETTINGS"), {"user_id": "55", "volume": 50})
        d.comando(CFG, "pessoa_mudo", "vic", valor=True); s.assertEqual(s.ult("SET_USER_VOICE_SETTINGS"), {"user_id": "66", "mute": True})
    def test_mudo(s): d.comando(CFG, "mudo", valor=True); s.assertEqual(s.ult("SET_VOICE_SETTINGS"), {"mute": True})
    def test_regra_da_pessoa_so_com_ela_na_call(s):
        s.assertNotEqual((comandos.interpretar("abaixa o Jeremias") or [("", {})])[0][0], "discord"); s.f.na = "1"
        s.assertEqual(comandos.interpretar("abaixa o Jeremias"), [("discord", {"cmd": "pessoa_volume", "nome": "jeremias", "delta": -30})])
        s.assertEqual(comandos.interpretar("abaixa o volume do Jeremias na call pra 40"), [("discord", {"cmd": "pessoa_volume", "nome": "jeremias", "valor": 40})])
        s.assertEqual(comandos.interpretar("abaixa o volume do spotify pra 40")[0][0], "volume")


class NaoTrava(Base):
    mudo = True
    def test_discord_que_nao_responde(s):
        t = time.time(); d.D.liga("123")
        with s.assertRaises(d.Erro): d.D._pede("GET_GUILDS", limite=0.4)
        s.assertLess(time.time() - t, 3)


class SemDiscord(unittest.TestCase):
    def test_fechado_ou_sem_conectar(s):
        s.assertIn("launcher", d.comando({}, "sair"))
        arq = pathlib.Path(tempfile.mkdtemp()) / "t.json"; arq.write_text(json.dumps({"cid": "123", "access_token": "x", "exp": time.time() + 999}))
        with mock.patch.object(d, "PIPE", r"\\.\pipe\nao-existe-"), mock.patch.object(d, "ARQ", arq), mock.patch.object(d, "D", d.Discord()): s.assertEqual(d.comando(CFG, "sair"), "O Discord não está aberto.")


class Frases(unittest.TestCase):
    def test_discord(s):
        E = lambda n="", sv="": ("discord", {"cmd": "entrar", "nome": n, "servidor": sv})
        for f, r in {"Entra na call casa.": E("casa"), "entra na call casa do The shy": E("casa", "the shy"), "entra na casa do The shy no discord": E("casa", "the shy"), "troca pra call vip": E("vip"),
                     "me coloca na call casa": E("casa"), "entra na call": E(), "entra na sala 1": E("sala 1"), "sai da call": ("discord", {"cmd": "sair"}), "quem tá na call?": ("discord", {"cmd": "quem"}),
                     "me muta": ("discord", {"cmd": "mudo", "valor": True}), "me desmuta": ("discord", {"cmd": "mudo", "valor": False}), "muta meu microfone no discord": ("discord", {"cmd": "mudo", "valor": True}),
                     "fica surdo": ("discord", {"cmd": "surdo", "valor": True})}.items(): s.assertEqual(comandos.interpretar(f), [r], f)
    def test_o_resto_continua_igual(s):
        for f, a in {"muta": "mudo", "desmuta": "mudo", "aumenta o volume do discord": "volume", "abre o discord": "abrir", "abaixa o volume": "volume", "cria uma reunião": "reuniao",
                     "toca numb do linkin park": "tocar", "entra no youtube": None, "muta o som": "mudo", "abaixa o spotify pra 30": "volume", "manda no discord pro Pedro que já vou": "mensagem"}.items():
            r = comandos.interpretar(f); s.assertNotEqual(r and r[0][0], "discord", f)
            if a: s.assertEqual(r[0][0], a, f)


class OuviuErrado(unittest.TestCase):
    """O reconhecimento quase nunca escreve "call": estas são transcrições de verdade, tiradas de 396 frases faladas."""
    CALLS = ["casa", "call vip", "LIVE", "geral"]
    SIM = {
        "entrar": "Entra na co casa. | Entra na qual casa? | Me coloca na qual casa? | Me coloca qual casa. | Vai pra qual casa. | Foi pra qual casa. | Troca para qual casa. | Toca pra qual casa. | Entra na cocasa. | Me coloca na cocasa. | Entra na cocaça. | Vai pra qual calça. | "
                  "Troca pra qual causa. | Vai pra qual caça. | Entra na com casa. | Me colocar com casa. | Entra na cola casa. | Vai para qual casa do servidor deixe. | Entra na qual casa que o servidor deixe.",
        "sair": "Sai da cor. | Sai da qual. | Saia com. | Saiba cor. | Me tira da cor. | Me tira da cola. | Me tira da com. | Mentira da cor. | Me tira da con. | Desliga qual. | Desliga como. | Desvida com. | Desvira com. | Desida qual. | Sai da col. | Pode sair da cor.",
        "quem": "Quem está na cor? | Quem está na cola? | Quem tá na col? | Quem tá na co? | Tem alguém na cor? | Tem alguém na qual? | Tem algum na cor? | Quem está na como? | Quantas pessoas tem na cor?",
        "mudo": "Me muta na cor. | Minuta na cor. | Nem muta na cor. | Me muda na cor. | Me muda. | Minuta. | Nem muta. | Me desmuda. | Me desmuta na cor. | Sai do mundo. | Multa meu microfone.",
        "surdo": "Muta cor. | Muta a cor. | Muta com. | Fica surto. | Sai do surto."}
    NAO = ("qual a previsão do tempo | qual casa é mais cara | muda a cor | muda a cor da ilha | muda a cor da luz | sai da conta | entra na conta do Google | entra no YouTube | vai pra próxima | vai pra casa | toca qual é a boa | toca uma música com calma | toca Cola na Corda | "
           "toca pra mim com volume em 20 | quem é o dono da casa | quem está na copa do mundo | sai do jogo | desliga o PC | desliga com calma o PC | desliga o ar | desenha com lápis | descreve como funciona | me mostra a cor | coloca com volume 30 | coloca qualquer música | "
           "toca qualquer coisa | bota qualquer coisa aí | entra em qualquer site | vai para Curitiba | me leva pra copacabana | coloca na cozinha | multa de trânsito | me muda de aba | tem alguém na porta | tem alguma coisa na tela | quem tá na frente")
    def setUp(s):
        for n, v in (("tem_call", lambda n: bool(d.parecido(n, s.CALLS))), ("na_call", lambda n: False)):
            p = mock.patch.object(d, n, v); p.start(); s.addCleanup(p.stop)
    def test_entende_o_que_ouviu_errado(s):
        for cmd, fs in s.SIM.items():
            for f in fs.split(" | "):
                with s.subTest(f):
                    r = comandos.interpretar(f); s.assertTrue(r and r[0][0] == "discord" and r[0][1]["cmd"] == cmd, r)
                    if cmd == "entrar": s.assertEqual(d.parecido(r[0][1]["nome"], s.CALLS), "casa", r)
    def test_parecidas_que_nao_sao(s):
        for f in s.NAO.split(" | "):
            with s.subTest(f): r = comandos.interpretar(f); s.assertFalse(r and r[0][0] == "discord", r)


class ServidorOuvidoErrado(Base):
    def test_um_servidor_so_com_essa_call(s):
        s.assertEqual(d.comando(CFG, "entrar", "call vip", "deixe"), "Entrei na call vip.")
        s.assertIn("Não achei o servidor", d.comando(CFG, "entrar", "casa", "xuxuzinho"))  # duas calls "casa": não chuta


if __name__ == "__main__": unittest.main()
