"""Gera as 12 peças em PNG (pasta 'pecas/') com visual 3D: sombra, espessura, bisel e brilho.

Uso:   python gerar_pecas.py
Exige: pip install Pillow  e uma fonte do sistema com os símbolos de xadrez
       (Segoe UI Symbol no Windows, DejaVu Sans no Linux, Apple Symbols no macOS).

Depois de gerar, escolha "PNG" em "Peças" no menu do jogo. Você também pode
trocar os arquivos por qualquer conjunto de peças seu: basta manter os nomes
wK.png, wQ.png, ... bP.png (w = brancas, b = pretas) com fundo transparente.
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

TAM = 512
SAIDA = 256
SIMBOLOS = {"K": "\u265a", "Q": "\u265b", "R": "\u265c", "B": "\u265d", "N": "\u265e", "P": "\u265f"}

FONTES = [
    "C:/Windows/Fonts/seguisym.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/System/Library/Fonts/Apple Symbols.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "DejaVuSans.ttf",
]

# cores: (topo do gradiente, base do gradiente, lado/espessura, contorno, luz da borda)
PALETAS = {
    "w": dict(topo=(255, 252, 240), base=(205, 198, 180), lado=(120, 112, 96),
              contorno=(40, 36, 30), luz=(255, 255, 255)),
    "b": dict(topo=(88, 88, 96), base=(24, 24, 30), lado=(8, 8, 10),
              contorno=(0, 0, 0), luz=(190, 190, 205)),
}


def achar_fonte():
    for caminho in FONTES:
        try:
            return ImageFont.truetype(caminho, 400)
        except OSError:
            continue
    sys.exit("Nenhuma fonte com símbolos de xadrez encontrada. Edite a lista FONTES em gerar_pecas.py.")


def mascara(simbolo, fonte):
    img = Image.new("L", (TAM, TAM), 0)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = d.textbbox((0, 0), simbolo, font=fonte)
    d.text(((TAM - (x1 - x0)) / 2 - x0, (TAM - (y1 - y0)) / 2 - y0 - 24), simbolo, font=fonte, fill=255)
    return img


def camada(cor, alfa):
    img = Image.new("RGBA", (TAM, TAM), cor + (255,))
    img.putalpha(alfa)
    return img


def desenhar(simbolo, paleta, fonte):
    m = mascara(simbolo, fonte)
    saida = Image.new("RGBA", (TAM, TAM), (0, 0, 0, 0))

    # sombra suave projetada no chão
    sombra = ImageChops.offset(m, 22, 34).filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55))
    saida = Image.alpha_composite(saida, camada((0, 0, 0), sombra))

    # espessura (extrusão para baixo/direita)
    for i in range(18, 0, -1):
        saida = Image.alpha_composite(saida, camada(paleta["lado"], ImageChops.offset(m, i // 2, i)))

    # contorno
    contorno = m.filter(ImageFilter.MaxFilter(9))
    saida = Image.alpha_composite(saida, camada(paleta["contorno"], contorno))

    # corpo com gradiente vertical
    grad = Image.linear_gradient("L").resize((TAM, TAM))
    corpo = ImageOps.colorize(grad, black=paleta["topo"], white=paleta["base"]).convert("RGBA")
    corpo.putalpha(m)
    saida = Image.alpha_composite(saida, corpo)

    # bisel: luz na borda superior esquerda, sombra na inferior direita
    luz = ImageChops.subtract(m, ImageChops.offset(m, 8, 8)).filter(ImageFilter.GaussianBlur(2.5))
    luz = ImageChops.multiply(luz, m.point(lambda v: 255 if v else 0))
    escuro = ImageChops.subtract(m, ImageChops.offset(m, -8, -8)).filter(ImageFilter.GaussianBlur(2.5))
    escuro = ImageChops.multiply(escuro, m.point(lambda v: 255 if v else 0))
    saida = Image.alpha_composite(saida, camada(paleta["luz"], luz.point(lambda v: int(v * 0.85))))
    saida = Image.alpha_composite(saida, camada((0, 0, 0), escuro.point(lambda v: int(v * 0.45))))

    return saida.resize((SAIDA, SAIDA), Image.LANCZOS)


def main():
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pecas")
    os.makedirs(pasta, exist_ok=True)
    fonte = achar_fonte()
    for cor, paleta in PALETAS.items():
        for letra, simbolo in SIMBOLOS.items():
            desenhar(simbolo, paleta, fonte).save(os.path.join(pasta, f"{cor}{letra}.png"))
            print("gerado:", f"{cor}{letra}.png")
    print(f"\nPronto! 12 peças salvas em: {pasta}")


if __name__ == "__main__":
    main()
