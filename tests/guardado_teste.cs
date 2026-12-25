// Um PC de mentira pro test_guardado.py: roda o código de verdade do launcher (Guardado.cs e Conta.cs) numa pasta de teste. Cada comando responde uma linha de JSON.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;
static class GuardadoTeste
{
    static void Main(string[] a)
    {
        Console.OutputEncoding = new UTF8Encoding(false); System.Net.WebRequest.DefaultWebProxy = null; var js = new JavaScriptSerializer(); Dictionary<string, object> v; Dictionary<string, Guardado.Situacao> s = null; Func<int, string[]> l = i => a.Length > i && a[i].Length > 0 ? a[i].Split(',') : null;
        if (a[0] == "zoom") { Console.WriteLine(js.Serialize(a.Skip(1).Select(x => { var p = x.Split('|'); return PainelChat.Passo(double.Parse(p[0], System.Globalization.CultureInfo.InvariantCulture), (System.Windows.Forms.Keys)Enum.Parse(typeof(System.Windows.Forms.Keys), p[1])); }).ToArray())); return; }
        if (a[0] == "ia")  // troca a IA de verdade (a[2]: para depois de tantos segundos). O Ollama precisa estar numa pasta de teste
        {
            string erro = null; var msgs = new List<string>(); if (a.Length > 2) new System.Threading.Timer(x => N.ParaDeBaixar(), null, int.Parse(a[2]) * 1000, -1);
            try { N.InstalarIA(m => { if (msgs.LastOrDefault() != m) msgs.Add(m); }, x => { }, a[1]); } catch (OperationCanceledException) { erro = "parou"; } catch (Exception e) { erro = e.Message; }
            Console.WriteLine(js.Serialize(new { erro, atual = N.ModeloAtual(), msgs })); return;
        }
        if (a[0] == "testada") { Console.WriteLine(js.Serialize(IAs.EhATestada(a[1], a[2]))); return; }
        if (a[0] == "limpa") { Console.WriteLine(js.Serialize(Math.Round(N.LimparSobras() * 1e9))); return; }
        if (a[0] == "novo") { ContaPC.Pede("pc-novo", null, new Dictionary<string, object> { { "nome", ContaPC.NomePC } }, out v); ContaPC.Guarda(new Dictionary<string, object> { { "segredo", v["segredo"] } }); Console.WriteLine(js.Serialize(v["codigo"])); return; }
        if (a[0] == "liga" || a[0] == "desliga") { foreach (var g in l(1)) Guardado.Escolhe(g, a[0] == "liga"); }
        if (a[0] == "esquece") { ContaPC.Esquece(); Console.WriteLine("0"); return; }
        int r = Guardado.EmDia(out s, a[0] == "traz" ? l(1) : null, a[0] == "daqui" ? l(1) : null); Console.WriteLine(js.Serialize(new { r, s, algum = Guardado.Algum() }));
    }
}
