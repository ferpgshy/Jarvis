// As páginas foram desenhadas num tamanho só, com posição em pontos. Aqui elas acompanham a janela: cartão, texto e campo crescem ou encolhem;
// botão, chave e ícone ficam do tamanho deles e andam junto com o lado em que estão. Guarda a medida original de cada controle, então ir e voltar não estraga nada.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Windows.Forms;

static class Fluido
{
    class Medida { public Rectangle d, posto; public int wPai, hPai; }
    static readonly ConditionalWeakTable<Control, Medida> guardadas = new ConditionalWeakTable<Control, Medida>();

    static readonly ConditionalWeakTable<Control, object> proprios = new ConditionalWeakTable<Control, object>();
    /// Este controle arruma os filhos dele sozinho, quando muda de tamanho.
    public static void Proprio(Control c) { proprios.GetOrCreateValue(c); }

    public static void Ajusta(Panel pagina, int w, int h)
    {
        Medida nada; if (pagina.Width == w && pagina.Height == h && guardadas.TryGetValue(pagina, out nada)) return;
        guardadas.GetOrCreateValue(pagina); int w0 = pagina.Width, h0 = pagina.Height; var rola = pagina.AutoScrollPosition; if (pagina.AutoScroll) pagina.AutoScrollPosition = Point.Empty;
        Anota(pagina, w0, h0); pagina.SuspendLayout(); pagina.Size = new Size(w, h); Filhos(pagina, w, h, true); pagina.ResumeLayout();
        if (pagina.AutoScroll) pagina.AutoScrollPosition = new Point(0, -rola.Y);
    }

    /// Guarda a medida de quem é novo, ou de quem o código mudou de lugar desde a última vez.
    static void Anota(Control pai, int w, int h)
    {
        foreach (Control c in pai.Controls)
        {
            Medida m; bool tem = guardadas.TryGetValue(c, out m);
            if (!tem) { m = guardadas.GetOrCreateValue(c); m.d = c.Bounds; m.wPai = w; m.hPai = h; }
            else if (c.Bounds != m.posto)
            {
                if (c.Left == m.posto.Left && c.Width == m.posto.Width) { m.d = new Rectangle(m.d.X, c.Top, m.d.Width, c.Height); m.hPai = h; }
                else { m.d = c.Bounds; m.wPai = w; m.hPai = h; }
            }
            m.posto = c.Bounds; object p; if (!proprios.TryGetValue(c, out p)) Anota(c, c.Width, c.Height);
        }
    }
    static readonly float dpi = MedeDpi();
    static float MedeDpi() { using (var g = Graphics.FromHwnd(IntPtr.Zero)) return g.DpiX / 96f; }
    /// Quem não estica: ícone, chave, botão de tamanho normal e aquelas etiquetas curtinhas (Ganha, Perde).
    static bool Firme(Control c, int w, int wPai) { return c is Chave || c is Marca || c is Orbe || c is NucleoVivo || c is PictureBox || c is Inicial || c is CheckBox || w <= 60 * dpi || ((c is Botao || c is ComboBox) && w < 220 * dpi) || ((c is TextBox || c is NumericUpDown) && w < 130 * dpi); }

