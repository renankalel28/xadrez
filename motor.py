"""Motor de xadrez: regras, IA, notação (SAN / PGN / FEN) e Stockfish opcional.

Este módulo não depende de interface gráfica.
"""
import os
import random
import re
import shutil
import time

# =====================================================================
# CONSTANTES
# =====================================================================
INICIAL = [
    "rnbqkbnr",
    "pppppppp",
    "        ",
    "        ",
    "        ",
    "        ",
    "PPPPPPPP",
    "RNBQKBNR",
]

SIMBOLOS = {"k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟"}
VALORES = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}
VAL = {k.upper(): v for k, v in VALORES.items()}

SALTOS_CAVALO = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
DIAGONAIS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
RETAS = [(-1, 0), (1, 0), (0, -1), (0, 1)]

# Tabelas de posição (do ponto de vista das brancas; linha 0 = 8ª fileira)
PST = {
    "P": [[0, 0, 0, 0, 0, 0, 0, 0], [50, 50, 50, 50, 50, 50, 50, 50],
          [10, 10, 20, 30, 30, 20, 10, 10], [5, 5, 10, 25, 25, 10, 5, 5],
          [0, 0, 0, 20, 20, 0, 0, 0], [5, -5, -10, 0, 0, -10, -5, 5],
          [5, 10, 10, -20, -20, 10, 10, 5], [0, 0, 0, 0, 0, 0, 0, 0]],
    "N": [[-50, -40, -30, -30, -30, -30, -40, -50], [-40, -20, 0, 0, 0, 0, -20, -40],
          [-30, 0, 10, 15, 15, 10, 0, -30], [-30, 5, 15, 20, 20, 15, 5, -30],
          [-30, 0, 15, 20, 20, 15, 0, -30], [-30, 5, 10, 15, 15, 10, 5, -30],
          [-40, -20, 0, 5, 5, 0, -20, -40], [-50, -40, -30, -30, -30, -30, -40, -50]],
    "B": [[-20, -10, -10, -10, -10, -10, -10, -20], [-10, 0, 0, 0, 0, 0, 0, -10],
          [-10, 0, 5, 10, 10, 5, 0, -10], [-10, 5, 5, 10, 10, 5, 5, -10],
          [-10, 0, 10, 10, 10, 10, 0, -10], [-10, 10, 10, 10, 10, 10, 10, -10],
          [-10, 5, 0, 0, 0, 0, 5, -10], [-20, -10, -10, -10, -10, -10, -10, -20]],
    "R": [[0, 0, 0, 0, 0, 0, 0, 0], [5, 10, 10, 10, 10, 10, 10, 5],
          [-5, 0, 0, 0, 0, 0, 0, -5], [-5, 0, 0, 0, 0, 0, 0, -5],
          [-5, 0, 0, 0, 0, 0, 0, -5], [-5, 0, 0, 0, 0, 0, 0, -5],
          [-5, 0, 0, 0, 0, 0, 0, -5], [0, 0, 0, 5, 5, 0, 0, 0]],
    "Q": [[-20, -10, -10, -5, -5, -10, -10, -20], [-10, 0, 0, 0, 0, 0, 0, -10],
          [-10, 0, 5, 5, 5, 5, 0, -10], [-5, 0, 5, 5, 5, 5, 0, -5],
          [0, 0, 5, 5, 5, 5, 0, -5], [-10, 5, 5, 5, 5, 5, 0, -10],
          [-10, 0, 5, 0, 0, 0, 0, -10], [-20, -10, -10, -5, -5, -10, -10, -20]],
    "K": [[-30, -40, -40, -50, -50, -40, -40, -30], [-30, -40, -40, -50, -50, -40, -40, -30],
          [-30, -40, -40, -50, -50, -40, -40, -30], [-30, -40, -40, -50, -50, -40, -40, -30],
          [-20, -30, -30, -40, -40, -30, -30, -20], [-10, -20, -20, -20, -20, -20, -20, -10],
          [20, 20, 0, 0, 0, 0, 20, 20], [20, 30, 10, 0, 0, 10, 30, 20]],
    "KF": [[-50, -40, -30, -20, -20, -30, -40, -50], [-30, -20, -10, 0, 0, -10, -20, -30],
           [-30, -10, 20, 30, 30, 20, -10, -30], [-30, -10, 30, 40, 40, 30, -10, -30],
           [-30, -10, 30, 40, 40, 30, -10, -30], [-30, -10, 20, 30, 30, 20, -10, -30],
           [-30, -30, 0, 0, 0, 0, -30, -30], [-50, -30, -30, -30, -30, -30, -30, -50]],
}

