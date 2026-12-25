// Chat rápido: a janelinha preta que desce do alto da tela no atalho (Ctrl+Alt+J). Quem abre é o Jarvis, com um convite de uso único
// na variável JARVIS_CHAT; ela só fala com o próprio Jarvis (127.0.0.1). Esc ou o atalho de novo fecham.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Linq;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Mapa = System.Collections.Generic.Dictionary<string, object>;

class Rapido : Form
{
    [DllImport("user32")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32", CharSet = CharSet.Unicode)] static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, string l);
    [DllImport("user32")] static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, ref Point l);
    static readonly Color Preto = Color.Black, Bloco = Color.FromArgb(22, 22, 26), Calmo = Color.FromArgb(159, 223, 235);
    readonly string raiz; readonly CookieContainer pote = new CookieContainer(); readonly JavaScriptSerializer js = new JavaScriptSerializer { MaxJsonLength = 32 << 20 };
    float k = 1; int S(float v) { return (int)Math.Round(v * k); }
    Label lEstado, lPedido, lSelo; RichTextBox resposta; TextBox caixa; Panel fundoCaixa, acoes; FlowLayoutPanel fontes; Botao bJanela, bFecha, bManda; ContextMenuStrip menu; ToolTip dica = new ToolTip();
    string marcado = "", texto = "", conversa; bool ocupado; object[] projetos = new object[0]; string limpo = "";

