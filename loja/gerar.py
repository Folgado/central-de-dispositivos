"""Gera a versão para a Microsoft Store: .exe (PyInstaller) + pacote MSIX.

Uso (na raiz do repositório):
    python loja\\gerar.py            -> dist\\CentralDeDispositivos\\ (exe) e dist\\CentralDeDispositivos.msix
    python loja\\gerar.py --so-exe   -> só o executável

Precisa de: PyInstaller (pip install pyinstaller) e o Windows SDK (makeappx.exe).
Os dados de identidade do pacote (nome, editor) vêm do Partner Center e ficam em loja\\identidade.json."""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from central import NOME, VERSAO  # noqa: E402
from central.icone import _pixel, gerar as gerar_ico  # noqa: E402

LOJA = RAIZ / "loja"
DIST = RAIZ / "dist"
APP = DIST / "CentralDeDispositivos"
LAYOUT = DIST / "msix"


# ---------------------------------------------------------------- imagens (PNG só com Python padrão)
def png(largura: int, altura: int, margem: float = 0.0) -> bytes:
    """Ícone centralizado num quadro transparente (margem = fração livre em volta, como pede a Store)."""
    lado = min(largura, altura) * (1 - 2 * margem)
    x0, y0, ss = (largura - lado) / 2, (altura - lado) / 2, 3
    linhas = []
    for py in range(altura):
        linha = bytearray(b"\x00")
        for px in range(largura):
            soma = [0, 0, 0, 0]
            for i in range(ss):
                for j in range(ss):
                    u, v = (px + (i + .5) / ss - x0) / lado, (py + (j + .5) / ss - y0) / lado
                    r, g, b, a = _pixel(u, v) if 0 <= u <= 1 and 0 <= v <= 1 else (0, 0, 0, 0)
                    soma[0] += r * a
                    soma[1] += g * a
                    soma[2] += b * a
                    soma[3] += a
            a = soma[3]
            linha += bytes([round(soma[k] / a) if a else 0 for k in range(3)] + [round(a / ss / ss)])
        linhas.append(bytes(linha))

    def bloco(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados))
    return (b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 6, 0, 0, 0))
            + bloco(b"IDAT", zlib.compress(b"".join(linhas), 9)) + bloco(b"IEND", b""))


LOGOS = {  # arquivo: (largura, altura, margem)
    "StoreLogo.png": (50, 50, 0), "Square44x44Logo.png": (44, 44, 0),
    "Square44x44Logo.targetsize-44_altform-unplated.png": (44, 44, 0),
    "Square150x150Logo.png": (150, 150, .18), "Wide310x150Logo.png": (310, 150, .18),
    "Square310x310Logo.png": (310, 310, .2), "SplashScreen.png": (620, 300, .2),
}


# ---------------------------------------------------------------- etapas
def gerar_exe() -> None:
    gerar_ico()
    sep = ";"
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--onedir",
            "--name", "CentralDeDispositivos", "--icon", str(RAIZ / "central" / "icone.ico"),
            "--distpath", str(DIST), "--workpath", str(DIST / "build"), "--specpath", str(DIST / "build"),
            "--add-data", f"{RAIZ / 'central' / 'controles' / 'listar_dispositivos.ps1'}{sep}central/controles",
            "--add-data", f"{RAIZ / 'central' / 'icone.ico'}{sep}central",
            "--add-data", f"{RAIZ / 'apoio.json'}{sep}.",
            "--add-data", f"{RAIZ / 'LICENSE'}{sep}.",
            "--collect-submodules", "central",
            str(RAIZ / "central_de_dispositivos.pyw")]
    subprocess.run(args, check=True, cwd=RAIZ)
    print(f"Executável: {APP / 'CentralDeDispositivos.exe'}")


def makeappx() -> Path:
    kits = Path(r"C:\Program Files (x86)\Windows Kits\10\bin")
    achados = sorted(kits.glob("10.*/x64/makeappx.exe"), reverse=True)
    if not achados:
        sys.exit("makeappx.exe não encontrado: instale o Windows SDK.")
    return achados[0]


def versao_pacote() -> str:
    partes = [int(p) for p in VERSAO.split(".")] + [0, 0, 0]
    return ".".join(str(p) for p in partes[:3]) + ".0"   # a Store exige o último número 0


def gerar_msix() -> Path:
    ident = json.loads((LOJA / "identidade.json").read_text(encoding="utf-8"))
    if LAYOUT.exists():
        shutil.rmtree(LAYOUT)
    shutil.copytree(APP, LAYOUT)
    (LAYOUT / "Assets").mkdir()
    for nome, (w, h, m) in LOGOS.items():
        (LAYOUT / "Assets" / nome).write_bytes(png(w, h, m))
    manifesto = (LOJA / "AppxManifest.xml").read_text(encoding="utf-8")
    for chave, valor in {**ident, "Version": versao_pacote(), "DisplayName": NOME}.items():
        manifesto = manifesto.replace("{{" + chave + "}}", valor)
    (LAYOUT / "AppxManifest.xml").write_text(manifesto, encoding="utf-8")
    saida = DIST / "CentralDeDispositivos.msix"
    subprocess.run([str(makeappx()), "pack", "/o", "/d", str(LAYOUT), "/p", str(saida)], check=True)
    print(f"Pacote: {saida}")
    return saida


if __name__ == "__main__":
    gerar_exe()
    if "--so-exe" not in sys.argv:
        gerar_msix()
