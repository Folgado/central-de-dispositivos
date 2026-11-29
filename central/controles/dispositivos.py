"""Detecção de controles de jogo no Windows, com nomes fáceis de entender e a posição XInput (Jogador 1-4)."""
from __future__ import annotations

import ctypes
import json
import re
import subprocess
from ctypes import wintypes as w
from dataclasses import dataclass, field
from pathlib import Path

from .. import programa_do_sistema
from ..idioma import t

AQUI = Path(__file__).resolve().parent
PS1 = AQUI / "listar_dispositivos.ps1"
CREATE_NO_WINDOW = 0x08000000

FABRICANTES = {
    "045E": "Microsoft", "054C": "Sony", "057E": "Nintendo", "1532": "Razer", "37D7": "Flydigi",
    "04B4": "Flydigi", "2DC8": "8BitDo", "0E6F": "PDP", "0F0D": "Hori", "24C6": "PowerA", "20D6": "PowerA",
    "046D": "Logitech", "28DE": "Valve (Steam)", "3537": "GameSir", "0079": "DragonRise", "11C0": "Betop",
    "11C1": "Betop", "1038": "SteelSeries", "1B1C": "Corsair", "2563": "ShanWan", "9886": "Astro",
    "31E3": "Wooting", "0738": "Mad Catz", "1949": "Amazon", "18D1": "Google (Stadia)", "2E24": "Hyperkin",
}
GENERICOS = re.compile(
    r"^(usb composite device|dispositivo composto usb|dispositivo de entrada usb|usb input device|controller|"
    r"enumerador le bluetooth.*|bluetooth le (device|service).*|rzvirt_\d+|none|)$", re.I)
TECLADO = re.compile(r"keyboard|teclado|huntsman|blackwidow|wooting|apex pro|\banalog\b|k70|k100|g915", re.I)
MOUSE = re.compile(r"\bmouse\b|deathadder|basilisk|viper|g502", re.I)

BARRAMENTOS = {
    "nefarius": (t("Nefarius ViGEm virtual controller bus", "Barramento de controles virtuais Nefarius ViGEm"),
                 t("Used by DS4Windows, Flydigi Space Station, Parsec, Steam Link and similar apps to create virtual "
                   "controllers. Only disable it if you use none of them.",
                   "Usado por DS4Windows, Flydigi Space Station, Parsec, Steam Link e similares para criar controles "
                   "virtuais. Só desabilite se você não usa nenhum desses programas.")),
    "oculus": (t("Oculus/Meta virtual controller bus", "Barramento de controles virtuais Oculus/Meta"),
               t("Used by Meta Quest Link. Disabling it doesn't affect physical controllers.",
                 "Usado pelo Meta Quest Link. Desabilitar não afeta controles físicos.")),
    "genitech": (t("GeniTech virtual controller", "Controle virtual GeniTech"),
                 t("Virtual controller driver installed by third-party software. Disable it if you don't recognize it.",
                   "Driver de controle virtual instalado por software de terceiros. Desabilite se não reconhecer o uso.")),
    "synthetic": (t("Windows virtual controller (Xbox)", "Controle virtual do Windows (Xbox)"),
                  t("Windows/Xbox app feature for a virtual controller. Usually harmless.",
                    "Recurso do Windows/app Xbox para controle virtual. Normalmente inofensivo.")),
}


@dataclass
class Dispositivo:
    instance_id: str
    nome_windows: str
    classe: str
    status: str
    problema: int
    nome: str = ""
    tipo: str = ""           # controle | teclado-controle | mouse-controle | virtual | barramento
    conexao: str = ""        # USB | Bluetooth | Software
    fabricante: str = ""
    sugestao: str = ""
    detalhes: dict = field(default_factory=dict)
    xinput: bool = False     # ocupa uma posição Jogador 1-4
    jogador: int | None = None
    vid: str = ""
    pid: str = ""
    rev: str = ""
    filhos: list[str] = field(default_factory=list)

    @property
    def desabilitado(self) -> bool:
        return self.problema == 22

    @property
    def estado(self) -> str:
        if self.desabilitado:
            return t("Disabled", "Desabilitado")
        if self.status == "OK":
            return t("Active", "Ativo")
        return t("Error (code {c})", "Com erro (código {c})", c=self.problema) if self.problema else self.status