# Níveis do computador
NIVEIS = {
    "Fácil":   dict(prof=1, tempo=1.0,  aleatorio=0.30, q=False, livro=False),
    "Médio":   dict(prof=3, tempo=2.0,  aleatorio=0.0,  q=True,  livro=True),
    "Difícil": dict(prof=5, tempo=5.0,  aleatorio=0.0,  q=True,  livro=True),
    "Mestre":  dict(prof=8, tempo=8.0 , aleatorio=0.0,  q=True,  livro=True),
}
# nível -> (Skill Level do Stockfish, tempo por lance em segundos)
STOCKFISH_NIVEIS = {
    "Stockfish (médio)": (8, 0.5),
    "Stockfish (máximo)": (20, 2.0),
}

# Pequeno livro de aberturas (em SAN, sem + nem #)
LIVRO = {
    (): ["e4", "d4", "Nf3", "c4"],
    ("e4",): ["e5", "c5", "e6", "c6"],
    ("d4",): ["d5", "Nf6", "e6"],
    ("Nf3",): ["d5", "Nf6", "c5"],
    ("c4",): ["e5", "Nf6", "c5"],
    ("e4", "e5"): ["Nf3", "Nc3", "Bc4"],
    ("e4", "e5", "Nf3"): ["Nc6"],
    ("e4", "e5", "Nf3", "Nc6"): ["Bb5", "Bc4", "d4"],
    ("e4", "c5"): ["Nf3", "Nc3"],
    ("e4", "c5", "Nf3"): ["d6", "Nc6", "e6"],
    ("e4", "e6"): ["d4"],
    ("e4", "e6", "d4"): ["d5"],
    ("e4", "c6"): ["d4"],
    ("e4", "c6", "d4"): ["d5"],
    ("d4", "d5"): ["c4", "Nf3"],
    ("d4", "d5", "c4"): ["e6", "c6"],
    ("d4", "Nf6"): ["c4", "Nf3"],
    ("d4", "Nf6", "c4"): ["e6", "g6"],
}


# =====================================================================
# FUNÇÕES AUXILIARES
# =====================================================================
def dentro(l, c):
    return 0 <= l < 8 and 0 <= c < 8


def cor_da_peca(p):
    return "w" if p.isupper() else "b"


def oposta(cor):
    return "b" if cor == "w" else "w"


def nome_casa(casa):
    l, c = casa
    return "abcdefgh"[c] + str(8 - l)


def achar_rei(tab, cor):
    alvo = "K" if cor == "w" else "k"
    for l in range(8):
        for c in range(8):
            if tab[l][c] == alvo:
                return l, c


def casa_atacada(tab, l, c, por):
    pl = l + 1 if por == "w" else l - 1
    peao = "P" if por == "w" else "p"
    for dc in (-1, 1):
        if dentro(pl, c + dc) and tab[pl][c + dc] == peao:
            return True

    cavalo = "N" if por == "w" else "n"
    for dl, dc in SALTOS_CAVALO:
        nl, nc = l + dl, c + dc
        if dentro(nl, nc) and tab[nl][nc] == cavalo:
            return True

    rei = "K" if por == "w" else "k"
    for dl in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dl, dc) != (0, 0):
                nl, nc = l + dl, c + dc
                if dentro(nl, nc) and tab[nl][nc] == rei:
                    return True

    for direcoes, tipos in ((DIAGONAIS, "BQ"), (RETAS, "RQ")):
        for dl, dc in direcoes:
            nl, nc = l + dl, c + dc
            while dentro(nl, nc):
                p = tab[nl][nc]
                if p != " ":
                    if cor_da_peca(p) == por and p.upper() in tipos:
                        return True
                    break
                nl += dl
                nc += dc
    return False


