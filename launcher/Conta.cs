// Jarvis-Launcher: tela Conta. Liga este PC à conta do site sem senha: aqui aparece um código, a pessoa digita no site e confirma.
// O launcher guarda só um segredo deste PC (cifrado pelo Windows): com ele dá pra ver o nome e o e-mail da conta, ler e gravar as configurações guardadas (Guardado.cs) e desligar o próprio PC, mais nada.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

static class ContaPC
{
    public static readonly string Site = (Environment.GetEnvironmentVariable("JARVIS_CONTA_URL") ?? "https://ei-jarvis.vercel.app").TrimEnd('/');  // a variável é só pra teste
    public static readonly string NomePC = Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_PC") ?? Environment.MachineName;  // a variável é só pros prints
    static string Arq { get { return Path.Combine(N.Dados, "conta.dat"); } }
    static readonly byte[] Sal = Encoding.UTF8.GetBytes("Jarvis conta");
    static readonly object trava = new object();

    /// segredo + codigo + ate (esperando) ou segredo + nome, email, meios, pc, desde (ligado). null = sem conta. Só o usuário deste Windows consegue abrir o arquivo.
    public static Dictionary<string, object> Le()
    {
        lock (trava)
            try { if (File.Exists(Arq)) return new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(Encoding.UTF8.GetString(ProtectedData.Unprotect(File.ReadAllBytes(Arq), Sal, DataProtectionScope.CurrentUser))); }
            catch (Exception e) { N.Log("conta: não abri o arquivo (" + e.GetType().Name + ")"); }
        return null;
    }
    public static void Guarda(Dictionary<string, object> d)
    {
        lock (trava)
        {
            Directory.CreateDirectory(N.Dados); var novo = Arq + ".novo";
            File.WriteAllBytes(novo, ProtectedData.Protect(Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(d)), Sal, DataProtectionScope.CurrentUser));
            if (File.Exists(Arq)) File.Replace(novo, Arq, null); else File.Move(novo, Arq);
        }
    }
    /// Muda o arquivo só se ele ainda for desta ligação: uma resposta atrasada não traz de volta uma conta que a pessoa já desligou.
    public static bool Muda(string segredo, Action<Dictionary<string, object>> f) { lock (trava) { var d = Le(); if (d == null || segredo.Length == 0 || Texto(d, "segredo") != segredo) return false; f(d); Guarda(d); return true; } }
    public static void Esquece() { lock (trava) try { File.Delete(Arq); } catch (Exception e) { N.Log("conta: " + e.Message); } }

    public static string Texto(Dictionary<string, object> d, string k) { object v; return d != null && d.TryGetValue(k, out v) ? Convert.ToString(v) : ""; }

    /// Fala com o site. Devolve o número da resposta; 0 = sem internet.
    public static int Pede(string acao, string segredo, Dictionary<string, object> corpo, out Dictionary<string, object> volta)
    {
        volta = null;
        try
        {
            var b = Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(corpo ?? new Dictionary<string, object>()));
            var r = (HttpWebRequest)WebRequest.Create(Site + "/api/conta/" + acao); r.Method = "POST"; r.ContentType = "application/json"; r.UserAgent = "Jarvis-Launcher"; r.Timeout = r.ReadWriteTimeout = 12000; r.AllowAutoRedirect = false; r.ContentLength = b.Length;
            if (segredo != null) r.Headers["Authorization"] = "Bearer " + segredo;
            using (var s = r.GetRequestStream()) s.Write(b, 0, b.Length);
            using (var x = (HttpWebResponse)r.GetResponse()) using (var l = new StreamReader(x.GetResponseStream(), Encoding.UTF8))
            {
                if (x.StatusCode != HttpStatusCode.OK) return 502;
                volta = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(l.ReadToEnd()); return volta == null ? 502 : 200;
            }
        }
        catch (WebException e) { var x = e.Response as HttpWebResponse; if (x == null) return 0; using (x) return (int)x.StatusCode; }
        catch (Exception e) { N.Log("conta: " + acao + ": " + e.GetType().Name); return 502; }
    }
}

