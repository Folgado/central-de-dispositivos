"""Acesso à API de áudio do Windows (Core Audio / MMDevice) via ctypes, sem bibliotecas externas.

- lista dispositivos de saída e entrada com nome, adaptador, tipo e estado;
- lê e define o dispositivo padrão e o padrão de comunicação;
- mede o nível de som de cada dispositivo (para identificar qual está tocando);
- lista os aplicativos que estão usando áudio;
- define um dispositivo específico por aplicativo (o mesmo mecanismo de
  Configurações > Som > Mixer de volume, usado também pelo EarTrumpet).

Todas as chamadas devem ser feitas numa thread com COM inicializado (use iniciar_com())."""
from __future__ import annotations

import ctypes
import os
import uuid
from ctypes import POINTER, WINFUNCTYPE, byref, c_float, c_int, c_uint, c_ulong, c_ushort, c_void_p, c_wchar_p
from ctypes import wintypes as w
from dataclasses import dataclass, field

from ..idioma import t

ole32 = ctypes.OleDLL("ole32")
combase = ctypes.WinDLL("combase")
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
version = ctypes.WinDLL("version")

# ---------------------------------------------------------------- constantes
SAIDA, ENTRADA = 0, 1                       # EDataFlow: eRender, eCapture
CONSOLE, MULTIMIDIA, COMUNICACAO = 0, 1, 2  # ERole
ATIVO, DESATIVADO, AUSENTE, DESCONECTADO = 1, 2, 4, 8
TODOS_ESTADOS = 0xF
CLSCTX_ALL = 23
E_NOTFOUND = -2147023728  # 0x80070490

TIPOS = {  # EndpointFormFactor -> (nome amigável, ícone)
    0: (t("Network", "Rede"), "🌐"), 1: (t("Speakers", "Alto-falantes"), "🔊"), 2: (t("Line", "Linha"), "🔌"),
    3: (t("Headphones", "Fones de ouvido"), "🎧"), 4: (t("Microphone", "Microfone"), "🎤"), 5: ("Headset", "🎧"),
    6: (t("Handset", "Fone de mão"), "📞"), 7: ("Digital", "🔌"),
    8: ("S/PDIF", "🔌"), 9: ("Monitor / TV (HDMI)", "🖥"), 10: (t("Other", "Outro"), "🔈"),
}
ESTADOS = {ATIVO: t("Active", "Ativo"), DESATIVADO: t("Disabled", "Desativado"), AUSENTE: t("Not found", "Não encontrado"),
           DESCONECTADO: t("Unplugged", "Desconectado")}


class GUID(ctypes.Structure):
    _fields_ = [("Data1", c_ulong), ("Data2", c_ushort), ("Data3", c_ushort), ("Data4", ctypes.c_ubyte * 8)]


def _guid(s: str) -> GUID:
    return GUID.from_buffer_copy(uuid.UUID(s).bytes_le)


class PROPERTYKEY(ctypes.Structure):
    _fields_ = [("fmtid", GUID), ("pid", w.DWORD)]


def _pkey(s: str, pid: int) -> PROPERTYKEY:
    return PROPERTYKEY(_guid(s), pid)


class PROPVARIANT(ctypes.Structure):
    _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort),
                ("val", c_void_p), ("val2", c_void_p)]


CLSID_MMDeviceEnumerator = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
IID_IMMDeviceEnumerator = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
CLSID_PolicyConfigClient = _guid("870af99c-171d-4f9e-af0d-e63df40c2bc9")
IID_IPolicyConfig = _guid("f8679f50-850a-41cf-9c72-430f290290c8")
IID_IAudioMeterInformation = _guid("C02216F6-8C67-4B5B-9D00-D008E73E0064")
IID_IAudioSessionManager2 = _guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")
IID_IAudioEndpointVolume = _guid("5CDF2C82-841E-4546-9722-0CF74078229A")
IID_IAudioSessionControl2 = _guid("bfb7ff88-7239-4fc9-8fa2-07c950be9c6d")
IIDS_POLICY_FACTORY = [_guid("ab3d4648-e242-459f-b02f-541c70306324"),   # Windows 10 21H2+ / Windows 11
                       _guid("2a59116d-6c4f-45e0-a74f-707e3fef9258")]   # Windows 10 1803 a 21H1
