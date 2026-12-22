"""Escreve no site a lista do resolvidos.json (o mesmo arquivo que o launcher mostra). Consertou um problema que alguém contou? Ponha uma linha
no topo do resolvidos.json e rode: python ferramentas/resolvidos_site.py. A lista fica em /novidades, montada junto com as outras páginas."""
from paginas_site import main
if __name__ == "__main__": main()
