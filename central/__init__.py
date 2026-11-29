"""Central de Dispositivos — controles, som e monitores do Windows num lugar só.

Código aberto (MIT). Só Python padrão + APIs do próprio Windows via ctypes."""
from __future__ import annotations

import os
from pathlib import Path

NOME = "Central de Dispositivos"
VERSAO = "1.0.0"

# Pasta do programa (raiz do repositório) e ponto de entrada usado pelos atalhos e reinícios
RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "central_de_dispositivos.pyw"

# Configurações e estado ficam só no PC de cada pessoa (nunca no repositório)
DADOS = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CentralDeDispositivos"

# ---------------------------------------------------------------- formas de distribuição
import sys as _sys

# CONGELADO: running as a frozen .exe (e.g. PyInstaller)
CONGELADO = bool(getattr(_sys, "frozen", False))




def programa_do_sistema(nome: str) -> str:
    """Full path of a Windows tool (never resolved through PATH or the current folder)."""
    raiz = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    if nome.lower() == "powershell.exe":
        return str(raiz / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    return str(raiz / nome)


def executavel() -> str:
    """Programa a chamar para abrir de novo este app (atalhos, tarefa agendada, reabrir como admin)."""
    if CONGELADO:
        return _sys.executable
    exe = Path(_sys.executable)
    return str(exe.with_name("pythonw.exe") if exe.with_name("pythonw.exe").exists() else exe)


def argumentos(*args: str) -> list[str]:
    """Argumentos para executavel(): no modo script inclui o arquivo de entrada."""
    return list(args) if CONGELADO else [str(ENTRADA), *args]