    Rapido(string endereco)
    {
        raiz = new Uri(endereco).GetLeftPart(UriPartial.Authority);
        Text = "Chat rápido do Jarvis"; FormBorderStyle = FormBorderStyle.None; StartPosition = FormStartPosition.Manual; ShowInTaskbar = false; TopMost = true; BackColor = Preto; ForeColor = Cor.Texto; KeyPreview = true; DoubleBuffered = true; AutoScaleMode = AutoScaleMode.None;
        using (var g = CreateGraphics()) k = g.DpiX / 96f;
        var tela = Screen.FromPoint(Cursor.Position).WorkingArea; var toda = Screen.FromPoint(Cursor.Position).Bounds; int w = Math.Min(S(720), tela.Width - S(40));
        SetBounds(toda.X + (toda.Width - w) / 2, tela.Y, w, S(136));
        lEstado = R("Abrindo", 10.5f, false, Cor.Sub); bJanela = B("Abrir na janela", Botao.Estilo.Normal, 10); bFecha = B("", Botao.Estilo.Normal, 10); bFecha.Simbolo = 2; bFecha.AccessibleName = "Fechar"; dica.SetToolTip(bFecha, "Fechar (Esc)");
        lPedido = R("", 11, false, Calmo); lPedido.AutoEllipsis = true; lSelo = R("", 9.5f, false, Cor.Sub); lSelo.AutoEllipsis = true;
        resposta = new RichTextBox { ReadOnly = true, BorderStyle = BorderStyle.None, BackColor = Preto, ForeColor = Cor.Texto, Font = Desenho.Fonte(12.5f, false), Visible = false, DetectUrls = false, ScrollBars = RichTextBoxScrollBars.Vertical, TabStop = false, AccessibleName = "Resposta" }; Controls.Add(resposta);
        fontes = new FlowLayoutPanel { BackColor = Preto, WrapContents = true, Visible = false }; Controls.Add(fontes); acoes = new Panel { BackColor = Preto, Visible = false }; Controls.Add(acoes);
        fundoCaixa = new Panel { BackColor = Preto }; Controls.Add(fundoCaixa); caixa = new TextBox { BorderStyle = BorderStyle.None, BackColor = Bloco, ForeColor = Cor.Texto, Font = Desenho.Fonte(13, false), MaxLength = 4000, AccessibleName = "Pergunta rápida" }; fundoCaixa.Controls.Add(caixa);
        fundoCaixa.Paint += (s, e) => { Desenho.Suave(e.Graphics); using (var p = Desenho.Arredondado(new RectangleF(0.5f, 0.5f, fundoCaixa.Width - 1.5f, fundoCaixa.Height - 1.5f), S(15))) using (var b = new SolidBrush(Bloco)) using (var c = new Pen(Color.FromArgb(52, 52, 60))) { e.Graphics.FillPath(b, p); e.Graphics.DrawPath(c, p); } }; fundoCaixa.Click += (s, e) => caixa.Focus();
        bManda = B("Mandar", Botao.Estilo.Principal, 10.5f); bManda.Click += (s, e) => { if (ocupado) Pede("para", new Mapa(), null); else Manda(); };
        caixa.KeyDown += (s, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; if (!ocupado) Manda(); } };
        bFecha.Click += (s, e) => Close(); bJanela.Click += (s, e) => { var c = new Mapa(); if (conversa != null) c["conversa"] = conversa; Pede("abre", c, d => Close()); };
        menu = new ContextMenuStrip { Renderer = new MenuEscuro(), Font = Desenho.Fonte(10.5f, false) };
        KeyDown += (s, e) => { if (e.KeyCode == Keys.Escape) { e.SuppressKeyPress = true; Close(); } };
        Arruma(); Shown += (s, e) => { SetForegroundWindow(Handle); caixa.Focus(); Fundo(() => Entra(endereco)); };
    }
    Label R(string t, float tam, bool n, Color c) { var l = new Label { Text = t, Font = Desenho.Fonte(tam, n), ForeColor = c, BackColor = Preto, AutoSize = false, UseMnemonic = false }; Controls.Add(l); return l; }
    Botao B(string t, Botao.Estilo e, float tam) { var b = new Botao { Text = t, Tipo = e, Font = Desenho.Fonte(tam, e == Botao.Estilo.Principal), TabStop = true }; Controls.Add(b); return b; }
    protected override CreateParams CreateParams { get { var c = base.CreateParams; c.ExStyle |= 0x80; c.ClassStyle |= 0x20000; return c; } }  // fora do Alt+Tab, com sombra
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); float x = S(26), y = S(21), t = S(28);
        using (var b = new SolidBrush(Color.FromArgb(7, 52, 61))) g.FillEllipse(b, x, y, t, t); using (var p = new Pen(Cor.Ciano, S(2.4f))) g.DrawEllipse(p, x + S(2), y + S(2), t - S(4), t - S(4)); using (var b = new SolidBrush(Color.FromArgb(191, 244, 255))) g.FillEllipse(b, x + t / 2 - S(3.4f), y + t / 2 - S(3.4f), S(6.8f), S(6.8f));
        using (var f = Desenho.Fonte(12, true)) TextRenderer.DrawText(g, "Jarvis", f, new Point(S(64), S(22)), Cor.Texto);
    }

    /// Mede tudo de cima pra baixo: a janela cresce com a resposta até metade da tela; daí em diante a resposta rola.
    void Arruma()
    {
        int m = S(26), w = Width - 2 * m, y = S(16); SuspendLayout();
        bFecha.SetBounds(Width - m - S(42), y, S(42), S(40)); bJanela.SetBounds(bFecha.Left - S(10) - S(136), y, S(136), S(40)); lEstado.SetBounds(S(126), y, Math.Max(10, bJanela.Left - S(136)), S(40)); lEstado.TextAlign = ContentAlignment.MiddleLeft; lEstado.AutoEllipsis = true; y += S(52);
        lPedido.Visible = lPedido.Text != ""; if (lPedido.Visible) { lPedido.SetBounds(m, y, w, S(26)); y += S(34); }
        if (resposta.Visible)
        {
            int max = Screen.FromControl(this).WorkingArea.Height / 2; resposta.Width = w; int ult = resposta.TextLength; var p = resposta.GetPositionFromCharIndex(Math.Max(0, ult - 1)); var p0 = resposta.GetPositionFromCharIndex(0); int alto = p.Y - p0.Y + S(30);
            resposta.SetBounds(m, y, w, Math.Max(S(30), Math.Min(max, alto))); y += resposta.Height + S(10);
        }
        if (fontes.Visible) { fontes.Width = w; fontes.SetBounds(m, y, w, fontes.GetPreferredSize(new Size(w, 0)).Height); y += fontes.Height + S(6); }
        lSelo.Visible = lSelo.Text != ""; if (lSelo.Visible) { lSelo.SetBounds(m, y, w, S(22)); y += S(30); }
        if (acoes.Visible) { int ax = 0, ay = 0; foreach (Control c in acoes.Controls) { int cw = TextRenderer.MeasureText(c.Text, c.Font).Width + S(30); if (c is Label) { c.SetBounds(0, ay, w, S(26)); ay += S(32); ax = 0; continue; } if (ax > 0 && ax + cw > w) { ax = 0; ay += S(46); } c.SetBounds(ax, ay, cw, S(40)); ax += cw + S(10); } acoes.SetBounds(m, y, w, ay + S(40)); y += acoes.Height + S(14); }
        int bw = S(96); fundoCaixa.SetBounds(m, y, w - bw - S(10), S(48)); caixa.SetBounds(S(16), (S(48) - caixa.PreferredHeight) / 2, fundoCaixa.Width - S(32), caixa.PreferredHeight); bManda.SetBounds(m + w - bw, y, bw, S(48)); y += S(48) + S(20);
        Height = y; int r = S(34); var forma = new GraphicsPath(); forma.AddLine(0, 0, Width, 0); forma.AddArc(Width - 2 * r, Height - 2 * r, 2 * r, 2 * r, 0, 90); forma.AddArc(0, Height - 2 * r, 2 * r, 2 * r, 90, 90); forma.CloseFigure(); Region = new Region(forma); ResumeLayout(); Invalidate();
    }

    // ---------- conversa com o Jarvis ----------
    void Fundo(Action a) { new Thread(() => { try { a(); } catch (Exception e) { Na(() => Erro(e)); } }) { IsBackground = true }.Start(); }
    void Na(Action a) { try { if (!IsDisposed && IsHandleCreated) BeginInvoke(a); } catch (InvalidOperationException) { } }
    void Erro(Exception e)
    {
        string t = "O Jarvis não respondeu. Ele está aberto?"; var w = e as WebException;
        if (w != null && w.Response != null) try { using (var r = new StreamReader(w.Response.GetResponseStream(), Encoding.UTF8)) t = Convert.ToString(((Mapa)js.DeserializeObject(r.ReadToEnd()))["erro"]); } catch { }
        ocupado = false; bManda.Text = "Mandar"; lEstado.Text = t; Arruma();
    }
    HttpWebRequest Req(string url, string metodo) { var r = (HttpWebRequest)WebRequest.Create(url); r.Method = metodo; r.CookieContainer = pote; r.Proxy = null; r.Timeout = 15000; r.ReadWriteTimeout = 300000; r.ServicePoint.Expect100Continue = false; if (metodo == "POST") { r.Headers["X-Jarvis"] = "1"; r.ContentType = "application/json"; } return r; }
    HttpWebResponse Posta(string rota, Mapa c, int espera) { var r = Req(raiz + "/api/" + rota, "POST"); r.Timeout = espera; var b = Encoding.UTF8.GetBytes(js.Serialize(c)); using (var s = r.GetRequestStream()) s.Write(b, 0, b.Length); return (HttpWebResponse)r.GetResponse(); }
    void Pede(string rota, Mapa c, Action<Mapa> depois) { Fundo(() => { using (var r = Posta(rota, c, 60000)) using (var l = new StreamReader(r.GetResponseStream(), Encoding.UTF8)) { var d = js.DeserializeObject(l.ReadToEnd()) as Mapa; if (depois != null) Na(() => depois(d)); } }); }
    void Entra(string endereco)
    {
        var e = Req(endereco, "GET"); e.AllowAutoRedirect = false; using (e.GetResponse()) { }
        Mapa d; using (var r = Req(raiz + "/api/rapido", "GET").GetResponse()) using (var l = new StreamReader(r.GetResponseStream(), Encoding.UTF8)) d = (Mapa)js.DeserializeObject(l.ReadToEnd());
        Na(() =>
        {
            marcado = Convert.ToString(d["marcado"]); projetos = (object[])d["projetos"]; var o = (Mapa)d["onde"];
            lEstado.Text = !(bool)o["ia"] ? "A IA local está desligada: liga no launcher, em IA local" : marcado != "" ? "vendo o texto que você marcou" : "pergunta de fato eu pesquiso e mostro a fonte";
            SendMessage(caixa.Handle, 0x1501, (IntPtr)1, marcado != "" ? "Isso aqui tá certo? Resume? Traduz?" : "Pergunta qualquer coisa"); Arruma();
        });
    }
    void Manda()
    {
        var t = caixa.Text.Trim(); if (t == "") return; caixa.Clear(); ocupado = true; bManda.Text = "Parar"; lPedido.Text = t; texto = ""; resposta.Visible = fontes.Visible = acoes.Visible = false; lSelo.Text = ""; lEstado.Text = "Já vou"; Arruma();
        var c = new Mapa { { "texto", t }, { "conversa", conversa } }; if (marcado != "" && conversa == null) c["marcado"] = marcado;
        Fundo(() =>
        {
            Mapa fim = null; int ult = 0;
            using (var r = Posta("manda", c, 300000)) using (var l = new StreamReader(r.GetResponseStream(), Encoding.UTF8))
            {
                string linha;
                while ((linha = l.ReadLine()) != null)
                {
                    var d = (Mapa)js.DeserializeObject(linha); string q = Convert.ToString(d["t"]);
                    if (q == "conversa") conversa = Convert.ToString(d["id"]); else if (q == "etapa") { var x = Convert.ToString(d["x"]); Na(() => lEstado.Text = x); } else if (q == "limpa") texto = ""; else if (q == "fim") fim = (Mapa)d["m"];
                    else if (q == "p") { texto += Convert.ToString(d["x"]); if (Environment.TickCount - ult > 90) { ult = Environment.TickCount; var x = texto; Na(() => Mostra(x, false)); } }
                }
            }
            Na(() => { if (fim == null) throw_("O Jarvis fechou no meio da resposta."); else Acabou(fim); });
        });
    }
    void throw_(string t) { ocupado = false; bManda.Text = "Mandar"; lEstado.Text = t; Arruma(); }
    /// Negrito, título, lista e código simples viram formato; o resto do markdown some. [1] fica ciano.
    void Mostra(string md, bool pronto)
    {
        md = Regex.Replace(md.Replace("\r", ""), @"(?m)^\s*(?:```\w*|\|[\s:|-]+\|)\s*$\n?", ""); md = Regex.Replace(md, @"(?m)^\s*[-*]\s+", "•  "); md = Regex.Replace(md, @"(?m)^#{1,4}\s+(.+)$", "**$1**"); md = Regex.Replace(md, @"(?m)^>\s?", ""); md = Regex.Replace(md, @"\n{3,}", "\n\n").Trim();
        resposta.Visible = md != ""; resposta.Clear(); Font n = resposta.Font, f = Desenho.Fonte(12.5f, true), p = Desenho.Fonte(10, true);
        foreach (Match m in Regex.Matches(md, @"\*\*(?<b>[^*\n]+)\*\*|\[(?<c>\d{1,2})\]|`(?<k>[^`\n]+)`|(?<t>[^*\[`]+|[*\[`])"))
        {
            resposta.SelectionStart = resposta.TextLength; bool b = m.Groups["b"].Success, c = m.Groups["c"].Success; resposta.SelectionFont = b ? f : c ? p : n; resposta.SelectionColor = c ? Cor.Ciano : Cor.Texto;
            resposta.AppendText(b ? m.Groups["b"].Value : c ? " " + m.Groups["c"].Value : m.Groups["k"].Success ? m.Groups["k"].Value : m.Groups["t"].Value);
        }
        limpo = Regex.Replace(Regex.Replace(md, @"\s*\[\d+\]", ""), @"\*\*|`", ""); resposta.Select(0, 0); Arruma();
    }
    void Acao(string t, bool forte, Action f) { var b = new Botao { Text = t, Tipo = forte ? Botao.Estilo.Principal : Botao.Estilo.Normal, Font = Desenho.Fonte(10.5f, forte), TabStop = true }; b.Click += (s, e) => f(); acoes.Controls.Add(b); }
    void Acabou(Mapa m)
    {
        ocupado = false; bManda.Text = "Mandar"; lEstado.Text = "Esc fecha"; var x = (Mapa)m["extra"]; Func<string, object> v = n => x.ContainsKey(n) ? x[n] : null;
        foreach (var velho in fontes.Controls.Cast<Control>().ToArray()) velho.Dispose(); foreach (var velho in acoes.Controls.Cast<Control>().ToArray()) velho.Dispose();
        foreach (Mapa f in (v("fontes") as object[]) ?? new object[0])
        {
            string url = Convert.ToString(f["url"]), tr = Convert.ToString(f["trecho"]); var l = new Label { Text = f["n"] + "  " + f["titulo"] + " · " + f["site"], AutoSize = true, MaximumSize = new Size(Width - S(60), 0), Font = Desenho.Fonte(10, false), ForeColor = Calmo, BackColor = Bloco, Padding = new Padding(S(10), S(6), S(10), S(6)), Margin = new Padding(0, 0, S(8), S(8)), UseMnemonic = false, Cursor = url != "" ? Cursors.Hand : Cursors.Default };
            dica.SetToolTip(l, tr.Length > 500 ? tr.Substring(0, 500) + "…" : tr); if (url != "") l.Click += (s, e) => Pede("link", new Mapa { { "url", url } }, null); fontes.Controls.Add(l);
        }
        fontes.Visible = fontes.Controls.Count > 0;
        lSelo.Text = v("conferida") != null ? "Cada frase foi conferida na fonte" : Convert.ToString(v("aviso") ?? v("nota") ?? ""); lSelo.ForeColor = v("conferida") != null ? Color.FromArgb(127, 240, 160) : v("aviso") != null ? Color.FromArgb(255, 194, 74) : Cor.Sub;
        var cs = (v("cartoes") as object[]) ?? new object[0];
        for (int i = 0; i < cs.Length; i++)
        {
            var c = (Mapa)cs[i]; int qual = i; string tipo = Convert.ToString(c["tipo"]), est = c.ContainsKey("estado") ? Convert.ToString(c["estado"]) : ""; string rot = tipo == "memoria" ? (est == "guardada" ? "Guardado na memória: " : "Guardo na memória? ") + c["texto"] : tipo == "google" ? "" : tipo == "feito" ? c["titulo"] + ": " + c["detalhe"] : Convert.ToString(c["titulo"]);
            if (rot != "") acoes.Controls.Add(new Label { Text = rot, Font = Desenho.Fonte(11, true), ForeColor = Cor.Texto, BackColor = Preto, AutoEllipsis = true, UseMnemonic = false });
            Action<string, string> faz = (f, dito) => Pede("cartao", new Mapa { { "mensagem", Convert.ToString(m["id"]) }, { "i", qual }, { "faz", f } }, d => { var c2 = (Mapa)d["c"]; foreach (var velho in acoes.Controls.Cast<Control>().ToArray()) velho.Dispose(); acoes.Visible = false; lSelo.ForeColor = Cor.Sub; lSelo.Text = c2.ContainsKey("resultado") ? Convert.ToString(c2["resultado"]) : dito; Arruma(); });
            if (tipo == "confirma") { Acao("Confirmar", true, () => faz("sim", "Feito.")); Acao("Não", false, () => faz("nao", "Não fiz nada.")); }
            else if (tipo == "memoria" && est == "pergunta") { Acao("Guardar", true, () => faz("sim", "Guardado.")); Acao("Agora não", false, () => faz("nao", "Não guardei.")); }
            else if (tipo == "google") Acao("Procurar no Google", false, () => { faz("sim", ""); Close(); });
            else if (tipo == "memoria" || c.ContainsKey("desfaz")) Acao("Desfazer", false, () => faz("desfaz", "Desfeito."));
        }
        var tx = Convert.ToString(m["texto"]);
        if (tx != "" && v("erro") == null)
        {
            Botao cop = null; Acao("Copiar", cs.Length == 0, () => { try { Clipboard.SetText(limpo); cop.Text = "Copiado"; } catch (ExternalException) { cop.Text = "Tenta de novo"; } Arruma(); }); cop = (Botao)acoes.Controls[acoes.Controls.Count - 1];
            if (projetos.Length > 0) { Botao g = null; Acao("Guardar no projeto", false, () => { menu.Items.Clear(); foreach (Mapa p in projetos) { var pr = p; menu.Items.Add(Convert.ToString(pr["nome"]).Replace("&", "&&"), null, (s, e) => Pede("guarda", new Mapa { { "conversa", conversa }, { "projeto", pr["id"] } }, d => { g.Text = "Guardado em " + pr["nome"]; Arruma(); })); } menu.Show(g, new Point(0, g.Height + S(4))); }); g = (Botao)acoes.Controls[acoes.Controls.Count - 1]; }
        }
        acoes.Visible = acoes.Controls.Count > 0; Mostra(tx, true); caixa.Focus();
    }

    /// Só um por vez: o atalho de novo fecha o que está aberto.
    public static void Abre()
    {
        var fora = Environment.GetEnvironmentVariable("JARVIS_CHAT") ?? ""; Environment.SetEnvironmentVariable("JARVIS_CHAT", null); Uri u;
        if (!Uri.TryCreate(fora, UriKind.Absolute, out u) || u.Scheme != "http" || u.Host != "127.0.0.1") return;
        bool novo; using (var sinal = new EventWaitHandle(false, EventResetMode.AutoReset, "Local\\JarvisRapido", out novo))
        {
            if (!novo) { sinal.Set(); return; }
            var j = new Rapido(fora); new Thread(() => { sinal.WaitOne(); try { j.BeginInvoke((Action)j.Close); } catch (InvalidOperationException) { } }) { IsBackground = true }.Start(); Application.Run(j);
        }
    }
}
