// Jarvis-Launcher: configurações que acompanham a conta. Só vai o grupo que a pessoa ligou, e nada muda neste PC sem ela clicar em Trazer.
// Quatro grupos: apelidos e atalhos de voz, jogos (só o nome, nunca a pasta), aparência e anotações. Voz, conversas e chaves nunca entram aqui.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Mapa = System.Collections.Generic.Dictionary<string, object>;

static class Guardado
{
    public class Grupo { public string Id, Nome, Ganha, Perde; public string[] Chaves; public Func<Mapa> Daqui; public Func<Mapa, bool> Vazio; public Action<Mapa> Traz; public Func<Mapa, Mapa, bool> Briga = (a, b) => Canon(a) != Canon(b); public Func<Mapa, Mapa, Mapa> Junta = (daqui, conta) => daqui; }
    public class Situacao { public bool Ligado, Tem, Difere, Vazio, Apagado, Grande, Ocupado; public string Pc = "", Quando = ""; }

    public static readonly Grupo[] Todos = {
        new Grupo { Id = "falas", Nome = "Apelidos e atalhos de voz", Ganha = "Num PC novo voltam os nomes que você deu pros programas, as correções, os sites e as teclas", Perde = "Uma cópia deles fica guardada na internet, na sua conta",
            Chaves = new[] { "apelidos_apps", "correcoes_de_fala", "sites", "atalhos_voz", "atalhos_em_jogo" }, Daqui = Falas, Traz = TrazFalas,
            Vazio = m => ((Mapa)m["apelidos"]).Count + ((Mapa)m["correcoes"]).Count + ((Mapa)m["sites"]).Count + Itens(m["atalhos"]).Count == 0 && (bool)m["em_jogo"] },
        new Grupo { Id = "jogos", Nome = "Jogos", Ganha = "Os jogos que deixam a placa de vídeo só pra eles já vêm marcados no outro PC", Perde = "O nome dos seus jogos fica na conta. As pastas não vão",
            Chaves = new[] { "jogos" }, Daqui = ListaJogos, Traz = TrazJogos, Vazio = m => Itens(m["lista"]).Count == 0, Briga = (a, b) => { var x = PorNome(b); return Itens(a["lista"]).Any(j => x.ContainsKey(Nome(j)) && !Equals(x[Nome(j)]["ativo"], j["ativo"])); },
            Junta = (a, b) => { var x = PorNome(a); return new Mapa { { "lista", Itens(a["lista"]).Concat(Itens(b["lista"]).Where(j => !x.ContainsKey(Nome(j)))).OrderBy(Nome, StringComparer.Ordinal).Take(500).ToList() } }; } },  // jogo que só o outro PC tem continua na conta
        new Grupo { Id = "aparencia", Nome = "Aparência", Ganha = "O tema, o tamanho e o que aparece na ilha ficam iguais nos seus PCs", Perde = "Nada. São só essas 5 escolhas de visual, guardadas na conta",
            Chaves = new[] { "tema_ilha", "tamanho_ilha", "ilha", "ilha_musica", "ilha_em_jogo" }, Daqui = Aparencia, Traz = TrazAparencia, Vazio = m => false },
        new Grupo { Id = "notas", Nome = "Anotações", Ganha = "O que você pediu pra ele anotar não se perde se trocar de PC", Perde = "O texto delas fica guardado na internet. Com isso ligado, não anote senha",
            Chaves = new string[0], Daqui = Notas, Traz = TrazNotas, Vazio = m => Itens(m["notas"]).Count == 0 } };