def material_insuficiente(tab):
    """True se nenhum dos lados consegue dar mate (K x K, K+B x K, K+C x K, bispos da mesma cor)."""
    menores = []
    for l in range(8):
        for c in range(8):
            p = tab[l][c]
            if p == " " or p.upper() == "K":
                continue
            t = p.upper()
            if t in "PRQ":
                return False
            menores.append((t, (l + c) % 2))
    if len(menores) <= 1:
        return True
    if all(t == "B" for t, _ in menores) and len({cor for _, cor in menores}) == 1:
        return True
    return False


# =====================================================================
# ESTADO DO JOGO E REGRAS
# =====================================================================
class Estado:
    def __init__(self):
        self.tab = [list(linha) for linha in INICIAL]
        self.turno = "w"
        self.roques = {"K": True, "Q": True, "k": True, "q": True}
        self.en_passant = None
        self.meio = 0  # meio-lances desde a última captura/lance de peão (regra dos 50 lances)

    def copiar(self):
        novo = Estado.__new__(Estado)
        novo.tab = [linha[:] for linha in self.tab]
        novo.turno = self.turno
        novo.roques = dict(self.roques)
        novo.en_passant = self.en_passant
        novo.meio = self.meio
        return novo

    def chave(self):
        """Identifica a posição (para detectar repetição)."""
        return ("".join("".join(l) for l in self.tab), self.turno,
                "".join(k for k in "KQkq" if self.roques[k]), self.en_passant)

    def movimentos_pseudo(self, l, c):
        tab = self.tab
        peca = tab[l][c]
        cor = cor_da_peca(peca)
        tipo = peca.upper()
        movs = []

        if tipo == "P":
            d = -1 if cor == "w" else 1
            inicio = 6 if cor == "w" else 1
            if dentro(l + d, c) and tab[l + d][c] == " ":
                movs.append((l + d, c))
                if l == inicio and tab[l + 2 * d][c] == " ":
                    movs.append((l + 2 * d, c))
            for dc in (-1, 1):
                nl, nc = l + d, c + dc
                if not dentro(nl, nc):
                    continue
                alvo = tab[nl][nc]
                if alvo != " " and cor_da_peca(alvo) != cor:
                    movs.append((nl, nc))
                elif (nl, nc) == self.en_passant:
                    movs.append((nl, nc))

        elif tipo == "N":
            for dl, dc in SALTOS_CAVALO:
                nl, nc = l + dl, c + dc
                if dentro(nl, nc) and (tab[nl][nc] == " " or cor_da_peca(tab[nl][nc]) != cor):
                    movs.append((nl, nc))

        elif tipo == "K":
            for dl in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if (dl, dc) == (0, 0):
                        continue
                    nl, nc = l + dl, c + dc
                    if dentro(nl, nc) and (tab[nl][nc] == " " or cor_da_peca(tab[nl][nc]) != cor):
                        movs.append((nl, nc))
            inimigo = oposta(cor)
            linha = 7 if cor == "w" else 0
            if l == linha and c == 4 and not casa_atacada(tab, l, c, inimigo):
                lado_rei = "K" if cor == "w" else "k"
                lado_dama = "Q" if cor == "w" else "q"
                torre = "R" if cor == "w" else "r"
                if (self.roques[lado_rei] and tab[linha][7] == torre
                        and tab[linha][5] == " " and tab[linha][6] == " "
                        and not casa_atacada(tab, linha, 5, inimigo)
                        and not casa_atacada(tab, linha, 6, inimigo)):
                    movs.append((linha, 6))
                if (self.roques[lado_dama] and tab[linha][0] == torre
                        and tab[linha][1] == " " and tab[linha][2] == " " and tab[linha][3] == " "
                        and not casa_atacada(tab, linha, 3, inimigo)
                        and not casa_atacada(tab, linha, 2, inimigo)):
                    movs.append((linha, 2))

        else:
            if tipo == "B":
                direcoes = DIAGONAIS
            elif tipo == "R":
                direcoes = RETAS
            else:
                direcoes = DIAGONAIS + RETAS
            for dl, dc in direcoes:
                nl, nc = l + dl, c + dc
                while dentro(nl, nc):
                    alvo = tab[nl][nc]
                    if alvo == " ":
                        movs.append((nl, nc))
                    else:
                        if cor_da_peca(alvo) != cor:
                            movs.append((nl, nc))
                        break
                    nl += dl
                    nc += dc
        return movs

    def aplicar(self, origem, destino, promo="Q"):
        (l0, c0), (l1, c1) = origem, destino
        tab = self.tab
        peca = tab[l0][c0]
        alvo = tab[l1][c1]
        tipo = peca.upper()
        cor = cor_da_peca(peca)
        capturou = alvo != " "

        if tipo == "P" and c0 != c1 and alvo == " ":  # en passant
            tab[l0][c1] = " "
            capturou = True

        if tipo == "K" and abs(c1 - c0) == 2:  # roque
            if c1 > c0:
                tab[l1][5] = tab[l1][7]
                tab[l1][7] = " "
            else:
                tab[l1][3] = tab[l1][0]
                tab[l1][0] = " "

        tab[l1][c1] = peca
        tab[l0][c0] = " "

        if tipo == "P" and l1 in (0, 7):
            tab[l1][c1] = promo.upper() if cor == "w" else promo.lower()

        if tipo == "P" and abs(l1 - l0) == 2:
            self.en_passant = ((l0 + l1) // 2, c0)
        else:
            self.en_passant = None

        if tipo == "P" or capturou:
            self.meio = 0
        else:
            self.meio += 1

        if peca == "K":
            self.roques["K"] = self.roques["Q"] = False
        if peca == "k":
            self.roques["k"] = self.roques["q"] = False
        for casa in (origem, destino):
            if casa == (7, 0):
                self.roques["Q"] = False
            elif casa == (7, 7):
                self.roques["K"] = False
            elif casa == (0, 0):
                self.roques["q"] = False
            elif casa == (0, 7):
                self.roques["k"] = False

        self.turno = oposta(self.turno)

    def movimentos_legais(self, l, c):
        peca = self.tab[l][c]
        cor = cor_da_peca(peca)
        legais = []
        for destino in self.movimentos_pseudo(l, c):
            novo = self.copiar()
            novo.aplicar((l, c), destino)
            rl, rc = achar_rei(novo.tab, cor)
            if not casa_atacada(novo.tab, rl, rc, oposta(cor)):
                legais.append(destino)
        return legais

    def todos_movimentos(self):
        lista = []
        for l in range(8):
            for c in range(8):
                p = self.tab[l][c]
                if p != " " and cor_da_peca(p) == self.turno:
                    for destino in self.movimentos_legais(l, c):
                        lista.append(((l, c), destino))
        return lista

    def pseudo_todos(self):
        lista = []
        for l in range(8):
            for c in range(8):
                p = self.tab[l][c]
                if p != " " and cor_da_peca(p) == self.turno:
                    for destino in self.movimentos_pseudo(l, c):
                        lista.append(((l, c), destino))
        return lista

    def em_xeque(self):
        rl, rc = achar_rei(self.tab, self.turno)
        return casa_atacada(self.tab, rl, rc, oposta(self.turno))

    def situacao(self):
        """'normal', 'xeque', 'mate' ou 'afogamento'."""
        tem_jogada = len(self.todos_movimentos()) > 0
        xeque = self.em_xeque()
        if not tem_jogada:
            return "mate" if xeque else "afogamento"
        return "xeque" if xeque else "normal"


# =====================================================================
# AVALIAÇÃO E BUSCA
# =====================================================================
INF = 10 ** 9


def avaliar(estado):
    """Material + posição das peças. Positivo = vantagem das brancas."""
    tab = estado.tab
    total = 0
    sem_peoes = 0
    reis = []
    for l in range(8):
        linha = tab[l]
        for c in range(8):
            p = linha[c]
            if p == " ":
                continue
            t = p.upper()
            if t == "K":
                reis.append((p, l, c))
                continue
            if p.isupper():
                total += VAL[t] + PST[t][l][c]
            else:
                total -= VAL[t] + PST[t][7 - l][c]
            if t != "P":
                sem_peoes += VAL[t]
    tabela = PST["KF"] if sem_peoes < 2600 else PST["K"]
    for p, l, c in reis:
        total += tabela[l][c] if p == "K" else -tabela[7 - l][c]
    return total


def ordem(estado, mov):
    """Capturas valiosas primeiro (MVV-LVA) e promoções: melhora muito a poda alfa-beta."""
    (l0, c0), (l1, c1) = mov
    alvo = estado.tab[l1][c1]
    atacante = estado.tab[l0][c0]
    s = 0
    if alvo != " ":
        s = 10 * VAL[alvo.upper()] - VAL[atacante.upper()]
    if atacante in "Pp" and l1 in (0, 7):
        s += 800
    return s


class _Tempo(Exception):
    pass


class Busca:
    def __init__(self, tempo, q=True):
        self.limite = time.monotonic() + tempo
        self.nos = 0
        self.q = q

    def checar(self):
        self.nos += 1
        if self.nos & 127 == 0 and time.monotonic() > self.limite:
            raise _Tempo()

    def quiesce(self, estado, alfa, beta, prof):
        """Só olha capturas, para não avaliar a posição no meio de uma troca."""
        self.checar()
        sinal = 1 if estado.turno == "w" else -1
        parado = sinal * avaliar(estado)
        if parado >= beta:
            return parado
        if parado > alfa:
            alfa = parado
        if prof == 0:
            return alfa
        cor = estado.turno
        caps = [m for m in estado.pseudo_todos() if estado.tab[m[1][0]][m[1][1]] != " "]
        caps.sort(key=lambda m: -ordem(estado, m))
        for o, d in caps:
            novo = estado.copiar()
            novo.aplicar(o, d)
            rl, rc = achar_rei(novo.tab, cor)
            if casa_atacada(novo.tab, rl, rc, oposta(cor)):
                continue
            v = -self.quiesce(novo, -beta, -alfa, prof - 1)
            if v > alfa:
                alfa = v
                if alfa >= beta:
                    break
        return alfa

    def negamax(self, estado, prof, alfa, beta, ply):
        self.checar()
        if prof <= 0:
            if self.q:
                return self.quiesce(estado, alfa, beta, 4)
            return (1 if estado.turno == "w" else -1) * avaliar(estado)
        cor = estado.turno
        movs = estado.pseudo_todos()
        movs.sort(key=lambda m: -ordem(estado, m))
        legais = 0
        for o, d in movs:
            novo = estado.copiar()
            novo.aplicar(o, d)
            rl, rc = achar_rei(novo.tab, cor)
            if casa_atacada(novo.tab, rl, rc, oposta(cor)):
                continue
            legais += 1
            v = -self.negamax(novo, prof - 1, -beta, -alfa, ply + 1)
            if v > alfa:
                alfa = v
                if alfa >= beta:
                    return alfa
        if legais == 0:
            return -100000 + ply if estado.em_xeque() else 0
        return alfa


def melhor_jogada(estado, prof_max=3, tempo=2.0, aleatorio=0.0, q=True):
    """Aprofundamento iterativo com limite de tempo. Devolve (origem, destino, promo) ou None."""
    movs = estado.todos_movimentos()
    if not movs:
        return None
    if len(movs) == 1:
        return movs[0] + ("Q",)
    if aleatorio and random.random() < aleatorio:
        return random.choice(movs) + ("Q",)

    random.shuffle(movs)  # desempata aleatoriamente
    movs.sort(key=lambda m: -ordem(estado, m))
    melhor = movs[0]
    busca = Busca(tempo, q)
    try:
        for prof in range(1, prof_max + 1):
            alfa = -INF
            melhor_it = None
            for o, d in movs:
                novo = estado.copiar()
                novo.aplicar(o, d)
                v = -busca.negamax(novo, prof - 1, -INF, -alfa, 1)
                if melhor_it is None or v > alfa:
                    alfa, melhor_it = v, (o, d)
            melhor = melhor_it
            movs.remove(melhor)
            movs.insert(0, melhor)  # a melhor da última profundidade é testada primeiro
            if abs(alfa) > 90000:  # mate encontrado
                break
    except _Tempo:
        pass
    return melhor + ("Q",)


# =====================================================================
# NOTAÇÃO ALGÉBRICA (SAN) E PGN
# =====================================================================
def san_base(estado, origem, destino, promo="Q", todos=None):
    """SAN sem o sufixo de xeque/mate."""
    (l0, c0), (l1, c1) = origem, destino
    tab = estado.tab
    peca = tab[l0][c0]
    tipo = peca.upper()

    if tipo == "K" and abs(c1 - c0) == 2:
        return "O-O" if c1 > c0 else "O-O-O"

    captura = tab[l1][c1] != " " or (tipo == "P" and c0 != c1)
    destino_txt = nome_casa(destino)

    if tipo == "P":
        s = ("abcdefgh"[c0] + "x") if captura else ""
        s += destino_txt
        if l1 in (0, 7):
            s += "=" + promo.upper()
        return s

    if todos is None:
        todos = estado.todos_movimentos()
    outros = [o for o, d in todos if d == destino and o != origem and tab[o[0]][o[1]] == peca]
    desamb = ""
    if outros:
        if not any(o[1] == c0 for o in outros):
            desamb = "abcdefgh"[c0]
        elif not any(o[0] == l0 for o in outros):
            desamb = str(8 - l0)
        else:
            desamb = nome_casa(origem)
    return tipo + desamb + ("x" if captura else "") + destino_txt


def san(estado, origem, destino, promo="Q"):
    """SAN completa (com + ou #), calculada ANTES de aplicar o lance."""
    base = san_base(estado, origem, destino, promo)
    novo = estado.copiar()
    novo.aplicar(origem, destino, promo)
    if novo.em_xeque():
        return base + ("#" if not novo.todos_movimentos() else "+")
    return base


def mapa_san(estado):
    """{SAN sem sufixo: (origem, destino, promo)} de todos os lances legais."""
    todos = estado.todos_movimentos()
    mapa = {}
    for o, d in todos:
        peca = estado.tab[o[0]][o[1]]
        if peca.upper() == "P" and d[0] in (0, 7):
            for pr in "QRBN":
                mapa[san_base(estado, o, d, pr, todos)] = (o, d, pr)
        else:
            mapa[san_base(estado, o, d, "Q", todos)] = (o, d, "Q")
    return mapa


def escolher_livro(estado, historico):
    """Lance do livro de aberturas, ou None."""
    if len(historico) > 10:
        return None
    opcoes = LIVRO.get(tuple(h.rstrip("+#") for h in historico))
    if not opcoes:
        return None
    mapa = mapa_san(estado)
    opcoes = list(opcoes)
    random.shuffle(opcoes)
    for s in opcoes:
        if s in mapa:
            return mapa[s]
    return None


RESULTADOS = {"1-0", "0-1", "1/2-1/2", "*"}


def gerar_pgn(sans, cabecalho, resultado="*"):
    linhas = [f'[{k} "{v}"]' for k, v in cabecalho.items()]
    partes = []
    for i, s in enumerate(sans):
        if i % 2 == 0:
            partes.append(f"{i // 2 + 1}.")
        partes.append(s)
    partes.append(resultado)
    texto, linha = "", ""
    for p in partes:
        if len(linha) + len(p) + 1 > 80:
            texto += linha.rstrip() + "\n"
            linha = ""
        linha += p + " "
    texto += linha.rstrip()
    return "\n".join(linhas) + "\n\n" + texto + "\n"


def ler_pgn(texto):
    """Lê a primeira partida de um PGN. Devolve (cabeçalho, lista de lances em SAN)."""
    cab = dict(re.findall(r'^\s*\[(\w+)\s+"([^"]*)"\]\s*$', texto, flags=re.M))
    corpo = re.sub(r'^\s*\[.*\]\s*$', ' ', texto, flags=re.M)
    corpo = re.sub(r'\{[^}]*\}', ' ', corpo)      # comentários { }
    corpo = re.sub(r';[^\n]*', ' ', corpo)         # comentários ;
    while True:                                    # variantes ( ), inclusive aninhadas
        novo = re.sub(r'\([^()]*\)', ' ', corpo)
        if novo == corpo:
            break
        corpo = novo
    corpo = re.sub(r'\$\d+', ' ', corpo)           # NAGs
    corpo = re.sub(r'\d+\.(\.\.)?', ' ', corpo)    # números de lance
    lances = []
    for tok in corpo.split():
        if tok in RESULTADOS:
            break
        tok = tok.strip("!?")
        if tok:
            lances.append(tok)
    return cab, lances


def reproduzir(lances):
    """Valida uma lista de lances SAN a partir da posição inicial. Devolve [(origem, destino, promo)]."""
    e = Estado()
    saida = []
    for i, tok in enumerate(lances):
        chave = (tok.replace("+", "").replace("#", "")
                 .replace("0-0-0", "O-O-O").replace("0-0", "O-O"))
        mapa = mapa_san(e)
        if chave not in mapa:
            raise ValueError(f"Lance inválido: '{tok}' (lance nº {i // 2 + 1})")
        o, d, pr = mapa[chave]
        saida.append((o, d, pr))
        e.aplicar(o, d, pr)
    return saida


# =====================================================================
# FEN E STOCKFISH (opcionais)
# =====================================================================
def para_fen(estado, lance_n=1):
    linhas = []
    for linha in estado.tab:
        s, vazios = "", 0
        for p in linha:
            if p == " ":
                vazios += 1
            else:
                if vazios:
                    s += str(vazios)
                    vazios = 0
                s += p
        if vazios:
            s += str(vazios)
        linhas.append(s)
    rocs = "".join(k for k in "KQkq" if estado.roques[k]) or "-"
    ep = nome_casa(estado.en_passant) if estado.en_passant else "-"
    return f"{'/'.join(linhas)} {estado.turno} {rocs} {ep} {estado.meio} {lance_n}"


def achar_stockfish():
    """Caminho do executável do Stockfish, se existir E a biblioteca python-chess estiver instalada."""
    try:
        import chess.engine  # noqa: F401
    except ImportError:
        return None
    caminho = os.environ.get("STOCKFISH_PATH")
    if caminho and os.path.isfile(caminho):
        return caminho
    achado = shutil.which("stockfish")
    if achado:
        return achado
    pasta = os.path.dirname(os.path.abspath(__file__))
    for nome in sorted(os.listdir(pasta)):
        caminho = os.path.join(pasta, nome)
        if (nome.lower().startswith("stockfish") and os.path.isfile(caminho)
                and not nome.lower().endswith((".zip", ".md", ".txt", ".py", ".pyc"))):
            return caminho
    return None


def jogada_stockfish(estado, caminho, skill, tempo, lance_n=1):
    import chess
    import chess.engine
    tabuleiro = chess.Board(para_fen(estado, lance_n))
    eng = chess.engine.SimpleEngine.popen_uci(caminho)
    try:
        try:
            eng.configure({"Skill Level": skill})
        except Exception:
            pass
        r = eng.play(tabuleiro, chess.engine.Limit(time=tempo))
    finally:
        eng.quit()
    m = r.move
    origem = (7 - chess.square_rank(m.from_square), chess.square_file(m.from_square))
    destino = (7 - chess.square_rank(m.to_square), chess.square_file(m.to_square))
    promo = chess.piece_symbol(m.promotion).upper() if m.promotion else "Q"
    return origem, destino, promo
