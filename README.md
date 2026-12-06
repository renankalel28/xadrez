# Xadrez em Python

Jogo de xadrez completo com interface moderna em tkinter.

## Como rodar

```
python main.py
```

Só precisa do Python 3.8+ com tkinter (já vem com o Python no Windows e no macOS;
no Linux: `sudo apt install python3-tk`). Mantenha todos os arquivos na mesma pasta.

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `main.py` | Ponto de entrada |
| `ui.py` | Interface: menu inicial, tabuleiro, relógio, animações, painel lateral |
| `motor.py` | Regras, IA (busca alfa-beta), notação SAN/PGN/FEN, Stockfish opcional |
| `sons.py` | Efeitos sonoros gerados por código (não precisa de arquivos de áudio) |
| `gerar_pecas.py` | Gera as peças PNG com visual 3D (opcional) |
| `pecas/` | As 12 peças PNG já geradas |

## Recursos

- **Menu inicial:** dificuldade, jogar de brancas/pretas/2 jogadores, relógio, tema e estilo das peças.
  As escolhas ficam salvas em `~/.xadrez_config.json`.
- **IA:** níveis Fácil, Médio, Difícil e Mestre (busca com poda alfa-beta, aprofundamento iterativo
  com limite de tempo, busca de capturas, tabelas de posição e pequeno livro de aberturas).
- **Regras completas:** roque, en passant, promoção (você escolhe a peça), xeque, mate, afogamento,
  tripla repetição, regra dos 50 lances e material insuficiente.
- **Relógio** com incremento (ex.: 15 + 10) e derrota por tempo.
- **Peças:** 3D simulado, plano ou PNG. **5 temas** de tabuleiro, trocáveis durante a partida.
- **Animação** do lance e **sons** (liga/desliga no painel).
- **Tabuleiro redimensionável:** arraste o canto da janela.
- **Painel:** histórico em notação algébrica, peças capturadas, vantagem de material.
- **Botões:** Desfazer, Dica (💡 destaca em azul o melhor lance), Virar tabuleiro, Novo jogo,
  Salvar/Abrir PGN. Clique direito cancela a seleção.

## Opcional: peças PNG

```
pip install Pillow
python gerar_pecas.py
```

(A pasta `pecas/` já vem pronta.) Você pode substituir os arquivos por qualquer conjunto de peças:
mantenha os nomes `wK.png`, `wQ.png`, `wR.png`, `wB.png`, `wN.png`, `wP.png` e `bK.png` ... `bP.png`,
com fundo transparente. No Linux, se o estilo "PNG" não aparecer, instale também `python3-pil.imagetk`.

## Opcional: jogar contra o Stockfish

1. `pip install python-chess`
2. Baixe o Stockfish em https://stockfishchess.org/download/
3. Coloque o executável na pasta do jogo (nome começando com `stockfish`), ou deixe-o no PATH,
   ou defina a variável de ambiente `STOCKFISH_PATH` com o caminho completo.

Os níveis "Stockfish (médio)" e "Stockfish (máximo)" aparecerão no menu.

## Personalizando

- Novos temas: adicione uma entrada em `TEMAS` no `ui.py`.
- Ajustar a força da IA: edite `NIVEIS` no `motor.py` (`prof` = profundidade máxima,
  `tempo` = segundos por lance).
- Mais aberturas: edite `LIVRO` no `motor.py`.