PKEY_FriendlyName = _pkey("a45c254e-df1c-4efd-8020-67d146a850e0", 14)
PKEY_DeviceDesc = _pkey("a45c254e-df1c-4efd-8020-67d146a850e0", 2)
PKEY_InterfaceName = _pkey("026e516e-b814-414b-83cd-856d6fef4822", 2)
PKEY_FormFactor = _pkey("1da5d803-d492-4edd-8c23-e0c0ffee7f0e", 0)

ole32.CoCreateInstance.argtypes = [POINTER(GUID), c_void_p, w.DWORD, POINTER(GUID), POINTER(c_void_p)]
ole32.PropVariantClear.argtypes = [POINTER(PROPVARIANT)]
ole32.CoTaskMemFree.argtypes = [c_void_p]
ole32.CoTaskMemFree.restype = None
combase.WindowsCreateString.argtypes = [c_wchar_p, c_uint, POINTER(c_void_p)]
combase.WindowsCreateString.restype = ctypes.HRESULT
combase.WindowsDeleteString.argtypes = [c_void_p]
combase.WindowsGetStringRawBuffer.argtypes = [c_void_p, POINTER(c_uint)]
combase.WindowsGetStringRawBuffer.restype = c_wchar_p
combase.RoGetActivationFactory.argtypes = [c_void_p, POINTER(GUID), POINTER(c_void_p)]
combase.RoGetActivationFactory.restype = ctypes.HRESULT
combase.RoInitialize.argtypes = [c_uint]
combase.RoInitialize.restype = ctypes.c_long


# ---------------------------------------------------------------- chamadas COM por índice da vtable
def _fn(obj, indice, *argtypes, res=ctypes.HRESULT):
    vtbl = ctypes.cast(obj, POINTER(POINTER(c_void_p))).contents
    return WINFUNCTYPE(res, c_void_p, *argtypes)(vtbl[indice])


def _liberar(obj):
    if obj:
        _fn(obj, 2, res=c_ulong)(obj)


def iniciar_com():
    """Inicializa COM/WinRT na thread atual (pode chamar mais de uma vez)."""
    try:
        ole32.CoInitializeEx(None, 2)   # COINIT_APARTMENTTHREADED
    except OSError:
        pass
    combase.RoInitialize(0)


# ---------------------------------------------------------------- modelos
@dataclass
class Dispositivo:
    id: str
    fluxo: int            # SAIDA / ENTRADA
    nome: str             # ex.: "Fones de ouvido (Astro A50 Game)"
    descricao: str        # ex.: "Fones de ouvido"
    adaptador: str        # ex.: "Astro A50 Game"
    tipo: int             # EndpointFormFactor
    estado: int
    padrao: bool = False
    comunicacao: bool = False

    @property
    def tipo_nome(self) -> str:
        return TIPOS.get(self.tipo, TIPOS[10])[0]

    @property
    def icone(self) -> str:
        return TIPOS.get(self.tipo, TIPOS[10])[1]

    @property
    def ativo(self) -> bool:
        return self.estado == ATIVO


@dataclass
class AppAudio:
    pid: int
    exe: str              # caminho completo
    nome: str             # nome amigável (descrição do executável)
    saida: str | None = None    # id do dispositivo definido para este app (None = segue o padrão)
    entrada: str | None = None
    tocando: bool = False
    fluxos: set = field(default_factory=set)