/// Bolinha com a inicial do nome.
class Inicial : Control
{
    public Inicial() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint, true); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor); int s = Math.Min(Width, Height) - 1;
        using (var b = new SolidBrush(Cor.Ciano)) g.FillEllipse(b, 0, 0, s, s);
        TextRenderer.DrawText(g, Text, Font, new Rectangle(0, 0, s, s), Color.FromArgb(0, 21, 27), TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPrefix);
    }
}

partial class Janela
{
    Panel pConta; NavItem navConta; Cartao cSemConta, cCodigo, cComConta, cGanha, cFica; Inicial cara;
    Label lCod, lCodTempo, lContaNome, lContaEmail, lContaPc, lContaAviso; Botao bLigaConta, bCodCopia, bSaiConta;
    readonly System.Windows.Forms.Timer tConta = new System.Windows.Forms.Timer { Interval = 1000 }; bool pedindoConta; int segConta, vezConta;  // vezConta: resposta velha não mexe na tela nova

    void MontaConta()
    {
        pConta = Pagina(); var W = pConta.Width; int alt = S(214);
        Rotulo(pConta, "Conta", 20, true, Cor.Texto, 0, 0, W, S(40));
        Rotulo(pConta, "Opcional. O Jarvis funciona igual sem ela.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        Func<Cartao> cartao = () => { var c = new Cartao { Location = new Point(0, S(84)), Size = new Size(W, alt), Visible = false }; pConta.Controls.Add(c); return c; };

        cSemConta = cartao();
        Rotulo(cSemConta, "Ligue este PC à sua conta do site", 16, true, Cor.Texto, S(24), S(24), W - S(48), S(34));
        Rotulo(cSemConta, "Aqui aparece um código. Você entra no site com o Discord, digita o código em Minha conta e confirma.\nNenhuma senha passa pelo launcher.", 10.5f, false, Cor.Sub, S(24), S(64), W - S(48), S(58));
        bLigaConta = NovoBotao(cSemConta, "Ligar a uma conta", Botao.Estilo.Principal, S(24), S(144), S(220), S(46), 11); bLigaConta.Click += (s, e) => PedeCodigo();

        cCodigo = cartao(); int meio = S(400);
        Rotulo(cCodigo, "Seu código", 10, true, Cor.Sub, S(24), S(20), meio - S(48), S(22));
        lCod = Rotulo(cCodigo, "", 38, true, Cor.Ciano, S(18), S(46), meio - S(30), S(76)); lCod.Font = new Font("Consolas", 38, FontStyle.Bold); lCod.AccessibleName = "Código";
        lCodTempo = Rotulo(cCodigo, "", 9.5f, false, Cor.Sub, S(24), S(126), meio - S(48), S(22));
        bCodCopia = NovoBotao(cCodigo, "Copiar código", Botao.Estilo.Normal, S(24), S(158), S(150), S(36), 9.5f);
        bCodCopia.Click += (s, e) => { try { Clipboard.SetText(lCod.Text); bCodCopia.Text = "Copiado"; } catch { } };
        var desiste = NovoBotao(cCodigo, "Cancelar", Botao.Estilo.Normal, S(184), S(158), S(120), S(36), 9.5f); desiste.Click += (s, e) => SoltaConta("");
        string[] passos = { "Abra o site e entre na sua conta", "Em Seus PCs, digite o código e clique em Continuar", "Confira o nome deste PC e confirme" };
        for (int i = 0; i < passos.Length; i++)
        {
            Rotulo(cCodigo, (i + 1).ToString(), 13, true, Cor.Ciano, meio, S(22) + i * S(38), S(26), S(28));
            Rotulo(cCodigo, passos[i], 10.5f, false, Cor.Texto, meio + S(30), S(25) + i * S(38), W - meio - S(54), S(26));
        }
        var abre = NovoBotao(cCodigo, "Abrir o site", Botao.Estilo.Principal, meio, S(152), S(190), S(44), 10.5f); abre.Click += (s, e) => AbreSite("/conta/#pc");

        cComConta = cartao(); cComConta.Height = S(134);
        cara = new Inicial { Location = new Point(S(24), S(21)), Size = new Size(S(92), S(92)), Font = Desenho.Fonte(30, true) }; cComConta.Controls.Add(cara);
        lContaNome = Rotulo(cComConta, "", 18, true, Cor.Texto, S(138), S(19), W - S(360), S(38)); lContaNome.UseMnemonic = false;
        lContaEmail = Rotulo(cComConta, "", 10.5f, false, Cor.Sub, S(138), S(59), W - S(360), S(24)); lContaEmail.UseMnemonic = false;
        lContaPc = Rotulo(cComConta, "", 10.5f, false, Cor.Verde, S(138), S(86), W - S(360), S(24)); lContaPc.UseMnemonic = false;
        var ver = NovoBotao(cComConta, "Abrir minha conta", Botao.Estilo.Normal, W - S(204), S(24), S(180), S(38), 9.5f); ver.Click += (s, e) => AbreSite("/conta/");
        bSaiConta = NovoBotao(cComConta, "Desligar este PC", Botao.Estilo.Perigo, W - S(204), S(72), S(180), S(38), 9.5f); bSaiConta.Click += (s, e) => DesligaConta();

        lContaAviso = Rotulo(pConta, "", 10, false, Cor.Amarelo, S(2), S(308), W, S(24));

        // o que muda ligando, e o que nunca sai do PC
        MontaGuardado(S(256), pConta.Height - S(256));
        int cw = (W - S(12)) / 2, y = S(342), h = S(226);
        var a = cGanha = new Cartao { Location = new Point(0, y), Size = new Size(cw, h) }; pConta.Controls.Add(a);
        Rotulo(a, "O que muda ligando", 12, true, Cor.Texto, S(20), S(16), cw - S(40), S(26));
        Rotulo(a, "Ganha", 9.5f, true, Cor.Verde, S(20), S(54), S(60), S(20));
        Rotulo(a, "Você escolhe o que acompanha a conta, e num PC novo é só trazer. Também dá pra ver e desligar os seus PCs pelo site.", 10, false, Cor.Sub, S(84), S(53), cw - S(104), S(62));
        Rotulo(a, "Perde", 9.5f, true, Cor.Amarelo, S(20), S(126), S(60), S(20));
        var pc = Rotulo(a, "Nada do que ele faz. O nome deste PC (" + ContaPC.NomePC + ") fica guardado na conta.", 10, false, Cor.Sub, S(84), S(125), cw - S(104), S(62)); pc.UseMnemonic = false;
        var b = cFica = new Cartao { Location = new Point(cw + S(12), y), Size = new Size(cw, h) }; pConta.Controls.Add(b);
        Rotulo(b, "Continua só neste PC", 12, true, Cor.Texto, S(20), S(16), cw - S(40), S(26));
        string[] fica = { "O áudio da sua voz e a calibragem", "O que você fala com o Jarvis", "As chaves do Spotify, do Discord e do ar", "As configurações, até você ligar" };
        for (int i = 0; i < fica.Length; i++) { b.Controls.Add(new Marca { Location = new Point(S(20), S(56) + i * S(38)), Size = new Size(S(24), S(24)) }); Rotulo(b, fica[i], 10.5f, false, Cor.Texto, S(56), S(57) + i * S(38), cw - S(76), S(24)); }

        tConta.Tick += (s, e) => BateConta();
    }

    void AbreSite(string caminho) { try { Process.Start(new ProcessStartInfo(ContaPC.Site + caminho) { UseShellExecute = true }); } catch (Exception e) { AvisaConta("Não consegui abrir o navegador. Entre em " + ContaPC.Site + caminho, false); N.Log("conta: navegador: " + e.Message); } }
    void AvisaConta(string t, bool bom) { lContaAviso.Text = t; lContaAviso.ForeColor = bom ? Cor.Verde : Cor.Amarelo; }

    void AbreConta() { AvisaConta("", true); MostraConta(); Mostra(pConta); if (ContaPC.Le() != null) VeConta(); }

    /// A tela conforme o que está guardado: sem conta, esperando o site, ou ligado.
    void MostraConta()
    {
        var d = ContaPC.Le(); var cod = ContaPC.Texto(d, "codigo"); bool espera = cod.Length == 6, com = d != null && !espera;
        cSemConta.Visible = d == null; cCodigo.Visible = espera; cComConta.Visible = cGuarda.Visible = com; cGanha.Visible = cFica.Visible = !com; lContaAviso.Top = com ? S(226) : S(308); if (!com) sitG = null; MostraGuardado(); tConta.Enabled = espera; segConta = 0;
        if (espera) { lCod.Text = cod.Substring(0, 3) + " " + cod.Substring(3); bCodCopia.Text = "Copiar código"; MostraTempo(d); }
        if (!com) return;
        var nome = ContaPC.Texto(d, "nome"); lContaNome.Text = nome; cara.Text = nome.Length == 0 ? "" : System.Globalization.StringInfo.GetNextTextElement(nome).ToUpper(); cara.Invalidate();
        var email = ContaPC.Texto(d, "email"); object m; d.TryGetValue("meios", out m); var meios = new List<string>();
        foreach (var x in (m as System.Collections.IEnumerable) ?? new object[0]) { var t = Convert.ToString(x); meios.Add(t == "discord" ? "Discord" : t == "google" ? "Google" : "e-mail"); }
        var por = meios.Count > 0 ? "entra pelo " + string.Join(" e pelo ", meios) : ""; lContaEmail.Text = email.Length > 0 && por.Length > 0 ? email + " · " + por : email + por;
        DateTime desde; bool sabe = DateTime.TryParse(ContaPC.Texto(d, "desde"), null, System.Globalization.DateTimeStyles.RoundtripKind, out desde);
        lContaPc.Text = "● " + ContaPC.Texto(d, "pc") + " ligado" + (sabe ? " desde " + desde.ToLocalTime().ToString("dd/MM/yyyy") : "");
    }

    static int FaltaConta(Dictionary<string, object> d) { long ate; return long.TryParse(ContaPC.Texto(d, "ate"), out ate) ? (int)Math.Max(0, Math.Min(600, (new DateTime(ate, DateTimeKind.Utc) - DateTime.UtcNow).TotalSeconds)) : 0; }
    void MostraTempo(Dictionary<string, object> d) { int f = FaltaConta(d); lCodTempo.Text = "Esperando você confirmar no site · vale mais " + (f / 60) + ":" + (f % 60).ToString("00"); }

    void PedeCodigo()
    {
        if (pedindoConta) return; pedindoConta = true; bLigaConta.Enabled = false; bLigaConta.Text = "Pedindo o código…"; AvisaConta("", true); int vez = ++vezConta;
        Task.Factory.StartNew(() =>
        {
            Dictionary<string, object> v; int r = ContaPC.Pede("pc-novo", null, new Dictionary<string, object> { { "nome", ContaPC.NomePC } }, out v);
            if (r == 200 && (ContaPC.Texto(v, "codigo").Length != 6 || ContaPC.Texto(v, "segredo").Length != 43)) r = 502;
            if (r == 200) try { ContaPC.Guarda(new Dictionary<string, object> { { "segredo", ContaPC.Texto(v, "segredo") }, { "codigo", ContaPC.Texto(v, "codigo") }, { "ate", DateTime.UtcNow.AddSeconds(600).Ticks.ToString() } }); } catch (Exception e) { N.Log("ERRO conta: não guardei: " + e); r = -1; }
            NaTela(() =>
            {
                pedindoConta = false; bLigaConta.Enabled = true; bLigaConta.Text = "Ligar a uma conta"; if (vez != vezConta) return;
                if (r == 200) MostraConta();
                else AvisaConta(r == 0 ? "Sem internet agora. Tente de novo quando voltar." : r == 429 ? "Muitos códigos pedidos. Espere uma hora e tente de novo." : r == -1 ? "O Windows não deixou guardar a conta neste PC. Nada foi ligado." : "A conta do site não respondeu agora. Tente de novo daqui a pouco.", false);
            });
        });
    }
    void NaTela(Action a) { try { if (!IsDisposed && IsHandleCreated) BeginInvoke(a); } catch (InvalidOperationException) { } }

    /// Enquanto espera: o relógio anda de segundo em segundo e pergunta pro site a cada 3.
    void BateConta()
    {
        var d = ContaPC.Le(); if (ContaPC.Texto(d, "codigo").Length == 0) { MostraConta(); return; }
        MostraTempo(d); if (++segConta % 3 == 0 || FaltaConta(d) == 0) VeConta();
    }

    /// Pergunta pro site como está este PC. Sem internet, a tela mostra o que já sabia.
    void VeConta()
    {
        if (pedindoConta) return; var d = ContaPC.Le(); var segredo = ContaPC.Texto(d, "segredo"); if (segredo.Length == 0) { ContaPC.Esquece(); MostraConta(); return; }
        bool espera = ContaPC.Texto(d, "codigo").Length > 0; int falta = FaltaConta(d), vez = vezConta; pedindoConta = true;
        Task.Factory.StartNew(() =>
        {
            Dictionary<string, object> v; int r = ContaPC.Pede("pc-estado", segredo, null, out v); bool ligado = r == 200 && ContaPC.Texto(v, "estado") == "ligado";
            NaTela(() =>
            {
                pedindoConta = false; if (vez != vezConta) return;
                if (ligado)
                {
                    v.Remove("estado"); v["segredo"] = segredo; try { if (!ContaPC.Muda(segredo, a => { object g; bool tem = a.TryGetValue("grupos", out g); a.Clear(); foreach (var x in v) a[x.Key] = x.Value; if (tem) a["grupos"] = g; })) return; } catch (Exception e) { N.Log("ERRO conta: não guardei: " + e); AvisaConta("O Windows não deixou guardar a conta neste PC.", false); return; }
                    MostraConta(); AvisaConta(espera ? "Pronto, este PC está ligado à sua conta. Quer o chat no celular? É em Acesso remoto, aí no menu." : "", true); MexeGuardado(null, null);
                }
                else if (r == 401 || (espera && falta == 0 && r == 200)) { ContaPC.Esquece(); MostraConta(); AvisaConta(espera ? "O código venceu. Peça outro." : "Este PC foi desligado da conta pelo site.", false); }
                else if (espera && falta == 0) { ContaPC.Esquece(); MostraConta(); AvisaConta("O código venceu sem resposta do site. Peça outro.", false); }
                else if (r != 200) AvisaConta(r == 0 ? "Sem internet agora." + (espera ? " Continuo tentando." : " Isto é o que eu sabia da última vez.") : "A conta do site não respondeu agora." + (espera ? " Continuo tentando." : " Isto é o que eu sabia da última vez."), false);
                else AvisaConta("", true);
            });
        });
    }

    /// Cancelar e desligar: some daqui na hora e avisa o site.
    void SoltaConta(string pronto)
    {
        var segredo = ContaPC.Texto(ContaPC.Le(), "segredo"); vezConta++; ContaPC.Esquece(); MostraConta(); AvisaConta(pronto, true); if (segredo.Length == 0) return; int vez = vezConta;
        Task.Factory.StartNew(() => { Dictionary<string, object> v; int r = ContaPC.Pede("pc-desliga", segredo, null, out v); if (r != 200 && pronto.Length > 0) NaTela(() => { if (vez == vezConta) AvisaConta("Desligado aqui, mas não consegui avisar o site. Tire este PC também em Minha conta.", false); }); });
    }
    void DesligaConta() { SoltaConta("Este PC foi desligado da conta. O Jarvis continua igual, e o que já estava na conta continua lá."); }
}
