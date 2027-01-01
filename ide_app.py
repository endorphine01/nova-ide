#!/usr/bin/env python3
"""Nova IDE windowed app entrypoint (pywebview native window, no console).
Server runs on a background thread; the native window hosts the frontend.
Env: NOVA_IDE_PORT (default 8791), NOVA_IDE_NO_BROWSER=1 serves headlessly.
"""
import os, sys, threading

def _exe_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def _bundle_dir():
    return getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))

for _p in (_bundle_dir(), _exe_dir(), os.path.join(_exe_dir(), '..')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

PORT = int(os.environ.get('NOVA_IDE_PORT', '8791'))

def _serve(server):
    import http.server
    http.server.ThreadingHTTPServer(('127.0.0.1', PORT), server.Handler).serve_forever()

class _Api:
    _win = None
    def _w(self):
        return _Api._win
    def window_close(self):
        w = self._w()
        if w:
            try: w.destroy(); return True
            except Exception: return False
        return False
    def window_minimize(self):
        w = self._w()
        if w:
            try: w.minimize(); return True
            except Exception: return False
        return False
    def open_folder(self, path=None):
        import backend.server as server
        chosen = (path or '')
        if not chosen:
            w = self._w()
            if w is None:
                return {'ok': False, 'error': 'No window'}
            try:
                import webview
                res = w.create_file_dialog(webview.FileDialog.FOLDER)
            except Exception as e:
                return {'ok': False, 'error': str(e)}
            if not res:
                return {'ok': False, 'cancelled': True}
            chosen = res[0] if isinstance(res, (list, tuple)) else res
        return server.project_open(chosen)

    def window_maximize(self):
        w = self._w()
        if w:
            try:
                w.toggle_fullscreen(); return True
            except Exception:
                pass
            try: w.maximize(); return True
            except Exception: return False
        return False

def _set_window_icon(window):
    """Set the native window + class icon so Task Manager/taskbar show the Nova icon (not the generic folder)."""
    try:
        import ctypes
        from ctypes import wintypes
        candidates = [os.path.join(_bundle_dir(), 'nova.ico'), os.path.join(_exe_dir(), 'nova.ico'), os.path.join(_exe_dir(), 'dist', 'nova.ico')]
        ico = next((p for p in candidates if os.path.isfile(p)), None)
        if not ico:
            return False
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x00000010
        LR_DEFAULTSIZE = 0x00000008
        LoadImageW = user32.LoadImageW
        LoadImageW.restype = wintypes.HANDLE
        LoadImageW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        big = LoadImageW(None, ico, IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
        small = LoadImageW(None, ico, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        if not big and not small:
            return False
        hwnd = getattr(window, 'native', None)
        if hwnd is None:
            return False
        if isinstance(hwnd, int):
            h = hwnd
        else:
            # native may be a wrapper object with a handle attr
            h = int(getattr(hwnd, 'handle', hwnd))
        WM_SETICON = 0x0080
        ICON_BIG, ICON_SMALL = 1, 0
        SendMessageW = user32.SendMessageW
        if big:
            SendMessageW(h, WM_SETICON, ICON_BIG, big)
            SendMessageW(h, WM_SETICON, ICON_SMALL, small or big)
        # also set class icons (Task Manager reads these for some views)
        try:
            SetClassLongPtrW = user32.SetClassLongPtrW
            GCLP_HICON = -14
            GCLP_HICONSM = -34
            if big:
                SetClassLongPtrW(h, GCLP_HICON, big)
            if small or big:
                SetClassLongPtrW(h, GCLP_HICONSM, small or big)
        except Exception:
            pass
        return True
    except Exception:
        return False

def _set_app_id():
    # Intentionally no forced AppUserModelID: Windows derives it from the
    # launching shortcut/exe, so the taskbar button groups under the
    # Desktop shortcut instead of showing as a separate icon.
    pass

def main():
    import backend.server as server
    url = f'http://127.0.0.1:{PORT}/'
    threading.Thread(target=_serve, args=(server,), daemon=True).start()
    import time; time.sleep(0.4)
    if os.environ.get('NOVA_IDE_NO_BROWSER') == '1':
        # headless mode: just serve (smoke tests)
        try:
            while True: time.sleep(3600)
        except KeyboardInterrupt:
            pass
        return
    _set_app_id()
    try:
        import webview
        _api = _Api()
        window = webview.create_window('Nova IDE', url, width=1440, height=900, min_size=(900, 540), js_api=_api)
        _Api._win = window
        def _on_shown():
            window.maximize()
            _set_window_icon(window)
            # WebView2/pywebview may retitle from <title>; force the app name back
            try:
                import ctypes
                h = window.native
                h = int(getattr(h, 'handle', h)) if not isinstance(h, int) else h
                ctypes.windll.user32.SetWindowTextW(h, 'Nova IDE')
                _set_window_icon(window)
            except Exception:
                pass
        try:
            window.events.shown += _on_shown
        except Exception:
            pass
        try:
            window.events.loaded += _on_shown
        except Exception:
            pass
        webview.start(debug=False, icon=os.path.join(_bundle_dir(), 'nova.ico') if os.path.isfile(os.path.join(_bundle_dir(), 'nova.ico')) else None)
    except Exception:
        # Fallback: system browser
        import webbrowser
        webbrowser.open(url)
        try:
            while True: time.sleep(3600)
        except KeyboardInterrupt:
            pass

if __name__ == '__main__':
    main()