# ---------------------------------------------------------------- enumerador
class Audio:
    def __init__(self):
        iniciar_com()
        self._en = c_void_p()
        ole32.CoCreateInstance(byref(CLSID_MMDeviceEnumerator), None, CLSCTX_ALL,
                               byref(IID_IMMDeviceEnumerator), byref(self._en))
        self._medidores: dict[str, c_void_p] = {}
        self._fabrica = None

    # ---- dispositivos
    def _abrir(self, dev_id: str) -> c_void_p:
        d = c_void_p()
        _fn(self._en, 5, c_wchar_p, POINTER(c_void_p))(self._en, dev_id, byref(d))
        return d

    @staticmethod
    def _prop(store, chave: PROPERTYKEY):
        pv = PROPVARIANT()
        try:
            _fn(store, 5, POINTER(PROPERTYKEY), POINTER(PROPVARIANT))(store, byref(chave), byref(pv))
        except OSError:
            return None
        try:
            if pv.vt == 31 and pv.val:          # VT_LPWSTR
                return ctypes.wstring_at(pv.val)
            if pv.vt in (19, 3):                # VT_UI4 / VT_I4
                return (pv.val or 0) & 0xFFFFFFFF
            return None
        finally:
            ole32.PropVariantClear(byref(pv))

    def _info(self, dev: c_void_p, fluxo: int) -> Dispositivo:
        pid = c_wchar_p()
        _fn(dev, 5, POINTER(c_wchar_p))(dev, byref(pid))
        dev_id = pid.value
        ole32.CoTaskMemFree(ctypes.cast(pid, c_void_p))
        estado = w.DWORD()
        _fn(dev, 6, POINTER(w.DWORD))(dev, byref(estado))
        store = c_void_p()
        _fn(dev, 4, w.DWORD, POINTER(c_void_p))(dev, 0, byref(store))   # STGM_READ
        try:
            nome = self._prop(store, PKEY_FriendlyName) or "Dispositivo sem nome"
            desc = self._prop(store, PKEY_DeviceDesc) or ""
            adap = self._prop(store, PKEY_InterfaceName) or ""
            tipo = self._prop(store, PKEY_FormFactor)
        finally:
            _liberar(store)
        return Dispositivo(dev_id, fluxo, nome, desc, adap, 10 if tipo is None else tipo, estado.value)

    def padrao(self, fluxo: int, papel: int) -> str | None:
        d = c_void_p()
        try:
            _fn(self._en, 4, c_int, c_int, POINTER(c_void_p))(self._en, fluxo, papel, byref(d))
        except OSError:
            return None   # nenhum dispositivo ativo
        try:
            pid = c_wchar_p()
            _fn(d, 5, POINTER(c_wchar_p))(d, byref(pid))
            v = pid.value
            ole32.CoTaskMemFree(ctypes.cast(pid, c_void_p))
            return v
        finally:
            _liberar(d)

    def listar(self, fluxo: int, estados: int = TODOS_ESTADOS) -> list[Dispositivo]:
        col = c_void_p()
        _fn(self._en, 3, c_int, w.DWORD, POINTER(c_void_p))(self._en, fluxo, estados, byref(col))
        n = c_uint()
        _fn(col, 3, POINTER(c_uint))(col, byref(n))
        pad, com = self.padrao(fluxo, CONSOLE), self.padrao(fluxo, COMUNICACAO)
        saida = []
        for i in range(n.value):
            d = c_void_p()
            _fn(col, 4, c_uint, POINTER(c_void_p))(col, i, byref(d))
            try:
                info = self._info(d, fluxo)
            finally:
                _liberar(d)
            if info.estado == AUSENTE:
                continue   # fantasmas de aparelhos que não existem mais
            info.padrao, info.comunicacao = info.id == pad, info.id == com
            saida.append(info)
        _liberar(col)
        ordem = {ATIVO: 0, DESCONECTADO: 1, DESATIVADO: 2}
        saida.sort(key=lambda d: (not d.padrao, not d.comunicacao, ordem.get(d.estado, 3), d.nome.lower()))
        return saida

    # ---- definir padrão
    def definir_padrao(self, dev_id: str, papeis=(CONSOLE, MULTIMIDIA)) -> None:
        pc = c_void_p()
        ole32.CoCreateInstance(byref(CLSID_PolicyConfigClient), None, CLSCTX_ALL, byref(IID_IPolicyConfig), byref(pc))
        try:
            setdef = _fn(pc, 13, c_wchar_p, c_int)   # IPolicyConfig::SetDefaultEndpoint
            for papel in papeis:
                setdef(pc, dev_id, papel)
        finally:
            _liberar(pc)

    # ---- medidor de nível (0.0 a 1.0)
    def nivel(self, dev_id: str) -> float:
        m = self._medidores.get(dev_id)
        if m is None:
            m = c_void_p()
            try:
                d = self._abrir(dev_id)
                try:
                    _fn(d, 3, POINTER(GUID), w.DWORD, c_void_p, POINTER(c_void_p))(
                        d, byref(IID_IAudioMeterInformation), CLSCTX_ALL, None, byref(m))
                finally:
                    _liberar(d)
            except OSError:
                m = c_void_p()
            self._medidores[dev_id] = m
        if not m:
            return 0.0
        v = c_float()
        try:
            _fn(m, 3, POINTER(c_float))(m, byref(v))
        except OSError:
            self._medidores.pop(dev_id, None)
            return 0.0
        return v.value

    # ---- volume e mudo do aparelho (o mesmo controle do ícone de som do Windows)
    def _volume_ep(self, dev_id: str) -> c_void_p:
        d = self._abrir(dev_id)
        try:
            v = c_void_p()
            _fn(d, 3, POINTER(GUID), w.DWORD, c_void_p, POINTER(c_void_p))(
                d, byref(IID_IAudioEndpointVolume), CLSCTX_ALL, None, byref(v))
            return v
        finally:
            _liberar(d)

    def obter_volume(self, dev_id: str) -> tuple[bool, float]:
        """(mudo, nível 0.0–1.0)"""
        v = self._volume_ep(dev_id)
        try:
            nivel, mudo = c_float(), w.BOOL()
            _fn(v, 9, POINTER(c_float))(v, byref(nivel))     # GetMasterVolumeLevelScalar
            _fn(v, 15, POINTER(w.BOOL))(v, byref(mudo))      # GetMute
            return bool(mudo.value), nivel.value
        finally:
            _liberar(v)

    def definir_volume(self, dev_id: str, mudo: bool | None = None, nivel: float | None = None) -> None:
        v = self._volume_ep(dev_id)
        try:
            if nivel is not None:
                _fn(v, 7, c_float, c_void_p)(v, max(0.0, min(1.0, nivel)), None)   # SetMasterVolumeLevelScalar
            if mudo is not None:
                _fn(v, 14, w.BOOL, c_void_p)(v, bool(mudo), None)                 # SetMute
        finally:
            _liberar(v)

    def limpar_medidores(self):
        for m in self._medidores.values():
            _liberar(m)
        self._medidores.clear()

    # ---- aplicativos usando áudio
    def apps_com_audio(self) -> dict[int, AppAudio]:
        apps: dict[int, AppAudio] = {}
        for fluxo in (SAIDA, ENTRADA):
            for disp in self.listar(fluxo, ATIVO):
                try:
                    d = self._abrir(disp.id)
                except OSError:
                    continue
                mgr = c_void_p()
                try:
                    _fn(d, 3, POINTER(GUID), w.DWORD, c_void_p, POINTER(c_void_p))(
                        d, byref(IID_IAudioSessionManager2), CLSCTX_ALL, None, byref(mgr))
                except OSError:
                    _liberar(d)
                    continue
                _liberar(d)
                enum = c_void_p()
                try:
                    _fn(mgr, 5, POINTER(c_void_p))(mgr, byref(enum))
                    n = c_int()
                    _fn(enum, 3, POINTER(c_int))(enum, byref(n))
                    for i in range(n.value):
                        ctl, ctl2 = c_void_p(), c_void_p()
                        _fn(enum, 4, c_int, POINTER(c_void_p))(enum, i, byref(ctl))
                        try:
                            _fn(ctl, 0, POINTER(GUID), POINTER(c_void_p))(ctl, byref(IID_IAudioSessionControl2), byref(ctl2))
                            pid = w.DWORD()
                            _fn(ctl2, 14, POINTER(w.DWORD))(ctl2, byref(pid))
                            estado = c_int()
                            _fn(ctl, 3, POINTER(c_int))(ctl, byref(estado))   # 1 = AudioSessionStateActive
                        except OSError:
                            continue
                        finally:
                            _liberar(ctl2)
                            _liberar(ctl)
                        if pid.value == 0:
                            continue   # sons do sistema
                        app = apps.get(pid.value)
                        if app is None:
                            exe = caminho_processo(pid.value)
                            if not exe:
                                continue
                            app = apps[pid.value] = AppAudio(pid.value, exe, nome_amigavel(exe))
                        app.fluxos.add(fluxo)
                        app.tocando = app.tocando or estado.value == 1
                finally:
                    _liberar(enum)
                    _liberar(mgr)
        return apps

    # ---- dispositivo por aplicativo
    def _fabrica_politica(self):
        if self._fabrica is None:
            nome = "Windows.Media.Internal.AudioPolicyConfig"
            hs = c_void_p()
            combase.WindowsCreateString(nome, len(nome), byref(hs))
            try:
                for iid in IIDS_POLICY_FACTORY:
                    f = c_void_p()
                    try:
                        combase.RoGetActivationFactory(hs, byref(iid), byref(f))
                        self._fabrica = f
                        break
                    except OSError:
                        continue
            finally:
                combase.WindowsDeleteString(hs)
            if self._fabrica is None:
                raise RuntimeError(t("This Windows version can't set a device per app (needs Windows 10 1803+).",
                                     "Este Windows não permite escolher dispositivo por aplicativo (precisa do Windows 10 1803+)."))
        return self._fabrica

    @staticmethod
    def _id_completo(dev_id: str, fluxo: int) -> str:
        sufixo = "{e6327cad-dcec-4949-ae8a-991e976a79d2}" if fluxo == SAIDA else "{2eef81be-33fa-4800-9670-1cd474972c3f}"
        return f"\\\\?\\SWD#MMDEVAPI#{dev_id}#{sufixo}"

    def definir_para_app(self, pid: int, fluxo: int, dev_id: str | None) -> None:
        """dev_id None = o app volta a seguir o padrão do Windows."""
        f = self._fabrica_politica()
        hs = c_void_p()
        if dev_id:
            texto = self._id_completo(dev_id, fluxo)
            combase.WindowsCreateString(texto, len(texto), byref(hs))
        try:
            setp = _fn(f, 25, c_uint, c_int, c_int, c_void_p)   # SetPersistedDefaultAudioEndpoint
            for papel in (CONSOLE, MULTIMIDIA):
                setp(f, pid, fluxo, papel, hs)
        finally:
            if hs:
                combase.WindowsDeleteString(hs)

    def dispositivo_do_app(self, pid: int, fluxo: int) -> str | None:
        f = self._fabrica_politica()
        hs = c_void_p()
        try:
            _fn(f, 26, c_uint, c_int, c_int, POINTER(c_void_p))(f, pid, fluxo, CONSOLE, byref(hs))
        except OSError:
            return None
        if not hs:
            return None
        try:
            texto = combase.WindowsGetStringRawBuffer(hs, None) or ""
        finally:
            combase.WindowsDeleteString(hs)
        # "\\?\SWD#MMDEVAPI#{0.0.0.00000000}.{guid}#{interface}" -> "{0.0.0.00000000}.{guid}"
        if "#MMDEVAPI#" in texto:
            texto = texto.split("#MMDEVAPI#", 1)[1].rsplit("#", 1)[0]
        return texto or None

    def fechar(self):
        self.limpar_medidores()
        _liberar(self._fabrica)
        _liberar(self._en)


