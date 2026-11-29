"""Gera o ícone do programa (.ico) só com Python padrão: quadrado arredondado azul com três controles deslizantes.

Uso: python -m central.icone  -> recria central/icone.ico (o programa também cria se faltar)."""
from __future__ import annotations

import struct
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent / "icone.ico"


def _pixel(x: float, y: float) -> tuple[int, int, int, int]:
    def caixa(x0, y0, x1, y1, r):
        cx, cy = min(max(x, x0 + r), x1 - r), min(max(y, y0 + r), y1 - r)
        return (x - cx) ** 2 + (y - cy) ** 2 <= r * r and x0 <= x <= x1 and y0 <= y <= y1

    # botões dos controles deslizantes (por cima de tudo)
    for bx, by in ((0.36, 0.30), (0.64, 0.50), (0.44, 0.70)):
        if (x - bx) ** 2 + (y - by) ** 2 <= 0.085 ** 2:
            return (255, 255, 255, 255)
    for ly in (0.30, 0.50, 0.70):                        # trilhos
        if caixa(0.20, ly - 0.022, 0.80, ly + 0.022, 0.022):
            return (205, 222, 255, 255)
    if caixa(0.04, 0.04, 0.96, 0.96, 0.20):              # fundo
        t = y                                            # degradê vertical
        return (int(58 + 30 * t), int(110 - 40 * t), int(235 - 40 * t), 255)
    return (0, 0, 0, 0)


def _imagem(n: int) -> bytes:
    ss = 4
    linhas = []
    for py in range(n):
        linha = bytearray()
        for px in range(n):
            soma = [0, 0, 0, 0]
            for i in range(ss):
                for j in range(ss):
                    r, g, b, a = _pixel((px + (i + 0.5) / ss) / n, (py + (j + 0.5) / ss) / n)
                    soma[0] += r * a
                    soma[1] += g * a
                    soma[2] += b * a
                    soma[3] += a
            a = soma[3]
            r, g, b = ((round(soma[k] / a) for k in range(3)) if a else (0, 0, 0))
            linha += bytes((b, g, r, round(a / (ss * ss))))
        linhas.append(bytes(linha))
    cab = struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    return cab + b"".join(reversed(linhas)) + b"\x00" * (((n + 31) // 32) * 4 * n)


def gerar(arquivo: Path = ARQUIVO) -> Path:
    tamanhos = (16, 24, 32, 48, 64, 128)
    imagens = [_imagem(n) for n in tamanhos]
    saida = struct.pack("<HHH", 0, 1, len(tamanhos))
    pos = 6 + 16 * len(tamanhos)
    for n, img in zip(tamanhos, imagens):
        saida += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(img), pos)
        pos += len(img)
    arquivo.write_bytes(saida + b"".join(imagens))
    return arquivo


def garantir(arquivo: Path = ARQUIVO) -> Path:
    if not arquivo.exists():
        gerar(arquivo)
    return arquivo


if __name__ == "__main__":
    print(gerar())
