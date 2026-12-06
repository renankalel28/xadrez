"""Efeitos sonoros gerados por código (nenhum arquivo de áudio é necessário).

Os sons são sintetizados como arquivos .wav temporários e tocados com o que o
sistema oferece: winsound (Windows), afplay (macOS) ou paplay/aplay/play (Linux).
Se nada estiver disponível, o jogo simplesmente fica em silêncio.
"""
import atexit
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

TAXA = 22050


def _tom(freqs, dur, vol=0.6, decaimento=30.0, ruido=0.0):
    """Soma de senoides com envelope exponencial (+ ruído opcional para dar 'madeira')."""
    amostras = []
    for i in range(int(TAXA * dur)):
        t = i / TAXA
        v = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        if ruido:
            v = v * (1 - ruido) + random.uniform(-1, 1) * ruido
        amostras.append(v * math.exp(-decaimento * t) * vol)
    return amostras


def _silencio(dur):
    return [0.0] * int(TAXA * dur)


def _gerar():
    random.seed(1)
    mover = _tom([200, 420], 0.12, 0.8, 38, 0.45)
    return {
        "mover": mover,
        "captura": _tom([150, 330], 0.20, 1.0, 22, 0.65),
        "roque": mover + _silencio(0.05) + mover,
        "xeque": _tom([660, 990], 0.28, 0.5, 9),
        "fim": (_tom([523], 0.16, 0.6, 8) + _tom([659], 0.16, 0.6, 8)
                + _tom([784], 0.16, 0.6, 8) + _tom([1046], 0.5, 0.6, 5)),
        "erro": _tom([140], 0.15, 0.6, 18),
    }


def _salvar(caminho, amostras):
    with wave.open(caminho, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, a)) * 32767)) for a in amostras))


class Sons:
    def __init__(self):
        self.arquivos = {}
        self.pasta = None
        self.player = None
        try:
            self.pasta = tempfile.mkdtemp(prefix="xadrez_sons_")
            atexit.register(shutil.rmtree, self.pasta, True)
            for nome, amostras in _gerar().items():
                caminho = os.path.join(self.pasta, nome + ".wav")
                _salvar(caminho, amostras)
                self.arquivos[nome] = caminho
        except Exception:
            self.arquivos = {}
        self.player = self._achar_player()

    @staticmethod
    def _achar_player():
        if sys.platform.startswith("win"):
            return "winsound"
        if sys.platform == "darwin":
            return ["afplay"] if shutil.which("afplay") else None
        for cmd in (["paplay"], ["aplay", "-q"], ["play", "-q"]):
            if shutil.which(cmd[0]):
                return cmd
        return None

    def tocar(self, nome):
        caminho = self.arquivos.get(nome)
        if not caminho or not self.player:
            return
        try:
            if self.player == "winsound":
                import winsound
                winsound.PlaySound(caminho, winsound.SND_FILENAME | winsound.SND_ASYNC)
            else:
                subprocess.Popen(self.player + [caminho], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
        except Exception:
            pass
