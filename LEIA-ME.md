# Jarvis

Fala **"Ei Jarvis"** (do jeito brasileiro mesmo, "djárvis"), espera o bip e manda o comando. Só "Jarvis" sozinho não ativa.

## Instalar
Baixe o `Jarvis-Launcher.exe` (link no README ou em https://ei-jarvis.vercel.app), dê dois cliques e clique em **Instalar o Jarvis**. Ele baixa tudo sozinho e cria o atalho "Jarvis". Pelo launcher também dá pra calibrar a voz, conectar o Spotify, instalar a IA local e desinstalar.

## Spotify dando play sozinho (precisa de Premium)
1. Entra em https://developer.spotify.com/dashboard e cria um app.
2. Em Redirect URI coloca exatamente `http://127.0.0.1:8888/callback` e marca Web API.
3. Copia o Client ID pro `spotify_client_id` do `config.json`.
4. No primeiro "toca tal música" abre o navegador pra você autorizar.

## Cérebro (pedidos fora do padrão)
No `config.json`, campo `cerebro`:
- `claude`: usa o teu plano. Instala com `npm install -g @anthropic-ai/claude-code`, roda `claude` uma vez e faz login.
- `local`: 100% offline. Instala o Ollama e roda `ollama pull qwen3.5:4b`. Roda só na CPU e RAM, zero VRAM.
- `nenhum`: só os comandos prontos.

Em `niveis` você escolhe modelo e esforço de cada nível. "Pensa bem" no pedido força o nível 3, "rapidinho" força o 1.
`limite_chamadas_dia` trava o gasto.

## Iniciar com o Windows
Win+R, digita `shell:startup` e cola ali um atalho do `jarvis.bat`.

## Se errar
- Não ativa ou ativa sozinho: roda `jarvis.bat --calibrar`, fala "Ei Jarvis" umas 6 vezes (com e sem música) e ele sugere a `sensibilidade` certa pra sua voz. Padrão: 0.3.
- Música alta por cima é o que mais atrapalha. Falar "Rêi Djárvis", com o h puxado do inglês, é o jeito que ele mais reconhece.
- Quando ele quase ouve, aparece no console "(quase ouvi "Ei Jarvis": 0.24 de 0.3)".
- "Ei Jarvis, dormir" encerra só o Jarvis (não o PC).
- Pegou o microfone errado: coloca parte do nome em `microfone`, tipo `fifine`.
- Entende um nome errado sempre do mesmo jeito: coloca em `correcoes_de_fala`.
