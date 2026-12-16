"""Imagens pra ilha, só com o que vem no Windows (sem biblioteca extra):
- ícone real de qualquer programa do Menu Iniciar (comum ou da Store), pela mesma interface que o Explorer usa (IShellItemImageFactory);
- capa do álbum (PNG/JPEG que o controle de mídia do Windows entrega), decodificada pelo GDI+.
Tudo devolve numpy float32 (h, w, 4) com cor PRÉ-multiplicada pelo alfa, 0..1, pronto pra compor na ilha."""
import ctypes, functools
from ctypes import wintypes as W
import numpy as np

ole32, shell32, gdi32, user32, shlwapi = ctypes.windll.ole32, ctypes.windll.shell32, ctypes.windll.gdi32, ctypes.windll.user32, ctypes.windll.shlwapi
class GUID(ctypes.Structure): _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]
def _guid(s):
    p = s.strip("{}").split("-"); d = bytes.fromhex(p[3] + p[4])
    return GUID(int(p[0], 16), int(p[1], 16), int(p[2], 16), (ctypes.c_ubyte * 8)(*d))
IID_FABRICA = _guid("{bcc18b79-ba16-442f-80c4-8a59c30c463b}")  # IShellItemImageFactory
class SIZE(ctypes.Structure): _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]
class BITMAP(ctypes.Structure): _fields_ = [("bmType", ctypes.c_long), ("bmWidth", ctypes.c_long), ("bmHeight", ctypes.c_long), ("bmWidthBytes", ctypes.c_long), ("bmPlanes", W.WORD), ("bmBitsPixel", W.WORD), ("bmBits", ctypes.c_void_p)]
class BMIH(ctypes.Structure): _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD), ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD), ("a", W.LONG), ("b", W.LONG), ("c", W.DWORD), ("d", W.DWORD)]
shell32.SHCreateItemFromParsingName.argtypes = [W.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
gdi32.GetObjectW.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p]; gdi32.DeleteObject.argtypes = [W.HANDLE]
gdi32.GetDIBits.argtypes = [W.HDC, W.HBITMAP, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
user32.GetDC.restype = W.HDC; user32.ReleaseDC.argtypes = [W.HWND, W.HDC]
shlwapi.SHCreateMemStream.restype = ctypes.c_void_p; shlwapi.SHCreateMemStream.argtypes = [ctypes.c_char_p, W.UINT]

def _com():
    try: ole32.CoInitializeEx(None, 2)  # STA; se a thread já tem COM, segue
    except OSError: pass

def _do_hbitmap(hbm):
    """HBITMAP 32 bits -> numpy (h, w, 4) RGBA pré-multiplicado."""
    bm = BITMAP(); gdi32.GetObjectW(hbm, ctypes.sizeof(bm), ctypes.byref(bm)); w, h = bm.bmWidth, abs(bm.bmHeight)
    bi = BMIH(ctypes.sizeof(BMIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); buf = (ctypes.c_ubyte * (w * h * 4))()
    dc = user32.GetDC(None); gdi32.GetDIBits(dc, hbm, 0, h, buf, ctypes.byref(bi), 0); user32.ReleaseDC(None, dc)
    a = np.frombuffer(buf, np.uint8).reshape(h, w, 4).astype(np.float32) / 255
    rgba = a[..., [2, 1, 0, 3]].copy()
    if rgba[..., 3].max() == 0: rgba[..., 3] = 1.0  # bitmap sem alfa (capa JPEG): opaco
    elif (rgba[..., :3] > rgba[..., 3:] + 0.02).any(): rgba[..., :3] *= rgba[..., 3:]  # veio sem pré-multiplicar
    return rgba

@functools.lru_cache(maxsize=1)
def _atalhos_url():
    """Jogo da Steam/Epic no Menu Iniciar é um atalho .url (steam://rungameid/...): o ícone de verdade está no IconFile dele."""
    import os, glob, configparser
    pastas = [os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"), os.path.join(os.environ.get("PROGRAMDATA", ""), r"Microsoft\Windows\Start Menu\Programs")]
    achados = {}
    for p in pastas:
        for arq in glob.glob(os.path.join(p, "**", "*.url"), recursive=True):
            try:
                c = configparser.ConfigParser(interpolation=None); c.read(arq, encoding="utf-8-sig")
                url, ico = c.get("InternetShortcut", "URL", fallback=""), c.get("InternetShortcut", "IconFile", fallback="")
                if url and ico and os.path.exists(ico): achados[url.strip().lower()] = ico
            except Exception: pass
    return achados

@functools.lru_cache(maxsize=64)
def do_app(app_id, lado=64):
    """Ícone do programa do Menu Iniciar (o mesmo id que o Jarvis usa pra abrir). None se o Windows não tiver."""
    if not app_id: return None
    _com(); item = ctypes.c_void_p()
    if "://" in app_id and app_id.strip().lower() in _atalhos_url(): app_id = _atalhos_url()[app_id.strip().lower()]  # o .ico do jogo, não a folha em branco
    alvo = app_id if "://" in app_id or app_id.startswith("shell:") or ":\\" in app_id else "shell:AppsFolder\\" + app_id
    if shell32.SHCreateItemFromParsingName(alvo, None, ctypes.byref(IID_FABRICA), ctypes.byref(item)) != 0 or not item: return None
    try:
        vt = ctypes.cast(ctypes.cast(item, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        GetImage = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, SIZE, ctypes.c_int, ctypes.POINTER(W.HBITMAP))(vt[3])
        hbm = W.HBITMAP()
        if GetImage(item, SIZE(lado, lado), 0x4 | 0x1, ctypes.byref(hbm)) != 0 or not hbm: return None  # ICONONLY | BIGGERSIZEOK
        try: return redimensiona(_do_hbitmap(hbm), lado)
        finally: gdi32.DeleteObject(hbm)
    finally:
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(item)  # Release

_gdip = None
def de_bytes(dados, lado=128):
    """PNG/JPEG (capa do álbum) -> numpy, decodificado pelo GDI+ do Windows. None se não der."""
    global _gdip
    if not dados: return None
    g = ctypes.windll.gdiplus
    if _gdip is None:
        class Entrada(ctypes.Structure): _fields_ = [("v", ctypes.c_uint32), ("cb", ctypes.c_void_p), ("a", ctypes.c_bool), ("b", ctypes.c_bool)]
        tok = ctypes.c_size_t(); g.GdiplusStartup(ctypes.byref(tok), ctypes.byref(Entrada(1, None, False, False)), None); _gdip = tok
    fluxo = shlwapi.SHCreateMemStream(dados, len(dados))
    if not fluxo: return None
    bmp, hbm = ctypes.c_void_p(), W.HBITMAP()
    try:
        if g.GdipCreateBitmapFromStream(ctypes.c_void_p(fluxo), ctypes.byref(bmp)) != 0: return None
        if g.GdipCreateHBITMAPFromBitmap(bmp, ctypes.byref(hbm), ctypes.c_uint32(0xFF000000)) != 0: return None
        img = _do_hbitmap(hbm); img[..., 3] = 1.0; img[..., :3] = np.clip(img[..., :3], 0, 1)
        return redimensiona(img, lado)
    finally:
        if hbm: gdi32.DeleteObject(hbm)
        if bmp: g.GdipDisposeImage(bmp)
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(ctypes.cast(ctypes.cast(ctypes.c_void_p(fluxo), ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))[2])(ctypes.c_void_p(fluxo))

def redimensiona(img, lado):
    """Cabe num quadrado lado x lado (média por área ao reduzir: sem serrilhado), centralizado."""
    h, w = img.shape[:2]; esc = lado / max(h, w); nh, nw = max(1, round(h * esc)), max(1, round(w * esc))
    if (nh, nw) != (h, w):
        ys = np.minimum(((np.arange(nh * 4) + 0.5) * h / (nh * 4)).astype(int), h - 1); xs = np.minimum(((np.arange(nw * 4) + 0.5) * w / (nw * 4)).astype(int), w - 1)
        img = img[ys][:, xs].reshape(nh, 4, nw, 4, 4).mean(axis=(1, 3))
    out = np.zeros((lado, lado, 4), np.float32); y0, x0 = (lado - nh) // 2, (lado - nw) // 2; out[y0:y0 + nh, x0:x0 + nw] = img
    return out

def arredonda(img, raio):
    """Cantos arredondados (capa do álbum), com borda lisa."""
    h, w = img.shape[:2]; Y, X = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    qx, qy = np.abs(X - w / 2) - (w / 2 - raio), np.abs(Y - h / 2) - (h / 2 - raio)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - raio
    return img * np.clip(0.5 - d, 0, 1)[..., None]
