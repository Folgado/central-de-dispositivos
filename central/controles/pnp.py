"""Device control that doesn't depend on other programs letting go of the device.

Why: turning a controller off with pnputil (or CM_Disable_DevNode) asks every program that has the controller open
to close it first. Games, Steam, browsers (Gamepad API) and even dwm.exe keep XInput controllers open and never
answer, so Windows waits ~65 s and refuses (CR_REMOVE_VETOED / "OutstandingOpen").

What works instead:
- mark the device as disabled in its configuration flags (CONFIGFLAG_DISABLED) without stopping it, then
- restart its USB port (IOCTL_USB_HUB_CYCLE_PORT): Windows handles that like pulling the cable out and back in
  (a surprise removal, no permission asked). The device comes back already disabled, or, if it wasn't marked,
  comes back normally and takes the lowest free XInput slot.
- CM_Enable_DevNode turns it back on (starting a device never needs anyone's permission).

Only USB devices have a port to restart; for Bluetooth or software devices the caller falls back to pnputil.
Everything here needs administrator rights except the read-only helpers."""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes as w

cm = ctypes.WinDLL("cfgmgr32")
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

CR_SUCCESS, CR_NO_SUCH_DEVNODE, CR_BUFFER_SMALL = 0x0, 0xD, 0x1A
CM_DRP_CONFIGFLAGS, CM_DRP_ADDRESS = 0x0B, 0x1D
CONFIGFLAG_DISABLED = 0x1
DN_STARTED = 0x8
CM_PROB_DISABLED = 22
GUID_DEVINTERFACE_USB_HUB = "{f18a0e88-c30c-11d0-8815-00a0c906bed8}"
IOCTL_USB_HUB_CYCLE_PORT = 0x220444
GENERIC_WRITE, FILE_SHARE_READ, FILE_SHARE_WRITE, OPEN_EXISTING = 0x40000000, 0x1, 0x2, 3
INVALID_HANDLE = w.HANDLE(-1).value


class GUID(ctypes.Structure):
    _fields_ = [("Data1", w.DWORD), ("Data2", w.WORD), ("Data3", w.WORD), ("Data4", ctypes.c_ubyte * 8)]


def _guid(texto: str) -> GUID:
    import uuid
    u = uuid.UUID(texto)
    g = GUID(u.fields[0], u.fields[1], u.fields[2])
    for i, b in enumerate(u.bytes[8:]):
        g.Data4[i] = b
    return g


class _CYCLE(ctypes.Structure):
    _fields_ = [("ConnectionIndex", w.ULONG), ("StatusReturned", w.ULONG)]


cm.CM_Locate_DevNodeW.argtypes = [ctypes.POINTER(w.DWORD), w.LPCWSTR, w.ULONG]
cm.CM_Get_Parent.argtypes = [ctypes.POINTER(w.DWORD), w.DWORD, w.ULONG]
cm.CM_Get_Device_IDW.argtypes = [w.DWORD, w.LPWSTR, w.ULONG, w.ULONG]
cm.CM_Get_DevNode_Status.argtypes = [ctypes.POINTER(w.ULONG), ctypes.POINTER(w.ULONG), w.DWORD, w.ULONG]
cm.CM_Get_DevNode_Registry_PropertyW.argtypes = [w.DWORD, w.ULONG, ctypes.POINTER(w.ULONG), ctypes.c_void_p,
                                                 ctypes.POINTER(w.ULONG), w.ULONG]
cm.CM_Set_DevNode_Registry_PropertyW.argtypes = [w.DWORD, w.ULONG, ctypes.c_void_p, w.ULONG, w.ULONG]
cm.CM_Enable_DevNode.argtypes = [w.DWORD, w.ULONG]
cm.CM_Get_Device_Interface_List_SizeW.argtypes = [ctypes.POINTER(w.ULONG), ctypes.POINTER(GUID), w.LPCWSTR, w.ULONG]
cm.CM_Get_Device_Interface_ListW.argtypes = [ctypes.POINTER(GUID), w.LPCWSTR, w.LPWSTR, w.ULONG, w.ULONG]
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
k32.CreateFileW.restype = w.HANDLE
k32.DeviceIoControl.argtypes = [w.HANDLE, w.DWORD, w.LPVOID, w.DWORD, w.LPVOID, w.DWORD, ctypes.POINTER(w.DWORD), w.LPVOID]
k32.CloseHandle.argtypes = [w.HANDLE]


class ErroPnp(OSError):
    pass


def localizar(instance_id: str) -> int | None:
    dn = w.DWORD()
    return dn.value if cm.CM_Locate_DevNodeW(ctypes.byref(dn), instance_id, 0) == CR_SUCCESS else None


def _pai(dn: int) -> int | None:
    p = w.DWORD()
    return p.value if cm.CM_Get_Parent(ctypes.byref(p), dn, 0) == CR_SUCCESS else None


def _id(dn: int) -> str:
    buf = ctypes.create_unicode_buffer(400)
    return buf.value if cm.CM_Get_Device_IDW(dn, buf, 400, 0) == CR_SUCCESS else ""


def situacao(instance_id: str) -> tuple[bool, int] | None:
    """(started, problem code) of a device that exists, or None if Windows doesn't see it right now."""
    dn = localizar(instance_id)
    if dn is None:
        return None
    st, prob = w.ULONG(), w.ULONG()
    if cm.CM_Get_DevNode_Status(ctypes.byref(st), ctypes.byref(prob), dn, 0) != CR_SUCCESS:
        return None
    return bool(st.value & DN_STARTED), prob.value