# ---------------------------------------------------------------- processos
kernel32.OpenProcess.restype = w.HANDLE
kernel32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, POINTER(w.DWORD)]
kernel32.CloseHandle.argtypes = [w.HANDLE]


def caminho_processo(pid: int) -> str:
    h = kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = w.DWORD(1024)
        return buf.value if kernel32.QueryFullProcessImageNameW(h, 0, buf, byref(n)) else ""
    finally:
        kernel32.CloseHandle(h)


_nomes: dict[str, str] = {}


def nome_amigavel(exe: str) -> str:
    """Descrição do executável (ex.: 'Discord', 'Google Chrome'); se não houver, o nome do arquivo."""
    if exe in _nomes:
        return _nomes[exe]
    nome = os.path.splitext(os.path.basename(exe))[0]
    try:
        tam = version.GetFileVersionInfoSizeW(exe, None)
        if tam:
            buf = ctypes.create_string_buffer(tam)
            if version.GetFileVersionInfoW(exe, 0, tam, buf):
                p, n = c_void_p(), c_uint()
                if version.VerQueryValueW(buf, "\\VarFileInfo\\Translation", byref(p), byref(n)) and n.value >= 4:
                    lang, cp = ctypes.cast(p, POINTER(c_ushort))[0], ctypes.cast(p, POINTER(c_ushort))[1]
                    chave = f"\\StringFileInfo\\{lang:04x}{cp:04x}\\FileDescription"
                    if version.VerQueryValueW(buf, chave, byref(p), byref(n)) and n.value > 1:
                        desc = ctypes.wstring_at(p.value).strip()
                        if desc:
                            nome = desc
    except OSError:
        pass
    _nomes[exe] = nome
    return nome


