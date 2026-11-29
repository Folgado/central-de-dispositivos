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
import ctypes as _ct
import sys as _sys

# CONGELADO: rodando como .exe (PyInstaller). EMPACOTADO: instalado como pacote MSIX (Microsoft Store).
CONGELADO = bool(getattr(_sys, "frozen", False))


def _empacotado() -> bool:
    try:
        n = _ct.c_uint32(0)
        # APPMODEL_ERROR_NO_PACKAGE (15700) = processo comum, fora de pacote
        return _ct.windll.kernel32.GetCurrentPackageFullName(_ct.byref(n), None) != 15700
    except (OSError, AttributeError):
        return False


EMPACOTADO = _empacotado()
ALIAS = "CentralDeDispositivos.exe"   # alias de execução declarado no pacote MSIX


def executavel() -> str:
    """Programa a chamar para abrir de novo este app (atalhos, tarefa agendada, reabrir como admin)."""
    if EMPACOTADO:   # o .exe dentro de WindowsApps não pode ser chamado direto; o alias pode
        return str(Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WindowsApps" / ALIAS)
    if CONGELADO:
        return _sys.executable
    exe = Path(_sys.executable)
    return str(exe.with_name("pythonw.exe") if exe.with_name("pythonw.exe").exists() else exe)


def argumentos(*args: str) -> list[str]:
    """Argumentos para executavel(): no modo script inclui o arquivo de entrada."""
    return list(args) if (CONGELADO or EMPACOTADO) else [str(ENTRADA), *args]


def pasta_dados_visivel() -> Path:
    r"""Onde a pasta de dados aparece no Explorer. No pacote MSIX o Windows redireciona o AppData do app
    para %LOCALAPPDATA%\Packages\<família>\LocalCache\Local."""
    if EMPACOTADO:
        n = _ct.c_uint32(256)
        buf = _ct.create_unicode_buffer(256)
        if _ct.windll.kernel32.GetCurrentPackageFamilyName(_ct.byref(n), buf) == 0:
            virt = (Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / buf.value / "LocalCache" / "Local"
                    / DADOS.name)
            if virt.exists():
                return virt
    return DADOS