    /// Em uma frase, o que este PC tem pra guardar.
    public static string Resumo(Grupo g)
    {
        Mapa m; try { m = g.Daqui(); } catch (Exception e) { N.Log("conta: resumo: " + e.GetType().Name); return ""; }
        Func<int, string, string, string> n = (k, um, varios) => k == 0 ? null : k + " " + (k == 1 ? um : varios); Func<string, bool> liga = k => Bo(m, k, false);
        if (g.Id == "jogos") { if (m == null) return "Os jogos deste PC ainda não foram procurados. Abra a aba Jogos."; var l = Itens(m["lista"]).Select(j => Tx(j, "nome")).ToList(); return l.Count == 0 ? "Nenhum jogo marcado neste PC." : n(l.Count, "jogo", "jogos") + ": " + string.Join(", ", l.Take(8)) + (l.Count > 8 ? " e mais " + (l.Count - 8) : "") + "."; }
        if (g.Id == "aparencia") return "Tema " + (Tx(m, "tema") == "auto" ? "automático" : Tx(m, "tema")) + ", ilha " + (liga("ilha") ? Tx(m, "tamanho") : "desligada") + (liga("ilha") ? ", " + (liga("musica") ? "com" : "sem") + " a música e " + (liga("em_jogo") ? "visível" : "escondida") + " durante o jogo." : ".");
        if (g.Id == "notas") { int k = Itens(m["notas"]).Count; return k == 0 ? "Nenhuma anotação neste PC." : n(k, "anotação", "anotações") + " neste PC."; }
        var partes = new[] { n(Ma(m["apelidos"]).Count, "nome de programa", "nomes de programas"), n(Ma(m["correcoes"]).Count, "correção de fala", "correções de fala"), n(Ma(m["sites"]).Count, "site", "sites"), n(Itens(m["atalhos"]).Count, "atalho de voz", "atalhos de voz") }.Where(p => p != null).ToList();
        return partes.Count == 0 ? "Nada criado por você neste PC ainda." : string.Join(", ", partes) + ".";
    }

    // ---------- ler o que é deste PC ----------
    static readonly JavaScriptSerializer Js = new JavaScriptSerializer { MaxJsonLength = 8000000 };
    static string Tx(Mapa m, string k) { object v; return m != null && m.TryGetValue(k, out v) && v is string ? (string)v : ""; }
    static bool Bo(Mapa m, string k, bool padrao) { object v; return m != null && m.TryGetValue(k, out v) && v is bool ? (bool)v : padrao; }
    static Mapa Ma(object o) { return o as Mapa ?? new Mapa(); }
    static List<Mapa> Itens(object o) { var l = o as System.Collections.IEnumerable; return l == null || o is string || o is Mapa ? new List<Mapa>() : l.Cast<object>().OfType<Mapa>().ToList(); }
    static string Nome(Mapa j) { return Tx(j, "nome").Trim().ToLowerInvariant(); }
    static Dictionary<string, Mapa> PorNome(Mapa m) { return Itens(m["lista"]).GroupBy(Nome).ToDictionary(g => g.Key, g => g.First()); }
    static string Limpo(string t, int max) { t = new string((t ?? "").Where(c => !char.IsControl(c) && char.GetUnicodeCategory(c) != System.Globalization.UnicodeCategory.Format).ToArray()).Trim(); return t.Length > max ? t.Substring(0, max).Trim() : t; }
    static bool EhSite(string t) { Uri u; return Uri.TryCreate(t, UriKind.Absolute, out u) && (u.Scheme == "http" || u.Scheme == "https"); }
    static bool Liga(string chave, bool padrao) { var v = N.ConfigEfetiva(chave); return v is bool ? (bool)v : padrao; }

