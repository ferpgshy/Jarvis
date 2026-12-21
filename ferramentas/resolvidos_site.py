"""Escreve no site a lista do resolvidos.json (o mesmo arquivo que o launcher mostra). Consertou um problema que alguém contou? Ponha uma linha
no topo do resolvidos.json e rode: python ferramentas/resolvidos_site.py (o teste tests/test_contar.py confere se os dois batem)."""
import datetime, html, json, pathlib
RAIZ = pathlib.Path(__file__).resolve().parent.parent; A, B = "<!-- resolvidos -->", "<!-- /resolvidos -->"
def dia(t): return datetime.datetime.strptime(t, "%d/%m/%Y").date()
def bloco(l):
    li = []
    for d in l:
        n = (dia(d["resolvido"]) - dia(d["contado"])).days; quando = "no mesmo dia" if n == 0 else "no dia seguinte" if n == 1 else f"em {n} dias"
        li.append(f'<li><p class="era">{html.escape(d["era"], quote=False)}</p><p class="agora">{html.escape(d["agora"], quote=False)}</p><small>Resolvido {quando}, na {d["versao"]}</small></li>')
    return A + '<ol class="resolvidos">' + "".join(li) + "</ol>" + B
def main():
    p = RAIZ / "site" / "index.html"; s = p.read_bytes().decode("utf-8"); i, j = s.index(A), s.index(B) + len(B)
    p.write_bytes((s[:i] + bloco(json.loads((RAIZ / "resolvidos.json").read_text("utf-8"))) + s[j:]).encode("utf-8"))
if __name__ == "__main__": main()
