"""Interface gráfica do xadrez (tkinter + ttk): menu inicial e tela da partida."""
import datetime
import json
import os
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

import motor
from motor import cor_da_peca, dentro, oposta
from sons import Sons

try:  # Pillow é opcional: só é necessário para o estilo de peças "PNG"
    from PIL import Image, ImageTk
    PIL_OK = True
    RESAMP = getattr(Image, "Resampling", Image).LANCZOS
except ImportError:
    PIL_OK = False

PASTA = os.path.dirname(os.path.abspath(__file__))
PASTA_PECAS = os.path.join(PASTA, "pecas")
ARQ_CFG = os.path.join(os.path.expanduser("~"), ".xadrez_config.json")

# ---------------------------------------------------------------- cores
BG = "#1b1d23"
CARD = "#262932"
CARD2 = "#31343f"
TEXTO = "#e8e9ee"
SUAVE = "#9aa0ae"
ACCENT = "#58a65c"
ACCENT_HOVER = "#6bbd6f"
COR_SELECAO = "#f6f669"
COR_XEQUE = "#e57373"
COR_ULTIMA = "#cdd26a"
COR_DICA = "#7fb3ff"

TEMAS = {
    "Clássico": dict(clara="#f0d9b5", escura="#b58863",
                     b_face="#fffdf5", b_lado="#8d8676", p_face="#2b2b2b", p_lado="#0b0b0b"),
    "Esmeralda": dict(clara="#eeeed2", escura="#769656",
                      b_face="#ffffff", b_lado="#8a8a8a", p_face="#2a2a2a", p_lado="#0b0b0b"),
    "Oceano": dict(clara="#dee3e6", escura="#8ca2ad",
                   b_face="#ffffff", b_lado="#7d8a93", p_face="#1f2d3a", p_lado="#0a1118"),
    "Noturno": dict(clara="#7b7f93", escura="#3f4256",
                    b_face="#f4f1ff", b_lado="#8b86a8", p_face="#14141f", p_lado="#000000"),
    "Rosa": dict(clara="#fbe4ec", escura="#d98ca8",
                 b_face="#ffffff", b_lado="#a88a95", p_face="#4a1f35", p_lado="#1d0b15"),
}

RELOGIOS = {"Sem relógio": (0, 0), "3 min": (180, 0), "5 min": (300, 0),
            "10 min": (600, 0), "15 + 10": (900, 10)}
MODOS = {"Brancas": "w", "Pretas": "b", "2 jogadores": None}

CFG_PADRAO = {"dificuldade": "Médio", "modo": "Brancas", "tema": "Clássico", "relogio": "Sem relógio",
              "estilo": "3D", "sons": True, "animacao": True}


def tem_pecas_png():
    if not PIL_OK or not os.path.isdir(PASTA_PECAS):
        return False
    return all(os.path.isfile(os.path.join(PASTA_PECAS, f"{c}{p}.png")) for c in "wb" for p in "KQRBNP")


def escurecer(hexcor, fator):
    r, g, b = (int(hexcor[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * fator), int(g * fator), int(b * fator))


def formatar_tempo(s):
    s = max(0.0, s)
    if s < 10:
        return f"{s:04.1f}"
    m, seg = divmod(int(s), 60)
    return f"{m:02d}:{seg:02d}"


def aplicar_estilo(root):
    """Tema escuro moderno para todos os widgets ttk."""
    s = ttk.Style(root)
    s.theme_use("clam")
    root.configure(bg=BG)
    s.configure(".", background=BG, foreground=TEXTO, fieldbackground=CARD2, bordercolor=BG,
                lightcolor=BG, darkcolor=BG, troughcolor=CARD, focuscolor=BG)
    s.configure("TFrame", background=BG)
    s.configure("Card.TFrame", background=CARD)
    s.configure("TLabel", background=BG, foreground=TEXTO, font=("Segoe UI", 10))
    s.configure("Card.TLabel", background=CARD, foreground=TEXTO)
    s.configure("Suave.TLabel", foreground=SUAVE)
    s.configure("Titulo.TLabel", font=("Segoe UI", 34, "bold"))
    s.configure("Sec.TLabel", font=("Segoe UI", 9, "bold"), foreground=SUAVE)
    s.configure("Status.TLabel", font=("Segoe UI", 14, "bold"))
    s.configure("Nome.TLabel", background=CARD, font=("Segoe UI", 11, "bold"))
    s.configure("Mat.TLabel", background=CARD, foreground=ACCENT, font=("Segoe UI", 10, "bold"))
    for nome, cor in (("Clock", CARD2), ("ClockAtivo", ACCENT), ("ClockBaixo", "#c0392b")):
        s.configure(f"{nome}.TLabel", background=cor, foreground="#ffffff" if nome != "Clock" else TEXTO,
                    font=("Consolas", 18, "bold"), padding=(12, 3), anchor="center")
    s.configure("TButton", background=CARD2, foreground=TEXTO, padding=(10, 7), relief="flat",
                borderwidth=0, focusthickness=0)
    s.map("TButton", background=[("disabled", CARD), ("active", "#454957")],
          foreground=[("disabled", SUAVE)])
    s.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                font=("Segoe UI", 13, "bold"), padding=(40, 10))
    s.map("Accent.TButton", background=[("active", ACCENT_HOVER)])
    s.configure("Seg.Toolbutton", background=CARD2, foreground=TEXTO, padding=(14, 8), relief="flat",
                borderwidth=0, focusthickness=0, anchor="center", font=("Segoe UI", 10))
    s.map("Seg.Toolbutton", background=[("selected", ACCENT), ("active", "#454957")],
          foreground=[("selected", "#ffffff")])
    s.configure("TCheckbutton", background=BG, foreground=TEXTO, focusthickness=0)
    s.map("TCheckbutton", background=[("active", BG)], indicatorcolor=[("selected", ACCENT)])
    s.configure("TCombobox", fieldbackground=CARD2, background=CARD2, foreground=TEXTO,
                arrowcolor=TEXTO, padding=4, selectbackground=CARD2, selectforeground=TEXTO)
    s.map("TCombobox", fieldbackground=[("readonly", CARD2)], foreground=[("readonly", TEXTO)],
          selectbackground=[("readonly", CARD2)], selectforeground=[("readonly", TEXTO)])
    s.configure("Vertical.TScrollbar", background=CARD2, troughcolor=CARD, arrowcolor=SUAVE)
    root.option_add("*TCombobox*Listbox.background", CARD2)
    root.option_add("*TCombobox*Listbox.foreground", TEXTO)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")


