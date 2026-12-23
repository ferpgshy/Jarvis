"""Ícone do Jarvis na bandeja (perto do relógio). Passar o mouse mostra a versão e o estado;
clique direito abre um menu escuro (o que abrir, como ele está agora, parar de ouvir, reiniciar, fechar); clique duplo abre o launcher.
Se o Explorer reiniciar, o ícone volta sozinho; ao fechar o Jarvis, ele sai da bandeja (sem ícone fantasma)."""
import atexit, ctypes, sys, threading
from ctypes import wintypes as W

u32, s32, k32 = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.kernel32
WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
u32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]; u32.DefWindowProcW.restype = ctypes.c_ssize_t
u32.CreateWindowExW.restype = W.HWND
u32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
u32.LoadImageW.restype = W.HANDLE; u32.LoadImageW.argtypes = [W.HINSTANCE, W.LPCWSTR, W.UINT, ctypes.c_int, ctypes.c_int, W.UINT]
u32.CreatePopupMenu.restype = W.HMENU; u32.AppendMenuW.argtypes = [W.HMENU, W.UINT, ctypes.c_size_t, W.LPCWSTR]
u32.TrackPopupMenu.argtypes = [W.HMENU, W.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND, W.LPVOID]
u32.DestroyMenu.argtypes = [W.HMENU]; u32.SetForegroundWindow.argtypes = [W.HWND]; u32.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.RegisterWindowMessageW.restype = W.UINT; u32.DestroyIcon.argtypes = [W.HICON]

class _GUID(ctypes.Structure): _fields_ = [("a", W.DWORD), ("b", W.WORD), ("c", W.WORD), ("d", ctypes.c_ubyte * 8)]
class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", W.DWORD), ("hWnd", W.HWND), ("uID", W.UINT), ("uFlags", W.UINT), ("uCallbackMessage", W.UINT), ("hIcon", W.HICON),
                ("szTip", ctypes.c_wchar * 128), ("dwState", W.DWORD), ("dwStateMask", W.DWORD), ("szInfo", ctypes.c_wchar * 256), ("uVersion", W.UINT),
                ("szInfoTitle", ctypes.c_wchar * 64), ("dwInfoFlags", W.DWORD), ("guidItem", _GUID), ("hBalloonIcon", W.HICON)]
s32.Shell_NotifyIconW.argtypes = [W.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]

class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", W.UINT), ("proc", WNDPROC), ("c1", ctypes.c_int), ("c2", ctypes.c_int), ("inst", W.HINSTANCE), ("ic", W.HICON),
                ("cur", W.HANDLE), ("bg", W.HBRUSH), ("menu", W.LPCWSTR), ("nome", W.LPCWSTR)]

class MENUITEMINFOW(ctypes.Structure):
    _fields_ = [("cbSize", W.UINT), ("fMask", W.UINT), ("fType", W.UINT), ("fState", W.UINT), ("wID", W.UINT), ("hSubMenu", W.HMENU), ("hbmpChecked", W.HBITMAP),
                ("hbmpUnchecked", W.HBITMAP), ("dwItemData", ctypes.c_size_t), ("dwTypeData", W.LPWSTR), ("cch", W.UINT), ("hbmpItem", W.HBITMAP)]
u32.SetMenuItemInfoW.argtypes = [W.HMENU, W.UINT, W.BOOL, ctypes.POINTER(MENUITEMINFOW)]

AVISO = 0x8000 + 77  # WM_APP + 77: o Windows avisa o clique no ícone por aqui
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_GUID = 0x20
# identidade fixa do ícone: se o Jarvis foi fechado à força (atualização, gerenciador de tarefas), o ícone velho fica "fantasma"
# na bandeja até alguém passar o mouse. Com o GUID, o Jarvis novo apaga o fantasma antes de pôr o dele: nunca aparecem dois.
GUID_JARVIS = _GUID(0x6A7C1E52, 0x3B1D, 0x4C2E, (ctypes.c_ubyte * 8)(0x9A, 0x51, 0x2F, 0x3E, 0x7D, 0x40, 0x18, 0x6B))
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_SHOWTIP = 0x1, 0x2, 0x4, 0x80
_E = {"hwnd": None, "nid": None, "titulo": "Jarvis", "estado": "", "abrir": None, "itens": None, "pronto": threading.Event(), "proc": None}