    /// Só o que a pessoa mudou ou criou: o que já vem com o Jarvis não precisa ir.
    static Mapa Meus(string chave, int max, bool site)
    {
        var p = Ma(N.ConfigPadrao(chave)); var c = N.LerConfig(); var r = new Mapa();
        foreach (var x in Ma(c.ContainsKey(chave) ? c[chave] : null)) { var v = Limpo(x.Value as string, max); var k = Limpo(x.Key, 80); if (k.Length > 0 && v.Length > 0 && !(p.ContainsKey(x.Key) && Equals(p[x.Key], x.Value)) && (!site || EhSite(v)) && r.Count < 300) r[k] = v; }
        return r;
    }
    static Mapa Falas()
    {
        var at = Itens(N.ConfigEfetiva("atalhos_voz")).Select(a => new Mapa { { "frase", Limpo(Tx(a, "frase"), 300) }, { "teclas", Limpo(Tx(a, "teclas"), 60) } }).Where(a => Tx(a, "frase").Length > 0 && Tx(a, "teclas").Length > 0).Take(50).ToList();
        return new Mapa { { "apelidos", Meus("apelidos_apps", 120, false) }, { "correcoes", Meus("correcoes_de_fala", 120, false) }, { "sites", Meus("sites", 500, true) }, { "atalhos", at }, { "em_jogo", Liga("atalhos_em_jogo", true) } };
    }
    static Mapa ListaJogos()
    {
        if (!Jogos.JaProcurou()) return null;  // ainda não olhou os jogos deste PC
        return new Mapa { { "lista", Jogos.Salvos().Select(j => new Mapa { { "nome", Limpo(j.Nome, 120) }, { "ativo", j.Ativo } }).Where(j => Nome(j).Length > 0).GroupBy(Nome).Select(g => g.First()).OrderBy(Nome, StringComparer.Ordinal).Take(500).ToList() } };
    }
    static readonly string[] Temas = { "escuro", "claro", "auto" }, Tamanhos = { "pequena", "normal", "grande", "enorme" };
    static string Um(string v, string[] de, string padrao) { return de.Contains(v) ? v : padrao; }
    static Mapa Aparencia() { return new Mapa { { "tema", Um(Convert.ToString(N.ConfigEfetiva("tema_ilha")), Temas, "escuro") }, { "tamanho", Um(Convert.ToString(N.ConfigEfetiva("tamanho_ilha")), Tamanhos, "normal") }, { "ilha", Liga("ilha", true) }, { "musica", Liga("ilha_musica", false) }, { "em_jogo", Liga("ilha_em_jogo", true) } }; }
    static string ArqNotas { get { return Path.Combine(N.Dados, "notas.json"); } }
    static Mapa LeNotas() { return File.Exists(ArqNotas) ? Js.Deserialize<Mapa>(File.ReadAllText(ArqNotas, Encoding.UTF8)) ?? new Mapa() : new Mapa(); }
    static List<Mapa> Limpas(List<Mapa> l) { return l.Select(n => new Mapa { { "texto", Limpo(Tx(n, "texto"), 1000) }, { "quando", Limpo(Tx(n, "quando"), 32) } }).Where(n => Tx(n, "texto").Length > 0 && Tx(n, "quando").Length > 0).ToList(); }
    static Mapa Notas() { var d = LeNotas(); var l = Limpas(Itens(d.ContainsKey("notas") ? d["notas"] : null)); return new Mapa { { "notas", l.Skip(Math.Max(0, l.Count - 500)).ToList() } }; }  // as 500 mais novas

    // ---------- trazer pra este PC: soma com o que já tem aqui; onde os dois têm, vale o da conta ----------
    static void TrazFalas(Mapa m)
    {
        var c = N.LerConfig(); var novo = new Mapa();
        foreach (var x in new[] { new[] { "apelidos", "apelidos_apps" }, new[] { "correcoes", "correcoes_de_fala" }, new[] { "sites", "sites" } })
        {
            var meu = new Mapa(Ma(c.ContainsKey(x[1]) ? c[x[1]] : null)); foreach (var v in Ma(m.ContainsKey(x[0]) ? m[x[0]] : null)) { var t = Limpo(v.Value as string, 500); if (t.Length > 0 && (x[0] != "sites" || EhSite(t))) meu[Limpo(v.Key, 80)] = t; }
            if (meu.Count > 0) novo[x[1]] = meu;
        }
        var de = Itens(m.ContainsKey("atalhos") ? m["atalhos"] : null).Where(a => Tx(a, "frase").Length > 0 && Tx(a, "teclas").Length > 0).Select(a => new Mapa { { "frase", Limpo(Tx(a, "frase"), 300) }, { "teclas", Limpo(Tx(a, "teclas"), 60) } }).ToList();
        var tem = new HashSet<string>(de.Select(a => Tx(a, "frase").ToLowerInvariant())); novo["atalhos_voz"] = de.Concat(Itens(N.ConfigEfetiva("atalhos_voz")).Where(a => !tem.Contains(Tx(a, "frase").Trim().ToLowerInvariant()))).ToList();
        novo["atalhos_em_jogo"] = Bo(m, "em_jogo", Liga("atalhos_em_jogo", true)); N.SalvarConfigs(novo);
    }
    static void TrazJogos(Mapa m) { if (!Jogos.JaProcurou()) return; var x = PorNome(m); var l = Jogos.Salvos(); foreach (var j in l) { Mapa q; if (x.TryGetValue(Limpo(j.Nome, 120).ToLowerInvariant(), out q)) j.Ativo = Bo(q, "ativo", j.Ativo); } Jogos.Salvar(l); }
    static void TrazAparencia(Mapa m) { var a = Aparencia(); N.SalvarConfigs(new Mapa { { "tema_ilha", Um(Tx(m, "tema"), Temas, Tx(a, "tema")) }, { "tamanho_ilha", Um(Tx(m, "tamanho"), Tamanhos, Tx(a, "tamanho")) }, { "ilha", Bo(m, "ilha", (bool)a["ilha"]) }, { "ilha_musica", Bo(m, "musica", (bool)a["musica"]) }, { "ilha_em_jogo", Bo(m, "em_jogo", (bool)a["em_jogo"]) } }); }
    static void TrazNotas(Mapa m)
    {
        var d = LeNotas(); var l = Itens(d.ContainsKey("notas") ? d["notas"] : null); Func<Mapa, string> id = n => Tx(n, "quando").Trim() + "\n" + Tx(n, "texto").Trim(); var tem = new HashSet<string>(l.Select(id));
        d["notas"] = l.Concat(Limpas(Itens(m.ContainsKey("notas") ? m["notas"] : null)).Where(n => tem.Add(id(n)))).OrderBy(n => Tx(n, "quando"), StringComparer.Ordinal).ToList(); if (!d.ContainsKey("apagadas")) d["apagadas"] = new object[0];
        Directory.CreateDirectory(N.Dados); var novo = ArqNotas + ".novo"; File.WriteAllText(novo, Js.Serialize(d), new UTF8Encoding(false)); if (File.Exists(ArqNotas)) File.Replace(novo, ArqNotas, null); else File.Move(novo, ArqNotas);
    }

