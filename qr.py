"""Um QR Code desenhado aqui mesmo, sem biblioteca e sem mandar o convite pra site nenhum: texto de até 213 letras, com correção de erro média."""
_BLOCOS = {1: (10, [16]), 2: (16, [28]), 3: (26, [44]), 4: (18, [32] * 2), 5: (24, [43] * 2), 6: (16, [27] * 4), 7: (18, [31] * 4), 8: (22, [38] * 2 + [39] * 2), 9: (22, [36] * 3 + [37] * 2), 10: (26, [43] * 4 + [44])}  # versão -> (correção por bloco, dados de cada bloco), nível M
_ALINHA = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
_E, _L = [0] * 512, [0] * 256
x = 1
for i in range(255): _E[i] = x; _L[x] = i; x = x << 1 ^ (0x11D if x & 128 else 0)
for i in range(255, 512): _E[i] = _E[i - 255]
del x, i
_MASCARA = (lambda l, c: (l + c) % 2 == 0, lambda l, c: l % 2 == 0, lambda l, c: c % 3 == 0, lambda l, c: (l + c) % 3 == 0, lambda l, c: (l // 2 + c // 3) % 2 == 0, lambda l, c: l * c % 2 + l * c % 3 == 0, lambda l, c: (l * c % 2 + l * c % 3) % 2 == 0, lambda l, c: ((l + c) % 2 + l * c % 3) % 2 == 0)


def _correcao(dados, n):
    g = [1]
    for i in range(n): g = [a ^ (_E[_L[b] + i] if b else 0) for a, b in zip(g + [0], [0] + g)]
    r = list(dados) + [0] * n
    for i in range(len(dados)):
        k = r[i]
        if k:
            for j, a in enumerate(g): r[i + j] ^= _E[_L[a] + _L[k]] if a else 0
    return r[-n:]
def _resto(v, p, n):
    r = v << n
    while r.bit_length() > n: r ^= p << r.bit_length() - p.bit_length()
    return v << n | r
def _feiura(m):
    n = len(m); p = 0
    for g in (m, [list(x) for x in zip(*m)]):
        for l in g:
            k = 1
            for a, b in zip(l, l[1:] + [None]):
                if a == b: k += 1
                else: p += k - 2 if k >= 5 else 0; k = 1
            t = "".join("1" if x else "0" for x in l); p += 40 * sum(t[i:i + 11] in ("10111010000", "00001011101") for i in range(n - 10))
    p += 3 * sum(m[l][c] == m[l][c + 1] == m[l + 1][c] == m[l + 1][c + 1] for l in range(n - 1) for c in range(n - 1)); return p + 10 * int(abs(sum(map(sum, m)) * 20 - n * n * 10) / (n * n))

def desenha(texto):
    """-> as linhas do QR, cada uma um texto de 0 e 1"""
    b = texto.encode(); v = next((v for v, (_, d) in _BLOCOS.items() if len(b) + (2 if v < 10 else 3) <= sum(d)), None)
    if not v: raise ValueError("grande demais pra um QR")
    ec, tam = _BLOCOS[v]; bits = "0100" + format(len(b), "08b" if v < 10 else "016b") + "".join(format(x, "08b") for x in b); total = sum(tam) * 8
    bits += "0" * min(4, total - len(bits)); bits += "0" * (-len(bits) % 8); ds = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]; ds += [0xEC if i % 2 == 0 else 0x11 for i in range(sum(tam) - len(ds))]
    bs, i = [], 0
    for t in tam: bs.append(ds[i:i + t]); i += t
    cs = [_correcao(x, ec) for x in bs]; fluxo = [x[k] for k in range(max(tam)) for x in bs if k < len(x)] + [x[k] for k in range(ec) for x in cs]; seq = "".join(format(x, "08b") for x in fluxo)
    n = 17 + 4 * v; m = [[None] * n for _ in range(n)]
    def quadro(l, c, r, f):
        for y in range(-r, r + 1):
            for z in range(-r, r + 1):
                if 0 <= l + y < n and 0 <= c + z < n: m[l + y][c + z] = f(max(abs(y), abs(z)))
    for l, c in ((3, 3), (3, n - 4), (n - 4, 3)): quadro(l, c, 4, lambda d: d not in (2, 4))
    for l in _ALINHA[v]:
        for c in _ALINHA[v]:
            if m[l][c] is None: quadro(l, c, 2, lambda d: d != 1)
    for i in range(8, n - 8):
        m[6][i] = i % 2 == 0; m[i][6] = i % 2 == 0
    m[n - 8][8] = True; reserva = [(8, i) for i in range(9)] + [(i, 8) for i in range(8)] + [(8, n - 1 - i) for i in range(8)] + [(n - 1 - i, 8) for i in range(7)]
    for l, c in reserva:
        if m[l][c] is None: m[l][c] = False
    if v >= 7:
        w = _resto(v, 0x1F25, 12)
        for i in range(18): m[i // 3][n - 11 + i % 3] = m[n - 11 + i % 3][i // 3] = bool(w >> i & 1)
    livre = [(l, c) for k, dir_ in enumerate(range(n - 1, 0, -2)) for l in (range(n - 1, -1, -1) if k % 2 == 0 else range(n)) for c in ((dir_, dir_ - 1) if dir_ > 6 else (dir_ - 1, dir_ - 2)) if c >= 0 and m[l][c] is None]
    melhor = None
    for q, f in enumerate(_MASCARA):
        x = [l[:] for l in m]
        for i, (l, c) in enumerate(livre): x[l][c] = (i < len(seq) and seq[i] == "1") ^ f(l, c)
        w = _resto(q, 0x537, 10) ^ 0x5412  # nível M é 00: só a máscara conta
        for i in range(15):
            a = bool(w >> i & 1); l, c = (i, 8) if i < 6 else (i + 1, 8) if i < 8 else (n - 15 + i, 8); x[l][c] = a; l, c = (8, n - 1 - i) if i < 8 else (8, 7) if i == 8 else (8, 14 - i); x[l][c] = a
        x[n - 8][8] = True; p = _feiura(x)
        if melhor is None or p < melhor[0]: melhor = p, x
    return ["".join("1" if y else "0" for y in l) for l in melhor[1]]
