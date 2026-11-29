"""Ações que alteram o sistema: desabilitar/reabilitar dispositivos, dar prioridade (Jogador 1) e
aplicar a prioridade automaticamente no logon. Tudo que o programa desabilita fica registrado para desfazer."""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import shutil

from .. import DADOS, ENTRADA, argumentos, executavel, programa_do_sistema
from . import dispositivos as D
from ..idioma import t

PASTA = DADOS / "controles"
ESTADO = PASTA / "estado.json"
LOG = PASTA / "acoes.log"
TAREFA = "CentralDeDispositivos-Controles"
# The sign-in task runs as administrator, so it must not run code that a normal process can change:
# it runs a copy of the program in Program Files (admin-only) with Python in isolated mode (-I).
PASTA_PROTEGIDA = Path(os.environ.get("ProgramW6432") or os.environ.get("ProgramFiles") or r"C:\Program Files") / "CentralDeDispositivos"
SIDS_COMUNS = {"S-1-1-0", "S-1-5-11", "S-1-5-32-545"}   # Everyone, Authenticated Users, Users


# ---------------------------------------------------------------- admin
def eh_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def reabrir_como_admin(args: list[str]) -> bool:
    exe = executavel()
    if "--aplicar-controles" in args and exe.lower().endswith("pythonw.exe"):
        exe = exe[:-len("pythonw.exe")] + "python.exe"
    params = subprocess.list2cmdline(argumentos(*args))
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
    return r > 32


# ---------------------------------------------------------------- estado / log
def carregar() -> dict:
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"desabilitados_pelo_programa": {}, "prioridade": None}


def salvar(est: dict) -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(est, ensure_ascii=False, indent=2), encoding="utf-8")


def log(msg: str) -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


# ---------------------------------------------------------------- pnputil
def _pnputil(acao: str, instance_id: str) -> tuple[bool, str]:
    r = subprocess.run([programa_do_sistema("pnputil.exe"), f"/{acao}-device", instance_id], capture_output=True,
                       creationflags=D.CREATE_NO_WINDOW, timeout=60)
    saida = (r.stdout + r.stderr).decode("cp850", errors="replace").strip()
    ok = r.returncode in (0, 3010)   # 3010 = ok, mas pede reinicialização
    log(f"{acao} {instance_id} -> rc={r.returncode} {saida[-200:]!r}")
    return ok, saida


def desabilitar(d: D.Dispositivo, registrar: bool = True) -> tuple[bool, str]:
    ok, saida = _pnputil("disable", d.instance_id)
    if ok and registrar:
        est = carregar()
        est["desabilitados_pelo_programa"][d.instance_id] = {"nome": d.nome, "quando": datetime.now().isoformat(timespec="seconds")}
        salvar(est)
    return ok, saida


def habilitar(instance_id: str) -> tuple[bool, str]:
    ok, saida = _pnputil("enable", instance_id)
    if ok:
        est = carregar()
        est["desabilitados_pelo_programa"].pop(instance_id, None)
        salvar(est)
    return ok, saida


def desfazer_tudo() -> list[str]:
    erros = []
    for iid, info in list(carregar()["desabilitados_pelo_programa"].items()):
        ok, saida = habilitar(iid)
        if not ok:
            erros.append(f"{info.get('nome', iid)}: {saida[-150:]}")
    return erros


# ---------------------------------------------------------------- prioridade
def dar_prioridade(escolhido: D.Dispositivo, todos: list[D.Dispositivo], progresso=print) -> tuple[bool, str]:
    """Faz o dispositivo escolhido virar Jogador 1.

    O Windows entrega as posições XInput na ordem em que os controles aparecem. Então:
    desliga todos os controles XInput ativos, liga o escolhido primeiro e depois os demais."""
    ativos = [d for d in todos if d.xinput and not d.desabilitado]
    if escolhido not in ativos:
        return False, t("The chosen device is not active or doesn't use XInput (it has no player slot).",
                         "O dispositivo escolhido não está ativo ou não usa XInput (não ocupa posição de Jogador).")
    ordem = [escolhido] + sorted([d for d in ativos if d is not escolhido], key=lambda d: d.jogador or 9)
    desligados: list[D.Dispositivo] = []
    try:
        for d in ordem:
            progresso(t("Temporarily turning off: {n}", "Desligando temporariamente: {n}", n=d.nome))
            ok, saida = desabilitar(d, registrar=False)
            if not ok:
                return False, t("Couldn't turn off '{n}': {e}", "Não consegui desligar '{n}': {e}", n=d.nome, e=saida[-200:])
            desligados.append(d)
        time.sleep(1.5)
    finally:
        for d in (ordem if len(desligados) == len(ordem) else desligados):
            progresso(t("Turning back on: {n}", "Religando: {n}", n=d.nome))
            habilitar(d.instance_id)
            time.sleep(1.5)   # dá tempo de o Windows atribuir a posição antes do próximo
    time.sleep(1.0)
    vagas = D.vagas_xinput()
    lista = D.montar(D.ler_brutos())
    D.associar_vagas(lista, vagas)
    novo = next((d for d in lista if d.instance_id == escolhido.instance_id), None)
    if novo and novo.jogador == 1:
        log(f"priority OK: {escolhido.nome}")
        return True, t("'{n}' is now Player 1.", "'{n}' agora é o Jogador 1.", n=escolhido.nome)
    j = novo.jogador if novo else None
    return False, t("Done, but '{n}' ended up as Player {j}. Some wireless controllers take a while to reconnect; "
                    "try again or disable the others.",
                    "Terminei, mas '{n}' ficou como Jogador {j}. Alguns controles sem fio demoram para reconectar; "
                    "tente de novo ou desabilite os outros.", n=escolhido.nome, j=j or "?")


