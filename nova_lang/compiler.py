"""Nova compiler: bundle a .nova program + the Nova runtime into ONE
self-contained Python file, and (if PyInstaller is available) a native .exe.

Usage:
    python -m nova_lang compile program.nova [-o out.py] [--exe]
    python nova_compiler.py program.nova -o out.py
"""
import os, sys, subprocess

RUNTIME_FILES = ["lexer.py", "parser.py", "interpreter.py"]

def _read_runtime():
    here = os.path.dirname(os.path.abspath(__file__))
    parts = []
    for fname in RUNTIME_FILES:
        p = os.path.join(here, fname)
        with open(p, encoding="utf-8") as f:
            src = f.read()
        # strip package-relative imports -> flat names (single file)
        src = src.replace("from .lexer import", "from lexer import")
        src = src.replace("from .parser import", "from parser import")
        src = src.replace("from .interpreter import", "from interpreter import")
        parts.append(src)
    return "\n\n".join(parts)

def compile_to_python(source_path, out_path=None):
    with open(source_path, encoding="utf-8") as f:
        nova_src = f.read()
    if out_path is None:
        base = os.path.splitext(os.path.basename(source_path))[0]
        out_path = base + ".py"
    runtime = _read_runtime()
    # neutralize any top-level "from X import" leftovers referencing the package
    runtime = runtime.replace("from nova_lang.", "from ")
    # The runtime modules import each other by module name; in one file we
    # exec them into a single namespace, so drop cross imports entirely.
    lines = []
    for ln in runtime.splitlines():
        s = ln.strip()
        if s.startswith("from lexer import") or s.startswith("from parser import") or s.startswith("from interpreter import") or s.startswith("from .lexer import") or s.startswith("from .parser import") or s.startswith("from .interpreter import"):
            continue
        if s.startswith("from nova_lang import"):
            continue
        lines.append(ln)
    runtime = "\n".join(lines)
    # parser.py does `from .lexer import lex` at top after our strip; also
    # interpreter does lazy `from .parser import parse` inside methods.
    runtime = runtime.replace("from .parser import parse", "# parse is a global in the bundle")
    runtime = runtime.replace("from .parser import parse as _p", "# bundle: parse global")
    runtime = runtime.replace("from .lexer import lex", "# lex defined above")
    runtime = runtime.replace("from .interpreter import", "# bundle global")
    runner = '''

# ---- embedded Nova program ----
NOVA_SOURCE = __NOVA_SRC__

def _nova_main():
    interp = Interpreter()
    try:
        interp.run_source(NOVA_SOURCE, "<compiled>")
    except NovaError as e:
        print(f"NovaError: {e}", file=__import__("sys").stderr)
        return 1
    except SystemExit as e:
        return int(e.code or 0)
    return 0

if __name__ == "__main__":
    raise SystemExit(_nova_main())
'''
    full = runtime + runner.replace("__NOVA_SRC__", repr(nova_src))
    # imports in interpreter that reference parser module at call time:
    # run_source does `from .parser import parse` -> replaced below by exec patch is fragile,
    # so instead just ensure `parse` is in globals (it is, from parser section).
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(full)
    return out_path

def compile_to_exe(source_path, out_path=None):
    py_out = compile_to_python(source_path, out_path or (os.path.splitext(source_path)[0] + ".py"))
    exe_name = os.path.splitext(os.path.basename(py_out))[0]
    # try PyInstaller if present
    try:
        import PyInstaller  # noqa
    except ImportError:
        return (py_out, None, "PyInstaller not installed. Install with: pip install pyinstaller  (then re-run with --exe)")
    r = subprocess.run([sys.executable, "-m", "PyInstaller", "--onefile", "--name", exe_name, "--distpath", ".", "--workpath", ".nova_build", "--specpath", ".nova_build", py_out], capture_output=True, text=True)
    if r.returncode != 0:
        return (py_out, None, "PyInstaller failed:\n" + r.stderr[-2000:])
    exe = os.path.join(os.getcwd(), exe_name + ".exe")
    return (py_out, exe if os.path.isfile(exe) else None, "ok")

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print("Usage: python -m nova_lang compile <file.nova> [-o out.py] [--exe]"); sys.exit(2)
    src = args[0]; out = None; want_exe = "--exe" in args
    if "-o" in args:
        out = args[args.index("-o") + 1]
    if want_exe:
        py_out, exe, msg = compile_to_exe(src, out)
        print(f"Python bundle: {py_out}")
        print(f"Exe: {exe or msg}")
    else:
        print(f"Compiled -> {compile_to_python(src, out)}")