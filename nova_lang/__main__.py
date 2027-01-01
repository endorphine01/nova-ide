#!/usr/bin/env python3
"""Nova CLI:  python -m nova_lang run file.nova [args]  |  repl  |  check file.nova"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nova_lang import Interpreter, NovaError
from nova_lang.parser import parse

def run_file(path):
    with open(path, encoding="utf-8") as f: src=f.read()
    interp=Interpreter()
    try:
        interp.run_source(src, path)
    except NovaError as e:
        print(f"NovaError: {e}", file=sys.stderr); return 1
    except SyntaxError as e:
        print(f"SyntaxError: {e}", file=sys.stderr); return 1
    except SystemExit as e:
        return int(e.code or 0)
    c = getattr(interp, "_render_active", None)
    if c is not None and os.name == "nt" and os.environ.get("NOVA_RENDER_WINDOW", "1") != "0":
        try:
            from nova_lang.render import show_window
            show_window(c, wait=True)
        except Exception as e:
            print("Render window error: %s" % e, file=sys.stderr)
    return 0

def repl():
    print("Nova REPL - type expressions/statements, Ctrl+C / Ctrl+Z+Enter to exit")
    interp=Interpreter(); env=interp.make_global_env()
    buf=""
    while True:
        try:
            line=input(">>> " if not buf else "... ")
        except EOFError:
            print(); break
        except KeyboardInterrupt:
            print(); buf=""; continue
        buf+=line+"\n"
        # crude completeness: balanced braces
        if buf.count("{")>buf.count("}"): continue
        src,buf=buf,""
        if not src.strip(): continue
        try:
            # try as program (no auto main)
            interp.run_source(src,"<repl>",env=env,call_main=False)
        except ReturnEx:
            pass
        except Exception as e:
            # show last expression value if it's a bare expression
            try:
                from nova_lang.parser import parse as _p
                from nova_lang.lexer import lex as _l
                from nova_lang.parser import Parser as _P
                prog=_p(src,"<repl>")
                if len(prog[1])==1 and prog[1][0][0]=="exprstmt":
                    from nova_lang.interpreter import display
                    print(display(interp.eval(prog[1][0][1],env)))
                else: raise e
            except Exception:
                print(f"{type(e).__name__}: {e}")
    return 0

# ReturnEx imported lazily to avoid cycle issues at top
from nova_lang.interpreter import ReturnEx

if __name__=="__main__":
    args=sys.argv[1:]
    if not args:
        print("Usage: python -m nova_lang run <file.nova> | repl | check <file.nova>"); sys.exit(2)
    cmd=args[0]
    if cmd=="run":
        if len(args)<2: print("usage: run <file.nova>"); sys.exit(2)
        sys.exit(run_file(args[1]))
    elif cmd=="check":
        path=args[1]
        with open(path,encoding="utf-8") as f: src=f.read()
        try: parse(src,path); print("OK - syntax valid")
        except SyntaxError as e: print(f"SyntaxError: {e}"); sys.exit(1)
    elif cmd=="repl":
        sys.exit(repl())
    elif cmd=="compile":
        from nova_lang.compiler import compile_to_python, compile_to_exe
        if len(args)<2: print("usage: compile <file.nova> [-o out.py] [--exe]"); sys.exit(2)
        src=args[1]; out=None; want_exe="--exe" in args
        if "-o" in args: out=args[args.index("-o")+1]
        if want_exe:
            py_out, exe, msg = compile_to_exe(src, out)
            print(f"Python bundle: {py_out}")
            print(f"Exe: {exe or msg}")
        else:
            print(f"Compiled -> {compile_to_python(src, out)}")
    else:
        print(f"unknown command '{cmd}'"); sys.exit(2)