"""Liga e desliga a energia dos monitores com a API do Windows (ctypes), sem suspender o PC.

- desligar(): WM_SYSCOMMAND / SC_MONITORPOWER = 2 para a nossa própria janela oculta (a DefWindowProc repassa ao
  Windows). É o mesmo que o Windows faz quando o "desligar a tela após X minutos" vence: os monitores entram em
  economia de energia (sem sinal), mas tudo continua rodando — downloads, jogos, programas em segundo plano.
  Se falhar, cai no envio clássico para HWND_BROADCAST (com tempo-limite, para nunca travar).
- religar(): um movimento de mouse "vazio" (SendInput 0,0) + ES_DISPLAY_REQUIRED, que é o que acorda os monitores
  de forma confiável no Windows 10/11 (SC_MONITORPOWER = -1 sozinho não funciona mais).
- O estado real da tela vem do próprio Windows (notificação GUID_CONSOLE_DISPLAY_STATE: 0 desligada, 1 ligada,
  2 escurecida), então o programa sabe quando alguém (mouse, teclado, um app) religou os monitores.
- manter_pc_acordado(True): ES_SYSTEM_REQUIRED contínuo, para o PC não entrar em suspensão por inatividade enquanto
  os monitores estão desligados (os monitores podem desligar; o PC não dorme).

Tudo roda numa thread própria com o loop de mensagens do Windows; o estado de execução (SetThreadExecutionState)
é por thread, por isso é aplicado nessa mesma thread, que vive enquanto o programa estiver aberto."""
from __future__ import annotations

import ctypes
import os
import threading
import time
from ctypes import wintypes as w

from ..idioma import t

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

WM_DESTROY, WM_CLOSE, WM_SYSCOMMAND, WM_POWERBROADCAST, WM_APP = 0x0002, 0x0010, 0x0112, 0x0218, 0x8000
SC_MONITORPOWER = 0xF170
PBT_POWERSETTINGCHANGE = 0x8013
HWND_BROADCAST = 0xFFFF
SMTO_ABORTIFHUNG = 0x0002
ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED, ES_CONTINUOUS = 0x1, 0x2, 0x80000000
INPUT_MOUSE, MOUSEEVENTF_MOVE = 0, 0x0001
DEVICE_NOTIFY_WINDOW_HANDLE = 0

MSG_DESLIGAR, MSG_RELIGAR, MSG_ACORDADO = WM_APP + 1, WM_APP + 2, WM_APP + 3

DESLIGADA, LIGADA, ESCURECIDA = 0, 1, 2
NOME_ESTADO = {DESLIGADA: t("off", "desligados"), LIGADA: t("on", "ligados"), ESCURECIDA: t("dimmed", "escurecidos"), None: "?"}


class GUID(ctypes.Structure):
    _fields_ = [("Data1", w.DWORD), ("Data2", w.WORD), ("Data3", w.WORD), ("Data4", ctypes.c_ubyte * 8)]


def _guid(texto: str) -> GUID:
    import uuid
    u = uuid.UUID(texto)
    g = GUID()
    g.Data1, g.Data2, g.Data3 = u.fields[0], u.fields[1], u.fields[2]
    for i, b in enumerate(u.bytes[8:]):
        g.Data4[i] = b
    return g


GUID_CONSOLE_DISPLAY_STATE = _guid("6fe69556-704a-47a0-8f24-c28d936fda47")


class POWERBROADCAST_SETTING(ctypes.Structure):
    _fields_ = [("PowerSetting", GUID), ("DataLength", w.DWORD), ("Data", w.DWORD)]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", w.HINSTANCE), ("hIcon", w.HICON), ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH),
                ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", w.UINT), ("dwTime", w.DWORD)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("mouseData", w.DWORD), ("dwFlags", w.DWORD), ("time", w.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _UNIAO(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("_pad", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("u", _UNIAO)]


