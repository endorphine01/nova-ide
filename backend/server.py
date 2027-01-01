#!/usr/bin/env python3
"""Nova IDE backend server (stdlib http.server).

Routes:
  GET  /api/files            -> project tree (JSON, relative paths)
  GET  /api/file?path=...    -> file contents
POST /api/file/save       {path, content} -> write file under project
POST /api/file/delete     {path} -> delete file under project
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

def project_dirs():
    out = []
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', '.git', 'node_modules')]
        for d in dirs:
            out.append(os.path.relpath(os.path.join(dirpath, d), ROOT).replace(chr(92), '/'))
    return sorted(out)

def project_status():
    return {'exists': os.path.isdir(ROOT), 'root': ROOT, 'name': os.path.basename(ROOT.rstrip(chr(92) + '/')) or ROOT}
def unload_project():
    global ROOT
    base = _frozen_root or (os.path.dirname(os.path.abspath(__file__)) + os.sep + '..')
    ROOT = os.path.normpath(base)
    return {'ok': True, 'root': ROOT, 'name': os.path.basename(ROOT.rstrip(chr(92) + '/')) or ROOT, 'files': project_files(), 'dirs': project_dirs()}
def project_open(path):
    global ROOT
    path = (path or '').strip().strip(chr(34))
    if not path:
        return {'ok': False, 'error': 'No folder given'}
    path = os.path.normpath(path)
    if not os.path.isdir(path):
        return {'ok': False, 'error': 'Not a folder: ' + path}
    ROOT = path
    name = os.path.basename(path.rstrip(chr(92) + '/')) or path
    return {'ok': True, 'root': ROOT, 'name': name, 'files': project_files(), 'dirs': project_dirs()}

def _diag(sev, line, col, end, msg):
    return {'severity': sev, 'line': int(line or 1), 'col': int(col or 1), 'end': int(end or (col or 1) + 1), 'message': msg}

_CALL_SPECS = {
    'canvas': (2, 3, 'width, height[, background]', 'width and height'),
    'create': (2, 3, 'width, height[, background]', 'width and height'),
    'surface': (2, 3, 'width, height[, background]', 'width and height'),
    'new': (2, 3, 'width, height[, background]', 'width and height'),
    'use': (1, 1, 'canvas', 'a canvas'),
    'color': (0, 1, '[color]', ''),
    'clear': (0, 1, '[color]', ''),
    'pixel': (2, 3, 'x, y[, color]', 'x and y'),
    'getPixel': (2, 2, 'x, y', 'x and y'),
    'rect': (4, 6, 'x, y, w, h[, color[, resizable]]', 'x, y, w and h'),
    'fillRect': (4, 6, 'x, y, w, h[, color[, resizable]]', 'x, y, w and h'),
    'roundRect': (5, 6, 'x, y, w, h, radius[, color]', 'x, y, w, h and radius'),
    'roundedRect': (5, 6, 'x, y, w, h, radius[, color]', 'x, y, w, h and radius'),
    'circle': (3, 4, 'cx, cy, r[, color]', 'cx, cy and r'),
    'ellipse': (4, 5, 'cx, cy, rx, ry[, color]', 'cx, cy, rx and ry'),
    'ring': (4, 5, 'cx, cy, rOuter, rInner[, color]', 'cx, cy, rOuter and rInner'),
    'line': (4, 6, 'x1, y1, x2, y2[, color, thickness]', 'x1, y1, x2 and y2'),
    'polyline': (1, 3, 'points[, color, thickness]', 'points'),
    'polygon': (1, 2, 'points[, color]', 'points'),
    'triangle': (6, 7, 'x1, y1, x2, y2, x3, y3[, color]', 'six coordinates (x1, y1, x2, y2, x3, y3)'),
    'arc': (5, 7, 'cx, cy, r, startDeg, endDeg[, color, thickness]', 'cx, cy, r, startDeg and endDeg'),
    'linearGradient': (6, 7, 'x, y, w, h, color1, color2[, vertical]', 'x, y, w, h, color1 and color2'),
    'radialGradient': (5, 5, 'cx, cy, r, innerColor, outerColor', 'cx, cy, r, innerColor and outerColor'),
    'toWindow': (1, 1, 'window', 'a window'),
    'save': (0, 1, '[path]', ''),
    'toDataURL': (0, 0, '', ''),
    'show': (0, 0, '', ''),
}
_MATH_SPECS = {
    'sin': (1, 1, 'x', 'a number x'), 'cos': (1, 1, 'x', 'a number x'), 'tan': (1, 1, 'x', 'a number x'),
    'asin': (1, 1, 'x', 'a number x'), 'acos': (1, 1, 'x', 'a number x'), 'atan': (1, 1, 'x', 'a number x'),
    'atan2': (2, 2, 'y, x', 'y and x'),
    'sinh': (1, 1, 'x', 'a number x'), 'cosh': (1, 1, 'x', 'a number x'), 'tanh': (1, 1, 'x', 'a number x'),
    'asinh': (1, 1, 'x', 'a number x'), 'acosh': (1, 1, 'x', 'a number x'), 'atanh': (1, 1, 'x', 'a number x'),
    'exp': (1, 1, 'x', 'a number x'), 'expm1': (1, 1, 'x', 'a number x'),
    'log': (1, 2, 'x[, base]', 'a number x'), 'ln': (1, 2, 'x[, base]', 'a number x'),
    'log2': (1, 1, 'x', 'a number x'), 'log10': (1, 1, 'x', 'a number x'), 'log1p': (1, 1, 'x', 'a number x'),
    'pow': (2, 2, 'x, y', 'x and y'), 'sqrt': (1, 1, 'x', 'a number x'), 'cbrt': (1, 1, 'x', 'a number x'),
    'fabs': (1, 1, 'x', 'a number x'), 'floor': (1, 1, 'x', 'a number x'), 'ceil': (1, 1, 'x', 'a number x'),
    'round': (1, 1, 'x', 'a number x'), 'trunc': (1, 1, 'x', 'a number x'), 'abs': (1, 1, 'x', 'a number x'),
    'sign': (1, 1, 'x', 'a number x'), 'hypot': (1, 99, 'x1, x2, ...', 'at least one number'),
    'dist': (4, 6, 'x1, y1, x2, y2[, z1, z2]', '4 or 6 coordinates (x1, y1, x2, y2)'),
    'fmod': (2, 2, 'x, y', 'x and y'), 'remainder': (2, 2, 'x, y', 'x and y'), 'copysign': (2, 2, 'x, y', 'x and y'),
    'fma': (3, 3, 'x, y, z', 'x, y and z'), 'degrees': (1, 1, 'x', 'a number x'), 'radians': (1, 1, 'x', 'a number x'),
    'factorial': (1, 1, 'n', 'a number n'), 'gcd': (1, 99, 'a, b, ...', 'at least one number'), 'lcm': (1, 99, 'a, b, ...', 'at least one number'),
    'isqrt': (1, 1, 'n', 'a number n'), 'comb': (2, 2, 'n, k', 'n and k'), 'perm': (2, 2, 'n, k', 'n and k'),
    'isnan': (1, 1, 'x', 'a number x'), 'isinf': (1, 1, 'x', 'a number x'), 'isfinite': (1, 1, 'x', 'a number x'),
    'isclose': (2, 2, 'a, b', 'a and b'), 'ldexp': (2, 2, 'x, i', 'x and i'), 'clamp': (3, 3, 'x, lo, hi', 'x, lo and hi'),
    'lerp': (3, 3, 'a, b, t', 'a, b and t'),
}

def _call_signature_diags(toks):
    """Check Render/Math calls for missing or extra arguments."""
    out = []
    n = len(toks)
    for i in range(n - 3):
        t = toks[i]
        if getattr(t, 'type', None) != 'IDENT':
            continue
        obj = t.value
        if obj not in ('Render', 'Math'):
            continue
        if toks[i + 1].type != '.' or toks[i + 2].type != 'IDENT':
            continue
        method = toks[i + 2].value
        specs = _CALL_SPECS if obj == 'Render' else _MATH_SPECS
        if method not in specs:
            continue
        mn, mx, sig, need = specs[method]
        nxt = toks[i + 3]
        if nxt.type != '(':
            # a bare call name used as a statement, e.g. "Render.create"
            prev = toks[i - 1] if i > 0 else None
            standalone = prev is None or prev.type in (';', '{', '}', ')')
            after = toks[i + 3]
            if standalone and mn > 0 and after.line >= t.line:
                msg = f"{obj}.{method} needs {need}: {obj}.{method}({sig})"
                out.append(_diag('error', t.line, t.col, min(len(toks[i + 2].value) + t.col, (toks[i + 2].end or t.col + 1)), msg))
            continue
        # count arguments between matching parentheses
        depth = 1
        j = i + 4
        commas = 0
        arg_tokens = 0
        closed = False
        while j < n:
            tk = toks[j]
            if tk.type in ('(', '[', '{'):
                depth += 1
            elif tk.type in (')', ']', '}'):
                depth -= 1
                if depth == 0:
                    closed = True
                    break
            elif tk.type == ',' and depth == 1:
                commas += 1
            if tk.type not in ('EOF',):
                arg_tokens += 1
            j += 1
        if not closed:
            continue
        argc = 0 if arg_tokens == 0 else commas + 1
        if argc < mn:
            msg = f"{obj}.{method} needs {need}: {obj}.{method}({sig})"
            out.append(_diag('error', t.line, t.col, (toks[i + 2].end or t.col + 1), msg))
        elif argc > mx:
            msg = f"{obj}.{method} takes at most {mx} argument(s): {obj}.{method}({sig})"
            out.append(_diag('error', t.line, t.col, (toks[i + 2].end or t.col + 1), msg))
    return out

def check_source(src, filename):
    """Live syntax check: parse errors (severity error) + IDEA-style warnings. Returns diagnostics list."""
    diags = []
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + os.sep + '..')
    try:
        from nova_lang.lexer import lex as _lex
        from nova_lang.parser import parse as _parse
    except Exception as e:
        return [_diag('error', 1, 1, 2, 'checker unavailable: %s' % e)]
    lines = (src or '').split('\n')
    def line_text(ln):
        return lines[ln-1] if 1 <= ln <= len(lines) else ''
    try:
        toks = _lex(src, filename)
    except SyntaxError as e:
        msg = str(e)
        import re as _re
        m = _re.search(r':(\d+):\s*(.*)', msg)
        ln = int(m.group(1)) if m else 1
        rest = m.group(2) if m else msg
        lt = line_text(ln)
        col = 1
        for ch in ('"', "'", '/*'):
            k = lt.find(ch)
            if k >= 0:
                col = k + 1
                break
        return [_diag('error', ln, col, max(col+1, len(lt)+1), rest)]
    except Exception as e:
        return [_diag('error', 1, 1, 2, str(e))]
    call_diags = _call_signature_diags(toks)
    try:
        ast = _parse(src, filename)
    except SyntaxError as e:
        ln = getattr(e, 'nova_line', 1) or 1
        col = getattr(e, 'nova_col', 1) or 1
        end = getattr(e, 'nova_end', col + 1) or (col + 1)
        val = str(getattr(e, 'nova_value', '') or '')
        msg = str(e)
        import re as _re
        m = _re.search(r':\d+:\s*(.*)', msg)
        if m: msg = m.group(1)
        lt = line_text(ln)
        if len(val) == 1 and val in '.,;:(){}[]':
            # expand punctuation token to the surrounding dotted identifier chain (e.g. System.out.println)
            i0 = col - 1
            a = i0
            while a > 0 and (lt[a-1].isalnum() or lt[a-1] in '_.'):
                a -= 1
            b = i0 + 1
            while b < len(lt) and (lt[b].isalnum() or lt[b] in '_.'):
                b += 1
            if b - a > 1:
                col, end = a + 1, b + 1
        if call_diags and "expected ';'" in msg:
            return call_diags
        return [_diag('error', ln, col, max(end, col+1), msg)] + call_diags
    except Exception as e:
        return [_diag('error', 1, 1, 2, str(e))]
    diags.extend(call_diags)
    # ---- warnings from AST + tokens ----
    # project class index: className -> [relative .nova paths defining it] (for auto-import)
    _builtins = {"String", "Object", "System", "Math", "Render", "println", "print", "len", "push", "pop", "range", "type", "str", "int", "float", "bool", "list", "dict", "set", "clock", "random", "sqrt", "floor", "ceil", "abs", "min", "max", "pow", "Memory", "Glfw", "GLFW", "Gl", "Shader", "Gpu", "GpuBuffer", "NovaError"}
    import re as _re3
    _class_index = {}
    try:
        _skip = ('__pycache__', '.git', 'node_modules', 'build', 'dist')
        for _dp, _dns, _fns in os.walk(ROOT):
            _dns[:] = [d for d in _dns if d not in _skip]
            for _fn in _fns:
                if _fn.endswith('.nova'):
                    _full = os.path.join(_dp, _fn)
                    _rel = os.path.relpath(_full, ROOT).replace(chr(92), '/')
                    try:
                        _txt = open(_full, encoding='utf-8', errors='replace').read()
                    except Exception:
                        continue
                    for _m in _re3.finditer(r'\bclass\s+([A-Za-z_][A-Za-z0-9_]*)', _txt):
                        _class_index.setdefault(_m.group(1), []).append(_rel)
    except Exception:
        pass
    _defined = set()  # only classes/interfaces defined in THIS file (others need an import)
    _imported_aliases = set()
    _declared_names = set()
    for _t in toks:
        if _t.type == 'IDENT':
            _declared_names.add(_t.value)
    def _collect_declared(node):
        if isinstance(node, tuple) and node and isinstance(node[0], str):
            if node[0] == 'class' and len(node) > 1: _defined.add(node[1])
            elif node[0] == 'interface' and len(node) > 1: _defined.add(node[1])
            elif node[0] == 'import' and len(node) > 2: _imported_aliases.add(node[2])
            elif node[0] == 'decl' and len(node) > 2:
                for _e in (node[2] or []):
                    if isinstance(_e, (list, tuple)) and _e: _declared_names.add(_e[0])
            for _ch in node[1:]: _collect_declared(_ch)
        elif isinstance(node, (list, tuple)):
            for _ch in node: _collect_declared(_ch)
    _collect_declared(ast)
    # generic type parameters: T in class Box<T> / Pair<K,V> - not class references
    for _t in toks:
        if _t.type == 'IDENT' and len(_t.value) == 1 and _t.value.isupper():
            _tk = toks.index(_t) if False else None
    _in_generic = set()
    for _gi, _gt in enumerate(toks):
        if _gt.type == '<':
            _gj = _gi + 1
            while _gj < len(toks) and toks[_gj].type != '>':
                if toks[_gj].type == 'IDENT' and len(toks[_gj].value) == 1:
                    _in_generic.add(_gj)
                _gj += 1
    # also treat a name as defined if it is a single-uppercase generic param anywhere in <...>
    for _gi in _in_generic:
        _defined.add(toks[_gi].value)
    # unresolved Capitalized references (class-like names used but never defined/imported)
    _reported = set()
    for _ti, _t in enumerate(toks):
        if _t.type != 'IDENT': continue
        _nm = _t.value
        if not _nm[:1].isupper(): continue
        if _nm in _builtins or _nm in _defined or _nm in _imported_aliases or _nm in _reported: continue
        _prev = toks[_ti-1] if _ti > 0 else None
        _next = toks[_ti+1] if _ti + 1 < len(toks) else None
        if _prev is not None and _prev.type == '.': continue  # member after dot: obj.Name() / Type.member
        if _prev is not None and _prev.value == 'new': pass  # explicit construction: real class ref
        elif _next is not None and _next.type == '(' and not (_prev is not None and _prev.value == 'new'): continue  # plain call name(...): function/method, not class ref (but new X(...) / new X<T>(...) is a class ref)
        if _prev is not None and _prev.value in ('class', 'interface', 'extends', 'implements'): continue
        if _next is not None and _next.type == '<' and not (_prev is not None and _prev.value == 'new'): continue  # generic type in declaration position
        # declaration position (class X / X name() method return / new X() is a USE) - skip pure decls:
        _ki = toks.index(_t) if False else None
        _reported.add(_nm)
        _cands = _class_index.get(_nm, [])
        # prefer file in same dir as current file, then shortest path
        _cur_dir = os.path.dirname(filename or '')
        _cands = sorted(_cands, key=lambda rp: (0 if os.path.dirname(rp) == _cur_dir else 1, len(rp)))
        diags.append(_diag('error', _t.line, _t.col, max(_t.end or _t.col+1, _t.col+1),
                           "Unresolved reference '%s'" % _nm))
        # attach candidates for the frontend quick fix
        diags[-1]['candidates'] = _cands[:3]
        diags[-1]['ref'] = _nm

    idents = {}
    for t in toks:
        if t.type == 'IDENT':
            idents.setdefault(t.value, []).append(t)
        elif t.type == 'ISTRING':
            # uses inside interpolated strings: $"Hello {name}" - count each {expr} identifier as a use
            import re as _re2
            for _kind, _txt in (t.value or []):
                if _kind == 'expr':
                    for _nm in _re2.findall(r'[A-Za-z_][A-Za-z0-9_]*', _txt or ''):
                        idents.setdefault(_nm, []).append(t)
    def tok_of(name, nth=0):
        occ = idents.get(name, [])
        return occ[nth] if len(occ) > nth else (occ[0] if occ else None)
    _type_toks = {"int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong","var","let","const"}
    def _decl_tok(name, counter):
        # find declaration occurrence(s): IDENT name preceded by var/let/const/type (optionally [])
        cnt = counter[0]; counter[0] += 1
        found = []
        for ki, t in enumerate(toks):
            if t.type == 'IDENT' and t.value == name:
                j = ki - 1
                while j >= 0 and toks[j].type in ('[', ']'):
                    j -= 1
                if j >= 0 and (toks[j].value in _type_toks or toks[j].type == 'IDENT'):
                    found.append(t)
        if found:
            return found[min(cnt, len(found)-1)]
        return tok_of(name)
    def warn_at(tok, msg):
        if tok is not None:
            diags.append(_diag('warning', tok.line, tok.col, max(tok.end or tok.col+1, tok.col+1), msg))
    classes = []
    blocks = []
    def walk(node):
        if isinstance(node, tuple) and node and isinstance(node[0], str):
            tag = node[0]
            if tag == 'class': classes.append(node)
            elif tag == 'block': blocks.append(node)
            elif tag == 'decl' and len(node) >= 3:
                _decl_count = [0]
                for entry in (node[2] or []):
                    if isinstance(entry, (list, tuple)) and entry:
                        nm = entry[0]
                        if isinstance(nm, str) and nm != '_' and len(idents.get(nm, [])) <= 1:
                            warn_at(_decl_tok(nm, _decl_count), "Local variable '%s' is never used" % nm)
            elif tag == 'fn' and len(node) >= 4:
                fname = node[1] if len(node) > 1 else ''
                for prm in (node[2] or []):
                    if isinstance(prm, (list, tuple)) and prm:
                        nm = prm[0]
                        if isinstance(nm, str) and nm not in ('_', 'args') and fname != 'main' and len(idents.get(nm, [])) <= 1:
                            warn_at(_decl_tok(nm, [0]), "Parameter '%s' is never used" % nm)
            for ch in node[1:]:
                walk(ch)
        elif isinstance(node, (list, tuple)):
            for ch in node: walk(ch)
    walk(ast)
    for cls in classes:
        cname = cls[1] if len(cls) > 1 else '?'
        members = cls[4] if len(cls) > 4 else []
        seen = {}
        def _sig(mem):
            try:
                if mem[0] in ('fn', 'ctor', 'kernel'):
                    params = mem[2] or []
                    types = []
                    for prm in params:
                        if isinstance(prm, (list, tuple)) and len(prm) >= 2:
                            types.append(str(prm[1]) if prm[1] is not None else '?')
                        else:
                            types.append('?')
                    if any(t != '?' for t in types):
                        return tuple(types)
                    return len(params)
            except Exception: pass
            return -1
        for item in members:
            try: vis, mem = item[0], item[1]
            except Exception: continue
            if not (isinstance(mem, tuple) and mem): continue
            mtag = mem[0]
            if mtag == 'field':
                nm = mem[1]
                if vis == 'private' and len(idents.get(nm, [])) <= 1:
                    warn_at(_decl_tok(nm, [0]), "Field '%s' is never used" % nm)
                kind = 'field'
            elif mtag in ('fn', 'kernel'):
                nm = mem[1]; kind = 'method'
            elif mtag == 'ctor':
                nm = mem[1]; kind = 'constructor'
            else:
                continue
            _key = (kind, nm, _sig(mem) if kind in ('method', 'constructor') else -1)
            if _key in seen:
                # locate 2nd definition-ish occurrence: IDENT followed by '(' (methods) else nth occurrence
                cand = None
                occ = idents.get(nm, [])
                if kind in ('method', 'constructor'):
                    toks_list = toks
                    idxs = [k for k, t in enumerate(toks_list) if t.type == 'IDENT' and t.value == nm]
                    defs = []
                    for k in idxs:
                        j = k + 1
                        while j < len(toks_list) and toks_list[j].type in ('*', '[', ']'):
                            j += 1
                        if j < len(toks_list) and toks_list[j].type == '(':
                            defs.append(toks_list[k])
                    cand = defs[1] if len(defs) > 1 else (occ[1] if len(occ) > 1 else (occ[0] if occ else None))
                else:
                    cand = occ[1] if len(occ) > 1 else (occ[0] if occ else None)
                warn_at(cand, "%s '%s' is already defined in class '%s'" % (kind.capitalize(), nm, cname))
            else:
                seen[_key] = True
    # unreachable code after return/throw/break/continue in same block (token-range per block)
    TERMS = ('return', 'throw', 'break', 'continue')
    _bi = [0]
    def _block_range():
        # next '{' at/after _bi -> (start_idx, end_idx_exclusive of matching '}')
        k = _bi[0]
        while k < len(toks) and toks[k].type != '{':
            k += 1
        if k >= len(toks): return None
        depth = 0; j = k
        while j < len(toks):
            if toks[j].type == '{': depth += 1
            elif toks[j].type == '}':
                depth -= 1
                if depth == 0: break
            j += 1
        _bi[0] = j + 1
        return (k, j)
    for blk in blocks:
        stmts = blk[1] if len(blk) > 1 else []
        rng = _block_range()
        if rng is None: break
        _bs, _be = rng
        for si, st in enumerate(stmts):
            if isinstance(st, tuple) and st and st[0] in TERMS and si + 1 < len(stmts):
                term = st[0]
                k = _bs
                while k < _be and toks[k].value != term and toks[k].type != term:
                    k += 1
                while k < _be and toks[k].type != ';':
                    k += 1
                nxt = toks[k+1] if k + 1 < _be else None
                if nxt is not None and nxt.type != '}':
                    warn_at(nxt, 'Unreachable code')
                break
    return diags

def _render_payload(interp):
    c = getattr(interp, '_render_active', None) if interp is not None else None
    if c is None:
        return None
    try:
        import base64
        png = c.to_png_bytes()
        return {'width': c.w, 'height': c.h, 'dataUrl': 'data:image/png;base64,' + base64.b64encode(png).decode('ascii')}
    except Exception:
        return None

def _show_render_native(interp):
    c = getattr(interp, '_render_active', None) if interp is not None else None
    if c is None or os.environ.get('NOVA_RENDER_WINDOW', '1') == '0':
        return
    try:
        from nova_lang.render import show_window
        show_window(c, wait=False)
    except Exception:
        pass

def run_source(src, filename, vm=None, debug_slot=None):
    os.environ['NOVA_OUTPUT_DIR'] = ROOT
    interp = Interpreter()
    if debug_slot is not None:
        debug_slot['interp'] = interp
    if vm:
        vm.setdefault('breakpoints', {})
        interp.debug_config = vm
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
CREATE_NO_WINDOW = 0x08000000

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
        r = _sp.run([exe] + args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout, creationflags=0x08000000)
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
def build_export(body):
    fmt = (body.get('format') or 'exe').strip().lower()
    source = body.get('source') or ''
    filename = body.get('filename') or 'program.nova'
    import tempfile, shutil
    base = os.path.splitext(os.path.basename(filename))[0] or 'program'
    workdir = tempfile.mkdtemp(prefix='nova_build_')
    src_path = os.path.join(workdir, base + '.nova')
    with open(src_path, 'w', encoding='utf-8') as f: f.write(source)
    from nova_lang.compiler import compile_to_python, compile_to_exe, compile_to_dll
    outdir = os.path.join(ROOT, 'build_export')
    os.makedirs(outdir, exist_ok=True)
    try:
        if fmt == 'exe':
            py_out, exe, msg = compile_to_exe(src_path, os.path.join(outdir, base + '.py'))
            if not exe:
                return {'ok': False, 'format': fmt, 'error': msg, 'python': py_out}
            return {'ok': True, 'format': fmt, 'name': os.path.basename(exe), 'path': exe, 'size': os.path.getsize(exe), 'python': py_out}
        elif fmt == 'dll':
            dll, msg = compile_to_dll(src_path, os.path.join(outdir, base + '.dll'))
            py_out = compile_to_python(src_path, os.path.join(outdir, base + '.py'))
            if not dll:
                return {'ok': False, 'format': fmt, 'error': msg, 'python': py_out}
            return {'ok': True, 'format': fmt, 'name': os.path.basename(dll), 'path': dll, 'size': os.path.getsize(dll), 'python': py_out}
        else:
            return {'ok': False, 'error': 'unknown format (use exe or dll)'}
    except Exception as e:
        return {'ok': False, 'format': fmt, 'error': str(e)}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


# ---- Discord Rich Presence (local IPC, stdlib only) ----
import struct, socket as _sock, time as _time, json as _json
RPC_STATE = {'sock': None, 'app_id': None, 'start': int(_time.time()), 'last': None}

class _WinPipe:
    """Minimal client for Discord's Windows named IPC pipe (\.\pipe\discord-ipc-N)."""
    def __init__(self, handle):
        self.handle = handle
    def sendall(self, data):
        import ctypes
        k32 = ctypes.windll.kernel32
        written = ctypes.c_ulong(0)
        buf = ctypes.create_string_buffer(data, len(data))
        if not k32.WriteFile(ctypes.c_void_p(self.handle), buf, len(data), ctypes.byref(written), None):
            raise OSError('WriteFile failed')
    def try_read(self):
        import ctypes
        k32 = ctypes.windll.kernel32
        avail = ctypes.c_ulong(0)
        if k32.PeekNamedPipe(ctypes.c_void_p(self.handle), None, 0, None, ctypes.byref(avail), None) and avail.value:
            buf = ctypes.create_string_buffer(avail.value)
            got = ctypes.c_ulong(0)
            if k32.ReadFile(ctypes.c_void_p(self.handle), buf, avail.value, ctypes.byref(got), None):
                return buf.raw[:got.value]
        return b''
    def close(self):
        import ctypes
        try: ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(self.handle))
        except Exception: pass