def _ulong_prop(dn: int, prop: int) -> int | None:
    val, tam = w.ULONG(), w.ULONG(4)
    r = cm.CM_Get_DevNode_Registry_PropertyW(dn, prop, None, ctypes.byref(val), ctypes.byref(tam), 0)
    return val.value if r == CR_SUCCESS else None


def _hub(dn: int) -> str | None:
    """Device interface path of a USB hub (None if this node isn't a hub)."""
    g, iid = _guid(GUID_DEVINTERFACE_USB_HUB), _id(dn)
    tam = w.ULONG()
    if not iid or cm.CM_Get_Device_Interface_List_SizeW(ctypes.byref(tam), ctypes.byref(g), iid, 0) != CR_SUCCESS \
            or tam.value <= 1:
        return None
    buf = ctypes.create_unicode_buffer(tam.value)
    if cm.CM_Get_Device_Interface_ListW(ctypes.byref(g), iid, buf, tam.value, 0) != CR_SUCCESS:
        return None
    return buf.value or None


def porta_usb(instance_id: str) -> tuple[str, int, str, str] | None:
    """(hub path, port number, USB device id, stable node id) of the physical USB device the given device belongs to.

    The "stable node" is the USB interface (or the USB device itself) that contains the given device. Some devices
    are created by a driver with a new instance ID every time (e.g. a keyboard's controller emulation); disabling the
    interface that creates them is what survives a reconnection.
    Only follows USB nodes: a Bluetooth controller must never lead to restarting the Bluetooth adapter's port."""
    dn = localizar(instance_id)
    anterior = None
    while dn is not None:
        if not _id(dn).upper().startswith("USB\\"):
            return None
        pai = _pai(dn)
        if pai is None:
            return None
        hub = _hub(pai)
        if hub:
            porta = _ulong_prop(dn, CM_DRP_ADDRESS)
            estavel = _id(anterior) if anterior is not None else _id(dn)
            return (hub, porta, _id(dn), estavel) if porta else None
        anterior, dn = dn, pai
    return None


def marcar_desabilitado(instance_id: str, sim: bool) -> None:
    """Sets/clears CONFIGFLAG_DISABLED without stopping the device (nobody is asked anything)."""
    dn = localizar(instance_id)
    if dn is None:
        raise ErroPnp(f"device not found: {instance_id}")
    flags = _ulong_prop(dn, CM_DRP_CONFIGFLAGS) or 0
    novo = (flags | CONFIGFLAG_DISABLED) if sim else (flags & ~CONFIGFLAG_DISABLED)
    if novo != flags:
        v = w.ULONG(novo)
        r = cm.CM_Set_DevNode_Registry_PropertyW(dn, CM_DRP_CONFIGFLAGS, ctypes.byref(v), 4, 0)
        if r != CR_SUCCESS:
            raise ErroPnp(f"CM_Set_DevNode_Registry_Property(CONFIGFLAGS) failed: CR {r}")


def ciclar_porta(hub: str, porta: int) -> None:
    """Restarts a USB port: the device on it disconnects and reconnects (like unplugging the cable)."""
    h = k32.CreateFileW(hub, GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING, 0, None)
    if not h or h == INVALID_HANDLE:
        raise ErroPnp(f"can't open the USB hub (error {ctypes.get_last_error()})")
    try:
        p = _CYCLE(porta, 0)
        ret = w.DWORD()
        if not k32.DeviceIoControl(h, IOCTL_USB_HUB_CYCLE_PORT, ctypes.byref(p), ctypes.sizeof(p), ctypes.byref(p),
                                   ctypes.sizeof(p), ctypes.byref(ret), None):
            raise ErroPnp(f"the USB hub refused to restart port {porta} (error {ctypes.get_last_error()})")
    finally:
        k32.CloseHandle(h)


def habilitar(instance_id: str) -> None:
    """Clears the disabled flag and starts the device (CM_Enable_DevNode)."""
    dn = localizar(instance_id)
    if dn is None:   # not present right now: just make sure it comes back enabled
        return
    marcar_desabilitado(instance_id, False)
    r = cm.CM_Enable_DevNode(dn, 0)
    if r != CR_SUCCESS:
        raise ErroPnp(f"CM_Enable_DevNode failed: CR {r}")


def esperar(cond, limite: float, passo: float = 0.25) -> bool:
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        if cond():
            return True
        time.sleep(passo)
    return bool(cond())


def desligado(instance_id: str) -> bool:
    s = situacao(instance_id)
    return s is not None and not s[0] and s[1] == CM_PROB_DISABLED


def desligar_sem_pedir(instance_id: str, alvo: str | None = None, limite: float = 15) -> str | None:
    """Turns a USB device off without asking programs to let go: marks `alvo` (default: the device itself) disabled,
    restarts the USB port and waits until it comes back disabled. Returns the instance ID that was disabled, or None
    if the device has no USB port (the caller falls back to pnputil)."""
    porta = porta_usb(instance_id)
    if not porta:
        return None
    hub, n, _, _ = porta
    alvo = alvo or instance_id
    marcar_desabilitado(alvo, True)
    try:
        ciclar_porta(hub, n)
        time.sleep(0.5)
        if not esperar(lambda: desligado(alvo), limite):
            raise ErroPnp("the device didn't come back turned off after its USB port restarted")
    except OSError:
        habilitar(alvo)
        raise
    return alvo


def reconectar(instance_id: str) -> bool:
    """Restarts the USB port of a device so it reconnects (and takes the lowest free XInput slot).
    Returns False if it has no USB port."""
    porta = porta_usb(instance_id)
    if not porta:
        return False
    ciclar_porta(porta[0], porta[1])
    return True


def no_estavel(instance_id: str) -> str | None:
    """The USB interface (or device) that contains this device and keeps its ID across reconnections."""
    porta = porta_usb(instance_id)
    return porta[3] if porta else None