    static void Filhos(Control pai, int w, int h, bool pagina)
    {
        var todos = new List<KeyValuePair<Control, Medida>>(); foreach (Control c in pai.Controls) { Medida m; if (guardadas.TryGetValue(c, out m)) todos.Add(new KeyValuePair<Control, Medida>(c, m)); }
        foreach (var p in todos)
        {
            Control c = p.Key; Medida m = p.Value; int w0 = m.wPai, extra = w - w0, x1 = m.d.Left, x2 = m.d.Right;
            if (extra != 0)
            {
                var linha = todos.Where(o => o.Value.wPai == w0 && o.Value.d.Top < m.d.Bottom && o.Value.d.Bottom > m.d.Top).ToList();
                var firmes = linha.Where(o => Firme(o.Key, o.Value.d.Width, w0)).Select(o => o.Value.d).ToList(); var moles = linha.Where(o => !Firme(o.Key, o.Value.d.Width, w0)).Select(o => o.Value.d).ToList();
                x1 = Leva(x1, w0, extra, firmes, moles); x2 = Leva(x2, w0, extra, firmes, moles); if (Firme(c, m.d.Width, w0)) x2 = x1 + m.d.Width;
            }
            int y = m.d.Top, a = m.d.Height, sobe = h - m.hPai;  // na altura, só cresce quem já ia até o pé: a lista, o texto comprido
            if (sobe != 0 && !(pai is ScrollableControl && ((ScrollableControl)pai).AutoScroll))
            {
                bool noPe = m.d.Bottom >= m.hPai - (pagina ? m.hPai * 0.015 : m.hPai * 0.28);
                if (noPe && !Firme(c, m.d.Width, w0) && !(c is Botao) && a > m.hPai * (pagina ? 0.2 : 0.5)) a = Math.Max(a / 2, a + sobe); else if (!pagina && m.d.Top > m.hPai / 2) y += sobe;
            }
            int la = c.Width, aa = c.Height; var novo = new Rectangle(x1, y, Math.Max(1, x2 - x1), Math.Max(1, a)); if (c.Bounds != novo) c.Bounds = novo; m.posto = c.Bounds;
            object proprio; if (c.Controls.Count > 0 && !proprios.TryGetValue(c, out proprio) && (c.Width != la || c.Height != aa)) Filhos(c, c.Width, c.Height, false);
        }
    }
    /// Pra onde vai o ponto x quando a linha ganha (ou perde) espaço: a diferença é dividida só entre o que estica.
    static int Leva(int x, int w, int extra, List<Rectangle> firmes, List<Rectangle> moles)
    {
        var cortes = firmes.Concat(moles).SelectMany(r => new[] { r.Left, r.Right }).Concat(new[] { 0, w }).Where(v => v >= 0 && v <= w).Distinct().OrderBy(v => v).ToList();
        Func<List<Rectangle>, int, int, bool> cobre = (l, a, b) => l.Any(r => r.Left <= a && r.Right >= b); double total = 0, antes = 0;
        for (int i = 0; i + 1 < cortes.Count; i++)
        {
            int a = cortes[i], b = cortes[i + 1]; if (cobre(firmes, a, b)) continue;
            if (!cobre(moles, a, b) && b - a <= 26 * dpi) continue;  // vão pequeno é o respiro entre um e outro: não muda
            total += b - a; if (x > a) antes += Math.Min(x, b) - a;
        }
        if (total < 1) return x;
        return x + (int)Math.Round(extra * antes / total);
    }

    /// Pro teste: textos que não couberam no espaço deles.
    public static IEnumerable<string> Apertados(Control pai)
    {
        foreach (Control c in pai.Controls)
        {
            if (!c.Visible) continue; var l = c as Label;
            if (l != null && l.Text.Length > 0) { var t = TextRenderer.MeasureText(l.Text, l.Font, new Size(l.Width, 9999), TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix); if (t.Height > l.Height + 3 || t.Width > l.Width + 3) yield return l.Width + "x" + l.Height + " pede " + t.Width + "x" + t.Height + ": " + l.Text.Replace("\n", " / "); }
            var b = c as Botao; if (b != null && b.Text.Length > 0 && TextRenderer.MeasureText(b.Text, b.Font).Width > b.Width + 2) yield return "botão " + b.Width + ": " + b.Text;
            if (c.Right > pai.Width + 2 && !(pai is ScrollableControl && ((ScrollableControl)pai).AutoScroll)) yield return "sai pela direita: " + c.GetType().Name + " " + c.Text;
            foreach (var x in Apertados(c)) yield return x;
        }
    }
}