def _ids(texto: str | None) -> tuple[str, str, str]:
    t = texto or ""
    # USB: 'VID_37D7&'; Bluetooth: 'VID&02045E_' (prefixo de 2 dígitos da origem do ID)
    vid = re.search(r"VID[_&](?:0[0-2](?=[0-9A-F]{4}[_&\\]))?([0-9A-F]{4})", t, re.I)
    pid = re.search(r"PID[_&]([0-9A-F]{4})", t, re.I)
    rev = re.search(r"REV[_&]([0-9A-F]{4})", t, re.I)
    return (vid.group(1).upper() if vid else "", pid.group(1).upper() if pid else "", rev.group(1).upper() if rev else "")


def _bom_nome(*cands: str | None) -> str:
    for c in cands:
        c = (c or "").strip()
        m = re.match(r"^controller \((.+)\)$", c, re.I)      # 'Controller (Flydigi APEX5 Wireless)'
        if m:
            c = m.group(1)
        if c and not GENERICOS.match(c):
            return c
    return ""


def ler_brutos() -> list[dict]:
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(PS1)],
                       capture_output=True, timeout=120, creationflags=CREATE_NO_WINDOW)
    txt = r.stdout.decode("utf-8-sig", errors="replace").strip()
    if not txt:
        raise RuntimeError(t("Could not list devices: ", "Falha ao listar dispositivos: ") + r.stderr.decode(errors="replace")[:300])
    data = json.loads(txt)
    return data if isinstance(data, list) else [data]