def _rpc_open_pipe(i):
    import ctypes
    k32 = ctypes.windll.kernel32
    path = '\\\\.\pipe\discord-ipc-%d' % i
    for _attempt in range(10):
        h = k32.CreateFileW(path, 0xC0000000, 0, None, 3, 0x80, None)
        if h and h != ctypes.c_void_p(-1).value:
            return _WinPipe(h)
        err = ctypes.get_last_error()
        if err == 231:  # ERROR_PIPE_BUSY
            k32.WaitNamedPipeW(path, 2000)
            continue
        break
    return None

def _rpc_connect(app_id):
    _rpc_close()
    for i in range(10):
        try:
            if os.name == 'nt':
                s = _rpc_open_pipe(i)
                if not s: continue
            else:
                if not hasattr(_sock, 'AF_UNIX'): return False
                path = os.path.join(os.environ.get('XDG_RUNTIME_DIR','/tmp'), 'discord-ipc-%d' % i)
                s = _sock.socket(_sock.AF_UNIX, _sock.SOCK_STREAM)
                s.settimeout(2)
                s.connect(path)
            RPC_STATE['sock'] = s
            RPC_STATE['app_id'] = str(app_id)
            payload = _json.dumps({'v': 1, 'client_id': str(app_id)}).encode('utf-8')
            s.sendall(struct.pack('<II', 0, len(payload)) + payload)
            try: s.try_read()
            except Exception: pass
            return True
        except Exception:
            try: s.close()
            except Exception: pass
    return False