    // ---------- comparar ----------
    /// O mesmo conteúdo dá sempre o mesmo texto, em qualquer ordem de chaves.
    public static string Canon(object o)
    {
        var m = o as Mapa; if (m != null) return "{" + string.Join(",", m.OrderBy(x => x.Key, StringComparer.Ordinal).Select(x => Js.Serialize(x.Key) + ":" + Canon(x.Value))) + "}";
        var l = o as System.Collections.IEnumerable; return l != null && !(o is string) ? "[" + string.Join(",", l.Cast<object>().Select(Canon)) + "]" : Js.Serialize(o);
    }
    static string Marca(Mapa m) { using (var h = SHA256.Create()) return Convert.ToBase64String(h.ComputeHash(Encoding.UTF8.GetBytes(Canon(m)))); }

    // ---------- em dia com a conta ----------
    static readonly object travaSync = new object();
    static Mapa Grupos(Mapa d) { return Ma(d != null && d.ContainsKey("grupos") ? d["grupos"] : null); }
    public static bool Algum() { return Grupos(ContaPC.Le()).Values.Any(g => Bo(Ma(g), "on", false)); }
    static bool Anota(string segredo, string id, bool on, string rev, string marca) { return ContaPC.Muda(segredo, d => { var g = Grupos(d); g[id] = new Mapa { { "on", on }, { "rev", rev }, { "marca", marca } }; d["grupos"] = g; }); }
    public static void Escolhe(string id, bool on) { lock (travaSync) { var s = ContaPC.Texto(ContaPC.Le(), "segredo"); Anota(s, id, on, "", ""); } }

