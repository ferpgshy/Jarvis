// node tira_tipos.js < arquivo -> o mesmo .jsx sem as anotações de TypeScript, com as linhas no mesmo lugar. Não diz nada se ele já abre, ou se o erro é outro.
const fs = require('fs'), path = require('path'), vm = require('vm'); vm.runInThisContext(fs.readFileSync(path.join(__dirname, 'sucrase.js'), 'utf8'));
const t = fs.readFileSync(0, 'utf8').replace(/^\uFEFF/, ''), abre = (x) => { try { Sucrase.transform(x, { transforms: ['imports', 'jsx'], production: true }); return true; } catch (e) { return false; } };
if (!abre(t)) try { const x = Sucrase.transform(t, { transforms: ['jsx', 'typescript'], jsxRuntime: 'preserve', keepUnusedImports: true, disableESTransforms: true }).code; if (abre(x)) process.stdout.write(x); } catch (e) { /* o erro é outro */ }
