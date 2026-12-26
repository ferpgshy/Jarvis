"""Onde o chat guarda tudo: conversas, projetos, arquivos lidos e memória. Um arquivo só (dados/chat/chat.db), só neste PC: nada disto vai
pra conta, pro site nem pra telemetria. A conversa temporária usa o mesmo código num banco que só existe na memória e some."""
import base64, json, os, pathlib, re, sqlite3, threading, time

CORES = ("#22d3ee", "#8b9cff", "#ff9f5a", "#5ee07f", "#ff7ab8", "#ffc24a", "#c792ff", "#4fd1b5")
PEDACO = 900  # letras de cada pedaço de arquivo (a IA lê só os pedaços que têm a ver com a pergunta quando o arquivo é grande)
TABELAS = """
create table if not exists projetos(id integer primary key, nome text not null, cor text not null, regra text not null default '', criado real not null);
create table if not exists conversas(id integer primary key, nome text not null, projeto integer, voz integer not null default 0, batizada integer not null default 0, criada real not null, mexida real not null);
create table if not exists mensagens(id integer primary key, conversa integer not null, papel text not null, texto text not null, extra text not null default '{}', quando real not null);
create table if not exists memorias(id integer primary key, texto text not null, projeto integer, origem text not null default '', quando real not null);
create table if not exists arquivos(id integer primary key, projeto integer, conversa integer, nome text not null, tipo text not null, detalhe text not null default '', texto text not null default '', imagem blob, quando real not null);
create table if not exists code_antes(id integer primary key, conversa integer not null, mensagem integer not null, caminho text not null, antes blob, depois text not null default '', quando real not null, unique(mensagem, caminho));
create table if not exists andando(conversa integer primary key, eu integer not null, dados text not null default '{}', estado text not null default '', agiu integer not null default 0, vezes integer not null default 0, vivo integer not null default 1, quando real not null);
create table if not exists tarefas(id integer primary key, chefe integer not null, lote integer not null, n integer not null, titulo text not null, pedido text not null, agente integer, depende text not null default '[]', tipo text not null default 'faz', estado text not null default 'espera', filho integer, resumo text not null default '', mudou text not null default '[]', vezes integer not null default 0, seg integer not null default 0, criado real not null, mexida real not null);
create table if not exists recusadas(texto text primary key, quando real not null);
create table if not exists respostas(id text primary key, valor text, memorias text not null default '[]', quando real not null);
create table if not exists agentes(id integer primary key, chave text unique, nome text not null, descricao text not null default '', instrucoes text not null default '', metodo text not null default 'agir', ferramentas text not null default '[]', cor text not null, criado real not null);
create index if not exists i_msg on mensagens(conversa, id);
create virtual table if not exists busca using fts5(texto, conversa unindexed, mensagem unindexed, tokenize="unicode61 remove_diacritics 2");
create virtual table if not exists pedacos using fts5(texto, arquivo unindexed, ordem unindexed, tokenize="unicode61 remove_diacritics 2");
"""
VAZIAS = set("que com para pra pro por uma uns umas dos das nos nas não nao mais como este esta esse essa isso isto aqui ali você voce ele ela eles elas meu minha seu sua são sao tem ter foi ser está esta "
             "quando onde qual quais quem porque sobre entre até ate muito muita também tambem então entao desse dessa deste desta arquivo texto documento explica explique resume resumo fala diz".split())


def termos(q, todos=False):
    """Pergunta livre -> busca do FTS5 segura (cada palavra entre aspas: nada do que a pessoa digita vira operador)."""
    ps = [p for p in re.findall(r"\w+", (q or "").lower()) if todos or (len(p) > 2 and p not in VAZIAS)]
    return [f'"{p}"*' for p in ps[:24]]


def parte_em_pedacos(texto):
    """Quebra em parágrafo; parágrafo enorme quebra em frase; frase enorme, no tamanho. Cada pedaço sabe de que página (ou slide, ou aba) saiu."""
    saida, atual, marca = [], "", ""
    for par in re.split(r"\n\s*\n|\n(?=\S)", texto):
        m = re.match(r"\[(?:Página|Slide|Aba) [^\]\n]{1,60}\]", par)
        if m: marca = m.group()
        for fr in ([par] if len(par) <= PEDACO else re.split(r"(?<=[.!?;])\s+", par)):
            for k in range(0, max(len(fr), 1), PEDACO):
                x = fr[k:k + PEDACO].strip()
                if not x: continue
                if atual and len(atual) + len(x) > PEDACO: saida.append(atual); atual = "" if m and x.startswith(marca) else marca
                atual += ("\n" if atual else "") + x
    if atual: saida.append(atual)
    return saida