def texto_dica(titulo, estado):
    """O que aparece passando o mouse (o Windows corta em 127 caracteres)."""
    return (f"{titulo} · {estado}" if estado else titulo)[:127]

def _icone(caminho):
    h = u32.LoadImageW(None, str(caminho), 1, 0, 0, 0x10 | 0x40) if caminho else None  # IMAGE_ICON, LR_LOADFROMFILE | LR_DEFAULTSIZE
    return h or u32.LoadIconW(None, ctypes.c_void_p(32512))  # sem o arquivo: o ícone padrão do Windows

def _escuro():
    """Menu escuro, igual ao resto do Jarvis (Windows 10 1903 em diante; antes disso fica o menu comum)."""
    if sys.getwindowsversion().build < 18362: return
    try:
        ux = ctypes.WinDLL("uxtheme"); modo = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_int)((135, ux)); modo(2); ctypes.WINFUNCTYPE(None)((136, ux))()  # SetPreferredAppMode(sempre escuro) e FlushMenuThemes
    except (OSError, AttributeError) as e: print("[bandeja] menu escuro:", e)

def _respiro(alto):
    """Uma figura transparente de 1 ponto de largura: posta em cada linha, dá a altura dela (o menu do Windows sai espremido)."""
    g = ctypes.windll.gdi32; g.CreateDIBSection.restype = W.HBITMAP; g.DeleteObject.argtypes = [W.HGDIOBJ]; p = ctypes.c_void_p()
    h = g.CreateDIBSection(None, (W.DWORD * 10)(40, 1, alto, 1 | 32 << 16), 0, ctypes.byref(p), None, 0)
    if p: ctypes.memmove(p, b"\0\0\0\1" * alto, alto * 4)  # quase transparente: tudo zero o Windows lê como "sem transparência" e pinta de preto
    return h

def _menu(hwnd):
    """itens() -> lista: None é a linha que separa, (texto, None) é só informação, (texto, função) é um botão. -> a função escolhida"""
    try: itens = _E["itens"]()
    except Exception as e: print("[bandeja] menu:", repr(e)); itens = [("Abrir o Jarvis", _E["abrir"])]
    m = u32.CreatePopupMenu()
    for i, x in enumerate(itens, 1): u32.AppendMenuW(m, 0x800 if x is None else 0 if x[1] else 0x1, i, x and x[0])  # MF_SEPARATOR, MF_STRING, MF_GRAYED
    ar = _respiro(u32.GetSystemMetrics(15) * 7 // 5)
    for i, x in enumerate(itens, 1):
        if x and x[1]: mi = MENUITEMINFOW(cbSize=ctypes.sizeof(MENUITEMINFOW), fMask=0x80, hbmpItem=ar); u32.SetMenuItemInfoW(m, i, False, ctypes.byref(mi))
    p = W.POINT(); u32.GetCursorPos(ctypes.byref(p)); u32.SetForegroundWindow(hwnd)  # sem isso o menu não fecha ao clicar fora
    esc = u32.TrackPopupMenu(m, 0x0100 | 0x0002 | 0x0080, p.x, p.y, 0, hwnd, None)  # TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_NONOTIFY
    u32.PostMessageW(hwnd, 0, 0, 0); u32.DestroyMenu(m); ctypes.windll.gdi32.DeleteObject(ar)
    return itens[esc - 1][1] if 0 < esc <= len(itens) and itens[esc - 1] else None

def _faz(fn):
    if fn: threading.Thread(target=fn, daemon=True).start()

def _proc(hwnd, msg, wp, lp):
    if msg == AVISO:
        ev = lp & 0xFFFF
        if ev in (0x0205, 0x007B): _faz(_menu(hwnd))  # WM_RBUTTONUP / WM_CONTEXTMENU
        elif ev == 0x0203: _faz(_E["abrir"])  # WM_LBUTTONDBLCLK
        return 0
    if msg == _E.get("recriado") and _E["nid"] is not None: s32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(_E["nid"])); return 0  # o Explorer reiniciou
    return u32.DefWindowProcW(hwnd, msg, wp, lp)

