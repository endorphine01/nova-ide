#!/usr/bin/env python3
"""Nova IDE backend server (stdlib http.server).

Routes:
  GET  /api/files            -> project tree (JSON, relative paths)
  GET  /api/file?path=...    -> file contents
  POST /api/run              {source, filename, args}  -> {output, error}
  POST /api/debug/start      {source, filename, vm:{...}, breakpoints:{file:[lines]}} -> session
  POST /api/debug/step       {mode: over|into|out|resume|stop, vm:{...}} -> paused snapshot
  POST /api/themes           -> list"""
import http.server, json, os, sys, threading, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + os.sep + '..')
from nova_lang import Interpreter, NovaError

import sys as _sy
_frozen_root = os.path.dirname(_sy.executable) if getattr(_sy,'frozen',False) else None
ROOT = _frozen_root or (os.path.dirname(os.path.abspath(__file__)) + os.sep + '..')
STATIC_ROOTS = [ROOT, getattr(_sy,'_MEIPASS','')]
DEBUG = {'interp': None, 'thread': None, 'cfg': None, 'done': False}

def project_files():
    out = []
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', '.git', 'node_modules')]
        for f in files:
            rel = os.path.relpath(os.path.join(dirpath, f), ROOT).replace(chr(92), '/')
            out.append(rel)
    return sorted(out)

def run_source(src, filename, vm=None):
    interp = Interpreter()
    if vm:
        interp.debug_config = {"trace": vm.get('trace', False), "suspend_on_start": vm.get('suspend', False), "breakpoints": vm.get('breakpoints', {})}
    import io, contextlib
    buf = io.StringIO()
    err = None
    try:
        with contextlib.redirect_stdout(buf):
            interp.run_source(src, filename, call_main=True)
    except NovaError as e:
        err = str(e)
    except SystemExit as e:
        if str(e) not in ('debug stop', ''):
            err = f'exited: {e}'
    except Exception as e:
        err = f'{type(e).__name__}: {e}'
    return buf.getvalue(), err, interp

import subprocess as _sp, shutil as _sh

def _git_bin():
    p = _sh.which('git')
    if p: return p
    for cand in [r'C:\Program Files\Git\cmd\git.exe', r'C:\Program Files (x86)\Git\cmd\git.exe', os.path.expanduser(r'~\AppData\Local\Programs\Git\cmd\git.exe'), os.path.expanduser(r'~\scoop\apps\git\current\cmd\git.exe')]:
        if os.path.isfile(cand): return cand
    return None

