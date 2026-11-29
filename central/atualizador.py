"""Atualização do programa a partir do repositório privado no GitHub (via git).

O programa precisa estar numa cópia clonada do repositório (pasta com .git). A autenticação do repositório
privado é feita pelo próprio git (Git Credential Manager / gh), então nenhuma senha passa por aqui."""
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import RAIZ, argumentos, executavel
from .idioma import t

PASTA = RAIZ
CREATE_NO_WINDOW = 0x08000000


@dataclass
class Situacao:
    disponivel: bool          # é uma cópia git com remoto configurado
    atras: int = 0            # commits novos no GitHub
    local_alterado: bool = False
    versao: str = "?"
    remota: str = ""
    erro: str = ""


def _git(*args: str, timeout: int = 30) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(PASTA), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, creationflags=CREATE_NO_WINDOW)


def versao_local() -> str:
    try:
        r = _git("log", "-1", "--format=%h (%cd)", "--date=format:%d/%m/%Y")
        return r.stdout.strip() or "?"
    except (OSError, subprocess.SubprocessError):
        return "?"


def verificar() -> Situacao:
    """Consulta o GitHub e diz se há versão nova. Não altera nada."""
    if not (PASTA / ".git").exists():
        return Situacao(False, erro=t("This folder is not a copy of the repository (no .git).",
                                         "Esta pasta não é uma cópia do repositório (falta .git)."))
    try:
        if _git("remote", "get-url", "origin").returncode != 0:
            return Situacao(False, erro="Repositório sem remoto 'origin'.")
        f = _git("fetch", "--quiet", "origin", timeout=60)
        if f.returncode != 0:
            return Situacao(True, versao=versao_local(), erro=t("Could not reach GitHub: ", "Não consegui consultar o GitHub: ") + f.stderr.strip()[-200:])
        atras = _git("rev-list", "--count", "HEAD..@{u}")
        n = int(atras.stdout.strip() or 0) if atras.returncode == 0 else 0
        sujo = bool(_git("status", "--porcelain", "--untracked-files=no").stdout.strip())
        remota = _git("log", "-1", "--format=%h (%cd)", "--date=format:%d/%m/%Y", "@{u}").stdout.strip()
        return Situacao(True, atras=n, local_alterado=sujo, versao=versao_local(), remota=remota)
    except FileNotFoundError:
        return Situacao(False, erro=t("git is not installed on this computer.", "git não está instalado neste computador."))
    except (OSError, subprocess.SubprocessError) as ex:
        return Situacao(True, versao=versao_local(), erro=str(ex))


def atualizar() -> tuple[bool, str]:
    """Baixa e aplica a versão nova (só avanço direto; nunca sobrescreve alterações locais)."""
    s = verificar()
    if not s.disponivel or s.erro:
        return False, s.erro or t("Update unavailable.", "Atualização indisponível.")
    if s.local_alterado:
        return False, t("The program files have local changes. To keep them, the update was cancelled. "
                        "Undo them (git checkout .) or commit them first.",
                        "Há alterações locais nos arquivos do programa. Para não perdê-las, a atualização foi "
                        "cancelada. Desfaça-as (git checkout .) ou faça commit antes.")
    if s.atras == 0:
        return True, t("You already have the latest version.", "Você já está na versão mais recente.")
    r = _git("pull", "--ff-only", "--quiet", timeout=120)
    if r.returncode != 0:
        return False, t("Update failed: ", "Falha ao atualizar: ") + (r.stderr or r.stdout).strip()[-300:]
    return True, t("Updated to {v} ({n} change(s)).", "Atualizado para {v} ({n} mudança(s)).", v=versao_local(), n=s.atras)


def reiniciar(args: list[str]) -> None:
    """Abre o programa de novo (versão atualizada) e encerra este processo."""
    subprocess.Popen([executavel(), *argumentos(*args)], cwd=str(PASTA), close_fds=True)
    os._exit(0)
