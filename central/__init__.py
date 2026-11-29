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