def _mesma(a, b): return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))
def _criou(ex): return [a for x in ex.get("midia") or [] for a in ([x["id"], x["capa"]] if x.get("capa") and x.get("propria") else [x["id"]])]
def _levava(ex): return [*(ex.get("arquivos") or []), *_criou(ex)]
def _proj(p):
    for k in ("agentes", "skills"):
        try: v = json.loads(p.get(k) or "[]")
        except ValueError: v = []
        p[k] = v if isinstance(v, list) else []
    return p

class Banco:
    def __init__(self, arquivo=None):
        self.trava = threading.RLock(); self.mudou = 0; self.onde = pathlib.Path(arquivo) if arquivo else None
        if self.onde: self.onde.parent.mkdir(parents=True, exist_ok=True)
        try: self._abre()
        except sqlite3.DatabaseError as e:
            if not self.onde or isinstance(e, sqlite3.OperationalError): raise  # ocupado ou sem permissão: não é estrago, não mexe no arquivo
            self.c.close(); ruim = self.onde.with_name(f"chat-estragado-{int(time.time())}.db"); self.onde.replace(ruim)  # guarda o estragado, nunca apaga
            for s in ("-wal", "-shm"): pathlib.Path(str(self.onde) + s).unlink(missing_ok=True)
            print(f"[chat] o arquivo das conversas estava estragado: guardei em {ruim.name} e comecei outro"); self._abre()

    def _abre(self):
        self.c = sqlite3.connect(str(self.onde) if self.onde else ":memory:", check_same_thread=False, timeout=10); self.c.row_factory = sqlite3.Row
        self.c.execute("pragma secure_delete=on")  # apagou, some do arquivo de verdade (não fica o texto velho no espaço livre)
        if self.onde: self.c.execute("pragma journal_mode=wal")
        self.c.executescript(TABELAS)
        tem = {x[1] for x in self.c.execute("pragma table_info(conversas)")}  # banco de uma versão mais velha: ganha as colunas que faltam
        for col, tipo in (("agente", "integer"), ("skill", "text not null default ''"), ("fixada", "integer not null default 0"), ("arquivada", "integer not null default 0"), ("nao_lida", "integer not null default 0"), ("pasta", "text not null default ''"), ("code", "text not null default ''"), ("chefe", "integer not null default 0"), ("pai", "integer")):  # chefe: é o chat pai do projeto. pai: o chat pai de quem esta conversa recebeu a tarefa
            if col not in tem: self.c.execute(f"alter table conversas add column {col} {tipo}")
        tem = {x[1] for x in self.c.execute("pragma table_info(memorias)")}
        for col, tipo in (("tipo", "text not null default ''"), ("peso", "integer not null default 3"), ("vezes", "integer not null default 1"), ("usos", "integer not null default 0"), ("fixo", "integer not null default 0")):
            if col not in tem: self.c.execute(f"alter table memorias add column {col} {tipo}")
        tem = {x[1] for x in self.c.execute("pragma table_info(agentes)")}
        for col in ("avatar", "origem"):
            if col not in tem: self.c.execute(f"alter table agentes add column {col} text not null default ''")
        tem = {x[1] for x in self.c.execute("pragma table_info(projetos)")}  # pasta: projeto do Code. agentes e skills: os que valem dentro dele. agente: quem começa respondendo
        for col, tipo in (("pasta", "text not null default ''"), ("agentes", "text not null default '[]'"), ("agente", "integer"), ("skills", "text not null default '[]'")):
            if col not in tem: self.c.execute(f"alter table projetos add column {col} {tipo}")
        for x in self.c.execute("select distinct pasta from conversas where pasta<>'' and projeto is null").fetchall(): self.projeto_da_pasta(x[0])  # sessão de antes de a pasta virar projeto
        if "longe" not in {x[1] for x in self.c.execute("pragma table_info(tarefas)")}: self.c.execute("alter table tarefas add column longe text not null default ''")  # o navegador de onde a tarefa foi pedida
        for t in ("busca", "pedacos"):
            try: self.c.execute(f"insert into {t}({t}, rank) values('secure-delete', 1)")
            except sqlite3.Error: pass  # SQLite antigo
        velho = time.time() - 86400  # anexo que a pessoa soltou e nunca mandou: não fica guardado à toa
        self.c.execute("delete from pedacos where arquivo in (select id from arquivos where projeto is null and conversa is null and quando<?)", (velho,)); self.c.execute("delete from arquivos where projeto is null and conversa is null and quando<?", (velho,)); self.c.commit()

    def fecha(self):
        with self.trava: self.c.close()

    def _faz(self, sql, *a):
        with self.trava:
            r = self.c.execute(sql, a); self.c.commit(); self.mudou += 1; return r

    def _le(self, sql, *a):
        with self.trava: return [dict(x) for x in self.c.execute(sql, a).fetchall()]

    def _limpa(self):
        """Depois de apagar: esvazia também o diário de gravação (o que foi apagado ainda estava lá)."""
        if self.onde:
            with self.trava:
                try: self.c.execute("pragma wal_checkpoint(truncate)").fetchall()
                except sqlite3.Error: pass

    # ---------- projetos ----------
    def projetos(self): return [_proj(p) for p in self._le("select p.*, (select count(*) from conversas c where c.projeto=p.id and not c.arquivada) n from projetos p order by p.criado")]
    def projeto(self, id): r = self._le("select * from projetos where id=?", id); return _proj(r[0]) if r else None
    def novo_projeto(self, nome, cor="", pasta=""):
        cor = cor if cor in CORES else CORES[self._le("select count(*) n from projetos")[0]["n"] % len(CORES)]
        return self._faz("insert into projetos(nome,cor,criado,pasta) values(?,?,?,?)", (nome or "").strip()[:80] or "Projeto sem nome", cor, time.time(), pasta).lastrowid
    def acha_pasta(self, pasta): return next((p for p in self.projetos() if p["pasta"] and _mesma(p["pasta"], pasta)), None)
    def projeto_da_pasta(self, pasta, nome=""):
        """Cada pasta do Code é um projeto, e só um: acha o dela, ou cria. As sessões soltas dessa pasta entram junto."""
        with self.trava:
            p = self.acha_pasta(pasta); id = p["id"] if p else self.novo_projeto(nome or pathlib.PureWindowsPath(pasta).name or pasta, pasta=pasta)
            for c in self._le("select id, pasta from conversas where pasta<>'' and projeto is null"):
                if _mesma(c["pasta"], pasta): self._faz("update conversas set projeto=? where id=?", id, c["id"])
            return id
    def muda_projeto(self, id, nome=None, cor=None, regra=None, agentes=None, agente="igual", skills=None, pasta=None):
        with self.trava:
            p = self.projeto(id)
            if not p: return
            if agentes is not None:
                agentes = [a for a in dict.fromkeys(agentes) if self.agente(a)][:20]; self._faz("update projetos set agentes=? where id=?", json.dumps(agentes), id)
                if agente == "igual" and p["agente"] not in agentes: agente = agentes[0] if agentes and not p["agentes"] else None  # o primeiro vinculado já começa respondendo; tirou o que respondia: volta a ser o Jarvis
            if agente != "igual": self._faz("update projetos set agente=? where id=?", agente if agente in (agentes if agentes is not None else p["agentes"]) else None, id)
            if skills is not None: self._faz("update projetos set skills=? where id=?", json.dumps(list(dict.fromkeys(str(s)[:48] for s in skills))[:20]), id)
            if pasta: self._faz("update projetos set pasta=? where id=?", pasta, id); self._faz("update conversas set pasta=? where projeto=? and pasta<>''", pasta, id)
        if nome is not None and nome.strip(): self._faz("update projetos set nome=? where id=?", nome.strip()[:80], id)
        if cor in CORES: self._faz("update projetos set cor=? where id=?", cor, id)
        if regra is not None: self._faz("update projetos set regra=? where id=?", regra.strip()[:2000], id)
    def apaga_projeto(self, id, com_conversas=False):
        with self.trava:
            com_conversas = com_conversas or bool((self.projeto(id) or {}).get("pasta"))  # sessão do Code não existe sem o projeto dela
            for c in self._le("select id from conversas where projeto=?", id):
                if com_conversas: self.apaga_conversa(c["id"])
                else: self._faz("update conversas set projeto=null, chefe=0, pai=null where id=?", c["id"]); self._faz("delete from tarefas where chefe=?", c["id"])
            for a in self._le("select id from arquivos where projeto=?", id): self.apaga_arquivo(a["id"])
            self._faz("delete from memorias where projeto=?", id); self._faz("delete from projetos where id=?", id)
        self._limpa()

    # ---------- conversas ----------
    def conversas(self, projeto="todas", limite=400):
        if projeto == "todas": return self._le("select * from conversas order by fixada desc, mexida desc limit ?", limite)
        return self._le("select * from conversas where projeto is ? order by fixada desc, mexida desc limit ?", projeto, limite)
    def conversa(self, id): r = self._le("select * from conversas where id=?", id); return r[0] if r else None
    def nova_conversa(self, nome="Conversa nova", projeto=None, voz=False, pasta="", code=""):
        t = time.time(); return self._faz("insert into conversas(nome,projeto,voz,criada,mexida,pasta,code) values(?,?,?,?,?,?,?)", nome[:90], projeto, int(voz), t, t, pasta, code).lastrowid
    def muda_conversa(self, id, nome=None, projeto="igual", batizada=None, fixada=None, arquivada=None, nao_lida=None, code=None, skill=None):
        if skill is not None: self._faz("update conversas set skill=? where id=?", str(skill)[:48], id)
        if code is not None: self._faz("update conversas set code=? where id=?", code, id)
        if nome is not None and nome.strip(): self._faz("update conversas set nome=? where id=?", nome.strip()[:90], id)
        if projeto != "igual": self._faz("update conversas set pai=case when projeto is ? then pai else null end, projeto=? where id=?", *[projeto if projeto and self.projeto(projeto) else None] * 2, id)
        if batizada is not None: self._faz("update conversas set batizada=? where id=?", int(batizada), id)
        if fixada is not None: self._faz("update conversas set fixada=? where id=?", int(bool(fixada)), id)
        if arquivada is not None: self._faz("update conversas set arquivada=?, fixada=case when ? then 0 else fixada end where id=?", int(bool(arquivada)), int(bool(arquivada)), id)
        if nao_lida is not None: self._faz("update conversas set nao_lida=? where id=?", int(bool(nao_lida)), id)
    def ramifica(self, id, ate):
        """(conversa nova com o que veio antes da mensagem `ate`, os arquivos que essa mensagem levava). None se ela não existe."""
        with self.trava:
            m = self.mensagem(ate)
            if not m or m["conversa"] != id or m["papel"] != "eu": return None
            troca = {}; novo = self.duplica_conversa(id, ate, troca); n = len(self.mensagens(novo)); self.muda_conversa(novo, nome=self.conversa(id)["nome"][:74] + " (outro caminho)" if n else "Conversa nova", batizada=bool(n))
            return novo, [{k: a[k] for k in ("id", "nome", "tipo", "detalhe")} for a in (self.arquivo(troca[x]) for x in json.loads(m["extra"] or "{}").get("arquivos", []) if x in troca) if a]
    def duplica_conversa(self, id, ate=None, troca=None):
        """Uma cópia pra seguir por outro caminho, com as mensagens e os arquivos. Botão que ainda ia fazer (ou desfazer) alguma coisa não vai junto: ele só pode valer uma vez."""
        with self.trava:
            c = self.conversa(id)
            if not c: return None
            novo = self.nova_conversa(c["nome"][:80] + " (cópia)", c["projeto"], bool(c["voz"]), c["pasta"], c["code"]); self._faz("update conversas set agente=?, skill=?, batizada=1 where id=?", c["agente"], c["skill"], novo); troca = {} if troca is None else troca
            depois = {a for m in self.mensagens(id) if ate and m["id"] > ate for a in _levava(json.loads(m["extra"] or "{}"))}
            for a in self._le("select id, nome, tipo, detalhe, texto, imagem from arquivos where conversa=? and projeto is null", id):
                if a["id"] not in depois: troca[a["id"]] = self.novo_arquivo(a["nome"], a["tipo"], a["detalhe"], a["texto"], a["imagem"], conversa=novo)
            for m in self.mensagens(id):
                if ate and m["id"] >= ate: break
                ex = json.loads(m["extra"] or "{}")
                if ex.get("arquivos"): ex["arquivos"] = [troca.get(a, a) for a in ex["arquivos"]]
                if ex.get("midia"): ex["midia"] = [{**x, "id": troca.get(x["id"], x["id"]), **({"capa": troca.get(x["capa"], x["capa"])} if x.get("capa") else {})} for x in ex["midia"]]
                if ex.get("cartoes"): ex["cartoes"] = [{k: v for k, v in x.items() if k != "desfaz"} for x in ex["cartoes"] if x.get("tipo") == "feito" or (x.get("tipo") == "confirma" and x.get("estado") != "aberto")]
                self.nova_mensagem(novo, m["papel"], m["texto"], json.dumps(ex, ensure_ascii=False))
            return novo
    def apaga_conversa(self, id):
        with self.trava:
            for a in self._le("select id from arquivos where conversa=? and projeto is null", id): self.apaga_arquivo(a["id"])
            self._faz("delete from busca where conversa=?", id); self._faz("delete from mensagens where conversa=?", id); self._faz("delete from code_antes where conversa=?", id); self._faz("delete from andando where conversa=?", id); self._faz("delete from conversas where id=?", id)
            self._faz("delete from tarefas where chefe=?", id); self._faz("update conversas set pai=null where pai=?", id); self._faz("update tarefas set filho=null where filho=?", id)
        self._limpa()

    # ---------- Code: como cada arquivo era antes de ele mexer ----------
    def code_guarda(self, conversa, mensagem, caminho, antes): self._faz("insert or ignore into code_antes(conversa,mensagem,caminho,antes,quando) values(?,?,?,?,?)", conversa, mensagem, caminho, antes, time.time())
    def code_depois(self, mensagem, caminho, sha): self._faz("update code_antes set depois=? where mensagem=? and caminho=?", sha, mensagem, caminho)
    def code_antes(self, conversa, mensagem=None): return self._le("select * from code_antes where conversa=? and (? is null or mensagem=?) order by id", conversa, mensagem, mensagem)
    def code_tira(self, id): self._faz("delete from code_antes where id=?", id)

    # ---------- o que está sendo respondido agora: se cair a luz, é daqui que ele continua ----------
    def andando(self, conversa): r = self._le("select * from andando where conversa=?", conversa); return r[0] if r else None
    def andandos(self): return self._le("select * from andando where vivo=1 order by quando")
    def andando_comeca(self, conversa, eu, dados):
        self._faz("insert into andando(conversa,eu,dados,quando) values(?,?,?,?) on conflict(conversa) do update set eu=excluded.eu, dados=excluded.dados, vivo=1, estado=case when andando.eu=excluded.eu then andando.estado else '' end, agiu=case when andando.eu=excluded.eu then andando.agiu else 0 end, vezes=case when andando.eu=excluded.eu then andando.vezes else 0 end, quando=excluded.quando", conversa, eu, dados, time.time())
    def andando_guarda(self, conversa, estado): self._faz("update andando set estado=? where conversa=?", estado, conversa)
    def andando_agiu(self, conversa): self._faz("update andando set agiu=1 where conversa=?", conversa)
    def andando_volta(self, conversa, vezes): self._faz("update andando set vezes=?, vivo=1 where conversa=?", vezes, conversa)
    def andando_para(self, conversa): self._faz("update andando set vivo=0 where conversa=?", conversa)
    def andando_tira(self, conversa): self._faz("delete from andando where conversa=?", conversa)

    # ---------- o chat pai e as tarefas dele ----------
    def chefe(self, projeto): r = self._le("select * from conversas where projeto=? and chefe=1 order by id limit 1", projeto); return r[0] if r else None
    def novo_chefe(self, projeto, code=""):
        """Um por projeto: acha o que tem, ou cria."""
        with self.trava:
            c, p = self.chefe(projeto), self.projeto(projeto)
            if c or not p: return c["id"] if c else None
            id = self.nova_conversa("Chat pai", projeto, pasta=p["pasta"], code=code); self._faz("update conversas set chefe=1, batizada=1 where id=?", id); return id
    def filhos(self, chefe): return self._le("select * from conversas where pai=? order by id desc limit 60", chefe)
    def poe_filho(self, id, chefe): self._faz("update conversas set pai=? where id=? and chefe=0", chefe, id)
    def nova_tarefa(self, chefe, lote, n, titulo, pedido, agente=None, depende=(), tipo="faz", filho=None, longe=""):
        t = time.time(); return self._faz("insert into tarefas(chefe,lote,n,titulo,pedido,agente,depende,tipo,filho,longe,criado,mexida) values(?,?,?,?,?,?,?,?,?,?,?,?)", chefe, lote, n, titulo[:90], pedido[:20_000], agente, json.dumps(list(depende)), tipo, filho, longe, t, t).lastrowid
    def tarefas(self, chefe): return self._le("select * from tarefas where chefe=? order by lote, n", chefe)
    def tarefa(self, id): r = self._le("select * from tarefas where id=?", id); return r[0] if r else None
    def muda_tarefa(self, id, **k): self._faz(f"update tarefas set {', '.join(x + '=?' for x in k)}, mexida=? where id=?", *k.values(), time.time(), id)
    def tira_lote(self, chefe, lote): self._faz("delete from tarefas where chefe=? and lote=?", chefe, lote)

    # ---------- agentes ----------
    def _agente(self, a): return {**a, "ferramentas": json.loads(a["ferramentas"] or "[]")}
    def agentes(self): return [self._agente(a) for a in self._le("select * from agentes order by chave is null, id")]
    def agente(self, id): r = self._le("select * from agentes where id=?", id); return self._agente(r[0]) if r else None
    def poe_agentes(self, prontos):
        """Os de fábrica entram uma vez, e acompanham a versão nova enquanto a pessoa não mexer neles (mexeu: viram dela, sem a chave)."""
        for a in prontos: self._faz("insert into agentes(chave,nome,descricao,instrucoes,metodo,ferramentas,cor,criado) values(?,?,?,?,?,?,?,?) on conflict(chave) do update set nome=excluded.nome, descricao=excluded.descricao, instrucoes=excluded.instrucoes, metodo=excluded.metodo, ferramentas=excluded.ferramentas, cor=excluded.cor",
                                    a["chave"], a["nome"], a["descricao"], a["instrucoes"], a["metodo"], json.dumps(a["ferramentas"]), a["cor"], time.time())
    def grava_agente(self, id=None, nome="", descricao="", instrucoes="", metodo="agir", ferramentas=(), cor="", avatar="", origem=""):
        v = (nome.strip()[:60] or "Agente sem nome", descricao.strip()[:240], instrucoes.strip()[:12000], metodo, json.dumps(list(ferramentas)[:40]), cor if cor in CORES else CORES[0], avatar.strip()[:16])
        velho = self.agente(id) if id else None
        if velho and not velho["chave"]: self._faz("update agentes set nome=?, descricao=?, instrucoes=?, metodo=?, ferramentas=?, cor=?, avatar=? where id=?", *v, id); return id
        return self._faz("insert into agentes(nome,descricao,instrucoes,metodo,ferramentas,cor,avatar,origem,criado) values(?,?,?,?,?,?,?,?,?)", *v, origem[:300], time.time()).lastrowid
    def apaga_agente(self, id):
        with self.trava:
            if not self._faz("delete from agentes where id=? and chave is null", id).rowcount: return False
            self._faz("update conversas set agente=null where agente=?", id)
            for p in self.projetos():
                if id in p["agentes"]: self.muda_projeto(p["id"], agentes=[a for a in p["agentes"] if a != id])
            return True
        return False
    def agente_da_conversa(self, conversa, agente): self._faz("update conversas set agente=? where id=?", agente, conversa)

    # ---------- mensagens ----------
    def mensagens(self, conversa): return self._le("select * from mensagens where conversa=? order by id", conversa)
    def esperam_o_gerador(self, limite=5):
        """As conversas em que o último recado é o cartão de baixar o gerador, com um pedido esperando por ele. -> [{"id", "pacote"}]"""
        r = [(m["conversa"], k) for m in self._le("select conversa, extra from mensagens where papel<>'eu' and extra like '%\"estudio\"%' and id in (select max(id) from mensagens group by conversa) order by id desc limit ?", limite) for k in json.loads(m["extra"]).get("cartoes", []) if k.get("tipo") == "estudio" and k.get("faz")]
        return [{"id": c, "pacote": k.get("pacote")} for c, k in reversed(r)]
    def mensagem(self, id): r = self._le("select * from mensagens where id=?", id); return r[0] if r else None
    def nova_mensagem(self, conversa, papel, texto, extra="{}"):
        with self.trava:
            t = time.time(); m = self._faz("insert into mensagens(conversa,papel,texto,extra,quando) values(?,?,?,?,?)", conversa, papel, texto, extra, t).lastrowid
            if texto.strip(): self._faz("insert into busca(texto,conversa,mensagem) values(?,?,?)", texto, conversa, m)
            self._faz("update conversas set mexida=?, arquivada=0 where id=?", t, conversa); return m  # falou numa arquivada: ela volta pra lista
    def muda_mensagem(self, id, extra): self._faz("update mensagens set extra=? where id=?", extra, id)
    def apaga_mensagem(self, id):
        for a in _criou(json.loads((self.mensagem(id) or {}).get("extra") or "{}")): self.apaga_arquivo(a)  # a imagem que ele criou nela vai junto
        self._faz("delete from busca where mensagem=?", id); self._faz("delete from mensagens where id=?", id); self._faz("delete from tarefas where lote=?", id)  # o pedido saiu: as tarefas dele também

    def procura(self, q, limite=40):
        """Procura nos nomes e no que foi dito, sem ligar pra acento nem pra palavra pela metade. Uma linha por conversa."""
        ts = termos(q, todos=True)
        if not ts: return []
        achou = {}
        like = "%" + re.sub(r"([%_\\])", r"\\\1", q.strip()) + "%"
        for c in self._le(r"select id, nome, projeto from conversas where nome like ? escape '\' order by mexida desc limit ?", like, limite): achou[c["id"]] = {**c, "trecho": ""}
        for x in self._le("select b.conversa id, c.nome, c.projeto, snippet(busca, 0, '', '', '…', 14) trecho from busca b join conversas c on c.id=b.conversa where busca match ? order by rank limit 200", " ".join(ts)):
            if x["id"] not in achou and len(achou) < limite: achou[x["id"]] = x
            elif x["id"] in achou and not achou[x["id"]]["trecho"]: achou[x["id"]]["trecho"] = x["trecho"]
        return list(achou.values())
    def trechos_da_conversa(self, conversa, q, antes_de, limite=4):
        """O que já foi dito nesta conversa, longe demais pra ir inteiro, e que tem a ver com a pergunta."""
        ts = termos(q)
        if not ts: return []
        r = self._le("select m.id, m.papel, m.texto from busca b join mensagens m on m.id=b.mensagem where busca match ? and b.conversa=? and m.id<? order by rank limit ?", " OR ".join(ts), conversa, antes_de, limite)
        return sorted(r, key=lambda m: m["id"])

    # ---------- memória ----------
    def memorias(self, projeto="todas"):
        if projeto == "todas": return self._le("select m.*, p.nome projeto_nome from memorias m left join projetos p on p.id=m.projeto order by m.quando desc")
        return self._le("select m.*, p.nome projeto_nome from memorias m left join projetos p on p.id=m.projeto where m.projeto is null or m.projeto is ? order by m.quando desc", projeto)
    def nova_memoria(self, texto, projeto=None, origem="", tipo="", peso=3):
        texto = re.sub(r"\s+", " ", texto or "").strip()[:300]
        if not texto: return None
        return self._faz("insert into memorias(texto,projeto,origem,quando,tipo,peso) values(?,?,?,?,?,?)", texto, projeto if projeto and self.projeto(projeto) else None, origem[:160], time.time(), tipo, max(1, min(5, int(peso)))).lastrowid
    def muda_memoria(self, id, texto=None, projeto="igual", fixo=None):
        if fixo is not None: self._faz("update memorias set fixo=? where id=?", max(0, min(5, int(fixo))), id)
        if texto is not None and texto.strip(): self._faz("update memorias set texto=? where id=?", re.sub(r"\s+", " ", texto).strip()[:300], id)
        if projeto != "igual": self._faz("update memorias set projeto=? where id=?", projeto if projeto and self.projeto(projeto) else None, id)
    def apaga_memoria(self, id): self._faz("delete from memorias where id=?", id); self._limpa()
    def falou_de_novo(self, id): self._faz("update memorias set vezes=vezes+1, quando=? where id=?", time.time(), id)
    def usou_memorias(self, ids):
        for i in ids: self._faz("update memorias set usos=usos+1 where id=?", i)
    def recusa(self, texto): self._faz("insert or replace into recusadas values(?,?)", texto, time.time())
    def recusou(self): return [x["texto"] for x in self._le("select texto from recusadas order by quando desc limit 200")]

    def respostas(self):
        """O que a pessoa respondeu nas perguntas pra IA conhecer ela: {pergunta: {"valor" (None = pulou), "memorias", "quando"}}."""
        return {x["id"]: {"valor": json.loads(x["valor"]) if x["valor"] else None, "memorias": json.loads(x["memorias"]), "quando": x["quando"]} for x in self._le("select * from respostas")}
    def responde(self, id, valor, memorias): self._faz("insert or replace into respostas values(?,?,?,?)", id, json.dumps(valor, ensure_ascii=False) if valor else None, json.dumps(memorias), time.time())

    # ---------- arquivos ----------
    COLUNAS = "id, projeto, conversa, nome, tipo, detalhe, length(texto) letras, quando"
    def arquivos(self, projeto=None, conversa=None):  # o print que o Code tirou é da resposta dele, não é um arquivo que a pessoa mandou
        return self._le(f"select {self.COLUNAS} from arquivos where tipo not in ('PRINT','VID') and ((projeto is not null and projeto is ?) or (conversa is not null and conversa is ?)) order by quando", projeto, conversa)
    def prints(self, conversa, fica=36):
        """Só os últimos prints da conversa ficam guardados: os velhos só ocupariam espaço."""
        for a in self._le("select id from arquivos where conversa=? and tipo='PRINT' order by id desc limit -1 offset ?", conversa, fica): self._faz("delete from arquivos where id=?", a["id"])
    def arquivo(self, id): r = self._le(f"select {self.COLUNAS}, texto from arquivos where id=?", id); return r[0] if r else None
    def imagem(self, id): r = self._le("select imagem from arquivos where id=?", id); return r[0]["imagem"] if r else None
    def imagem64(self, id): b = self.imagem(id); return base64.b64encode(b).decode() if b else None
    def novo_arquivo(self, nome, tipo, detalhe="", texto="", imagem=None, projeto=None, conversa=None):
        with self.trava:
            novo = self.ultimo_arq = max(int(time.time() * 1000), (self._le("select max(id) m from arquivos")[0]["m"] or 0) + 1, getattr(self, "ultimo_arq", 0) + 1)  # número que nunca se repete: a janela guarda a imagem pelo número, e mostraria a que foi apagada
            a = self._faz("insert into arquivos(id,projeto,conversa,nome,tipo,detalhe,texto,imagem,quando) values(?,?,?,?,?,?,?,?,?)", novo, projeto, conversa, nome[:160], tipo, detalhe, texto, imagem, time.time()).lastrowid
            self.c.executemany("insert into pedacos(texto,arquivo,ordem) values(?,?,?)", [(p, a, i) for i, p in enumerate(parte_em_pedacos(texto))]); self.c.commit(); return a
    def muda_arquivo(self, id, projeto=None, conversa=None): self._faz("update arquivos set projeto=?, conversa=? where id=?", projeto, conversa, id)
    def apaga_arquivo(self, id): self._faz("delete from pedacos where arquivo=?", id); self._faz("delete from arquivos where id=?", id); self._limpa()
    def pedacos(self, arquivo, q, limite):
        """Os pedaços do arquivo que mais têm a ver com a pergunta, na ordem do arquivo. Nada bateu (ex.: "resume"): começo, meio e fim, espalhados."""
        ts = termos(q); r = []
        if ts: r = self._le("select ordem, texto from pedacos where pedacos match ? and arquivo=? order by rank limit ?", " OR ".join(ts), arquivo, limite)
        if not r:
            n = self._le("select count(*) n from pedacos where arquivo=?", arquivo)[0]["n"]
            quais = sorted({round(i * (n - 1) / max(limite - 1, 1)) for i in range(limite)}) if n else []
            r = [x for x in self._le("select ordem, texto from pedacos where arquivo=?", arquivo) if x["ordem"] in quais]
        return sorted(r, key=lambda x: x["ordem"])
    def quantos_pedacos(self, arquivo): return self._le("select count(*) n from pedacos where arquivo=?", arquivo)[0]["n"]
