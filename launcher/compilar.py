"""Compila o Jarvis-Launcher.exe com o csc.exe do próprio Windows (.NET Framework 4.x). A versão vem do versao.py e a lista de IAs, do modelos_ia.py (um lugar só).
Uso: python launcher/compilar.py [--versao X.Y.Z] (a opção só serve pra testar atualização)"""
import ast, json, pathlib, re, subprocess, sys, hashlib
AQUI = pathlib.Path(__file__).resolve().parent; RAIZ = AQUI.parent
versao = sys.argv[sys.argv.index("--versao") + 1] if "--versao" in sys.argv else re.search(r'VERSAO\s*=\s*"([\d.]+)"', (RAIZ / "versao.py").read_text(encoding="utf-8")).group(1)
n = (versao.split(".") + ["0", "0", "0"])[:4]
(AQUI / "Versao.cs").write_text(f'''// gerado pelo compilar.py a partir do versao.py: não edite à mão
using System.Reflection;
[assembly: AssemblyTitle("Jarvis-Launcher")] [assembly: AssemblyProduct("Jarvis")] [assembly: AssemblyCompany("Jarvis")]
[assembly: AssemblyVersion("{".".join(n)}")] [assembly: AssemblyFileVersion("{".".join(n)}")] [assembly: AssemblyInformationalVersion("{versao}")]
static class Versao {{ public const string TEXTO = "{versao}"; }}
''', encoding="utf-8")
def lista_de_ias():
    """O ListaIAs.cs sai do modelos_ia.py, lido como texto: aqui não precisa ter as bibliotecas do Jarvis."""
    v = {}
    for n in ast.parse((RAIZ / "modelos_ia.py").read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("MODELOS", "TESTADAS", "LISTAS"): v[n.targets[0].id] = ast.literal_eval(n.value)
    q = lambda x: json.dumps(x, ensure_ascii=False); partes = lambda xs: "new string[] { " + ", ".join(q(x) for x in sorted(xs)) + " }"
    ias = ",\n".join(f'        new ModeloIA {{ Id = {q(m["id"])}, Nome = {q(m["nome"])}, Feita = {q(m["feita"])}, Lema = {q(m["lema"])}, GB = {m["gb"]}, Mem = {m["mem"]}, Notas = {q(m["notas"])}, Ganha = {q(m["ganha"])}, Perde = {q(m["perde"])}'
                     + (f', Testada = {partes(v["TESTADAS"][m["id"]])}' if m["id"] in v["TESTADAS"] else "") + " }" for m in v["MODELOS"])
    return f"""// gerado pelo compilar.py a partir do modelos_ia.py: não edite à mão
static partial class IAs
{{
    public static readonly ModeloIA[] Todas =
    {{
{ias}
    }};
    static readonly string[] LISTAS = {partes(v["LISTAS"])};  // a própria lista de partes de cada uma, que o Ollama novo anota junto
}}
"""
(AQUI / "ListaIAs.cs").write_text(lista_de_ias(), encoding="utf-8")
(AQUI / "app.manifest").write_text('''<?xml version="1.0" encoding="utf-8"?>
<assembly manifestVersion="1.0" xmlns="urn:schemas-microsoft-com:asm.v1">
  <assemblyIdentity version="1.0.0.0" name="Jarvis.Launcher"/>
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v2"><security><requestedPrivileges xmlns="urn:schemas-microsoft-com:asm.v3"><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application><supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application></compatibility>
  <application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings><dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware></windowsSettings></application>
</assembly>''', encoding="utf-8")
csc = pathlib.Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
saida = RAIZ / "dist" / "Jarvis-Launcher.exe"; saida.parent.mkdir(exist_ok=True)
refs = ["System.dll", "System.Core.dll", "System.Drawing.dll", "System.Windows.Forms.dll", "System.IO.Compression.dll", "System.IO.Compression.FileSystem.dll", "System.Management.dll", "System.Web.Extensions.dll", "System.Security.dll", "Microsoft.CSharp.dll"]
cmd = [str(csc), "/nologo", "/target:winexe", "/optimize+", "/codepage:65001", f"/win32icon:{AQUI / 'Jarvis.ico'}", f"/resource:{AQUI / 'Jarvis.ico'},Jarvis.ico", f"/win32manifest:{AQUI / 'app.manifest'}", f"/out:{saida}"] + [f"/r:{r}" for r in refs] + [str(AQUI / f) for f in ("Versao.cs", "Nucleo.cs", "ListaIAs.cs", "Modelos.cs", "Jogos.cs", "Clipes.cs", "Desempenho.cs", "Conta.cs", "Guardado.cs", "Rapido.cs", "JanelaChat.cs", "Moldura.cs", "Fluido.cs", "Janela.cs")]
r = subprocess.run(cmd, capture_output=True, text=True, encoding="cp850", errors="replace")
print(r.stdout.strip() or "compilou sem avisos")
if r.returncode: sys.exit(r.returncode)
sha = hashlib.sha256(saida.read_bytes()).hexdigest().upper()
print(f"{saida} | versão {versao} | {saida.stat().st_size // 1024} KB | SHA-256 {sha}")