def _rpc_close():
    s = RPC_STATE.get('sock')
    if s:
        try: s.close()
        except Exception: pass
    RPC_STATE['sock'] = None

def _rpc_send_activity(activity):
    s = RPC_STATE.get('sock')
    if not s: return False
    payload = _json.dumps({'cmd': 'SET_ACTIVITY', 'args': {'pid': os.getpid(), 'activity': activity}, 'nonce': 'nova-%d' % int(_time.time()*1000)}).encode('utf-8')
    try:
        s.sendall(struct.pack('<II', 1, len(payload)) + payload)
        try: s.try_read()
        except Exception: pass
        return True
    except Exception:
        _rpc_close()
        return False

def rpc_handle(body):
    action = (body.get('action') or '').strip().lower()
    if action == 'disconnect':
        _rpc_close()
        return {'ok': True, 'connected': False}
    app_id = str(body.get('app_id') or '').strip()
    if not app_id:
        return {'ok': False, 'error': 'Application ID required (Discord Developer Portal -> your app)' }
    if RPC_STATE.get('sock') is None or RPC_STATE.get('app_id') != app_id:
        if not _rpc_connect(app_id):
            return {'ok': False, 'error': 'Discord not found (is Discord open? IPC pipes discord-ipc-0..9)' }
        RPC_STATE['start'] = int(body.get('start') or _time.time())
    act = {}
    details = (body.get('details') or '').strip()
    state = (body.get('state') or '').strip()
    if details: act['details'] = details[:128]
    if state: act['state'] = state[:128]
    act['timestamps'] = {'start': int(RPC_STATE['start'])}
    assets = {}
    if (body.get('large_key') or '').strip(): assets['large_image'] = body['large_key'].strip()
    if (body.get('large_text') or '').strip(): assets['large_text'] = body['large_text'].strip()[:128]
    if (body.get('small_key') or '').strip(): assets['small_image'] = body['small_key'].strip()
    if (body.get('small_text') or '').strip(): assets['small_text'] = body['small_text'].strip()[:128]
    if assets: act['assets'] = assets
    btns = []
    for lk, uk in (('btn1_label','btn1_url'), ('btn2_label','btn2_url')):
        lab = (body.get(lk) or '').strip(); url = (body.get(uk) or '').strip()
        if lab and url: btns.append({'label': lab[:32], 'url': url[:512]})
    if btns: act['buttons'] = btns
    ok = _rpc_send_activity(act)
    if not ok:
        if _rpc_connect(app_id): ok = _rpc_send_activity(act)
    return {'ok': bool(ok), 'connected': bool(ok)}