def processos_com_janela() -> dict[int, str]:
    """Processos com janela visível (para escolher apps que ainda não tocaram som). pid -> caminho do exe."""
    u = ctypes.windll.user32
    res: dict[int, str] = {}

    def cb(h, _):
        if u.IsWindowVisible(h) and u.GetWindowTextLengthW(h) > 0 and not u.GetWindow(h, 4):   # sem dono
            pid = w.DWORD()
            u.GetWindowThreadProcessId(h, byref(pid))
            if pid.value not in res:
                exe = caminho_processo(pid.value)
                if exe:
                    res[pid.value] = exe
        return True

    u.EnumWindows(WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(cb), 0)
    return res


def mapa_processos() -> dict[str, list[int]]:
    """Todos os processos em execução agrupados pelo executável (caminho normalizado) -> lista de pids."""
    res: dict[str, list[int]] = {}
    arr = (w.DWORD * 8192)()
    n = w.DWORD()
    if ctypes.windll.psapi.EnumProcesses(arr, ctypes.sizeof(arr), byref(n)):
        for pid in arr[: n.value // 4]:
            if pid:
                exe = caminho_processo(pid)
                if exe:
                    res.setdefault(os.path.normcase(exe), []).append(pid)
    return res


def pids_do_exe(exe: str) -> list[int]:
    """Todos os processos em execução de um executável (navegadores têm vários)."""
    alvo = os.path.normcase(exe)
    res = []
    arr = (w.DWORD * 4096)()
    n = w.DWORD()
    if ctypes.windll.psapi.EnumProcesses(arr, ctypes.sizeof(arr), byref(n)):
        for pid in arr[: n.value // 4]:
            if pid and os.path.normcase(caminho_processo(pid)) == alvo:
                res.append(pid)
    return res