    /// Compara cada grupo ligado com a conta e manda o que mudou aqui. Se outro PC mudou, não mexe em nada: avisa, e a pessoa escolhe.
    /// trazer = grupos que ela pediu pra trazer; daqui = grupos em que vale o deste PC. Devolve o número da resposta do site (0 = sem internet).
    public static int EmDia(out Dictionary<string, Situacao> s, ICollection<string> trazer = null, ICollection<string> daqui = null)
    {
        lock (travaSync)
        {
            s = new Dictionary<string, Situacao>(); var d = ContaPC.Le(); var segredo = ContaPC.Texto(d, "segredo"); if (segredo.Length == 0 || ContaPC.Texto(d, "codigo").Length > 0) return 401;
            Mapa v; int r = ContaPC.Pede("pc-guardado", segredo, null, out v); if (r != 200) return r; var conta = Ma(v.ContainsKey("grupos") ? v["grupos"] : null); var meus = Grupos(d);
            foreach (var g in Todos)
            {
                var st = Ma(meus.ContainsKey(g.Id) ? meus[g.Id] : null); bool on = Bo(st, "on", false); string rev = Tx(st, "rev"), marca = Tx(st, "marca"); var q = s[g.Id] = new Situacao { Ligado = on };
                var la = conta.ContainsKey(g.Id) ? Ma(conta[g.Id]) : null; if (la != null) { q.Tem = true; q.Pc = Tx(la, "pc"); q.Quando = Tx(la, "quando"); } var dados = la == null ? null : Ma(la["dados"]);
                try
                {
                    bool traz = trazer != null && trazer.Contains(g.Id) && la != null;
                    if (traz) { g.Traz(dados); rev = g.Daqui() == null ? "" : Tx(la, "rev"); marca = ""; if (!Anota(segredo, g.Id, true, rev, "")) return 401; q.Ligado = on = true; }  // jogos ainda não procurados: pergunta de novo depois da busca
                    if (!on) continue;
                    var aqui = g.Daqui(); if (la == null && rev.Length > 0) { Anota(segredo, g.Id, false, "", ""); q.Ligado = false; q.Apagado = true; continue; }  // apagou pelo site: não manda de novo sozinho
                    if (aqui == null || (la == null && g.Vazio(aqui))) { q.Vazio = true; continue; }
                    if (la != null && (traz || (daqui != null && daqui.Contains(g.Id)))) { rev = Tx(la, "rev"); marca = ""; }
                    if (la != null && rev != Tx(la, "rev")) { if (g.Briga(aqui, dados)) { q.Difere = true; continue; } marca = ""; }
                    var m = Marca(aqui); if (la != null && m == marca) continue;
                    var vai = la == null ? aqui : g.Junta(aqui, dados); if (la != null && Canon(vai) == Canon(dados)) { Anota(segredo, g.Id, true, Tx(la, "rev"), m); continue; }
                    Mapa w; int x = ContaPC.Pede("pc-guarda", segredo, new Mapa { { "grupo", g.Id }, { "base", la == null ? "" : Tx(la, "rev") }, { "dados", vai } }, out w);
                    if (x == 200) { if (!Anota(segredo, g.Id, true, Tx(w, "rev"), m)) return 401; q.Tem = true; q.Pc = ContaPC.Texto(d, "pc"); q.Quando = Tx(w, "quando"); }
                    else if (x == 413) q.Grande = true; else if (x == 409) q.Ocupado = true; else if (x == 401 || x == 0) return x; else { q.Ocupado = true; N.Log("conta: " + g.Id + " não foi guardado (" + x + ")"); }
                }
                catch (Exception e) { q.Ocupado = true; N.Log("conta: " + g.Id + ": " + e.GetType().Name); }
            }
            return 200;
        }
    }
}

partial class Janela
{
    Panel cGuarda; Label lGuarda, lGuardaSub; Botao bTrazTudo; readonly Dictionary<string, Cartao> qG = new Dictionary<string, Cartao>(); readonly Dictionary<string, Label[]> tG = new Dictionary<string, Label[]>(); readonly Dictionary<string, Chave> chG = new Dictionary<string, Chave>(); readonly Dictionary<string, Label> lG = new Dictionary<string, Label>(); readonly Dictionary<string, Botao[]> bG = new Dictionary<string, Botao[]>();
    readonly System.Windows.Forms.Timer tGuarda = new System.Windows.Forms.Timer { Interval = 4000 }; bool guardando, deNovo; Dictionary<string, Guardado.Situacao> sitG;

