"""Integrações simples com o Windows: instância única, iniciar com o Windows e DPI."""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from ctypes import wintypes as w
from pathlib import Path

from . import RAIZ, argumentos, executavel, programa_do_sistema
from .idioma import NOME, NOMES_ATALHO, t

CREATE_NO_WINDOW = 0x08000000

# ---------------------------------------------------------------- instância única
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
for _fn in ("CreateMutexW", "CreateEventW", "OpenEventW"):
    getattr(_k32, _fn).restype = w.HANDLE
_k32.CreateMutexW.argtypes = [w.LPVOID, w.BOOL, w.LPCWSTR]
_k32.CreateEventW.argtypes = [w.LPVOID, w.BOOL, w.BOOL, w.LPCWSTR]
_k32.OpenEventW.argtypes = [w.DWORD, w.BOOL, w.LPCWSTR]
_k32.SetEvent.argtypes = [w.HANDLE]
_k32.CloseHandle.argtypes = [w.HANDLE]
_k32.GetTickCount64.restype = ctypes.c_uint64
_k32.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
_evento = None


def instancia_unica() -> bool:
    """True = pode abrir. False = já havia uma janela aberta (ela foi avisada para reaparecer)."""
    global _evento
    _k32.CreateMutexW(None, False, "Local\\CentralDeDispositivos_App")
    if ctypes.get_last_error() == 183 and "--ignorar-instancia" not in sys.argv:   # ERROR_ALREADY_EXISTS
        ev = _k32.OpenEventW(0x0002, False, "Local\\CentralDeDispositivos_Mostrar")
        if ev:
            _k32.SetEvent(ev)
            _k32.CloseHandle(ev)
            return False
    _evento = _k32.CreateEventW(None, False, False, "Local\\CentralDeDispositivos_Mostrar")
    return True


def pediram_para_mostrar() -> bool:
    return bool(_evento) and _k32.WaitForSingleObject(_evento, 0) == 0


def nitidez_dpi() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (OSError, AttributeError):
        pass


# ---------------------------------------------------------------- atalhos (área de trabalho / iniciar com o Windows)
def _pasta(especial: str) -> Path:
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command", f"[Environment]::GetFolderPath('{especial}')"],
                       capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
    return Path(r.stdout.strip())


def caminho_atalho(onde: str, nome: str | None = None) -> Path:
    return _pasta("Startup" if onde == "inicializacao" else "Desktop") / f"{nome or NOME}.lnk"


def existe_atalho(onde: str) -> bool:
    pasta = caminho_atalho(onde).parent
    return any((pasta / f"{n}.lnk").exists() for n in NOMES_ATALHO)


def criar_atalho(onde: str, icone: Path, nome: str | None = None) -> tuple[bool, str]:
    remover_atalho(onde)   # a shortcut in another language would start the app twice
    destino = caminho_atalho(onde, nome)
    pyw = executavel()
    args = subprocess.list2cmdline(argumentos(*(["--minimizado"] if onde == "inicializacao" else [])))
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:ALVO_LNK);"
          "$s.TargetPath=$env:ALVO_EXE;$s.Arguments=$env:ALVO_ARGS;$s.WorkingDirectory=$env:ALVO_DIR;"
          "$s.IconLocation=$env:ALVO_ICO;$s.Description=$env:ALVO_DESC;$s.Save()")
    amb = dict(os.environ, ALVO_LNK=str(destino), ALVO_EXE=str(pyw), ALVO_ARGS=args, ALVO_DIR=str(RAIZ),
               ALVO_ICO=f"{icone},0", ALVO_DESC=t("Controllers, sound and monitors in one place",
                                                  "Controles, som e monitores num lugar só"))
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command", ps], capture_output=True, text=True, env=amb,
                       creationflags=CREATE_NO_WINDOW)
    return destino.exists(), (r.stderr or "").strip()[-300:]


def remover_atalho(onde: str) -> None:
    pasta = caminho_atalho(onde).parent
    for n in NOMES_ATALHO:
        try:
            (pasta / f"{n}.lnk").unlink()
        except OSError:
            pass