def assinatura(d: D.Dispositivo) -> dict:
    return {"instance_id": d.instance_id, "vid": d.vid, "pid": d.pid, "nome": d.nome}


def achar(lista: list[D.Dispositivo], ass: dict) -> D.Dispositivo | None:
    d = next((d for d in lista if d.instance_id == ass["instance_id"]), None)
    return d or next((d for d in lista if d.xinput and (d.vid, d.pid) == (ass["vid"], ass["pid"])), None)


# ---------------------------------------------------------------- tarefa no logon
def _usuarios_podem_alterar(pasta: Path) -> bool:
    """True if non-admin accounts (or the current user) can write to the folder."""
    ps = ("$a=(Get-Acl -LiteralPath $env:ALVO).Access | ? { $_.AccessControlType -eq 'Allow' -and "
          "$_.FileSystemRights -match 'Write|Modify|FullControl|CreateFiles|AppendData' };"
          "$a | % { try { $_.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value } catch {} };"
          "[Security.Principal.WindowsIdentity]::GetCurrent().User.Value")
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command", ps], capture_output=True,
                       text=True, env=dict(os.environ, ALVO=str(pasta)), creationflags=D.CREATE_NO_WINDOW)
    linhas = [x.strip() for x in r.stdout.splitlines() if x.strip()]
    if r.returncode != 0 or not linhas:
        return True   # unknown: assume unsafe
    eu, sids = linhas[-1], set(linhas[:-1])
    return bool(sids & (SIDS_COMUNS | {eu}))


def _copiar_protegida() -> Path:
    """Copies the program to Program Files (only administrators can change it there)."""
    if PASTA_PROTEGIDA.exists():
        shutil.rmtree(PASTA_PROTEGIDA)
    shutil.copytree(ENTRADA.parent / "central", PASTA_PROTEGIDA / "central",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(ENTRADA, PASTA_PROTEGIDA / ENTRADA.name)
    return PASTA_PROTEGIDA / ENTRADA.name


def criar_tarefa_logon() -> tuple[bool, str]:
    interpretador = Path(executavel())
    if _usuarios_podem_alterar(interpretador.parent):
        return False, t("For safety, this option needs Python installed for all users (in a folder only administrators "
                        "can change). Python here is in {p}, which normal programs can modify.",
                        "Por segurança, esta opção precisa do Python instalado para todos os usuários (numa pasta que só "
                        "administradores alteram). O Python daqui está em {p}, que programas comuns podem modificar.",
                        p=interpretador.parent)
    try:
        entrada = _copiar_protegida()
    except OSError as ex:
        return False, t("Couldn't copy the program to {p}: {e}", "Não consegui copiar o programa para {p}: {e}",
                        p=PASTA_PROTEGIDA, e=ex)
    cmd = f'"{interpretador}" -I "{entrada}" --aplicar-controles'   # schtasks needs every path quoted
    r = subprocess.run([programa_do_sistema("schtasks.exe"), "/Create", "/TN", TAREFA, "/TR", cmd, "/SC", "ONLOGON",
                        "/RL", "HIGHEST", "/DELAY", "0000:30", "/F"],
                       capture_output=True, creationflags=D.CREATE_NO_WINDOW)
    saida = (r.stdout + r.stderr).decode("cp850", errors="replace").strip()
    log(f"criar tarefa -> {r.returncode} {saida!r}")
    return r.returncode == 0, saida


def remover_tarefa_logon() -> tuple[bool, str]:
    r = subprocess.run([programa_do_sistema("schtasks.exe"), "/Delete", "/TN", TAREFA, "/F"], capture_output=True,
                       creationflags=D.CREATE_NO_WINDOW)
    shutil.rmtree(PASTA_PROTEGIDA, ignore_errors=True)
    return r.returncode == 0, (r.stdout + r.stderr).decode("cp850", errors="replace").strip()


def tarefa_existe() -> bool:
    r = subprocess.run([programa_do_sistema("schtasks.exe"), "/Query", "/TN", TAREFA], capture_output=True, creationflags=D.CREATE_NO_WINDOW)
    return r.returncode == 0


def aplicar_salvo() -> int:
    """Modo sem janela (logon): garante que o controle preferido seja o Jogador 1."""
    ass = carregar().get("prioridade")
    if not ass:
        log("apply: no saved favorite controller")
        return 0
    for tentativa in range(6):   # controles sem fio podem demorar a conectar após o logon
        lista = D.detectar()
        d = achar(lista, ass)
        if d and d.jogador == 1:
            log(f"apply: '{d.nome}' is already Player 1")
            return 0
        if d and d.xinput and not d.desabilitado:
            ok, msg = dar_prioridade(d, lista, progresso=log)
            log(f"apply: {msg}")
            return 0 if ok else 1
        time.sleep(10)
    log("apply: favorite controller not found (turned off?)")
    return 1