def montar(brutos: list[dict]) -> list[Dispositivo]:
    # nomes de produto conhecidos por VID/PID (tirados dos pais, ex.: 1532:0266 -> Razer Huntsman V2 Analog)
    produtos: dict[tuple[str, str], str] = {}
    for b in brutos:
        v, p, _ = _ids(b.get("ParentId"))
        nome = _bom_nome(b.get("ParentName"), b.get("ParentBusDesc"))
        if v and p and nome:
            produtos.setdefault((v, p), nome)

    lista: list[Dispositivo] = []
    hid_xinput: list[tuple[dict, Dispositivo]] = []
    bt_nodes: list[dict] = []
    for b in brutos:
        iid = b["InstanceId"]
        d = Dispositivo(iid, b.get("Name") or "", b.get("Class") or "", b.get("Status") or "", int(b.get("Problem") or 0))
        d.vid, d.pid, d.rev = _ids(iid)
        d.detalhes = {k: b.get(k) for k in ("InstanceId", "Name", "Class", "BusDesc", "ParentName",
                                             "ParentBusDesc", "ParentId", "LastArrival")}
        pv, pp, _ = _ids(b.get("ParentId"))
        low = (b.get("Name") or "").lower() + " " + iid.lower()

        # --- barramentos / virtuais por software
        if d.classe == "System" or "synthetic" in low:
            chave = next((k for k in BARRAMENTOS if k in low), None)
            d.nome, d.sugestao = BARRAMENTOS.get(chave, (d.nome_windows, t("Software component for virtual controllers.",
                                                                         "Componente de software para controles virtuais.")))
            d.tipo, d.conexao, d.fabricante = "barramento", "Software", ""
            lista.append(d)
            continue
        if d.classe == "Bluetooth":           # nó Bluetooth: mesclado na linha do controle
            bt_nodes.append(b)
            continue
        if d.classe == "HIDClass" and "&IG_" in iid.upper():   # lado HID de um controle XInput: agrupar depois
            hid_xinput.append((b, d))
            continue

        bt = iid.upper().startswith(("BTHLE", "BTHENUM"))
        d.conexao = "Bluetooth" if bt else ("Software" if iid.upper().startswith(("ROOT", "SWD")) else "USB")
        d.xinput = d.classe in ("XnaComposite", "XboxComposite") or "xinput" in low
        produto = _bom_nome(b.get("ParentName"), b.get("ParentBusDesc"), b.get("BusDesc")) or produtos.get((pv, pp), "")
        if not produto and d.vid:
            produto = produtos.get((d.vid, d.pid), "")
        fab_vid = pv if pv and pv != "045E" and d.vid == "045E" else (d.vid or pv)
        d.fabricante = FABRICANTES.get(fab_vid, "") or (produto.split()[0] if produto else "")
        if not produto:
            produto = f"{d.fabricante or t('Unknown maker', 'Fabricante desconhecido')} (ID {d.vid or '?'}:{d.pid or '?'})"

        modo = t("XInput / Xbox mode", "XInput / modo Xbox") if d.xinput else "DirectInput / HID"
        if TECLADO.search(produto):
            d.tipo = "teclado-controle"
            d.nome = t("Keyboard {p} — emulating a controller ({m})", "Teclado {p} — emulando controle ({m})", p=produto, m=modo)
            d.sugestao = t("Keyboard pretending to be a controller. It takes a player slot and can 'steal' Player 1. "
                           "Disable it if you play with a real controller.",
                           "Teclado se passando por controle. Ocupa uma posição de jogador e pode 'roubar' o Jogador 1. "
                           "Desabilite se você joga com um controle de verdade.")
        elif MOUSE.search(produto):
            d.tipo = "mouse-controle"
            d.nome = t("Mouse {p} — emulating a controller ({m})", "Mouse {p} — emulando controle ({m})", p=produto, m=modo)
            d.sugestao = t("Mouse pretending to be a controller. Disable it if you don't use this feature.",
                           "Mouse se passando por controle. Desabilite se não usa esse recurso.")
        elif d.vid == "045E" and d.pid == "028E" and not pv:
            d.tipo = "virtual"
            d.nome = t("Virtual Xbox 360 controller (created by software)", "Controle Xbox 360 virtual (criado por software)")
            d.sugestao = t("Controller simulated by a program (e.g. DS4Windows, Space Station). Keep it if it's your mapper.",
                           "Controle simulado por um programa (ex.: DS4Windows, Space Station). Mantenha se for o seu mapeador.")
        else:
            d.tipo = "controle"
            d.nome = f"{produto}" + (" (Bluetooth)" if bt else "") + f" — {modo}"
            d.sugestao = t("Physical controller.", "Controle físico.") + ("" if d.xinput else t(
                " Modern games usually prefer XInput mode.", " Jogos modernos geralmente preferem o modo XInput."))
        lista.append(d)

    # agrupa os filhos HID (IG_) no controle XInput correspondente
    xin = [d for d in lista if d.xinput]
    for b, h in hid_xinput:
        alvo = None
        nome_pai = _bom_nome(b.get("ParentBusDesc"), b.get("ParentName")).lower()
        for d in xin:
            if (h.vid, h.pid) == (d.vid, d.pid) or (nome_pai and (nome_pai in d.nome.lower() or
                                                                 any(p in d.nome.lower() for p in nome_pai.split()[:1]))):
                alvo = d
                break
        if alvo:
            alvo.filhos.append(h.instance_id)
            alvo.detalhes.setdefault("hid_ids", []).append(f"{h.vid}:{h.pid}")
        else:
            h.nome, h.tipo, h.conexao, h.xinput = (t("XInput controller (HID side) {v}:{p}", "Controle XInput (lado HID) {v}:{p}",
                                                      v=h.vid, p=h.pid), "controle", "USB", False)
            h.sugestao = t("HID part of an XInput controller.", "Parte HID de um controle XInput.")
            lista.append(h)
    return lista


# ------------------------------------------------------------------ XInput
class _GP(ctypes.Structure):
    _fields_ = [("b", ctypes.c_ushort), ("lt", ctypes.c_ubyte), ("rt", ctypes.c_ubyte),
                ("lx", ctypes.c_short), ("ly", ctypes.c_short), ("rx", ctypes.c_short), ("ry", ctypes.c_short)]