    /// Quatro cartões, dois por linha: o que é, como está, o que vai deste PC, e o que a pessoa ganha e perde.
    void MontaGuardado(int y, int h)
    {
        cGuarda = new Panel { Location = new Point(0, y), Size = new Size(pConta.Width, h), BackColor = Cor.Fundo, Visible = false }; pConta.Controls.Add(cGuarda); Fluido.Proprio(cGuarda);
        lGuarda = Rotulo(cGuarda, "Configurações que acompanham a conta", 14, true, Cor.Texto, 0, 0, S(500), S(28));
        lGuardaSub = Rotulo(cGuarda, "Só vai o que você ligar. A sua voz, as conversas e as chaves nunca vão.", 10, false, Cor.Sub, S(1), S(29), S(600), S(22));
        bTrazTudo = NovoBotao(cGuarda, "Trazer tudo da conta", Botao.Estilo.Principal, 0, S(6), S(190), S(38), 10); bTrazTudo.Visible = false;
        bTrazTudo.Click += (s, e) => { if (sitG != null) MexeGuardado(sitG.Where(x => Oferece(x.Value)).Select(x => x.Key).ToArray(), null); };
        foreach (var g0 in Guardado.Todos)
        {
            var g = g0; var q = qG[g.Id] = new Cartao(); cGuarda.Controls.Add(q); Func<string, float, bool, Color, Label> r = (t, tam, neg, cor) => { var l = Rotulo(q, t, tam, neg, cor, 0, 0, 10, 10); l.UseMnemonic = false; return l; };
            tG[g.Id] = new[] { r(g.Nome, 13, true, Cor.Texto), lG[g.Id] = r("", 10, false, Cor.Sub), r("", 11.5f, false, Cor.Texto), r("Ganha", 10, true, Cor.Verde), r(g.Ganha, 10, false, Cor.Sub), r("Perde", 10, true, Cor.Amarelo), r(g.Perde, 10, false, Cor.Sub) };
            var c = chG[g.Id] = new Chave { Size = new Size(S(42), S(24)), AccessibleDescription = g.Nome + " na conta" }; q.Controls.Add(c);
            c.Click += (s, e) => { if (guardando) return; Guardado.Escolhe(g.Id, !c.Ligado); c.Ligado = !c.Ligado; lG[g.Id].Text = ""; MexeGuardado(null, null); };
            var b1 = NovoBotao(q, "Trazer", Botao.Estilo.Principal, 0, 0, S(100), S(34), 9.5f); b1.Click += (s, e) => MexeGuardado(new[] { g.Id }, null);
            var b2 = NovoBotao(q, "Ficar com o daqui", Botao.Estilo.Normal, 0, 0, S(150), S(34), 9.5f); b2.Click += (s, e) => MexeGuardado(null, new[] { g.Id });
            bG[g.Id] = new[] { b1, b2 }; foreach (var b in bG[g.Id]) { b.Visible = false; b.BringToFront(); }
        }
        cGuarda.Resize += (s, e) => ArrumaGuardado(); ArrumaGuardado();
        tGuarda.Tick += (s, e) => { tGuarda.Stop(); if (Guardado.Algum()) MexeGuardado(null, null); };
        N.ConfigMudou = ks => { if (ks.Any(k => Guardado.Todos.Any(g => g.Chaves.Contains(k)))) NaTela(() => { tGuarda.Stop(); tGuarda.Start(); }); };  // mudou algo que vai pra conta: manda daqui a 4 s, tudo junto
    }
    void ArrumaGuardado()
    {
        int W = cGuarda.Width, vao = S(12), topo = S(66), cw = (W - vao) / 2, ch = Math.Min(S(244), (cGuarda.Height - topo - vao) / 2), p = S(22); if (cw < S(200) || ch < S(80)) return;
        lGuarda.Width = lGuardaSub.Width = W - S(210); bTrazTudo.Left = W - bTrazTudo.Width; int i = 0;
        foreach (var g in Guardado.Todos)
        {
            var q = qG[g.Id]; var t = tG[g.Id]; q.Bounds = new Rectangle(i % 2 * (cw + vao), topo + i / 2 * (ch + vao), cw, ch); i++; int w = cw - 2 * p, lb = S(54);
            Func<Label, int, int> alto = (l, larg) => TextRenderer.MeasureText(l.Text.Length == 0 ? " " : l.Text, l.Font, new Size(larg, 9999), TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix).Height + S(2);
            var ch1 = chG[g.Id]; ch1.Location = new Point(cw - p - ch1.Width, p); t[0].Bounds = new Rectangle(p, p - S(3), w - S(60), S(28)); t[1].Bounds = new Rectangle(p, p + S(26), w - S(60), S(22));
            int hp = alto(t[6], w - lb), hg = alto(t[4], w - lb), yp = ch - p - hp + S(4), yg = yp - hg - S(4);  // de baixo pra cima: perde, ganha, e o que sobra no meio é do resumo
            t[5].Bounds = new Rectangle(p, yp, lb, S(22)); t[6].Bounds = new Rectangle(p + lb, yp, w - lb, hp); t[3].Bounds = new Rectangle(p, yg, lb, S(22)); t[4].Bounds = new Rectangle(p + lb, yg, w - lb, hg);
            int y0 = p + S(54), livre = yg - S(10) - y0; bool bs = bG[g.Id].Any(b => b.Visible); t[2].Visible = !bs && livre >= S(20); int hr = Math.Min(livre, alto(t[2], w)); t[2].Bounds = new Rectangle(p, y0 + Math.Max(0, livre - hr) / 3, w, Math.Max(1, hr));
            int yb = y0 + Math.Max(0, livre - S(34)) / 3; bG[g.Id][0].Location = new Point(p + S(3), yb); bG[g.Id][1].Location = new Point(p + S(3) + bG[g.Id][0].Width + S(8), yb);
        }
    }

