# Abre o launcher de verdade numa área de trabalho escondida, com dados de mentira, e tira print de cada tela. Quem chama é o prints_launcher.py.
param([string]$Raiz, [string]$Saida, [string]$Versao, [string]$Projeto)
$rt = "$Raiz\runtime\python"; New-Item -ItemType Directory -Force $rt, "$Raiz\app", "$Raiz\modelos\parakeet" | Out-Null
Copy-Item "$env:LOCALAPPDATA\Jarvis\runtime\python\pythonw.exe" $rt; Copy-Item "$Projeto\falas_clipe.json", "$Projeto\config.padrao.json", "$Projeto\CHANGELOG.md" "$Raiz\app"
"VERSAO = `"$Versao`"" | Out-File -Encoding ascii "$Raiz\app\versao.py"; 'ok' | Out-File -Encoding ascii "$Raiz\modelos\parakeet\ok"; 'x' | Out-File -Encoding ascii "$Raiz\dados\voz_dono.npz"
'{"tem": ["medal","nvidia","amd","xbox","steam"], "abertos": ["medal","steam"], "favorito": "medal", "no_app": {"clipar": "alt+f8", "gravar": "alt+f7", "marcar": "f8"}, "desligados": []}' | Out-File -Encoding ascii "$rt\r.json"
Add-Type -TypeDefinition 'using System; class P { static void Main() { Console.WriteLine("CLIPES " + System.IO.File.ReadAllText(System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "r.json"))); } }' -OutputAssembly "$rt\python.exe" -OutputType ConsoleApplication
$oll = "$Raiz\ollama\manifests\registry.ollama.ai\library\qwen3.5"; New-Item -ItemType Directory -Force $oll | Out-Null; '{}' | Out-File -Encoding ascii "$oll\4b"; $env:JARVIS_LAUNCHER_OLLAMA = "$Raiz\ollama"  # no print, a IA instalada é sempre a padrão, e não a que você usa
$env:JARVIS_LAUNCHER_RAIZ = $Raiz; $env:JARVIS_LAUNCHER_PRINT = '1'; $env:JARVIS_LAUNCHER_PC = 'PC-DA-ANA'; $env:JARVIS_LAUNCHER_TRAVA = 'Local\JarvisTestePrints';  $env:JARVIS_LAUNCHER_EVENTO = 'Prints'; $exe = "$Projeto\dist\Jarvis-Launcher.exe"
foreach ($p in 'discord', 'spotify', 'ar', 'conta') { & "$PSScriptRoot\print_escondido.ps1" -Exe $exe -Argumentos "/$p" -Segundos 5 -Saida "$Saida\$p.png" }
'{}' | Out-File -Encoding ascii "$Raiz\dados\discord_token.json"; '{}' | Out-File -Encoding ascii "$Raiz\dados\spotify_token.json"
$m = New-Object Threading.Mutex($true, 'Local\JarvisTestePrints')
foreach ($p in 'inicio', 'conexoes', 'clipes', 'config', 'ia') { & "$PSScriptRoot\print_escondido.ps1" -Exe $exe -Argumentos "/$p" -Segundos 7 -Saida "$Saida\$p.png" }
$m.ReleaseMutex(); $m.Dispose()
