"""Ponto de entrada do jogo de xadrez.  Execute:  python main.py"""
import tkinter as tk

from ui import App


def main():
    janela = tk.Tk()
    App(janela)
    janela.mainloop()


if __name__ == "__main__":
    main()
