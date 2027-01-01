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
    try:
        import webview
        window = webview.create_window('Nova IDE', url, width=1440, height=900, min_size=(900, 540))
        try:
            window.events.shown += lambda: window.maximize()
        except Exception:
            pass
        webview.start(debug=False)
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