class _ST(ctypes.Structure):
    _fields_ = [("pkt", w.DWORD), ("gp", _GP)]


class _CAP(ctypes.Structure):
    _fields_ = [("Type", ctypes.c_ubyte), ("SubType", ctypes.c_ubyte), ("Flags", ctypes.c_ushort),
                ("gp", _GP), ("vl", ctypes.c_ushort), ("vr", ctypes.c_ushort)]


class _CAPEX(ctypes.Structure):
    _fields_ = [("cap", _CAP), ("vid", ctypes.c_ushort), ("pid", ctypes.c_ushort),
                ("ver", ctypes.c_ushort), ("u1", ctypes.c_ushort), ("u2", w.DWORD)]


try:
    _X = ctypes.WinDLL("xinput1_4")
    _get_state = _X.XInputGetState
    _get_state.argtypes = [w.DWORD, ctypes.POINTER(_ST)]
    _get_caps_ex = _X[108]   # XInputGetCapabilitiesEx (não documentada; expõe VID/PID)
    _get_caps_ex.argtypes = [w.DWORD, w.DWORD, w.DWORD, ctypes.POINTER(_CAPEX)]
    _get_caps_ex.restype = w.DWORD
except (OSError, AttributeError):
    _X = None


@dataclass
class Vaga:
    jogador: int
    vid: str
    pid: str
    rev: str


def vagas_xinput() -> list[Vaga]:
    if not _X:
        return []
    out = []
    for i in range(4):
        c = _CAPEX()
        if _get_caps_ex(1, i, 0, ctypes.byref(c)) == 0:
            out.append(Vaga(i + 1, f"{c.vid:04X}", f"{c.pid:04X}", f"{c.ver:04X}"))
    return out


def atividade(jogador: int) -> bool | None:
    """True se algum botão/gatilho/analógico estiver acionado; None se a vaga estiver vazia."""
    if not _X:
        return None
    s = _ST()
    if _get_state(jogador - 1, ctypes.byref(s)) != 0:
        return None
    g = s.gp
    return bool(g.b or g.lt > 40 or g.rt > 40 or max(abs(g.lx), abs(g.ly), abs(g.rx), abs(g.ry)) > 12000)


def associar_vagas(lista: list[Dispositivo], vagas: list[Vaga]) -> None:
    """Descobre qual dispositivo ocupa cada Jogador 1-4 (VID/PID, depois revisão, depois eliminação)."""
    cands = [d for d in lista if d.xinput and not d.desabilitado]
    for d in cands:
        d.jogador = None
    livres = list(vagas)

    def tira(v, d):
        d.jogador = v.jogador
        livres.remove(v)
        cands.remove(d)

    for v in list(livres):
        d = next((d for d in cands if (d.vid, d.pid) == (v.vid, v.pid)
                  or f"{v.vid}:{v.pid}" in d.detalhes.get("hid_ids", [])), None)
        if d:
            tira(v, d)
    for v in list(livres):
        d = next((d for d in cands if d.rev and d.rev.lstrip("0") == v.rev.lstrip("0")), None)
        if d:
            tira(v, d)
    if len(livres) == 1 and len(cands) == 1:
        tira(livres[0], cands[0])


def detectar() -> list[Dispositivo]:
    lista = montar(ler_brutos())
    associar_vagas(lista, vagas_xinput())
    ordem = {"controle": 0, "virtual": 1, "teclado-controle": 2, "mouse-controle": 2, "barramento": 3}
    lista.sort(key=lambda d: (d.jogador or 9, ordem.get(d.tipo, 5), d.nome.lower()))
    return lista


if __name__ == "__main__":
    for d in detectar():
        j = f"J{d.jogador}" if d.jogador else "--"
        print(f"{j:3} {d.estado:14} {d.conexao:9} {d.nome}\n    → {d.sugestao}\n    {d.instance_id}")