# =====================================================================
# APLICAÇÃO (alterna entre menu e jogo, guarda preferências)
# =====================================================================
class App:
    def __init__(self, janela):
        self.janela = janela
        janela.title("Xadrez")
        janela.minsize(700, 640)
        aplicar_estilo(janela)
        self.cfg = self.carregar_cfg()
        self.sons = Sons()
        self.stockfish = motor.achar_stockfish()
        self.frame = None
        self.mostrar_menu()

    def carregar_cfg(self):
        cfg = dict(CFG_PADRAO)
        try:
            with open(ARQ_CFG, encoding="utf-8") as f:
                cfg.update(json.load(f))
        except (OSError, ValueError):
            pass
        return cfg

    def salvar_cfg(self, novos=None):
        if novos:
            self.cfg.update(novos)
        try:
            with open(ARQ_CFG, "w", encoding="utf-8") as f:
                json.dump(self.cfg, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def trocar(self, novo):
        if self.frame:
            self.frame.destroy()
        self.frame = novo
        novo.pack(fill="both", expand=True, padx=14, pady=12)

    def mostrar_menu(self):
        self.trocar(Menu(self.janela, self))

    def iniciar(self, cfg):
        self.salvar_cfg(cfg)
        self.trocar(Jogo(self.janela, self, dict(self.cfg)))


# =====================================================================
# MENU INICIAL
# =====================================================================
class Menu(ttk.Frame):
    def __init__(self, janela, app):
        super().__init__(janela)
        self.app = app
        cfg = app.cfg
        niveis = list(motor.NIVEIS) + (list(motor.STOCKFISH_NIVEIS) if app.stockfish else [])
        if cfg["dificuldade"] not in niveis:
            cfg["dificuldade"] = "Médio"
        estilos = ["3D", "Plano"] + (["PNG"] if tem_pecas_png() else [])
        if cfg["estilo"] not in estilos:
            cfg["estilo"] = "3D"
        if cfg["tema"] not in TEMAS:
            cfg["tema"] = "Clássico"

        self.v_dif = tk.StringVar(value=cfg["dificuldade"])
        self.v_modo = tk.StringVar(value=cfg["modo"])
        self.v_relogio = tk.StringVar(value=cfg["relogio"])
        self.v_tema = tk.StringVar(value=cfg["tema"])
        self.v_estilo = tk.StringVar(value=cfg["estilo"])

        centro = ttk.Frame(self)
        centro.pack(expand=True)
        ttk.Label(centro, text="♚ Xadrez", style="Titulo.TLabel").pack()
        ttk.Label(centro, text="Escolha como quer jogar", style="Suave.TLabel").pack(pady=(0, 14))

        self.secao(centro, "DIFICULDADE", self.v_dif, niveis, colunas=4)
        self.secao(centro, "JOGAR DE", self.v_modo, list(MODOS))
        self.secao(centro, "RELÓGIO", self.v_relogio, list(RELOGIOS), colunas=5)
        self.secao(centro, "ESTILO DAS PEÇAS", self.v_estilo, estilos)
        self.secao_temas(centro)

        ttk.Button(centro, text="JOGAR", style="Accent.TButton", command=self.jogar).pack(pady=(18, 4))
        if not app.stockfish:
            ttk.Label(centro, text="Dica: instale python-chess + Stockfish para ganhar níveis extras (veja o README).",
                      style="Suave.TLabel", font=("Segoe UI", 8)).pack(pady=(6, 0))

    def secao(self, pai, titulo, var, opcoes, colunas=6):
        ttk.Label(pai, text=titulo, style="Sec.TLabel").pack(pady=(12, 4))
        linha = ttk.Frame(pai)
        linha.pack()
        for i, o in enumerate(opcoes):
            ttk.Radiobutton(linha, text=o, value=o, variable=var, style="Seg.Toolbutton").grid(
                row=i // colunas, column=i % colunas, padx=2, pady=2, sticky="ew")

    def secao_temas(self, pai):
        ttk.Label(pai, text="TEMA DO TABULEIRO", style="Sec.TLabel").pack(pady=(12, 4))
        linha = ttk.Frame(pai)
        linha.pack()
        self.swatches = {}
        for i, nome in enumerate(TEMAS):
            cv = tk.Canvas(linha, width=66, height=74, bg=BG, highlightthickness=0, cursor="hand2")
            cv.grid(row=0, column=i, padx=3)
            cv.bind("<Button-1>", lambda e, n=nome: self.escolher_tema(n))
            self.swatches[nome] = cv
        self.pintar_swatches()

    def escolher_tema(self, nome):
        self.v_tema.set(nome)
        self.pintar_swatches()

    def pintar_swatches(self):
        for nome, cv in self.swatches.items():
            t = TEMAS[nome]
            cv.delete("all")
            for i in range(2):
                for j in range(2):
                    cor = t["clara"] if (i + j) % 2 == 0 else t["escura"]
                    cv.create_rectangle(9 + i * 24, 5 + j * 24, 33 + i * 24, 29 + j * 24, fill=cor, outline="")
            if nome == self.v_tema.get():
                cv.create_rectangle(6, 2, 60, 56, outline=ACCENT, width=3)
            cv.create_text(33, 65, text=nome, fill=TEXTO, font=("Segoe UI", 8))

    def jogar(self):
        self.app.iniciar({"dificuldade": self.v_dif.get(), "modo": self.v_modo.get(),
                          "relogio": self.v_relogio.get(), "tema": self.v_tema.get(),
                          "estilo": self.v_estilo.get()})


# =====================================================================
# TELA DO JOGO
# =====================================================================
class Jogo(ttk.Frame):
    def __init__(self, janela, app, cfg):
        super().__init__(janela)
        self.janela = janela
        self.app = app
        self.cfg = cfg
        self.humano = MODOS[cfg["modo"]]
        self.nivel = cfg["dificuldade"]
        self.seg, self.inc = RELOGIOS[cfg["relogio"]]
        self.tema = TEMAS[cfg["tema"]]
        self.estilo = cfg["estilo"]
        self.png_ok = tem_pecas_png()
        if self.estilo == "PNG" and not self.png_ok:
            self.estilo = "3D"
        self.cache_png = {}
        self.tam, self.ox, self.oy = 70, 0, 0
        self._redim_id = None
        self.virado = False
        self.geracao = 0
        self.animando = False
        self.pensando = False

        disponiveis = set(tkfont.families())
        self.fonte = "Arial"
        for nome in ("Segoe UI Symbol", "DejaVu Sans", "Apple Symbols", "Arial Unicode MS"):
            if nome in disponiveis:
                self.fonte = nome
                break

        self.var_sons = tk.BooleanVar(value=cfg.get("sons", True))
        self.var_anim = tk.BooleanVar(value=cfg.get("animacao", True))
        self.msg = tk.StringVar()
        self.v_tema = tk.StringVar(value=cfg["tema"])
        self.v_estilo = tk.StringVar(value=self.estilo)

        ttk.Label(self, textvariable=self.msg, style="Status.TLabel").pack(pady=(2, 8))
        corpo = ttk.Frame(self)
        corpo.pack(fill="both", expand=True)

        esquerda = ttk.Frame(corpo)
        esquerda.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(esquerda, width=560, height=560, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.clicar)
        self.canvas.bind("<Button-3>", self.clique_direito)
        self.canvas.bind("<Configure>", self.redimensionar)

        direita = ttk.Frame(corpo)
        direita.pack(side="right", fill="y", padx=(14, 0))
        self.cartao_topo = self.criar_cartao(direita)
        self.cartao_topo["frame"].pack(fill="x")

        hist_frame = ttk.Frame(direita, style="Card.TFrame", padding=(6, 6))
        hist_frame.pack(fill="both", expand=True, pady=10)
        self.hist = tk.Text(hist_frame, width=26, height=10, state="disabled", bg=CARD, fg=TEXTO,
                            relief="flat", font=("Consolas", 11), padx=8, pady=4, highlightthickness=0,
                            wrap="word", cursor="arrow")
        barra = ttk.Scrollbar(hist_frame, orient="vertical", command=self.hist.yview)
        self.hist.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.hist.pack(side="left", fill="both", expand=True)

        self.cartao_base = self.criar_cartao(direita)
        self.cartao_base["frame"].pack(fill="x")

        botoes = ttk.Frame(direita)
        botoes.pack(fill="x", pady=(10, 4))
        for i, (texto, cmd) in enumerate((
                ("↶ Desfazer", self.desfazer), ("💡 Dica", self.pedir_dica),
                ("⇅ Virar", self.virar), ("⟳ Novo jogo", self.novo_jogo),
                ("💾 Salvar PGN", self.salvar_pgn), ("📂 Abrir PGN", self.abrir_pgn))):
            ttk.Button(botoes, text=texto, command=cmd).grid(row=i // 2, column=i % 2, padx=2, pady=2, sticky="ew")
        ttk.Button(botoes, text="☰ Menu", command=app.mostrar_menu).grid(
            row=3, column=0, columnspan=2, padx=2, pady=2, sticky="ew")
        botoes.columnconfigure(0, weight=1)
        botoes.columnconfigure(1, weight=1)

        opcoes = ttk.Frame(direita)
        opcoes.pack(fill="x", pady=(6, 0))
        ttk.Checkbutton(opcoes, text="Sons", variable=self.var_sons, command=self.salvar_opcoes).grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(opcoes, text="Animações", variable=self.var_anim, command=self.salvar_opcoes).grid(row=0, column=1, sticky="w", padx=10)
        cb_tema = ttk.Combobox(opcoes, textvariable=self.v_tema, values=list(TEMAS), state="readonly", width=11)
        cb_tema.grid(row=1, column=0, pady=6, sticky="w")
        cb_tema.bind("<<ComboboxSelected>>", self.trocar_tema)
        estilos = ["3D", "Plano"] + (["PNG"] if self.png_ok else [])
        cb_estilo = ttk.Combobox(opcoes, textvariable=self.v_estilo, values=estilos, state="readonly", width=8)
        cb_estilo.grid(row=1, column=1, pady=6, padx=10, sticky="w")
        cb_estilo.bind("<<ComboboxSelected>>", self.trocar_estilo)

        self.janela.minsize(900, 700)
        self.novo_jogo()
        self.after(100, self.tick)

    # ------------------------------------------------------------ utilidades
    def vivo(self):
        try:
            return bool(self.winfo_exists())
        except tk.TclError:
            return False

    def real(self, a, b):
        """Converte coordenadas da tela <-> tabuleiro (a conversão é a sua própria inversa)."""
        return (7 - a, 7 - b) if self.virado else (a, b)

    def vez_computador(self):
        return self.humano is not None and self.estado.turno != self.humano

    def tocar(self, nome):
        if self.var_sons.get():
            self.app.sons.tocar(nome)

    def salvar_opcoes(self):
        self.app.salvar_cfg({"sons": self.var_sons.get(), "animacao": self.var_anim.get()})

    def trocar_tema(self, _=None):
        self.tema = TEMAS[self.v_tema.get()]
        self.app.salvar_cfg({"tema": self.v_tema.get()})
        self.desenhar()

    def trocar_estilo(self, _=None):
        self.estilo = self.v_estilo.get()
        self.app.salvar_cfg({"estilo": self.estilo})
        self.desenhar()

    def nome_cor(self, cor):
        return "Brancas" if cor == "w" else "Pretas"

    def nome_jogador(self, cor):
        if self.humano is None:
            return self.nome_cor(cor)
        return "Humano" if cor == self.humano else f"Computador ({self.nivel})"

    # ------------------------------------------------------------ cartões laterais
    def criar_cartao(self, pai):
        f = ttk.Frame(pai, style="Card.TFrame", padding=10)
        nome = ttk.Label(f, style="Nome.TLabel")
        mat = ttk.Label(f, style="Mat.TLabel")
        rel = ttk.Label(f, text="—", style="Clock.TLabel", width=7)
        cap = ttk.Label(f, style="Card.TLabel", font=(self.fonte, 14))
        nome.grid(row=0, column=0, sticky="w")
        mat.grid(row=0, column=1, sticky="w", padx=6)
        rel.grid(row=0, column=2, sticky="e")
        cap.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))
        f.columnconfigure(1, weight=1)
        return {"frame": f, "nome": nome, "mat": mat, "rel": rel, "cap": cap, "cor": "b"}

    # ------------------------------------------------------------ partida
    def novo_jogo(self, iniciar=True):
        self.geracao += 1
        self.estado = motor.Estado()
        self.selecionada = None
        self.destinos = []
        self.ultima = None
        self.dica = None
        self.pensando = False
        self.animando = False
        self.historico = []
        self.capturadas = {"w": [], "b": []}
        self.pilha = []
        self.posicoes = {self.estado.chave(): 1}
        self.tempo = {"w": float(self.seg), "b": float(self.seg)}
        self.virado = self.humano == "b"
        self.ultimo_tick = time.monotonic()
        self.verificar_fim()
        self.mostrar_status()
        self.atualizar_painel()
        self.desenhar()
        if iniciar and self.vez_computador():
            self.iniciar_computador()

    def virar(self):
        self.virado = not self.virado
        self.atualizar_painel()
        self.desenhar()

    def verificar_fim(self):
        """Recalcula se a partida acabou (mate, afogamento, repetição, 50 lances, material)."""
        e = self.estado
        sit = e.situacao()
        self.fim, self.motivo, self.resultado = False, "", "*"
        if sit == "mate":
            venc = "Pretas" if e.turno == "w" else "Brancas"
            self.fim, self.motivo = True, f"Xeque-mate! {venc} vencem."
            self.resultado = "0-1" if e.turno == "w" else "1-0"
        elif sit == "afogamento":
            self.fim, self.motivo, self.resultado = True, "Empate por afogamento.", "1/2-1/2"
        elif self.posicoes.get(e.chave(), 0) >= 3:
            self.fim, self.motivo, self.resultado = True, "Empate por tripla repetição.", "1/2-1/2"
        elif e.meio >= 100:
            self.fim, self.motivo, self.resultado = True, "Empate pela regra dos 50 lances.", "1/2-1/2"
        elif motor.material_insuficiente(e.tab):
            self.fim, self.motivo, self.resultado = True, "Empate por material insuficiente.", "1/2-1/2"
        vez = "brancas" if e.turno == "w" else "pretas"
        if self.fim:
            self.status_txt = self.motivo
        else:
            self.status_txt = f"Xeque! Vez das {vez}" if sit == "xeque" else f"Vez das {vez}"
        self.sit = sit
        return sit

    def mostrar_status(self):
        self.msg.set(self.status_txt)

    # ------------------------------------------------------------ desenho
    def redimensionar(self, ev):
        t = max(36, min(ev.width, ev.height) // 8)
        self.ox = (ev.width - 8 * t) // 2
        self.oy = (ev.height - 8 * t) // 2
        if t != self.tam:
            self.tam = t
            self.cache_png.clear()
        if self._redim_id:
            self.after_cancel(self._redim_id)
        self._redim_id = self.after(40, self._redesenhar)

    def _redesenhar(self):
        self._redim_id = None
        if self.vivo() and not self.animando:
            self.desenhar()

    def desenhar(self, ocultar=None):
        cv = self.canvas
        cv.delete("all")
        tab = self.estado.tab
        t = self.tema
        tam, ox, oy = self.tam, self.ox, self.oy
        s = tam / 70

        rei_xeque = None
        if self.sit in ("xeque", "mate"):
            rei_xeque = motor.achar_rei(tab, self.estado.turno)

        casas = []
        for dl in range(8):
            for dc in range(8):
                l, c = self.real(dl, dc)
                x, y = ox + dc * tam, oy + dl * tam
                cor = t["clara"] if (l + c) % 2 == 0 else t["escura"]
                if self.ultima and (l, c) in self.ultima:
                    cor = COR_ULTIMA
                if self.dica and (l, c) in self.dica:
                    cor = COR_DICA
                if self.selecionada == (l, c):
                    cor = COR_SELECAO
                if rei_xeque == (l, c):
                    cor = COR_XEQUE
                cv.create_rectangle(x, y, x + tam, y + tam, fill=cor, outline="")
                casas.append((l, c, x, y, cor))
        # peças depois de todas as casas: a sombra/espessura nunca é coberta pela casa vizinha
        for l, c, x, y, cor in casas:
            p = tab[l][c]
            if p != " " and (l, c) != ocultar:
                self.desenhar_peca(p, x + tam / 2, y + tam / 2, cor)

        for l, c in self.destinos:
            dl, dc = self.real(l, c)
            cx, cy = ox + dc * tam + tam / 2, oy + dl * tam + tam / 2
            if tab[l][c] != " " or ((l, c) == self.estado.en_passant and tab[self.selecionada[0]][self.selecionada[1]].upper() == "P"):
                r = tam * 0.43
                cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#2e7d32", width=max(3, int(4 * s)))
            else:
                r = tam * 0.13
                cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#2e7d32", outline="")

        fonte_coord = ("Arial", max(7, int(8 * s)), "bold")
        for i in range(8):
            letra = "abcdefgh"[self.real(0, i)[1]]
            numero = 8 - self.real(i, 0)[0]
            cv.create_text(ox + i * tam + tam - 7 * s, oy + 8 * tam - 8 * s, text=letra, font=fonte_coord, fill="#555")
            cv.create_text(ox + 8 * s, oy + i * tam + 10 * s, text=str(numero), font=fonte_coord, fill="#555")

        if self.fim:
            cx, cy = ox + 4 * tam, oy + 4 * tam
            cv.create_rectangle(cx - 3.6 * tam, cy - 0.75 * tam, cx + 3.6 * tam, cy + 0.75 * tam,
                                fill="#16181d", outline=ACCENT, width=2)
            cv.create_text(cx, cy - 0.17 * tam, text=self.motivo, fill="#ffffff",
                           font=("Segoe UI", max(10, int(tam * 0.27)), "bold"))
            cv.create_text(cx, cy + 0.38 * tam, text="Clique em  ⟳ Novo jogo  para jogar de novo",
                           fill=SUAVE, font=("Segoe UI", max(8, int(tam * 0.15))))

    def imagem_png(self, p):
        tam = int(self.tam * 0.94)
        chave = (p, tam)
        if chave not in self.cache_png:
            arq = os.path.join(PASTA_PECAS, f"{cor_da_peca(p)}{p.upper()}.png")
            img = Image.open(arq).convert("RGBA").resize((tam, tam), RESAMP)
            self.cache_png[chave] = ImageTk.PhotoImage(img)
        return self.cache_png[chave]

    def desenhar_peca(self, p, x, y, cor_casa, tag="peca"):
        cv = self.canvas
        t = self.tema
        s = self.tam / 70

        if self.estilo == "PNG" and self.png_ok:
            cv.create_image(x, y - 2 * s, image=self.imagem_png(p), tags=tag)
            return

        simbolo = motor.SIMBOLOS[p.lower()]
        fonte = (self.fonte, max(10, int(40 * s)))
        if p.isupper():
            face, lado, brilho = t["b_face"], t["b_lado"], "#ffffff"
        else:
            face, lado, brilho = t["p_face"], t["p_lado"], "#8a8a8a"
        x, y = x - 2 * s, y - 4 * s

        if self.estilo == "3D":
            cv.create_oval(x - 22 * s, y + 20 * s, x + 28 * s, y + 33 * s,
                           fill=escurecer(cor_casa, 0.70), outline="", tags=tag)
            for i in range(7, 0, -1):  # espessura: cópias deslocadas para baixo/direita
                cv.create_text(x + i * 0.5 * s, y + i * 0.9 * s, text=simbolo, font=fonte, fill=lado, tags=tag)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            cv.create_text(x + dx * 1.4 * s, y + dy * 1.4 * s, text=simbolo, font=fonte, fill="#151515", tags=tag)
        if self.estilo == "3D":
            cv.create_text(x - 1.2 * s, y - 1.2 * s, text=simbolo, font=fonte, fill=brilho, tags=tag)
        cv.create_text(x, y, text=simbolo, font=fonte, fill=face, tags=tag)

    # ------------------------------------------------------------ painel lateral
    def atualizar_painel(self):
        cor_topo = "w" if self.virado else "b"
        mat = {c: sum(motor.VALORES[p.lower()] for p in self.capturadas[c]) for c in "wb"}
        for cartao, cor in ((self.cartao_topo, cor_topo), (self.cartao_base, oposta(cor_topo))):
            cartao["cor"] = cor
            cartao["nome"].config(text=f"{self.nome_cor(cor)} — {self.nome_jogador(cor)}"
                                  if self.humano is not None else self.nome_cor(cor))
            dif = mat[cor] - mat[oposta(cor)]
            cartao["mat"].config(text=f"+{dif // 100}" if dif >= 100 else "")
            ordenadas = sorted(self.capturadas[cor], key=lambda p: motor.VALORES[p.lower()])
            cartao["cap"].config(text=" ".join(motor.SIMBOLOS[p.lower()] for p in ordenadas))
        self.atualizar_relogios()

        linhas = []
        for i in range(0, len(self.historico), 2):
            s = f"{i // 2 + 1:>3}. {self.historico[i]:<9}"
            if i + 1 < len(self.historico):
                s += self.historico[i + 1]
            linhas.append(s)
        self.hist.config(state="normal")
        self.hist.delete("1.0", "end")
        self.hist.insert("1.0", "\n".join(linhas))
        self.hist.see("end")
        self.hist.config(state="disabled")

    def atualizar_relogios(self):
        for cartao in (self.cartao_topo, self.cartao_base):
            cor = cartao["cor"]
            if not self.seg:
                cartao["rel"].config(text="—", style="Clock.TLabel")
                continue
            t = self.tempo[cor]
            ativo = cor == self.estado.turno and not self.fim
            estilo = "ClockBaixo.TLabel" if (t < 20 and ativo) else ("ClockAtivo.TLabel" if ativo else "Clock.TLabel")
            cartao["rel"].config(text=formatar_tempo(t), style=estilo)

    def tick(self):
        if not self.vivo():
            return
        agora = time.monotonic()
        dt = agora - self.ultimo_tick
        self.ultimo_tick = agora
        if self.seg and not self.fim:
            cor = self.estado.turno
            self.tempo[cor] -= dt
            if self.tempo[cor] <= 0:
                self.tempo[cor] = 0.0
                self.terminar_por_tempo(cor)
        self.atualizar_relogios()
        self.after(100, self.tick)

    def terminar_por_tempo(self, perdedor):
        self.geracao += 1
        self.pensando = False
        self.fim = True
        venc = self.nome_cor(oposta(perdedor))
        self.motivo = f"Tempo esgotado! {venc} vencem."
        self.status_txt = self.motivo
        self.resultado = "0-1" if perdedor == "w" else "1-0"
        self.selecionada, self.destinos = None, []
        self.tocar("fim")
        self.mostrar_status()
        self.desenhar()

    # ------------------------------------------------------------ interação
    def clique_direito(self, _):
        self.selecionada, self.destinos, self.dica = None, [], None
        self.desenhar()

    def clicar(self, ev):
        if self.fim or self.pensando or self.animando or self.vez_computador():
            return
        dc, dl = (ev.x - self.ox) // self.tam, (ev.y - self.oy) // self.tam
        if not dentro(dl, dc):
            return
        l, c = self.real(dl, dc)
        self.dica = None

        if self.selecionada and (l, c) in self.destinos:
            origem = self.selecionada
            peca = self.estado.tab[origem[0]][origem[1]]
            promo = "Q"
            if peca.upper() == "P" and l in (0, 7):
                promo = self.perguntar_promocao()
            self.animar_e_jogar(origem, (l, c), promo)
            return

        p = self.estado.tab[l][c]
        if p != " " and cor_da_peca(p) == self.estado.turno:
            self.selecionada = (l, c)
            self.destinos = self.estado.movimentos_legais(l, c)
        else:
            self.selecionada, self.destinos = None, []
            if p != " ":
                self.tocar("erro")
        self.desenhar()

    def perguntar_promocao(self):
        top = tk.Toplevel(self, bg=BG)
        top.title("Promoção")
        top.transient(self.winfo_toplevel())
        top.resizable(False, False)
        try:  # alguns gerenciadores de janela exigem que a janela esteja visível antes do grab
            top.wait_visibility()
            top.grab_set()
        except tk.TclError:
            pass
        escolha = tk.StringVar(value="Q")
        ttk.Label(top, text="Promover o peão a:", font=("Segoe UI", 11, "bold")).pack(padx=24, pady=(14, 8))
        for letra, nome in (("Q", "♛  Dama"), ("R", "♜  Torre"), ("B", "♝  Bispo"), ("N", "♞  Cavalo")):
            ttk.Button(top, text=nome, width=14,
                       command=lambda x=letra: (escolha.set(x), top.destroy())).pack(padx=24, pady=2)
        ttk.Frame(top, height=10).pack()
        top.protocol("WM_DELETE_WINDOW", top.destroy)
        self.wait_window(top)
        return escolha.get()

    # ------------------------------------------------------------ jogar um lance
    def animar_e_jogar(self, origem, destino, promo="Q"):
        """Desliza a peça de uma casa para a outra e só então executa o lance."""
        if not self.var_anim.get():
            self.executar_jogada(origem, destino, promo)
            return
        geracao = self.geracao
        self.animando = True
        self.selecionada, self.destinos, self.dica = None, [], None
        peca = self.estado.tab[origem[0]][origem[1]]
        self.desenhar(ocultar=origem)
        tam = self.tam
        dl0, dc0 = self.real(*origem)
        dl1, dc1 = self.real(*destino)
        x0, y0 = self.ox + dc0 * tam + tam / 2, self.oy + dl0 * tam + tam / 2
        x1, y1 = self.ox + dc1 * tam + tam / 2, self.oy + dl1 * tam + tam / 2
        cor_casa = self.tema["clara"] if (origem[0] + origem[1]) % 2 == 0 else self.tema["escura"]
        self.desenhar_peca(peca, x0, y0, cor_casa, tag="anim")
        passos = 10
        dx, dy = (x1 - x0) / passos, (y1 - y0) / passos

        def passo(i):
            if not self.vivo() or geracao != self.geracao:
                return
            if i < passos:
                self.canvas.move("anim", dx, dy)
                self.after(14, lambda: passo(i + 1))
            else:
                self.animando = False
                self.executar_jogada(origem, destino, promo)

        passo(0)

    def executar_jogada(self, origem, destino, promo="Q", *, som=True, render=True, auto=True):
        e = self.estado
        (l0, c0), (l1, c1) = origem, destino
        peca = e.tab[l0][c0]
        alvo = e.tab[l1][c1]
        tipo = peca.upper()
        cor = cor_da_peca(peca)
        notacao = motor.san(e, origem, destino, promo)

        self.pilha.append((e.copiar(), self.ultima, {k: list(v) for k, v in self.capturadas.items()},
                           len(self.historico), dict(self.posicoes), dict(self.tempo)))

        captura = alvo != " "
        if tipo == "P" and c0 != c1 and alvo == " ":  # en passant
            alvo, captura = e.tab[l0][c1], True
        if captura:
            self.capturadas[cor].append(alvo)
        roque = tipo == "K" and abs(c1 - c0) == 2

        e.aplicar(origem, destino, promo)
        if self.seg:
            self.tempo[cor] += self.inc
        self.historico.append(notacao)
        chave = e.chave()
        self.posicoes[chave] = self.posicoes.get(chave, 0) + 1
        self.ultima = (origem, destino)
        self.selecionada, self.destinos, self.dica = None, [], None
        sit = self.verificar_fim()

        if som:
            if self.fim:
                self.tocar("fim")
            elif sit == "xeque":
                self.tocar("xeque")
            elif captura:
                self.tocar("captura")
            elif roque:
                self.tocar("roque")
            else:
                self.tocar("mover")
        if render:
            self.mostrar_status()
            self.atualizar_painel()
            self.desenhar()
        if auto and not self.fim and self.vez_computador():
            self.iniciar_computador()

    def desfazer(self):
        if self.pensando or self.animando or not self.pilha:
            return
        self.geracao += 1
        self._voltar()
        while self.humano is not None and self.estado.turno != self.humano and self.pilha:
            self._voltar()
        self.selecionada, self.destinos, self.dica = None, [], None
        self.ultimo_tick = time.monotonic()
        self.verificar_fim()
        self.mostrar_status()
        self.atualizar_painel()
        self.desenhar()
        if not self.fim and self.vez_computador():
            self.iniciar_computador()

    def _voltar(self):
        est, ult, cap, n, pos, tempo = self.pilha.pop()
        self.estado, self.ultima, self.capturadas = est, ult, cap
        self.posicoes, self.tempo = pos, tempo
        del self.historico[n:]

    # ------------------------------------------------------------ computador (em thread)
    def iniciar_computador(self):
        self.pensando = True
        self.msg.set("Computador pensando…")
        geracao = self.geracao

        niv = motor.NIVEIS.get(self.nivel)
        if niv and niv["livro"]:
            livro = motor.escolher_livro(self.estado, self.historico)
            if livro:
                self.after(450, lambda: self.concluir_computador(geracao, livro))
                return

        copia = self.estado.copiar()
        lance_n = len(self.historico) // 2 + 1
        resultado = [None]

        def trabalho():
            try:
                if self.nivel in motor.STOCKFISH_NIVEIS and self.app.stockfish:
                    skill, tempo = motor.STOCKFISH_NIVEIS[self.nivel]
                    resultado[0] = motor.jogada_stockfish(copia, self.app.stockfish, skill, tempo, lance_n)
                else:
                    n = niv or motor.NIVEIS["Médio"]
                    resultado[0] = motor.melhor_jogada(copia, n["prof"], n["tempo"], n["aleatorio"], n["q"])
            except Exception:
                try:
                    resultado[0] = motor.melhor_jogada(copia, 2, 1.0)
                except Exception:
                    resultado[0] = None

        t = threading.Thread(target=trabalho, daemon=True)
        t.start()
        self.aguardar(t, resultado, geracao, self.concluir_computador)

    def aguardar(self, t, resultado, geracao, quando_pronto):
        if not self.vivo():
            return
        if t.is_alive():
            self.after(80, lambda: self.aguardar(t, resultado, geracao, quando_pronto))
            return
        quando_pronto(geracao, resultado[0])

    def concluir_computador(self, geracao, jogada):
        if not self.vivo() or geracao != self.geracao:
            return
        self.pensando = False
        if jogada:
            self.animar_e_jogar(*jogada)
        else:
            self.mostrar_status()

    # ------------------------------------------------------------ dica
    def pedir_dica(self):
        if self.fim or self.pensando or self.animando or self.vez_computador():
            return
        self.pensando = True
        self.msg.set("Calculando uma dica…")
        geracao = self.geracao
        copia = self.estado.copiar()
        resultado = [None]

        def trabalho():
            try:
                resultado[0] = motor.melhor_jogada(copia, 4, 2.0)
            except Exception:
                resultado[0] = None

        t = threading.Thread(target=trabalho, daemon=True)
        t.start()
        self.aguardar(t, resultado, geracao, self.concluir_dica)

    def concluir_dica(self, geracao, jogada):
        if not self.vivo() or geracao != self.geracao:
            return
        self.pensando = False
        self.mostrar_status()
        if jogada:
            self.dica = (jogada[0], jogada[1])
            self.selecionada, self.destinos = None, []
            self.desenhar()

    # ------------------------------------------------------------ PGN
    def salvar_pgn(self):
        caminho = filedialog.asksaveasfilename(
            defaultextension=".pgn", initialfile="partida.pgn",
            filetypes=[("Partida PGN", "*.pgn"), ("Todos os arquivos", "*.*")])
        if not caminho:
            return
        cab = {"Event": "Partida casual", "Site": "Xadrez (Python)",
               "Date": datetime.date.today().strftime("%Y.%m.%d"), "Round": "-",
               "White": self.nome_jogador("w"), "Black": self.nome_jogador("b"), "Result": self.resultado}
        try:
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(motor.gerar_pgn(self.historico, cab, self.resultado))
        except OSError as erro:
            messagebox.showerror("Erro ao salvar", str(erro))
            return
        messagebox.showinfo("Partida salva", f"Partida salva em:\n{caminho}")

    def abrir_pgn(self):
        if self.pensando or self.animando:
            return
        caminho = filedialog.askopenfilename(
            filetypes=[("Partida PGN", "*.pgn"), ("Todos os arquivos", "*.*")])
        if not caminho:
            return
        try:
            with open(caminho, encoding="utf-8", errors="replace") as f:
                texto = f.read()
            _, lances = motor.ler_pgn(texto)
            if not lances:
                raise ValueError("Nenhum lance encontrado no arquivo.")
            jogadas = motor.reproduzir(lances)
        except (OSError, ValueError) as erro:
            messagebox.showerror("Não foi possível abrir o PGN", str(erro))
            return
        self.novo_jogo(iniciar=False)
        for origem, destino, promo in jogadas:
            self.executar_jogada(origem, destino, promo, som=False, render=False, auto=False)
        self.ultimo_tick = time.monotonic()
        self.mostrar_status()
        self.atualizar_painel()
        self.desenhar()
        if not self.fim and self.vez_computador():
            self.iniciar_computador()