    static bool Oferece(Guardado.Situacao q) { return q.Difere || (!q.Ligado && q.Tem); }

    void MexeGuardado(ICollection<string> trazer, ICollection<string> daqui)
    {
        if (guardando) { deNovo = true; return; } guardando = true; foreach (var b in bG.Values.SelectMany(x => x)) b.Enabled = false; bTrazTudo.Enabled = false; int vez = vezConta;
        Task.Factory.StartNew(() =>
        {
            Dictionary<string, Guardado.Situacao> s = null; int r = 502; try { r = Guardado.EmDia(out s, trazer, daqui); } catch (Exception e) { N.Log("ERRO conta: configurações: " + e); }
            NaTela(() =>
            {
                guardando = false; foreach (var b in bG.Values.SelectMany(x => x)) b.Enabled = true; bTrazTudo.Enabled = true; if (deNovo) { deNovo = false; tGuarda.Stop(); tGuarda.Start(); } if (vez != vezConta) return;
                if (r == 200) { sitG = s; MostraGuardado(); if (trazer != null) AvisaConta(trazer.Contains("jogos") && !Jogos.JaProcurou() ? "Pronto. Os jogos entram quando você abrir a aba Jogos e trazer de novo." : "Pronto, este PC ficou com o que estava na conta.", true); }
                else if (r == 401) VeConta(); else { AvisaConta(r == 0 ? "Sem internet agora. As configurações vão pra conta quando voltar." : r == 429 ? "Muitos pedidos seguidos. Espere um pouco e tente de novo." : "A conta do site não respondeu agora. Nada foi mudado aqui.", false); }
            });
        });
    }

    void MostraGuardado()
    {
        if (sitG == null) { foreach (var l in lG.Values) l.Text = ""; foreach (var c in chG.Values) c.Ligado = false; foreach (var b in bG.Values.SelectMany(x => x)) b.Visible = false; bTrazTudo.Visible = false; return; }
        foreach (var x in sitG)
        {
            var q = x.Value; DateTime t; var quando = DateTime.TryParse(q.Quando, null, System.Globalization.DateTimeStyles.RoundtripKind, out t) ? t.ToLocalTime().ToString("dd/MM 'às' HH:mm") : ""; var l = lG[x.Key]; chG[x.Key].Ligado = q.Ligado;
            l.Text = q.Difere ? "O da conta é diferente: veio de " + q.Pc + ", " + quando : q.Grande ? "Passou do tamanho que a conta guarda" : q.Ocupado ? "Não deu agora. Tento de novo sozinho" : q.Apagado ? "Você apagou pelo site. Ligue pra guardar de novo" : q.Vazio ? "Nada seu ainda. Quando tiver, vai sozinho" : q.Ligado ? "Guardado na conta, " + quando : q.Tem ? "Na conta tem o de " + q.Pc + ", " + quando : "Só neste PC";
            l.ForeColor = q.Difere || q.Grande || q.Ocupado || q.Apagado ? Cor.Amarelo : q.Ligado && !q.Vazio ? Cor.Verde : Cor.Sub; bG[x.Key][0].Visible = Oferece(q); bG[x.Key][1].Visible = q.Difere;
        }
        bTrazTudo.Visible = sitG.Values.Count(Oferece) > 1; foreach (var g in Guardado.Todos) tG[g.Id][2].Text = Guardado.Resumo(g); ArrumaGuardado();
    }
}
