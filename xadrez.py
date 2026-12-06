import tkinter as tk
import random

# =====================================================================
# PARTE 1: CONSTANTES E DADOS
# =====================================================================
TAMANHO = 70
COR_CLARA = "#f0d9b5"
COR_ESCURA = "#b58863"
COR_SELECAO = "#f6f669"
COR_XEQUE = "#e57373"
COR_ULTIMA = "#cdd26a"

# Maiúscula = brancas, minúscula = pretas. Espaço = casa vazia.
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

# Usamos o símbolo "cheio" para as duas cores e pintamos de branco ou preto
SIMBOLOS = {"k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟"}

VALORES = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}

SALTOS_CAVALO = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
DIAGONAIS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
RETAS = [(-1, 0), (1, 0), (0, -1), (0, 1)]


# =====================================================================
# PARTE 2: FUNÇÕES AUXILIARES
# =====================================================================
def dentro(l, c):
    """A casa (linha, coluna) existe no tabuleiro?"""
    return 0 <= l < 8 and 0 <= c < 8


def cor_da_peca(p):
    """'w' para peças brancas (maiúsculas), 'b' para pretas (minúsculas)."""
    return "w" if p.isupper() else "b"


def oposta(cor):
    return "b" if cor == "w" else "w"


def achar_rei(tab, cor):
    alvo = "K" if cor == "w" else "k"
    for l in range(8):
        for c in range(8):
            if tab[l][c] == alvo:
                return l, c


def casa_atacada(tab, l, c, por):
    """A casa (l, c) está sendo atacada por alguma peça da cor 'por'?"""
    # Peões (brancos sobem: atacam a linha de cima; pretos descem)
    pl = l + 1 if por == "w" else l - 1
    peao = "P" if por == "w" else "p"
    for dc in (-1, 1):
        if dentro(pl, c + dc) and tab[pl][c + dc] == peao:
            return True

    # Cavalos
    cavalo = "N" if por == "w" else "n"
    for dl, dc in SALTOS_CAVALO:
        nl, nc = l + dl, c + dc
        if dentro(nl, nc) and tab[nl][nc] == cavalo:
            return True

    # Rei
    rei = "K" if por == "w" else "k"
    for dl in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dl, dc) != (0, 0):
                nl, nc = l + dl, c + dc
                if dentro(nl, nc) and tab[nl][nc] == rei:
                    return True

    # Peças que deslizam: bispo/dama (diagonais) e torre/dama (retas)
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


