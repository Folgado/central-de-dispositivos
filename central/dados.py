"""Configurações locais (só no PC de cada pessoa) e importação dos programas antigos que deram origem a este.

Nada aqui é enviado para lugar nenhum: são arquivos JSON em %LOCALAPPDATA%\\CentralDeDispositivos."""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import DADOS

CONFIG = DADOS / "config.json"
PADRAO = {
    "fechar_para_bandeja": True,      # o X esconde a janela; o programa segue na bandeja
    "verificar_atualizacoes": True,   # consulta o repositório ao abrir (só git fetch; nada é enviado)
    "manter_pc_acordado": True,       # com os monitores desligados por uma rotina, o PC não suspende
    "manual_min": 60,                 # duração padrão de "silenciar agora por" / "desligar monitores por"
    "importado": False,
}


def ler_json(arquivo: Path, padrao):
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return padrao


def salvar_json(arquivo: Path, dados) -> None:
    """Grava de forma atômica (arquivo temporário + troca), para nunca deixar JSON pela metade."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    tmp = arquivo.with_suffix(arquivo.suffix + ".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(arquivo)


class Config(dict):
    def __init__(self):
        super().__init__(PADRAO)
        self.update(ler_json(CONFIG, {}))

    def salvar(self) -> None:
        salvar_json(CONFIG, dict(self))


# ---------------------------------------------------------------- importação única dos programas antigos
_LOCAL = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
ANTIGOS = {
    "regras_audio": _LOCAL / "GerenciadorAudio" / "regras.json",
    "soneca": _LOCAL / "GerenciadorAudio" / "soneca.json",
    "monitores": _LOCAL / "DesligarMonitores" / "agendas.json",
    "controles": _LOCAL / "PrioridadeControles" / "estado.json",
}


def existem_antigos() -> bool:
    return any(p.exists() for p in ANTIGOS.values())