def _git(args, timeout=30):
    exe = _git_bin()
    if not exe: return {'ok': False, 'error': 'git not found on this machine (install Git for Windows)'}
    try:
        r = _sp.run([exe] + args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        return {'ok': r.returncode == 0, 'code': r.returncode, 'stdout': r.stdout or '', 'stderr': r.stderr or ''}
    except Exception as e:
        return {'ok': False, 'error': str(e)}

def git_is_repo():
    r = _git(['rev-parse', '--is-inside-work-tree'])
    return bool(r.get('ok') and r.get('stdout','').strip() == 'true')

def git_status_porcelain():
    r = _git(['status', '--porcelain', '-z', '--untracked-files=all'])
    if not r.get('ok'): return []
    out = []
    parts = r['stdout'].split('\x00')
    i = 0
    while i < len(parts):
        entry = parts[i]; i += 1
        if len(entry) < 4: continue
        xy, path = entry[:2], entry[3:]
        if xy[0] in 'RC' and i < len(parts):
            orig = parts[i]; i += 1
            out.append({'x': xy[0], 'y': xy[1] if len(xy)>1 else ' ', 'path': path, 'orig': orig})
        else:
            out.append({'x': xy[0], 'y': xy[1] if len(xy)>1 else ' ', 'path': path})
    return out

def git_branch_info():
    r = _git(['branch', '--show-current'])
    cur = r.get('stdout','').strip() if r.get('ok') else ''
    r2 = _git(['branch', '--format=%(refname:short)|%(HEAD)|%(upstream:short)'])
    branches = []
    if r2.get('ok'):
        for line in r2['stdout'].splitlines():
            if not line.strip(): continue
            bits = line.split('|'); bits += [''] * (3 - len(bits))
            branches.append({'name': bits[0], 'current': bits[1] == '*', 'upstream': bits[2]})
    if cur and not any(b['name'] == cur for b in branches):
        branches.insert(0, {'name': cur, 'current': True, 'upstream': ''})
    return cur, branches

def git_log(n=30):
    r = _git(['log', '--oneline', '--decorate', '-n', str(int(n))])
    if not r.get('ok'): return []
    out = []
    for line in r['stdout'].splitlines():
        if not line.strip(): continue
        parts = line.split(' ', 1)
        out.append({'hash': parts[0], 'msg': parts[1] if len(parts) > 1 else ''})
    return out

def git_remote_url():
    r = _git(['remote', 'get-url', 'origin'])
    return r.get('stdout','').strip() if r.get('ok') else ''

def git_status_payload():
    if not git_is_repo():
        return {'repo': False, 'branch': '', 'branches': [], 'files': [], 'log': [], 'remote': '', 'ahead': 0, 'behind': 0}
    files = git_status_porcelain()
    cur, branches = git_branch_info()
    r = _git(['rev-list', '--left-right', '--count', '@{upstream}...HEAD'])
    behind = ahead = 0
    if r.get('ok') and r.get('stdout','').strip():
        bits = r['stdout'].split()
        try: behind, ahead = int(bits[0]), int(bits[1])
        except Exception: pass
    return {'repo': True, 'branch': cur, 'branches': branches, 'files': files, 'log': git_log(), 'remote': git_remote_url(), 'ahead': ahead, 'behind': behind}

def git_handle(body):
    action = (body.get('action') or '').strip()
    path = (body.get('path') or '').strip()
    if action == 'init':
        if git_is_repo(): return {'ok': True, 'already': True}
        return _git(['init'])
    if action == 'status':
        return git_status_payload()
    if action == 'add':
        if path: return _git(['add', '--', path])
        return _git(['add', '-A'])
    if action == 'add_all':
        return _git(['add', '-A'])
    if action == 'reset':
        if path: return _git(['reset', '--', path])
        return _git(['reset'])
    if action == 'checkout_file':
        return _git(['checkout', '--', path]) if path else {'ok': False, 'error': 'path required'}
    if action == 'log':
        return {'log': git_log(int(body.get('n', 30) or 30))}
    if action == 'diff':
        staged = bool(body.get('staged'))
        if path:
            args = ['diff', '--cached', '--', path] if staged else ['diff', '--', path]
            r = _git(args)
            if staged or r.get('stdout','').strip(): return r
            return _git(['diff', '--cached', '--', path])
        return _git(['diff', '--cached'] if staged else ['diff'])
    if action == 'commit':
        msg = (body.get('message') or '').strip()
        if not msg: return {'ok': False, 'error': 'Commit message required'}
        if body.get('add_all'): _git(['add', '-A'])
        return _git(['commit', '-m', msg])
    if action == 'checkout_branch':
        name = (body.get('branch') or '').strip()
        return _git(['checkout', name]) if name else {'ok': False, 'error': 'branch required'}
    if action == 'create_branch':
        name = (body.get('branch') or '').strip()
        return _git(['checkout', '-b', name]) if name else {'ok': False, 'error': 'branch name required'}
    if action == 'push':
        r = _git(['push'])
        if r.get('ok'): return r
        cur, _b = git_branch_info()
        if cur: return _git(['push', '-u', 'origin', cur])
        return r
    if action == 'pull':
        return _git(['pull'], timeout=60)
    if action == 'fetch':
        return _git(['fetch', '--all'], timeout=60)
    return {'ok': False, 'error': 'unknown git action'}



def search_index():
    out = {'classes': [], 'symbols': [], 'files': []}
    import re as _re
    for rel in project_files():
        if rel.startswith(('build/', 'dist/', '.git/')) or rel.endswith(('.exe', '.ico', '.woff2', '.ttf', '.pyc')):
            continue
        out['files'].append(rel)
        if not rel.lower().endswith(('.nova', '.py', '.js')):
            continue
        full = _resolve_static(rel) if '_resolve_static' in globals() else None
        # resolve via ROOT fallback
        if not full:
            cand = os.path.join(ROOT, *rel.split('/'))
            full = cand if os.path.isfile(cand) else None
        if not full:
            continue
        try:
            txt = open(full, encoding='utf-8', errors='ignore').read()
        except Exception:
            continue
        try:
            for m in _re.finditer(r'(?:class|interface)\s+(\w+)', txt):
                out['classes'].append({'name': m.group(1), 'file': rel})
            for m in _re.finditer(r'(?:fn|void|int|float|double|bool|string|long|public|private|protected)[^\n;{=]*?\b(\w+)\s*\(', txt):
                out['symbols'].append({'name': m.group(1), 'file': rel})
        except Exception:
            pass
    return out
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def _body(self):
        n = int(self.headers.get('Content-Length', 0) or 0)
        return json.loads(self.rfile.read(n) or b'{}') if n else {}
    def _resolve_static(self, rel):
        for _sr in STATIC_ROOTS:
            if not _sr: continue
            cand = os.path.normpath(os.path.join(_sr, rel))
            base = os.path.normpath(_sr)
            if cand.startswith(base) and os.path.isfile(cand):
                return cand
        return None
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/api/files':
            return self._json({'files': project_files()})
        if u.path == '/api/search':
            return self._json(search_index())
        if u.path == '/api/file':
            q = urllib.parse.parse_qs(u.query)
            rel = q.get('path', [''])[0]
            full = self._resolve_static(rel)
            if full is None:
                return self._json({'error': 'not found'}, 404)
            try:
                with open(full, encoding='utf-8') as fh:
                    return self._json({'path': rel, 'content': fh.read()})
            except Exception as e:
                return self._json({'error': str(e)}, 404)
        rel = u.path.lstrip('/') or 'index.html'
        full = self._resolve_static(rel)
        if full is not None:
            ext = os.path.splitext(full)[1].lower()
            ctype = {'.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.ttf': 'font/ttf', '.woff2': 'font/woff2', '.woff': 'font/woff', '.otf': 'font/otf'}.get(ext, 'text/plain')
            data = open(full, 'rb').read()
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return self._json({'error': 'not found'}, 404)
    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        try:
            body = self._body()
        except Exception as e:
            return self._json({'error': str(e)}, 400)
        if u.path == '/api/git':
            return self._json(git_handle(body))
        if u.path == '/api/run':
            out, err, _ = run_source(body.get('source',''), body.get('filename','<ide>'))
            return self._json({'output': out, 'error': err})
        if u.path == '/api/debug/start':
            vm = body.get('vm', {})
            if DEBUG['thread'] and DEBUG['thread'].is_alive():
                DEBUG['cfg']['_stop'] = True
                DEBUG['thread'].join(timeout=2)
            cfg = {"trace": vm.get('trace', False), "suspend": vm.get('suspend', False), "suspend_on_start": vm.get('suspend', False), "breakpoints": body.get('breakpoints', {}), "heap_mb": vm.get('heap_mb', 512), "options": vm.get('options','')}
            DEBUG['cfg'] = cfg
            def worker():
                out, err, interp = run_source(body.get('source',''), body.get('filename','<ide>'), vm=cfg)
                interp.debug_config = cfg
                DEBUG['interp'] = interp
                DEBUG['output'] = out; DEBUG['error'] = err; DEBUG['done'] = True
            DEBUG['thread'] = threading.Thread(target=worker, daemon=True)
            DEBUG['thread'].start()
            import time as _t; _t.sleep(0.6)
            interp = DEBUG.get('interp')
            snap = getattr(interp, '_dbg_snapshot', []) if interp else []
            return self._json({'started': True, 'snapshot': snap, 'output': DEBUG.get('output',''), 'error': DEBUG.get('error'), 'vm': {k: cfg.get(k) for k in ('options','heap_mb','trace','suspend','breakpoints')}})
        if u.path == '/api/debug/step':
            cfg = DEBUG.get('cfg')
            if cfg is None:
                return self._json({'error': 'no debug session'})
            mode = body.get('mode','resume')
            interp = DEBUG.get('interp')
            if mode == 'stop':
                cfg['_stop'] = True
                return self._json({'stopped': True})
            if mode == 'resume':
                cfg.pop('_mode', None)
                return self._json({'resumed': True})
            cfg['_step'] = mode
            cfg['_depth_at_pause'] = getattr(interp, '_dbg_depth', 0) if interp else 0
            cfg.pop('_mode', None)
            import time as _t; _t.sleep(0.8)
            snap = getattr(interp, '_dbg_snapshot', []) if interp else []
            return self._json({'snapshot': snap, 'output': DEBUG.get('output',''), 'error': DEBUG.get('error')})
        return self._json({'error': 'unknown route'}, 404)

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
    http.server.HTTPServer(('127.0.0.1', port), Handler).serve_forever()
    print(f'Nova IDE backend on http://127.0.0.1:{port}')
