"""Interface language. English is the default; Brazilian Portuguese is built in.

Every user-facing text goes through t():
    t("Saved “{name}”.", "Rotina “{name}” salva.", name=r["nome"])
The first argument is English (also the key for other languages), the second is Portuguese.

Other languages: add central/idiomas/<code>.json with {"_name": "Español", "<English text>": "<translation>", ...}.
Missing entries fall back to English. The language is read once at startup (changing it restarts the app)."""
from __future__ import annotations

import json
from pathlib import Path

from . import DADOS

PASTA_EXTRAS = Path(__file__).resolve().parent / "idiomas"
EMBUTIDOS = {"en": "English", "pt": "Português (Brasil)"}


def _ler(arquivo: Path) -> dict:
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def disponiveis() -> dict[str, str]:
    """{code: display name} — built-in languages plus any JSON in central/idiomas/."""
    res = dict(EMBUTIDOS)
    for arq in sorted(PASTA_EXTRAS.glob("*.json")):
        res.setdefault(arq.stem, _ler(arq).get("_name", arq.stem))
    return res


ATUAL = str(_ler(DADOS / "config.json").get("idioma") or "en")
if ATUAL not in disponiveis():
    ATUAL = "en"
_EXTRA = _ler(PASTA_EXTRAS / f"{ATUAL}.json") if ATUAL not in EMBUTIDOS else {}


def t(en: str, pt: str | None = None, **kw) -> str:
    if ATUAL == "pt" and pt is not None:
        s = pt
    elif ATUAL == "en":
        s = en
    else:
        s = _EXTRA.get(en) or en
    return s.format(**kw) if kw else s


def em_portugues() -> bool:
    return ATUAL == "pt"


NOME = t("Device Hub", "Central de Dispositivos")   # name shown to people (the internal id stays the same)
NOMES_ATALHO = ("Device Hub", "Central de Dispositivos")   # shortcut file names in every built-in language
