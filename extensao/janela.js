const $ = (i) => document.getElementById(i), pede = (m) => chrome.runtime.sendMessage(m);
const DIZ = { ligado: 'Ligado. Quando um agente precisar do navegador, ele usa este Chrome.', usando: 'O Jarvis está usando uma página agora.', sem_codigo: 'Ainda não está ligado neste Chrome.', codigo_errado: 'Esse código não vale. Copia de novo no chat do Jarvis.', fechado: 'O Jarvis está fechado, ou a parte do Chrome está desligada lá. Quando ele abrir, eu ligo sozinho.' };
function pinta({ estado: e }) { $('diz').textContent = DIZ[e] || DIZ.fechado; const sem = e === 'sem_codigo' || e === 'codigo_errado'; $('liga').hidden = !sem; $('sai').hidden = $('regras').hidden = sem; $('para').hidden = e !== 'usando'; if (sem) $('cod').focus(); }
$('liga').addEventListener('submit', async (e) => { e.preventDefault(); const v = $('cod').value.trim(); if (!v) return; $('cod').value = ''; pinta(await pede({ t: 'codigo', v })); });
$('sai').addEventListener('click', async () => pinta(await pede({ t: 'sai' }))); $('para').addEventListener('click', async () => { pinta(await pede({ t: 'para' })); $('diz').textContent = 'Mandei parar.'; });
pede({ t: 'ver' }).then(pinta);
