"""Ícone na bandeja do sistema (perto do relógio) com a API do Windows via ctypes, sem bibliotecas extras.

Roda numa thread própria com o loop de mensagens do Windows. O menu do botão direito é montado a partir de
`self.itens` (lista atualizada pela janela) e as escolhas viram ações na fila `self.acoes`, que a janela
consulta periodicamente — o Tk não pode ser chamado de outra thread."""
from __future__ import annotations

import ctypes
import os
import queue
import threading
from ctypes import wintypes as w

from .idioma import t

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

WM_DESTROY, WM_CLOSE, WM_USER = 0x0002, 0x0010, 0x0400
WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0202, 0x0203, 0x0205
WM_BANDEJA = WM_USER + 20
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
MF_STRING, MF_GRAYED, MF_CHECKED, MF_SEPARATOR = 0x0, 0x1, 0x8, 0x800
TPM_RETURNCMD, TPM_NONOTIFY, TPM_RIGHTBUTTON = 0x100, 0x80, 0x2


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", w.HINSTANCE), ("hIcon", w.HICON), ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH),
                ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("hWnd", w.HWND), ("uID", w.UINT), ("uFlags", w.UINT),
                ("uCallbackMessage", w.UINT), ("hIcon", w.HICON), ("szTip", w.WCHAR * 128),
                ("dwState", w.DWORD), ("dwStateMask", w.DWORD), ("szInfo", w.WCHAR * 256),
                ("uVersion", w.UINT), ("szInfoTitle", w.WCHAR * 64), ("dwInfoFlags", w.DWORD),
                ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", w.HICON)]


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


user32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.CreateWindowExW.restype = w.HWND
user32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user32.TrackPopupMenu.argtypes = [w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID]
user32.AppendMenuW.argtypes = [w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR]
shell32.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.ExtractIconW.restype = w.HICON
shell32.ExtractIconW.argtypes = [w.HINSTANCE, w.LPCWSTR, w.UINT]
kernel32.GetModuleHandleW.restype = w.HMODULE


class Bandeja:
    """b = Bandeja(...); b.iniciar(); b.itens = [(texto, acao|None, marcado), None (separador), ...]
    Ações chegam em b.acoes: 'abrir', 'sair' ou a string de ação de um item."""

    def __init__(self, dica: str, texto_abrir: str, arquivo_icone: str, nome_classe: str):
        self.dica, self.texto_abrir = dica, texto_abrir
        self.arquivo_icone, self.nome_classe = arquivo_icone, nome_classe
        self.itens: list = []
        self.acoes: queue.Queue[str] = queue.Queue()
        self._hwnd = None
        self._nid = None
        self._pronto = threading.Event()
        self._proc = WNDPROC(self._wndproc)   # manter referência, senão o callback é coletado

    def iniciar(self) -> bool:
        threading.Thread(target=self._loop, daemon=True, name="bandeja").start()
        self._pronto.wait(5)
        return self._hwnd is not None

    def atualizar_dica(self, dica: str) -> None:
        self.dica = dica
        if self._nid:
            self._nid.szTip = dica[:127]
            self._nid.uFlags = NIF_TIP
            shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self._nid))

    def aviso(self, titulo: str, texto: str) -> None:
        if self._nid:
            self._nid.szInfoTitle = titulo[:63]
            self._nid.szInfo = texto[:255]
            self._nid.dwInfoFlags = 1
            self._nid.uFlags = NIF_INFO
            shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self._nid))

    def remover(self) -> None:
        if self._nid:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid))
            self._nid = None
        if self._hwnd:
            user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)

    # ---------------------------------------------------------------- interno
    def _loop(self):
        hinst = kernel32.GetModuleHandleW(None)
        nome = f"{self.nome_classe}{os.getpid()}"
        wc = WNDCLASSW(lpfnWndProc=self._proc, hInstance=hinst, lpszClassName=nome)
        user32.RegisterClassW(ctypes.byref(wc))
        self._hwnd = user32.CreateWindowExW(0, nome, nome, 0, 0, 0, 0, 0, None, None, hinst, None)
        if not self._hwnd:
            self._pronto.set()
            return
        icone = shell32.ExtractIconW(hinst, os.path.expandvars(self.arquivo_icone), 0) \
            or user32.LoadIconW(None, ctypes.c_void_p(32512))
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd, nid.uID = self._hwnd, 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_BANDEJA
        nid.hIcon = icone
        nid.szTip = self.dica[:127]
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        self._nid = nid
        self._pronto.set()
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _menu(self, hwnd):
        menu = user32.CreatePopupMenu()
        acoes = {1: "abrir", 2: "sair"}
        prox = 100
        for item in list(self.itens):
            if item is None:
                user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
                continue
            texto, acao, marcado = item
            flags = MF_STRING | (MF_CHECKED if marcado else 0) | (MF_GRAYED if acao is None else 0)
            user32.AppendMenuW(menu, flags, prox, texto)
            if acao:
                acoes[prox] = acao
            prox += 1
        if self.itens:
            user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu, MF_STRING, 1, self.texto_abrir)
        user32.AppendMenuW(menu, MF_STRING, 2, t("Exit", "Sair"))
        pt = POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(hwnd)
        cmd = user32.TrackPopupMenu(menu, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON, pt.x, pt.y, 0, hwnd, None)
        user32.DestroyMenu(menu)
        if cmd in acoes:
            self.acoes.put(acoes[cmd])

    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == WM_BANDEJA:
            evento = lparam & 0xFFFF
            if evento in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                self.acoes.put("abrir")
            elif evento == WM_RBUTTONUP:
                self._menu(hwnd)
            return 0
        if msg == WM_CLOSE:
            if self._nid:
                shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid))
                self._nid = None
            user32.DestroyWindow(hwnd)
            return 0
        if msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