def _safe_root_path(rel):
    """Resolve rel inside ROOT only (never _MEIPASS); None if it escapes."""
    rel = (rel or '').replace(chr(92), '/').lstrip('/')
    if not rel or rel.startswith('../') or '/../' in rel or rel.endswith('/..'):
        return None
    cand = os.path.normpath(os.path.join(ROOT, rel))
    base = os.path.normpath(ROOT)
    if cand != base and not cand.startswith(base + os.sep):
        return None
    return cand

def file_save(body):
    full = _safe_root_path(body.get('path', ''))
    if full is None:
        return {'ok': False, 'error': 'Invalid path'}
    if os.path.isdir(full):
        return {'ok': False, 'error': 'Path is a folder'}
    parent = os.path.dirname(full)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(full, 'w', encoding='utf-8') as fh:
        fh.write(body.get('content', '') or '')
    return {'ok': True, 'path': (body.get('path','') or '').replace(chr(92), '/').lstrip('/')}

def file_delete(body):
    full = _safe_root_path(body.get('path', ''))
    if full is None:
        return {'ok': False, 'error': 'Invalid path'}
    if os.path.isdir(full):
        return {'ok': False, 'error': 'Folders cannot be deleted here - delete the folder in Explorer'}
    if not os.path.isfile(full):
        return {'ok': False, 'error': 'File not found'}
    os.remove(full)
    return {'ok': True, 'path': (body.get('path','') or '').replace(chr(92), '/').lstrip('/')}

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
        if u.path == '/api/project/status':
            return self._json(project_status())
        if u.path == '/api/files':
            return self._json({'files': project_files(), 'dirs': project_dirs(), 'root': ROOT, 'name': os.path.basename(ROOT.rstrip(chr(92) + '/')) or ROOT})
        if u.path == '/api/search':
            return self._json(search_index())
        if u.path == '/api/image':
            q = urllib.parse.parse_qs(u.query)
            rel = q.get('path', [''])[0]
            full = _safe_root_path(rel)
            if not (full and os.path.isfile(full)):
                full = self._resolve_static(rel)
            if full is None:
                return self._json({'error': 'not found'}, 404)
            ext = os.path.splitext(full)[1].lower()
            ctype = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.bmp': 'image/bmp', '.avif': 'image/avif'}.get(ext, 'application/octet-stream')
            try:
                data = open(full, 'rb').read()
            except Exception as e:
                return self._json({'error': str(e)}, 404)
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(data)
            return
        if u.path == '/api/file':
            q = urllib.parse.parse_qs(u.query)
            rel = q.get('path', [''])[0]
            full = _safe_root_path(rel)
            if not (full and os.path.isfile(full)):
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
        if u.path == '/api/file/save':
            return self._json(file_save(body))
        if u.path == '/api/file/delete':
            return self._json(file_delete(body))
        if u.path == '/api/project/unload':
            return self._json(unload_project())
        if u.path == '/api/project/open':
            return self._json(project_open(body.get('path','')))
        if u.path == '/api/rpc':
            return self._json(rpc_handle(body))
        if u.path == '/api/build':
            return self._json(build_export(body))
        if u.path == '/api/git':
            return self._json(git_handle(body))
        if u.path == '/api/check':
            return self._json({'ok': True, 'diagnostics': check_source(body.get('source',''), body.get('filename','<ide>'))})
        if u.path == '/api/run':
            out, err, _interp = run_source(body.get('source',''), body.get('filename','<ide>'))
            _show_render_native(_interp)
            return self._json({'output': out, 'error': err, 'render': _render_payload(_interp)})
        if u.path == '/api/debug/start':
            vm = body.get('vm', {})
            if DEBUG['thread'] and DEBUG['thread'].is_alive():
                DEBUG['cfg']['_stop'] = True
                DEBUG['thread'].join(timeout=2)
            cfg = {"trace": vm.get('trace', False), "suspend": vm.get('suspend', False), "suspend_on_start": vm.get('suspend', False), "breakpoints": body.get('breakpoints', {}), "heap_mb": vm.get('heap_mb', 512), "options": vm.get('options','')}
            DEBUG['cfg'] = cfg
            def worker():
                out, err, interp = run_source(body.get('source',''), body.get('filename','<ide>'), vm=cfg, debug_slot=DEBUG)
                if not err:
                    _show_render_native(interp)
                DEBUG['output'] = out; DEBUG['error'] = err; DEBUG['done'] = True
            DEBUG['thread'] = threading.Thread(target=worker, daemon=True)
            DEBUG['thread'].start()
            import time as _t; _t.sleep(0.6)
            interp = DEBUG.get('interp')
            snap = getattr(interp, '_dbg_snapshot', []) if interp else []
            return self._json({'started': True, 'snapshot': snap, 'output': DEBUG.get('output',''), 'error': DEBUG.get('error'), 'render': _render_payload(interp), 'vm': {k: cfg.get(k) for k in ('options','heap_mb','trace','suspend','breakpoints')}})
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
                import time as _t; _t.sleep(0.35)
                return self._json({'resumed': True, 'snapshot': getattr(interp, '_dbg_snapshot', []) if interp else [], 'output': DEBUG.get('output',''), 'error': DEBUG.get('error'), 'render': _render_payload(interp)})
            cfg['_step'] = mode
            cfg['_depth_at_pause'] = getattr(interp, '_dbg_depth', 0) if interp else 0
            cfg.pop('_mode', None)
            import time as _t; _t.sleep(0.8)
            snap = getattr(interp, '_dbg_snapshot', []) if interp else []
            return self._json({'snapshot': snap, 'output': DEBUG.get('output',''), 'error': DEBUG.get('error'), 'render': _render_payload(interp)})
        return self._json({'error': 'unknown route'}, 404)

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
    http.server.HTTPServer(('127.0.0.1', port), Handler).serve_forever()
    print(f'Nova IDE backend on http://127.0.0.1:{port}')