user32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.CreateWindowExW.restype = w.HWND
user32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user32.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, ctypes.POINTER(ctypes.c_size_t)]
user32.SendMessageTimeoutW.restype = LRESULT
user32.RegisterPowerSettingNotification.argtypes = [w.HANDLE, ctypes.POINTER(GUID), w.DWORD]
user32.RegisterPowerSettingNotification.restype = w.HANDLE
user32.UnregisterPowerSettingNotification.argtypes = [w.HANDLE]
user32.GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
user32.SendInput.argtypes = [w.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
kernel32.GetModuleHandleW.restype = w.HMODULE
kernel32.SetThreadExecutionState.argtypes = [w.DWORD]
kernel32.SetThreadExecutionState.restype = w.DWORD
kernel32.GetTickCount.restype = w.DWORD


def ocioso_s() -> float:
    """Segundos desde a última vez que alguém mexeu no mouse ou no teclado (de qualquer programa)."""
    li = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    if not user32.GetLastInputInfo(ctypes.byref(li)):
        return 0.0
    return ((kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0


class Controle:
    """c = Controle(ao_mudar=fn); c.iniciar(); c.desligar(); c.religar(); c.estado (0/1/2 ou None).
    ao_mudar(estado) é chamado na thread interna — quem usa Tk deve só enfileirar."""

    def __init__(self, ao_mudar=None, nome_classe: str = "DesligarMonitoresJanela"):
        self.ao_mudar = ao_mudar
        self.nome_classe = nome_classe
        self.estado: int | None = None
        self.mudou_em = time.monotonic()
        self.religado_por_nos_em = 0.0       # momento do último religar() (o mouse "vazio" conta como entrada)
        self.desligado_por_nos_em = 0.0
        self.notificacoes = False            # o Windows está avisando as mudanças de estado da tela
        self._hwnd = None
        self._reg = None
        self._pronto = threading.Event()
        self._proc = WNDPROC(self._wndproc)

    def iniciar(self) -> bool:
        threading.Thread(target=self._loop, daemon=True, name="monitores").start()
        self._pronto.wait(5)
        return self._hwnd is not None

    # ------------------------------------------------------------ comandos (qualquer thread)
    def desligar(self) -> None:
        self.desligado_por_nos_em = time.monotonic()
        if self._hwnd:
            user32.PostMessageW(self._hwnd, MSG_DESLIGAR, 0, 0)
        else:
            self._desligar_agora(None)

    def religar(self) -> None:
        self.religado_por_nos_em = time.monotonic()
        if self._hwnd:
            user32.PostMessageW(self._hwnd, MSG_RELIGAR, 0, 0)
        else:
            self._religar_agora(None)

    def manter_pc_acordado(self, sim: bool) -> None:
        if self._hwnd:
            user32.PostMessageW(self._hwnd, MSG_ACORDADO, 1 if sim else 0, 0)

    def parar(self) -> None:
        if self._hwnd:
            user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)

    # ------------------------------------------------------------ execução (thread da janela)
    @staticmethod
    def _desligar_agora(hwnd) -> None:
        r = ctypes.c_size_t()
        if hwnd:
            # DefWindowProc da nossa janela trata SC_MONITORPOWER: desliga todos os monitores
            user32.DefWindowProcW(hwnd, WM_SYSCOMMAND, SC_MONITORPOWER, 2)
        else:
            user32.SendMessageTimeoutW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, 2, SMTO_ABORTIFHUNG, 2000,
                                       ctypes.byref(r))

    @staticmethod
    def _religar_agora(hwnd) -> None:
        kernel32.SetThreadExecutionState(ES_DISPLAY_REQUIRED)
        ent = INPUT(type=INPUT_MOUSE)
        ent.u.mi = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_MOVE, 0, 0)    # movimento de 0 pixel: acorda sem mexer o cursor
        user32.SendInput(1, ctypes.byref(ent), ctypes.sizeof(INPUT))
        if hwnd:
            user32.DefWindowProcW(hwnd, WM_SYSCOMMAND, SC_MONITORPOWER, -1)

    def _loop(self):
        hinst = kernel32.GetModuleHandleW(None)
        nome = f"{self.nome_classe}{os.getpid()}"
        wc = WNDCLASSW(lpfnWndProc=self._proc, hInstance=hinst, lpszClassName=nome)
        user32.RegisterClassW(ctypes.byref(wc))
        self._hwnd = user32.CreateWindowExW(0, nome, nome, 0, 0, 0, 0, 0, None, None, hinst, None)
        if self._hwnd:
            self._reg = user32.RegisterPowerSettingNotification(self._hwnd, ctypes.byref(GUID_CONSOLE_DISPLAY_STATE),
                                                                DEVICE_NOTIFY_WINDOW_HANDLE)
            self.notificacoes = bool(self._reg)
        self._pronto.set()
        if not self._hwnd:
            return
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _wndproc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_POWERBROADCAST and wparam == PBT_POWERSETTINGCHANGE and lparam:
                s = ctypes.cast(lparam, ctypes.POINTER(POWERBROADCAST_SETTING)).contents
                if bytes(s.PowerSetting) == bytes(GUID_CONSOLE_DISPLAY_STATE):
                    novo = int(s.Data)
                    if novo != self.estado:
                        self.estado = novo
                        self.mudou_em = time.monotonic()
                        if self.ao_mudar:
                            self.ao_mudar(novo)
                return 1
            if msg == MSG_DESLIGAR:
                self._desligar_agora(hwnd)
                return 0
            if msg == MSG_RELIGAR:
                self._religar_agora(hwnd)
                return 0
            if msg == MSG_ACORDADO:
                kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if wparam else 0))
                return 0
            if msg == WM_CLOSE:
                kernel32.SetThreadExecutionState(ES_CONTINUOUS)
                if self._reg:
                    user32.UnregisterPowerSettingNotification(self._reg)
                    self._reg = None
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
        except Exception:   # nunca deixar exceção escapar do callback do Windows
            pass
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