# =====================================================================
# PARTE 3: O ESTADO DO JOGO E AS REGRAS
# =====================================================================
class Estado:
    def __init__(self):
        self.tab = [list(linha) for linha in INICIAL]
        self.turno = "w"
        self.roques = {"K": True, "Q": True, "k": True, "q": True}
        self.en_passant = None  # casa "pulada" por um peão que andou 2 casas

    def copiar(self):
        novo = Estado.__new__(Estado)
        novo.tab = [linha[:] for linha in self.tab]
        novo.turno = self.turno
        novo.roques = dict(self.roques)
        novo.en_passant = self.en_passant
        return novo

    # ---------- Movimentos "pseudo-legais" (ainda não checam o xeque) ----------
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
            # Roque
            inimigo = oposta(cor)
            linha = 7 if cor == "w" else 0
            if l == linha and c == 4 and not casa_atacada(tab, l, c, inimigo):
                lado_rei = "K" if cor == "w" else "k"
                lado_dama = "Q" if cor == "w" else "q"
                if (self.roques[lado_rei] and tab[linha][5] == " " and tab[linha][6] == " "
                        and not casa_atacada(tab, linha, 5, inimigo)
                        and not casa_atacada(tab, linha, 6, inimigo)):
                    movs.append((linha, 6))
                if (self.roques[lado_dama] and tab[linha][1] == " " and tab[linha][2] == " "
                        and tab[linha][3] == " "
                        and not casa_atacada(tab, linha, 3, inimigo)
                        and not casa_atacada(tab, linha, 2, inimigo)):
                    movs.append((linha, 2))

        else:  # bispo, torre, dama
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

    # ---------- Executar um movimento ----------
    def aplicar(self, origem, destino, promo="Q"):
        (l0, c0), (l1, c1) = origem, destino
        tab = self.tab
        peca = tab[l0][c0]
        alvo = tab[l1][c1]
        tipo = peca.upper()
        cor = cor_da_peca(peca)

        # En passant: peão anda na diagonal para uma casa vazia
        if tipo == "P" and c0 != c1 and alvo == " ":
            tab[l0][c1] = " "

        # Roque: o rei anda 2 colunas, então a torre também se move
        if tipo == "K" and abs(c1 - c0) == 2:
            if c1 > c0:
                tab[l1][5] = tab[l1][7]
                tab[l1][7] = " "
            else:
                tab[l1][3] = tab[l1][0]
                tab[l1][0] = " "

        tab[l1][c1] = peca
        tab[l0][c0] = " "

        # Promoção do peão (por padrão vira dama)
        if tipo == "P" and l1 in (0, 7):
            tab[l1][c1] = promo.upper() if cor == "w" else promo.lower()

        # Registra a casa de en passant (só vale no turno seguinte)
        if tipo == "P" and abs(l1 - l0) == 2:
            self.en_passant = ((l0 + l1) // 2, c0)
        else:
            self.en_passant = None

        # Perde direito de roque se o rei ou a torre se mexeu (ou a torre foi capturada)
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

    # ---------- Movimentos legais (não deixam o próprio rei em xeque) ----------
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

    def em_xeque(self):
        rl, rc = achar_rei(self.tab, self.turno)
        return casa_atacada(self.tab, rl, rc, oposta(self.turno))

    def situacao(self):
        """Devolve 'normal', 'xeque', 'mate' ou 'afogamento'."""
        tem_jogada = len(self.todos_movimentos()) > 0
        xeque = self.em_xeque()
        if not tem_jogada:
            return "mate" if xeque else "afogamento"
        return "xeque" if xeque else "normal"


# =====================================================================
# PARTE 4: COMPUTADOR (busca simples de 2 jogadas à frente)
# =====================================================================
def avaliar(estado):
    """Soma do valor das peças. Positivo = vantagem das brancas."""
    total = 0
    for linha in estado.tab:
        for p in linha:
            if p != " ":
                v = VALORES[p.lower()]
                total += v if p.isupper() else -v
    return total


def melhor_jogada(estado):
    """Escolhe a jogada que fica melhor depois da melhor resposta do adversário."""
    cor = estado.turno
    sinal = 1 if cor == "w" else -1
    movs = estado.todos_movimentos()
    random.shuffle(movs)  # desempata aleatoriamente, para não jogar sempre igual
    melhor, melhor_valor = None, -10 ** 9

    for origem, destino in movs:
        novo = estado.copiar()
        novo.aplicar(origem, destino)
        respostas = novo.todos_movimentos()
        if not respostas:
            valor = 100000 if novo.em_xeque() else 0  # mate ou afogamento
        else:
            valor = 10 ** 9
            for o2, d2 in respostas:
                n2 = novo.copiar()
                n2.aplicar(o2, d2)
                valor = min(valor, sinal * avaliar(n2))
        if valor > melhor_valor:
            melhor_valor, melhor = valor, (origem, destino)
    return melhor


# =====================================================================
# PARTE 5: INTERFACE GRÁFICA
# =====================================================================
class JogoXadrez:
    def __init__(self, janela):
        self.janela = janela
        janela.title("Xadrez")
        janela.resizable(False, False)

        self.vs_computador = tk.BooleanVar(value=True)
        self.mensagem = tk.StringVar()

        tk.Label(janela, textvariable=self.mensagem, font=("Arial", 13)).pack(pady=6)
        self.canvas = tk.Canvas(janela, width=8 * TAMANHO, height=8 * TAMANHO)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.clicar)

        barra = tk.Frame(janela)
        barra.pack(pady=6)
        tk.Button(barra, text="Novo jogo", command=self.novo_jogo).pack(side="left", padx=8)
        tk.Checkbutton(
            barra, text="Jogar contra o computador (você de brancas)",
            variable=self.vs_computador, command=self.novo_jogo
        ).pack(side="left", padx=8)

        self.novo_jogo()

    def novo_jogo(self):
        self.estado = Estado()
        self.selecionada = None
        self.destinos = []
        self.ultima = None
        self.fim = False
        self.mensagem.set("Vez das brancas")
        self.desenhar()

    # ---------- Desenho ----------
    def desenhar(self):
        cv = self.canvas
        cv.delete("all")
        tab = self.estado.tab

        rei_em_xeque = None
        if not self.fim and self.estado.em_xeque():
            rei_em_xeque = achar_rei(tab, self.estado.turno)

        for l in range(8):
            for c in range(8):
                x, y = c * TAMANHO, l * TAMANHO
                cor = COR_CLARA if (l + c) % 2 == 0 else COR_ESCURA
                if self.ultima and (l, c) in self.ultima:
                    cor = COR_ULTIMA
                if self.selecionada == (l, c):
                    cor = COR_SELECAO
                if rei_em_xeque == (l, c):
                    cor = COR_XEQUE
                cv.create_rectangle(x, y, x + TAMANHO, y + TAMANHO, fill=cor, outline="")

                p = tab[l][c]
                if p != " ":
                    self.desenhar_peca(p, x + TAMANHO / 2, y + TAMANHO / 2)

        # Marcadores das casas para onde a peça selecionada pode ir
        for l, c in self.destinos:
            cx, cy = c * TAMANHO + TAMANHO / 2, l * TAMANHO + TAMANHO / 2
            if tab[l][c] != " ":
                cv.create_oval(cx - 30, cy - 30, cx + 30, cy + 30, outline="#2e7d32", width=4)
            else:
                cv.create_oval(cx - 9, cy - 9, cx + 9, cy + 9, fill="#2e7d32", outline="")

        # Coordenadas (a-h e 1-8)
        for i in range(8):
            cv.create_text(i * TAMANHO + TAMANHO - 8, 8 * TAMANHO - 8, text="abcdefgh"[i],
                           font=("Arial", 8), fill="#555")
            cv.create_text(8, i * TAMANHO + 10, text=str(8 - i), font=("Arial", 8), fill="#555")

    def desenhar_peca(self, p, x, y):
        simbolo = SIMBOLOS[p.lower()]
        fonte = ("Segoe UI Symbol", 40)
        if p.isupper():
            # contorno preto + preenchimento branco
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                self.canvas.create_text(x + dx * 1.5, y + dy * 1.5, text=simbolo, font=fonte, fill="black")
            self.canvas.create_text(x, y, text=simbolo, font=fonte, fill="white")
        else:
            self.canvas.create_text(x, y, text=simbolo, font=fonte, fill="black")

    # ---------- Interação ----------
    def clicar(self, evento):
        if self.fim:
            return
        if self.vs_computador.get() and self.estado.turno == "b":
            return  # vez do computador

        c, l = evento.x // TAMANHO, evento.y // TAMANHO
        if not dentro(l, c):
            return

        # Segundo clique: tenta mover a peça já selecionada
        if self.selecionada and (l, c) in self.destinos:
            self.jogar(self.selecionada, (l, c))
            return

        # Primeiro clique: seleciona uma peça do jogador da vez
        p = self.estado.tab[l][c]
        if p != " " and cor_da_peca(p) == self.estado.turno:
            self.selecionada = (l, c)
            self.destinos = self.estado.movimentos_legais(l, c)
        else:
            self.selecionada = None
            self.destinos = []
        self.desenhar()

    def jogar(self, origem, destino):
        self.estado.aplicar(origem, destino)
        self.ultima = (origem, destino)
        self.selecionada = None
        self.destinos = []
        self.atualizar_status()
        self.desenhar()

        if not self.fim and self.vs_computador.get() and self.estado.turno == "b":
            self.mensagem.set("Computador pensando...")
            self.janela.after(300, self.jogada_computador)

    def jogada_computador(self):
        jogada = melhor_jogada(self.estado)
        if jogada:
            self.jogar(*jogada)

    def atualizar_status(self):
        vez = "brancas" if self.estado.turno == "w" else "pretas"
        vencedor = "Pretas" if self.estado.turno == "w" else "Brancas"
        sit = self.estado.situacao()
        if sit == "mate":
            self.mensagem.set(f"Xeque-mate! {vencedor} vencem.")
            self.fim = True
        elif sit == "afogamento":
            self.mensagem.set("Empate por afogamento.")
            self.fim = True
        elif sit == "xeque":
            self.mensagem.set(f"Xeque! Vez das {vez}")
        else:
            self.mensagem.set(f"Vez das {vez}")


if __name__ == "__main__":
    janela = tk.Tk()
    JogoXadrez(janela)
    janela.mainloop()
