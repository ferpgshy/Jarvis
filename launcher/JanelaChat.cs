// O chat mora dentro da janela do Jarvis: este painel é a página "Chat" do menu, com a página do chat dentro (WebView2, que já vem com o
// Windows 11 e com o Edge). Sem WebView2 no PC, o Jarvis abre do jeito antigo, numa janela do Edge. As interfaces abaixo são as públicas do
// WebView2: a ordem dos métodos é o contrato.
using System;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

static class WV
{
    [StructLayout(LayoutKind.Sequential)] public struct Ficha { public long v; }
    [StructLayout(LayoutKind.Sequential)] public struct Caixa { public int l, t, r, b; }

    [ComImport, Guid("4e8a3389-c9d8-4bd2-b6b5-124fee6cc14d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IAmbientePronto { void Invoke(int erro, IAmbiente a); }
    [ComImport, Guid("6c4819f3-c9b7-4260-8127-c9f5bde7f68c"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IControlePronto { void Invoke(int erro, IControle c); }
    [ComImport, Guid("57213f19-00e6-49fa-8e07-898ea01ecbd2"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IRecado { void Invoke(IPagina p, IRecadoArgs a); }
    [ComImport, Guid("0f99a40c-e962-4207-9e92-e3d542eff849"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IRecadoArgs { [return: MarshalAs(UnmanagedType.LPWStr)] string Origem(); [return: MarshalAs(UnmanagedType.LPWStr)] string Json(); [return: MarshalAs(UnmanagedType.LPWStr)] string Texto(); }
    [ComImport, Guid("9adbe429-f36d-432b-9ddc-f8881fbd76e3"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IVaiNavegar { void Invoke(IPagina p, IVaiNavegarArgs a); }
    [ComImport, Guid("5b495469-e119-438a-9b18-7604f25f2e49"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IVaiNavegarArgs { [return: MarshalAs(UnmanagedType.LPWStr)] string Uri(); int DaPessoa(); int Redirecionado(); IntPtr Cabecalhos(); int GetCancela(); void Cancela(int v); }
    [ComImport, Guid("d4c185fe-c81c-4989-97af-2d3fa7ab5651"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IJanelaNova { void Invoke(IPagina p, IJanelaNovaArgs a); }
    [ComImport, Guid("34acb11c-fc37-4418-9132-f9c21d1eafb9"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IJanelaNovaArgs { [return: MarshalAs(UnmanagedType.LPWStr)] string Uri(); void PoeJanela(IPagina p); IPagina Janela(); void Tratei(int v); }
    [ComImport, Guid("79e0aea4-990b-42d9-aa1d-0fcc2e5bc7f1"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface ICaiu { void Invoke(IPagina p, ICaiuArgs a); }
    [ComImport, Guid("8155a9a4-1474-4a86-8cae-151b0fa6b8ca"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface ICaiuArgs { int Tipo(); }
    [StructLayout(LayoutKind.Sequential)] public struct TeclaFisica { public uint vezes, codigo; public int estendida, alt, estava, soltou; }
    [ComImport, Guid("b29c7e28-fa79-41a8-8e44-65811c76dcb2"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface ITeclou { void Invoke(IControle c, ITeclouArgs a); }
    [ComImport, Guid("9f760f8a-fb79-42be-9990-7b56900fa9c7"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface ITeclouArgs { int Tipo(); uint Tecla(); int LParam(); TeclaFisica Fisica(); int GetTratei(); void Tratei(int v); }
    [ComImport, Guid("b52d71d6-c4df-4543-a90c-64a3e60f38cb"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IZoomMudou { void Invoke(IControle c, IntPtr a); }

    [ComImport, Guid("b96d755e-0319-4e92-a296-23436f46a1fc"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IAmbiente { void CriaControle(IntPtr janela, IControlePronto p); }
    [ComImport, Guid("4d00c0d1-9434-4eb6-8078-8697a560334f"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IControle
    {
        int GetVisivel(); void Visivel(int v); Caixa GetLugar(); void Lugar(Caixa c); double GetZoom(); void Zoom(double z); void AoMudarZoom(IZoomMudou h, out Ficha f); void _b(Ficha f); void LugarEZoom(Caixa c, double z); void Foco(int motivo);
        void _c(IntPtr h, out Ficha f); void _d(Ficha f); void _e(IntPtr h, out Ficha f); void _f(Ficha f); void _g(IntPtr h, out Ficha f); void _h(Ficha f); void AoTeclar(ITeclou h, out Ficha f); void _j(Ficha f);
        IntPtr GetMae(); void Mae(IntPtr h); void MaeMexeu(); void Fecha(); IPagina Pagina();
    }
    [ComImport, Guid("76eceacb-0462-4d94-ac83-423a6793775e"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPagina
    {
        IAjustes Ajustes(); [return: MarshalAs(UnmanagedType.LPWStr)] string Endereco(); void Vai([MarshalAs(UnmanagedType.LPWStr)] string uri); void VaiTexto([MarshalAs(UnmanagedType.LPWStr)] string html);
        void AoNavegar(IVaiNavegar h, out Ficha f); void _a(Ficha f); void _b(IntPtr h, out Ficha f); void _c(Ficha f); void _d(IntPtr h, out Ficha f); void _e(Ficha f); void _f(IntPtr h, out Ficha f); void _g(Ficha f); void _h(IntPtr h, out Ficha f); void _i(Ficha f);
        void AoNavegarQuadro(IVaiNavegar h, out Ficha f); void _j(Ficha f); void _k(IntPtr h, out Ficha f); void _l(Ficha f); void _m(IntPtr h, out Ficha f); void _n(Ficha f); void _o(IntPtr h, out Ficha f); void _p(Ficha f);
        void AoCair(ICaiu h, out Ficha f); void _q(Ficha f); void _r(IntPtr js, IntPtr h); void _s(IntPtr id); void _t(IntPtr js, IntPtr h); void _u(int formato, IntPtr s, IntPtr h); void Recarrega(); void _v(IntPtr json);
        void Fala([MarshalAs(UnmanagedType.LPWStr)] string t); void AoFalar(IRecado h, out Ficha f); void _w(Ficha f); void _x(IntPtr m, IntPtr p, IntPtr h); uint Processo(); int _y(); int _z(); void _1(); void _2(); IntPtr _3(IntPtr n); void _4();
        void AoAbrirJanela(IJanelaNova h, out Ficha f);
    }
    // Ajustes3 herda de Ajustes2 e Ajustes: no contrato, os métodos de todos vêm em fila
    [ComImport, Guid("e562e4f0-d7fa-43ac-8d71-c05150499f00"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IAjustes { }
    [ComImport, Guid("fdb5ab74-af33-4854-84f0-0a631deb5eba"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IAjustes3
    {
        int _a(); void Script(int v); int _b(); void Recados(int v); int _c(); void Dialogos(int v); int _d(); void BarraDeStatus(int v); int _e(); void DevTools(int v); int _f(); void MenuDoNavegador(int v); int _g(); void Objetos(int v); int _h(); void ZoomNaRoda(int v); int _i(); void PaginaDeErro(int v);
        IntPtr _j(); void _k(IntPtr ua); int _l(); void AtalhosDoNavegador(int v);
    }

    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Cria([MarshalAs(UnmanagedType.I1)] bool confere, int tipo, [MarshalAs(UnmanagedType.LPWStr)] string perfil, IntPtr opcoes, IAmbientePronto pronto);
    [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryEx(string f, IntPtr z, uint modo);
    [DllImport("kernel32", CharSet = CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr m, string n);

    /// A pasta da versão instalada do WebView2 (null: este PC não tem).
    static string Motor()
    {
        string arq = Environment.GetEnvironmentVariable("PROCESSOR_ARCHITECTURE") ?? "AMD64"; arq = arq == "ARM64" ? "arm64" : IntPtr.Size == 8 ? "x64" : "x86"; const string ID = @"Microsoft\EdgeUpdate\ClientState\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}";
        foreach (var k in new[] { RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry32), RegistryKey.OpenBaseKey(RegistryHive.CurrentUser, RegistryView.Default) })
            using (k) using (var c = k.OpenSubKey(@"SOFTWARE\" + ID))
            {
                var p = c == null ? null : c.GetValue("EBWebView") as string; if (string.IsNullOrEmpty(p)) continue;
                p = Path.Combine(p, @"EBWebView\" + arq + @"\EmbeddedBrowserWebView.dll"); if (File.Exists(p)) return p;
            }
        return null;
    }
    public static bool Tem() { return Environment.GetEnvironmentVariable("JARVIS_SEM_WEBVIEW") == null && Motor() != null; }  // a variável é só pros testes
    public static void Ambiente(string perfil, IAmbientePronto pronto)
    {
        var m = LoadLibraryEx(Motor(), IntPtr.Zero, 0x1100); if (m == IntPtr.Zero) throw new System.ComponentModel.Win32Exception();
        var f = GetProcAddress(m, "CreateWebViewEnvironmentWithOptionsInternal"); if (f == IntPtr.Zero) throw new EntryPointNotFoundException("WebView2");
        Marshal.ThrowExceptionForHR(((Cria)Marshal.GetDelegateForFunctionPointer(f, typeof(Cria)))(true, 0, perfil, IntPtr.Zero, pronto));
    }
}

/// Página "Chat" do menu. Carrega na primeira vez que a pessoa abre e fica viva enquanto a janela estiver aberta: trocar de página não perde nada.
class PainelChat : Panel, WV.IAmbientePronto, WV.IControlePronto, WV.IRecado, WV.IVaiNavegar, WV.IJanelaNova, WV.ICaiu, WV.ITeclou, WV.IZoomMudou
{
    public Action<string> Recado = t => { }; public Action Mudou = () => { }; public Action<string> Botao = t => { };  // o que a página pede, quando ela carrega ou cai, e o clique no botão do aviso
    public bool Pronto { get { return pagina != null && falou; } }
    string endereco, raiz; readonly string pasta; WV.IControle controle; WV.IPagina pagina; bool falou, criando; readonly Label aviso; readonly Botao botao; readonly float k;

    public PainelChat(string pasta, float k)
    {
        this.pasta = pasta; this.k = k; BackColor = Cor.Fundo; Visible = false;
        aviso = new Label { AutoSize = false, TextAlign = ContentAlignment.MiddleCenter, Font = Desenho.Fonte(12, false), ForeColor = Cor.Sub, BackColor = Cor.Fundo, UseMnemonic = false }; Controls.Add(aviso);
        botao = new Botao { Font = Desenho.Fonte(10, true), Tipo = global::Botao.Estilo.Principal, Visible = false }; Controls.Add(botao); botao.Click += (s, e) => Botao(botao.Text);
        Resize += (s, e) => Encaixa(); VisibleChanged += (s, e) => { Encaixa(); if (Visible) Foco(); };
    }
    /// O que aparece enquanto a página não carregou. botao vazio: só o texto.
    public void Avisa(string t, string b = "") { aviso.Text = t; botao.Text = b; Encaixa(); }

    /// Abre (ou troca) o endereço. Só o próprio Jarvis, neste PC, com um convite de uso único.
    public void Abre(string url)
    {
        endereco = url; raiz = new Uri(url).GetLeftPart(UriPartial.Authority) + "/"; falou = false;
        if (pagina != null) { try { pagina.Vai(endereco); return; } catch (COMException) { Solta(); } }
        if (criando) return; criando = true;
        try { Directory.CreateDirectory(pasta); Environment.SetEnvironmentVariable("WEBVIEW2_DEFAULT_BACKGROUND_COLOR", "0xFF0B0B0D"); WV.Ambiente(Path.Combine(pasta, "janela_wv"), this); } catch (Exception x) { Falhou(x); }  // a cor: sem clarão branco ao abrir
    }
    void Falhou(Exception e) { N.Log("chat: " + e.GetType().Name + " " + e.Message); Solta(); Avisa("O chat não abriu aqui dentro.", "Abrir pelo Edge"); Mudou(); }
    public void Solta() { try { if (controle != null) controle.Fecha(); } catch (COMException) { } catch (InvalidComObjectException) { } controle = null; pagina = null; falou = criando = false; }
    /// Em que conversa a pessoa estava (o pedaço depois do #), pra voltar nela.
    public string Onde() { try { var u = pagina == null ? "" : pagina.Endereco(); int i = u.IndexOf('#'); var r = i < 0 ? "" : u.Substring(i + 1); return System.Text.RegularExpressions.Regex.IsMatch(r, @"^(?:c\d+|p\d+|memoria|conhecer|ferramentas|remoto|code)$") ? r : ""; } catch (COMException) { return ""; } }
    public void Diz(string t) { if (Pronto) try { pagina.Fala(t); } catch (COMException) { } }
    public void Foco() { if (controle != null && Visible) try { controle.Foco(0); } catch (COMException) { } catch (ArgumentException) { } }
    public void Mexeu() { if (controle != null) try { controle.MaeMexeu(); } catch (COMException) { } }
    void Encaixa()
    {
        int w = Math.Min(Width, (int)(460 * k)), h = (int)(56 * k), y = Height / 2 - h; aviso.Bounds = new Rectangle((Width - w) / 2, y, w, h); botao.Bounds = new Rectangle((Width - (int)(220 * k)) / 2, y + h + (int)(8 * k), (int)(220 * k), (int)(42 * k));
        aviso.Visible = !falou; botao.Visible = !falou && botao.Text.Length > 0;  // com a página no ar, o aviso sai de cima dela
        if (controle == null) return; bool ve = Visible && falou && Width > 0 && Height > 0;
        try { if (ve) controle.Lugar(new WV.Caixa { l = 0, t = 0, r = Width, b = Height }); controle.Visivel(ve ? 1 : 0); } catch (COMException) { }
    }

    // ---------- zoom: Ctrl + e Ctrl -, como em qualquer navegador. Ctrl 0 volta ao normal, e da próxima vez ela abre do jeito que ficou ----------
    static readonly double[] ZOOMS = { 0.5, 0.67, 0.75, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3 }; double zoom = 1; string ArqZoom { get { return Path.Combine(pasta, "zoom.txt"); } }
    /// O zoom depois desta tecla. 0: não é tecla de zoom.
    public static double Passo(double z, Keys t)
    {
        if ((t & Keys.Modifiers & ~Keys.Shift) != Keys.Control) return 0;  // o AltGr chega como Ctrl + Alt, e aí a pessoa está escrevendo
        switch (t & Keys.KeyCode)
        {
            case Keys.Oemplus: case Keys.Add: return ZOOMS.Where(x => x > z + 0.005).DefaultIfEmpty(z).First();
            case Keys.OemMinus: case Keys.Subtract: return ZOOMS.Where(x => x < z - 0.005).DefaultIfEmpty(z).Last();
            case Keys.D0: case Keys.NumPad0: return 1;
        }
        return 0;
    }
    public bool Tecla(Keys t) { double z = Passo(zoom, t); if (z == 0 || controle == null) return false; if (z != zoom) { zoom = z; PoeZoom(); } return true; }
    void PoeZoom() { try { controle.Zoom(zoom); File.WriteAllText(ArqZoom, zoom.ToString(CultureInfo.InvariantCulture)); } catch (COMException) { } catch (IOException) { } catch (UnauthorizedAccessException) { } }
    void LeZoom() { double z; try { if (File.Exists(ArqZoom) && double.TryParse(File.ReadAllText(ArqZoom), NumberStyles.Float, CultureInfo.InvariantCulture, out z) && z >= ZOOMS[0] && z <= ZOOMS.Last()) zoom = z; } catch (IOException) { } catch (UnauthorizedAccessException) { } if (zoom != 1) PoeZoom(); }
    void WV.ITeclou.Invoke(WV.IControle c, WV.ITeclouArgs a) { var t = (Keys)a.Tecla() | ModifierKeys; if (Passo(zoom, t) == 0) return; a.Tratei(1); if (a.Tipo() == 0) BeginInvoke((Action)(() => Tecla(t))); }  // vale também com o cursor dentro da prévia do Code
    void WV.IZoomMudou.Invoke(WV.IControle c, IntPtr a) { BeginInvoke((Action)(() => { try { double z = controle == null ? 0 : Math.Round(controle.GetZoom(), 3); if (z < ZOOMS[0] || z > ZOOMS.Last() || Math.Abs(z - zoom) < 0.005) return; zoom = z; PoeZoom(); } catch (COMException) { } })); }  // mudou pela rodinha do mouse: o teclado segue daí

    // ---------- a página ----------
    void WV.IAmbientePronto.Invoke(int erro, WV.IAmbiente a) { if (IsDisposed) return; if (erro < 0 || a == null) { Falhou(new COMException("ambiente", erro)); return; } try { a.CriaControle(Handle, this); } catch (Exception x) { Falhou(x); } }
    void WV.IControlePronto.Invoke(int erro, WV.IControle c)
    {
        criando = false; if (IsDisposed) return; if (erro < 0 || c == null) { Falhou(new COMException("controle", erro)); return; }
        try
        {
            controle = c; pagina = c.Pagina(); var a = (WV.IAjustes3)pagina.Ajustes(); bool teste = Environment.GetEnvironmentVariable("JARVIS_CHAT_TESTE") == "1";
            a.MenuDoNavegador(0); a.AtalhosDoNavegador(0); a.BarraDeStatus(0); a.Objetos(0); a.DevTools(teste ? 1 : 0);
            WV.Ficha f; pagina.AoNavegar(this, out f); pagina.AoNavegarQuadro(new Quadro(), out f); pagina.AoAbrirJanela(this, out f); pagina.AoFalar(this, out f); pagina.AoCair(this, out f); LeZoom(); controle.AoTeclar(this, out f); controle.AoMudarZoom(this, out f);
            controle.Lugar(new WV.Caixa { l = 0, t = 0, r = Math.Max(1, Width), b = Math.Max(1, Height) }); Encaixa(); pagina.Vai(endereco);
        }
        catch (Exception x) { Falhou(x); }
    }
    void WV.IVaiNavegar.Invoke(WV.IPagina p, WV.IVaiNavegarArgs a) { if (!a.Uri().StartsWith(raiz, StringComparison.Ordinal)) a.Cancela(1); }  // aqui só abre o chat
    /// O quadro da prévia do Code. Qual endereço cabe nele quem diz é a página do chat (frame-src: só localhost); aqui para o que abriria outro programa ou um arquivo do PC.
    class Quadro : WV.IVaiNavegar { void WV.IVaiNavegar.Invoke(WV.IPagina p, WV.IVaiNavegarArgs a) { if (!System.Text.RegularExpressions.Regex.IsMatch(a.Uri(), "^(?:https?|about|data|blob):", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) a.Cancela(1); } }
    void WV.IJanelaNova.Invoke(WV.IPagina p, WV.IJanelaNovaArgs a) { a.Tratei(1); }
    void WV.ICaiu.Invoke(WV.IPagina p, WV.ICaiuArgs a) { int t = a.Tipo(); N.Log("chat: a página caiu " + t); BeginInvoke((Action)(() => { if (t == 0) { Solta(); Avisa("O chat parou de responder.", "Abrir de novo"); Encaixa(); Mudou(); } else if (t == 1 && pagina != null) try { pagina.Recarrega(); } catch (COMException) { } })); }
    void WV.IRecado.Invoke(WV.IPagina p, WV.IRecadoArgs a)
    {
        string t; try { if (!a.Origem().StartsWith(raiz, StringComparison.Ordinal)) return; t = a.Texto(); } catch (ArgumentException) { return; }
        BeginInvoke((Action)(() => { if (t == "oi") { falou = true; Encaixa(); Foco(); Mudou(); } else Recado(t); }));
    }
}