def _laco(icone, dica):
    _escuro(); inst = k32.GetModuleHandleW(None); _E["proc"] = WNDPROC(_proc)
    wc = WNDCLASSW(0, _E["proc"], 0, 0, inst, None, None, None, None, "JarvisBandeja"); u32.RegisterClassW(ctypes.byref(wc))
    hwnd = u32.CreateWindowExW(0x80, "JarvisBandeja", "Jarvis", 0, 0, 0, 0, 0, None, None, inst, None)  # TOOLWINDOW, nunca mostrada
    _E["recriado"] = u32.RegisterWindowMessageW("TaskbarCreated")
    nid = NOTIFYICONDATAW(); nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW); nid.hWnd = hwnd; nid.uID = 1
    nid.uCallbackMessage = AVISO; nid.hIcon = _icone(icone); nid.szTip = dica; nid.guidItem = GUID_JARVIS
    _E["hwnd"], _E["nid"] = hwnd, nid
    velho = NOTIFYICONDATAW(); velho.cbSize = nid.cbSize; velho.uFlags = NIF_GUID; velho.guidItem = GUID_JARVIS
    s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(velho))  # some com o ícone fantasma de um Jarvis anterior
    _E["base"] = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP | NIF_GUID; nid.uFlags = _E["base"]
    ok = s32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
    if not ok:  # o Windows liga o GUID ao caminho do programa: se mudou de pasta, recusa. Sem GUID funciona igual (só sem a limpeza)
        _E["base"] = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP; nid.uFlags = _E["base"]; ok = s32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
    _E["pronto"].set()
    if not ok: print("[bandeja] o Windows não aceitou o ícone")
    msg = W.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0: u32.TranslateMessage(ctypes.byref(msg)); u32.DispatchMessageW(ctypes.byref(msg))

def iniciar(icone, titulo, abrir, itens, estado=""):
    """Põe o ícone na bandeja (numa thread só dele). abrir(): o clique duplo. itens(): o menu, montado na hora em que a pessoa abre."""
    if _E["hwnd"]: return
    _E.update(titulo=titulo, estado=estado, abrir=abrir, itens=itens)
    threading.Thread(target=_laco, args=(icone, texto_dica(titulo, estado)), daemon=True, name="bandeja").start()
    _E["pronto"].wait(3); atexit.register(remover)

def estado(texto):
    """Atualiza o que aparece passando o mouse ("ouvindo", "modo spike ligado"...)."""
    if _E["nid"] is None or texto == _E["estado"]: return
    _E["estado"] = texto; _E["nid"].szTip = texto_dica(_E["titulo"], texto); _E["nid"].uFlags = NIF_TIP | NIF_SHOWTIP
    _E["nid"].uFlags = NIF_TIP | NIF_SHOWTIP | (_E.get("base", 0) & NIF_GUID)
    s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(_E["nid"])); _E["nid"].uFlags = _E.get("base", NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP)

def aviso(titulo, texto):
    """Balão discreto do ícone da bandeja (o Windows guarda na central de notificações se estiver em jogo)."""
    if _E["nid"] is None: return
    n = _E["nid"]; n.uFlags = 0x10 | (_E.get("base", 0) & NIF_GUID); n.szInfoTitle = titulo[:63]; n.szInfo = texto[:255]; n.dwInfoFlags = 0x1  # NIF_INFO, NIIF_INFO
    s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(n)); n.uFlags = _E.get("base", NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP)

def remover():
    if _E["nid"] is not None: s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(_E["nid"])); _E["nid"] = None
