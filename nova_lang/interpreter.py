# Nova interpreter
import math, os, random as _random, time as _time
from .render import NovaCanvas, RenderHandle, parse_color

class NovaError(Exception): pass
class ReturnEx(Exception):
    def __init__(self,v): self.value=v
class BreakEx(Exception): pass
class ContinueEx(Exception): pass
class ThrowEx(Exception):
    def __init__(self,v): self.value=v

class Cell:
    __slots__=("value","const")
    def __init__(self,v=None): self.value=v; self.const=False

class Env:
    def __init__(self,parent=None): self.vars={}; self.parent=parent
    def define(self,name,value=None,cell=None):
        c=cell if cell is not None else Cell(value); self.vars[name]=c; return c
    def lookup_cell(self,name):
        e=self
        while e is not None:
            if name in e.vars: return e.vars[name]
            e=e.parent
        return None
    def get(self,name):
        c=self.lookup_cell(name)
        if c is None: raise NovaError(f"undefined variable '{name}'")
        return c.value
    def set(self,name,value):
        c=self.lookup_cell(name)
        if c is None: raise NovaError(f"undefined variable '{name}'")
        if c.const: raise NovaError(f"cannot assign to constant '{name}'")
        c.value=value
    def root(self):
        e=self
        while e.parent is not None: e=e.parent
        return e

class Pointer:
    def __init__(self,cell,name=None): self.cell=cell; self.name=name
    def get(self): return self.cell.value
    def set(self,v): self.cell.value=v

class NovaFunction:
    def __init__(self,name,params,body,env,ret=None,is_block=True,defining_class=None,tparams=None,mods=None):
        self.name=name; self.params=params; self.body=body; self.env=env
        self.ret=ret; self.is_block=is_block; self.defining_class=defining_class
        self.tparams=tparams or []; self.is_async=False
        self.mods=set(mods or [])
    @property
    def is_static(self): return "static" in self.mods
    @property
    def is_unsafe(self): return "unsafe" in self.mods
    @property
    def is_native(self): return "native" in self.mods

class RawPointer:
    """C++-style typed pointer into the Memory arena: int* p = Memory.alloc(4); *(p+2)=5;"""
    def __init__(self,addr,elem="int",mem=None):
        self.addr=int(addr); self.elem=elem; self.mem=mem
    def __repr__(self): return f"<{self.elem}* 0x{self.addr:X}>"

class NovaKernel:
    def __init__(self,name,params,body,env):
        self.name=name; self.params=params; self.body=body; self.env=env
        self.fn_for_launch=NovaFunction(name,params,body,env,None,True)

class GpuBuffer:
    def __init__(self,data): self.data=list(data)
    def __len__(self): return len(self.data)

class BoundMethod:
    def __init__(self,func,this,defclass=None): self.func=func; self.this=this; self.defclass=defclass

class NovaBuiltin:
    def __init__(self,name,fn): self.name=name; self.fn=fn

class NovaClass:
    def __init__(self,name,parent=None):
        self.name=name; self.parent=parent; self.type_params=[]
        self.methods={}   # name -> (func, vis, is_static)
        self.fields={}    # name -> (type, init_expr, vis, env)
        self.statics={}
        self.ctor=None    # (func, vis)
        self.operators={} # binary op symbol -> func
        self.unary_operators={} # unary op symbol -> func (operator -() / operator ++())
        self.interfaces=[]
    def all_methods(self):
        m={}
        k=self
        while k is not None:
            for n,v in k.methods.items():
                if n not in m: m[n]=v
            k=k.parent
        return m
    def find_method(self,name):
        k=self
        while k is not None:
            if name in k.methods: return k.methods[name], k
            k=k.parent
        return None,None
    def find_operator(self,op):
        k=self
        while k is not None:
            if op in k.operators: return k.operators[op], k
            k=k.parent
        return None,None
    def find_unary_operator(self,op):
        k=self
        while k is not None:
            if op in k.unary_operators: return k.unary_operators[op], k
            k=k.parent
        return None,None
    def find_field(self,name):
        k=self
        while k is not None:
            if name in k.fields: return k.fields[name], k
            k=k.parent
        return None,None
    def hierarchy(self):
        ks=[]; k=self
        while k is not None: ks.append(k); k=k.parent
        return list(reversed(ks))

class Instance:
    def __init__(self,klass): self.klass=klass; self.fields={}; self.type_args={}

class NovaTask:
    """A lazy async task. Runs when awaited / .result accessed / alo() called."""
    def __init__(self, thunk, name="<task>"):
        self.thunk=thunk; self.name=name; self._done=False; self._value=None; self._error=None
    def run(self):
        if not self._done:
            self._done=True
            try: self._value=self.thunk()
            except (ReturnEx,) as r: self._value=r.value
            except Exception as e: self._error=e
        if self._error is not None: raise self._error
        return self._value

class SuperProxy:
    def __init__(self,instance,defclass): self.instance=instance; self.defclass=defclass

class _MemoryHandle:
    def __init__(self,interp): self.interp=interp
class _MathHandle:
    def __init__(self,interp=None): self.interp=interp
class _GpuHandle:
    def __init__(self,interp): self.interp=interp
class _GlfwHandle:
    def __init__(self,interp): self.interp=interp
class _GlHandle:
    def __init__(self,interp): self.interp=interp
class NovaWindow:
    def __init__(self,title,w,h):
        self.title=title; self.w=int(w); self.h=int(h)
        self.hwnd=None; self.hdc=None; self.hglrc=None
        self.should_close=False; self.keys={}; self.mouse_x=0; self.mouse_y=0
        self.buttons={}; self.callbacks={}; self.event_queue=[]; self.mouse_inside=False
        self.backend="offscreen"  # upgraded to "win32-gl" when a real window opens
        self.fb=None              # offscreen pixel buffer (list of [r,g,b,a] rows)
        self.clear_r=0.0; self.clear_g=0.0; self.clear_b=0.0; self.clear_a=1.0
        self.viewport=(0,0,int(w),int(h))
    def ensure_fb(self):
        if self.fb is None:
            self.fb=[[ [self.clear_r,self.clear_g,self.clear_b,self.clear_a] for _ in range(self.w)] for _ in range(self.h)]
        return self.fb
class GlShader:
    def __init__(self,kind,source):
        self.kind=kind; self.source=source; self.handle=0; self.compiled=False; self.log=""
class GlProgram:
    def __init__(self):
        self.handle=0; self.attached=[]; self.linked=False; self.log=""
        self.vs=None; self.fs=None; self.uniforms={}
class NovaShader:
    """User-facing: Shader.load(vsSrc, fsSrc), .use(), .setFloat/.setVec3/.setVec4/.setInt/.setMat4"""
    def __init__(self,interp,vs,fs):
        self.interp=interp; self.vs_src=vs; self.fs_src=fs
        self.program=interp.gl_compile_program(vs,fs) if (vs or fs) else None
        # CPU fallback parsed programs (always available, headless-safe)
        self.cpu_vs=interp.glsl_parse(vs) if vs else None
        self.cpu_fs=interp.glsl_parse(fs) if fs else None
        self.uniforms={}
class _NativeLib:
    def __init__(self,path,lib): self.path=path; self.lib=lib
    def __repr__(self): return f"<native lib {self.path}>"

class ModuleObj:
    def __init__(self,env,name): self.env=env; self.name=name

def truthy(v):
    if v is None or v is False: return False
    if isinstance(v,bool): return v
    if isinstance(v,(int,float)): return v!=0
    if isinstance(v,str): return len(v)>0
    if isinstance(v,(list,dict)): return len(v)>0
    return True

def display(v):
    if v is None: return "null"
    if v is True: return "true"
    if v is False: return "false"
    if isinstance(v,float): return str(v)
    if isinstance(v,str): return v
    if isinstance(v,list): return "["+", ".join(display(x) if not isinstance(x,str) else x for x in v)+"]"
    if isinstance(v,dict): return "{"+", ".join(f"{display(k)}: {display(x)}" for k,x in v.items())+"}"
    if isinstance(v,Instance):
        # use toString if defined handled by caller normally; fallback
        return f"<{v.klass.name} instance>"
    if isinstance(v,NovaClass): return f"<class {v.name}>"
    if isinstance(v,Pointer): return f"<ref {display(v.get())}>"
    if isinstance(v,RawPointer): return f"<{v.elem}* 0x{v.addr:X}>"
    if isinstance(v,GpuBuffer): return f"<GpuBuffer len={len(v.data)} [{', '.join(display(x) for x in v.data[:8])}{'...' if len(v.data)>8 else ''}]>"
    if isinstance(v,NovaKernel): return f"<kernel {v.name}>"
    return str(v)

def is_num(v): return isinstance(v,(int,float)) and not isinstance(v,bool)

class TypedList(list):
    """A list with an element type: int[]/float[]/string[]/bool[]/auto[]."""
    def __init__(self, elem_type=None, items=None):
        super().__init__(items or [])
        self.elem_type=elem_type or "auto"
    def check(self, v):
        t=self.elem_type
        if t=="auto" or v is None: return v
        if t=="int":
            if is_num(v) and float(v)==int(v): return int(v)
            raise NovaError(f"type error: expected int in int[] but got {display(v)}")
        if t in ("float","double"):
            if is_num(v): return float(v)
            raise NovaError(f"type error: expected float in float[] but got {display(v)}")
        if t=="string":
            if isinstance(v,str): return v
            raise NovaError(f"type error: expected string in string[] but got {display(v)}")
        if t=="bool":
            if isinstance(v,bool): return v
            raise NovaError(f"type error: expected bool in bool[] but got {display(v)}")
        return v
    def append(self,v): super().append(self.check(v))
    def __setitem__(self,i,v): super().__setitem__(i, self.check(v) if not isinstance(i,slice) else v)
    def copy_typed(self):
        t=TypedList(self.elem_type, list(self))
        return t

def nova_equal(a,b):
    if isinstance(a,bool) or isinstance(b,bool): return a is b
    if is_num(a) and is_num(b): return a==b
    if isinstance(a,list) and isinstance(b,list):
        return len(a)==len(b) and all(nova_equal(x,y) for x,y in zip(a,b))
    if isinstance(a,dict) and isinstance(b,dict):
        return a.keys()==b.keys() and all(nova_equal(a[k],b[k]) for k in a)
    return a==b

class MemoryArena:
    """Byte-addressable arena backing RawPointer / Memory.* (simulated C++ heap)."""
    def __init__(self,size=1<<20):
        self.buf=bytearray(size); self.next=0x10000; self.size=size-self.next
    def alloc(self,nbytes):
        nbytes=int(nbytes)
        if self.next+nbytes>len(self.buf): raise NovaError("out of memory (arena exhausted)")
        addr=self.next; self.next+= ((nbytes+7)//8)*8 or 8; return addr
    def free(self,addr): pass  # arena: bump allocator, free is a no-op (documented)
    def _check(self,addr,n):
        if addr<0x10000 or addr+n>len(self.buf): raise NovaError(f"segfault: invalid address 0x{addr:X}")
    def read(self,addr,n):
        self._check(addr,n); off=addr; return bytes(self.buf[off:off+n])
    def write(self,addr,data):
        self._check(addr,len(data)); self.buf[addr:addr+len(data)]=data
    def read_int(self,addr): return int.from_bytes(self.read(addr,4),"little",signed=True)
    def write_int(self,addr,v): self.write(addr,int(v).to_bytes(4,"little",signed=True))
    def read_float(self,addr):
        import struct; return struct.unpack("<f",self.read(addr,4))[0]
    def write_float(self,addr,v):
        import struct; self.write(addr,struct.pack("<f",float(v)))
    def read_double(self,addr):
        import struct; return struct.unpack("<d",self.read(addr,8))[0]
    def write_double(self,addr,v):
        import struct; self.write(addr,struct.pack("<d",float(v)))
    def read_byte(self,addr): return self.read(addr,1)[0]
    def write_byte(self,addr,v): self.write(addr,bytes([int(v)&0xFF]))

class Interpreter:
    def __init__(self):
        self.modules={}
        self.start=_time.time()
        self.memory=MemoryArena()
        self.native_libs={}
        self.unsafe_depth=0
        self.debug_config=None; self._dbg_depth=0; self._dbg_snapshot=[]; self._dbg_line_count=0
        self._glsl_body_cache={}; self._glsl_expr_cache={}

    # ---------- entry ----------
    def run_source(self,src,filename="<stdin>",env=None,call_main=True):
        from .parser import parse
        try:
            prog=parse(src,filename)
        except SyntaxError as e:
            raise NovaError(str(e))
        if env is None: env=self.make_global_env()
        self.exec_program(prog[1],env,filename)
        if call_main:
            import sys as _sys
            cli_args=_sys.argv[2:] if len(_sys.argv)>2 and _sys.argv[1:2]==["run"] else []
            c=env.lookup_cell("main")
            if c is not None and isinstance(c.value,(NovaFunction,NovaBuiltin)):
                if getattr(c.value,"params",None):
                    self.call_value(c.value,[cli_args],env)
                else:
                    self.call_value(c.value,[],env)
            else:
                # Java-style entry: public static void main(String[] args) inside a class
                for cell in list(env.vars.values()):
                    v=cell.value
                    if isinstance(v,NovaClass):
                        m,dc=v.find_method("main")
                        if m is not None:
                            fn=m[0]
                            if fn.params:
                                self.call_function(fn,[cli_args],None,dc)
                            else:
                                self.call_function(fn,[],None,dc)
                            break
        return env

    def make_task(self,args):
        # task(fn, arg1, ...) -> NovaTask that calls fn lazily
        if not args: raise NovaError("task() needs a function")
        fn=args[0]; rest=args[1:]
        if callable(getattr(fn,"fn",None)) or isinstance(fn,(NovaFunction,BoundMethod,NovaBuiltin)):
            return NovaTask(lambda: self.call_value(fn,list(rest),None), getattr(fn,"name","task"))
        return NovaTask(lambda: fn, "task")

    def _math_table(self):
        """Full default math library: constants + functions (Python math module)."""
        m=math
        def num(x):
            if isinstance(x,bool): return int(x)
            if isinstance(x,(int,float)): return x
            raise NovaError("math function needs a number")
        def A(a,i):
            if len(a)<=i: raise NovaError("math function needs more arguments")
            return num(a[i])
        def u(f): return lambda a: f(A(a,0))
        def b2(f): return lambda a: f(A(a,0),A(a,1))
        def cbrt(x): return m.copysign(abs(x)**(1.0/3.0),x)
        def rnd(x): return int(m.floor(x+0.5)) if x>=0 else int(m.ceil(x-0.5))
        def log(a): return m.log(A(a,0)) if len(a)<2 else m.log(A(a,0),A(a,1))
        def gcd(a): return m.gcd(*[int(num(x)) for x in a]) if a else 0
        def lcm(a): return m.lcm(*[int(num(x)) for x in a]) if a else 1
        def comb(a): return m.comb(int(A(a,0)),int(A(a,1)))
        def perm(a): return m.perm(int(A(a,0)),int(A(a,1)))
        def clamp(a):
            x,lo,hi=A(a,0),A(a,1),A(a,2)
            return lo if x<lo else hi if x>hi else x
        F={
          "min": lambda a: min(a) if a else None,
          "max": lambda a: max(a) if a else None,
          "abs": lambda a: abs(A(a,0)),
          "random": lambda a: _random.random() if not a else _random.randint(0,int(A(a,0))-1) if len(a)==1 else _random.randint(int(A(a,0)),int(A(a,1))),
          "sin": u(m.sin), "cos": u(m.cos), "tan": u(m.tan),
          "asin": u(m.asin), "acos": u(m.acos), "atan": u(m.atan),
          "atan2": b2(m.atan2),
          "sinh": u(m.sinh), "cosh": u(m.cosh), "tanh": u(m.tanh),
          "asinh": u(m.asinh), "acosh": u(m.acosh), "atanh": u(m.atanh),
          "exp": u(m.exp), "expm1": u(m.expm1),
          "log": log, "ln": log, "log2": u(m.log2), "log10": u(m.log10), "log1p": u(m.log1p),
          "pow": lambda a: A(a,0)**A(a,1),
          "sqrt": u(m.sqrt), "cbrt": u(cbrt), "fabs": u(m.fabs),
          "floor": u(m.floor), "ceil": u(m.ceil), "trunc": u(m.trunc), "round": u(rnd),
          "sign": lambda a: (1 if A(a,0)>0 else -1 if A(a,0)<0 else 0),
          "hypot": lambda a: m.hypot(*[num(x) for x in a]),
          "dist": lambda a: m.hypot(A(a,2)-A(a,0),A(a,3)-A(a,1)) if len(a)==4 else m.hypot(A(a,3)-A(a,0),A(a,4)-A(a,1),A(a,5)-A(a,2)) if len(a)==6 else (_ for _ in ()).throw(NovaError("dist needs 4 or 6 numbers (x1,y1,x2,y2)")),
          "fmod": b2(m.fmod), "remainder": b2(m.remainder), "copysign": b2(m.copysign),
          "fma": lambda a: m.fma(A(a,0),A(a,1),A(a,2)) if hasattr(m,"fma") else A(a,0)*A(a,1)+A(a,2),
          "degrees": u(m.degrees), "radians": u(m.radians),
          "factorial": lambda a: m.factorial(int(A(a,0))),
          "gcd": gcd, "lcm": lcm,
          "isqrt": lambda a: m.isqrt(int(A(a,0))),
          "comb": comb, "perm": perm,
          "isnan": lambda a: m.isnan(A(a,0)), "isinf": lambda a: m.isinf(A(a,0)), "isfinite": lambda a: m.isfinite(A(a,0)),
          "isclose": lambda a: m.isclose(A(a,0),A(a,1)),
          "ldexp": b2(lambda x,i: m.ldexp(x,int(i))),
          "clamp": clamp, "lerp": lambda a: A(a,0)+(A(a,1)-A(a,0))*A(a,2),
        }
        C={
          "PI": m.pi, "E": m.e, "TAU": m.tau, "INF": m.inf, "NAN": m.nan,
          "SQRT2": m.sqrt(2), "SQRT1_2": m.sqrt(0.5),
          "LN2": m.log(2), "LN10": m.log(10),
          "LOG2E": 1.0/m.log(2), "LOG10E": 1.0/m.log(10),
        }
        return C,F

    def math_member(self,name):
        C,F=self._math_table()
        if name in C: return C[name]
        if name in F:
            fn=F[name]
            return NovaBuiltin(name, lambda interp,args,kw,_f=fn: _f(args))
        raise NovaError(f"Math has no member '{name}'")

    # ================= basic 2D render library =================
    def _render_call(self,fn,args):
        try:
            return fn(*args)
        except NovaError:
            raise
        except Exception as e:
            raise NovaError("Render: "+str(e))

    def render_create(self,args):
        if len(args)<2: raise NovaError("Render.canvas(width, height) needs width and height")
        try:
            w=int(args[0]); h=int(args[1])
        except Exception:
            raise NovaError("Render.canvas width and height must be numbers")
        if w<1 or h<1: raise NovaError("Render.canvas width and height must be positive")
        if w>8192 or h>8192: raise NovaError("Render.canvas size too large (max 8192 x 8192)")
        c=NovaCanvas(w,h)
        if len(args)>=3: self._render_call(c.clear,[args[2]])
        self._render_active=c
        return c

    def canvas_member(self,c,name):
        if name=="width": return c.w
        if name=="height": return c.h
        M={
          "clear": c.clear, "pixel": c.pixel, "getPixel": c.get_pixel,
          "rect": c.rect, "fillRect": c.rect,
          "roundRect": c.roundRect, "roundedRect": c.roundRect,
          "circle": c.circle, "ellipse": c.ellipse, "ring": c.ring,
          "line": c.line, "polyline": c.polyline, "polygon": c.polygon,
          "triangle": c.triangle, "arc": c.arc,
          "linearGradient": c.linearGradient, "radialGradient": c.radialGradient,
          "toWindow": c.to_window, "save": c.save, "show": c.show,
        }
        if name in M:
            fn=M[name]
            return NovaBuiltin(name, lambda interp,args,kw,_f=fn: interp._render_call(_f,args))
        raise NovaError(f"canvas has no member '{name}'")

    def render_member(self,name):
        if name in ("canvas","create","surface","new"):
            return NovaBuiltin("Render."+name, lambda interp,args,kw: interp.render_create(args))
        if name=="color":
            return NovaBuiltin("Render.color", lambda interp,args,kw: list(interp._render_call(parse_color,[args[0] if args else "black"])))
        if name=="use":
            def _use(interp,args,kw):
                if not args or not isinstance(args[0],NovaCanvas): raise NovaError("Render.use needs a canvas")
                interp._render_active=args[0]; return args[0]
            return NovaBuiltin("Render.use", _use)
        if name=="active":
            return getattr(self,"_render_active",None)
        c=getattr(self,"_render_active",None)
        if c is None:
            # no canvas yet: create a default 800x600 canvas so Render.rect(...) works directly
            c=NovaCanvas(800,600)
            c.auto_created=True
            self._render_active=c
        return self.canvas_member(c,name)

    def make_global_env(self):
        g=Env()
        def b(name,fn): g.define(name,NovaBuiltin(name,fn))
        b("print", lambda interp,args,kw: (print(*[interp.format_value(a) for a in args], sep=kw.get("sep"," "), end=kw.get("end","\n")), None)[1])
        b("println", lambda interp,args,kw: (print(*[interp.format_value(a) for a in args]), None)[1])
        b("len", lambda interp,args,kw: len(args[0]) if isinstance(args[0],(str,list,dict)) else (_ for _ in ()).throw(NovaError("len() needs string/list/dict")))
        b("str", lambda interp,args,kw: interp.format_value(args[0]) if args else "")
        b("toString", lambda interp,args,kw: interp.obj_to_string(args[0]))
        b("int", lambda interp,args,kw: interp.to_int(args[0]))
        b("float", lambda interp,args,kw: interp.to_float(args[0]))
        b("bool", lambda interp,args,kw: truthy(args[0]))
        b("type", lambda interp,args,kw: interp.type_name(args[0]))
        b("input", lambda interp,args,kw: input(display(args[0]) if args else ""))
        b("readLine", lambda interp,args,kw: input(display(args[0]) if args else ""))
        b("range", lambda interp,args,kw: list(range(*[int(a) for a in args])))
        # built-in math library: every function is a global and also Math.<name>
        _mc,_mf=self._math_table()
        for _mn,_mfn in _mf.items():
            b(_mn, lambda interp,args,kw,_f=_mfn: _f(args))
        g.define("Math", _MathHandle(self))
        g.define("Render", RenderHandle())
        b("clock", lambda interp,args,kw: int((_time.time()-interp.start)*1000))
        b("exit", lambda interp,args,kw: (_ for _ in ()).throw(SystemExit(int(args[0]) if args else 0)))
        b("assert", lambda interp,args,kw: None if truthy(args[0]) else (_ for _ in ()).throw(NovaError("assertion failed: "+(display(args[1]) if len(args)>1 else ""))))
        b("push", lambda interp,args,kw: (args[0].append(args[1]), args[0])[1])
        b("delay", lambda interp,args,kw: NovaTask(lambda ms=int(args[0]): (_time.sleep(ms/1000.0), ms)[1], "delay"))
        # alo(a,b,...): run tasks "in parallel" (sequentially here - same ordering semantics for pure code)
        def _alo(interp,args,kw):
            return [a.run() if isinstance(a,NovaTask) else a for a in args]
        b("alo", _alo)
        # Task.run(fn) -> task ; Task is also usable via task() helper
        b("task", lambda interp,args,kw: interp.make_task(args))
        b("spawn", lambda interp,args,kw: interp.make_task(args))
        b("keys", lambda interp,args,kw: list(args[0].keys()))
        b("values", lambda interp,args,kw: list(args[0].values()))
        # --- C++ memory / unsafe --- (objects, not functions: Memory.alloc(...))
        g.define("Memory", _MemoryHandle(self))
        g.define("Gpu", _GpuHandle(self))
        g.define("Glfw", _GlfwHandle(self))
        g.define("Gl", _GlHandle(self))
        g.define("Shader", _GlfwHandle(self))  # Shader.* also routed via glfw_member table
        g.define("GLFW", _GlfwHandle(self))
        # --- native interop ---
        b("loadLibrary", lambda interp,args,kw: interp.load_library(args[0]))
        b("callNative", lambda interp,args,kw: interp.call_native(args))
        b("readProcessMemory", lambda interp,args,kw: interp.read_process_memory(args))
        b("writeProcessMemory", lambda interp,args,kw: interp.write_process_memory(args))
        b("openProcess", lambda interp,args,kw: interp.open_process(args))
        b("findProcess", lambda interp,args,kw: interp.find_process(args))
        b("listProcesses", lambda interp,args,kw: interp.list_processes())
        b("moduleBase", lambda interp,args,kw: interp.module_base(args))
        b("listModules", lambda interp,args,kw: interp.list_modules(int(args[0])))
        b("readPtr", lambda interp,args,kw: interp.read_ptr(args))
        b("readChain", lambda interp,args,kw: interp.read_chain(args))
        b("readAtChain", lambda interp,args,kw: interp.read_at_chain(args))
        b("scanMemory", lambda interp,args,kw: interp.scan_memory(args))
        b("findPattern", lambda interp,args,kw: interp.scan_memory(args))
        b("dumpMemory", lambda interp,args,kw: interp.dump_memory(args))
        b("allocRemote", lambda interp,args,kw: interp.alloc_remote(args))
        b("freeRemote", lambda interp,args,kw: interp.free_remote(args))
        b("protectRemote", lambda interp,args,kw: interp.protect_remote(args))
        b("currentPid", lambda interp,args,kw: interp.current_pid())
        # --- GPU ---
        # Gpu defined above as handle object
        b("gpuBuffer", lambda interp,args,kw: interp.gpu_buffer(args))
        b("threadId", lambda interp,args,kw: interp.thread_id())
        b("blockDim", lambda interp,args,kw: interp.block_dim())
        b("gridDim", lambda interp,args,kw: interp.grid_dim())
        return g

    # ---------- Memory / native / process / GPU helpers ----------
    def memory_obj(self): return _MemoryHandle(self)
    def gpu_obj(self): return _GpuHandle(self)
    def gpu_buffer(self,args):
        if not args: return GpuBuffer([])
        src=args[0]
        if isinstance(src,list): return GpuBuffer([float(x) if isinstance(x,float) else x for x in src])
        if isinstance(src,int) and not isinstance(src,bool): return GpuBuffer([0]*int(src))
        raise NovaError("gpuBuffer() needs a list or size")
    def thread_id(self): return getattr(self,"_thread_id",0)
    def block_dim(self): return getattr(self,"_block_dim",1)
    def grid_dim(self): return getattr(self,"_grid_dim",1)

    def type_name(self,v):
        if v is None: return "null"
        if isinstance(v,bool): return "bool"
        if isinstance(v,int): return "int"
        if isinstance(v,float): return "float"
        if isinstance(v,str): return "string"
        if isinstance(v,list): return "list"
        if isinstance(v,dict): return "dict"
        if isinstance(v,Instance): return v.klass.name
        if isinstance(v,NovaClass): return "class"
        if isinstance(v,NovaCanvas): return "Canvas"
        if isinstance(v,RenderHandle): return "Render"
        if isinstance(v,Pointer): return "ref"
        return "function"

    def to_int(self,v):
        if isinstance(v,bool): return 1 if v else 0
        if isinstance(v,(int,float)): return int(v)
        if isinstance(v,str):
            try: return int(float(v.strip()))
            except Exception: raise NovaError(f"cannot convert '{v}' to int")
        raise NovaError(f"cannot convert {display(v)} to int")
    def to_float(self,v):
        if isinstance(v,(int,float)) and not isinstance(v,bool): return float(v)
        if isinstance(v,str):
            try: return float(v.strip())
            except Exception: raise NovaError(f"cannot convert '{v}' to float")
        raise NovaError(f"cannot convert {display(v)} to float")

    def _unqualified_member(self,name,env):
        """Find a field/static/method of 'this' when a name is used without 'this.'."""
        tc=env.lookup_cell("this")
        if tc is None or not isinstance(tc.value,Instance): return None
        v=tc.value
        if name in v.fields: return ("field",v,v.fields[name])
        k=v.klass
        while k is not None:
            if name in k.statics: return ("static",k,k.statics[name])
            k=k.parent
        m,dc=v.klass.find_method(name)
        if m is not None:
            return ("method",v,BoundMethod(m[0],None,dc) if m[2] else BoundMethod(m[0],v,dc))
        return None

    def format_value(self,v):
        """Render a value for print/str/+ : nested objects use their toString()."""
        if isinstance(v,list):
            return "["+", ".join(self.format_value(x) for x in v)+"]"
        if isinstance(v,dict):
            return "{"+", ".join(f"{self.format_value(k)}: {self.format_value(x)}" for k,x in v.items())+"}"
        if isinstance(v,Instance):
            return self.obj_to_string(v)
        return display(v)

    def obj_to_string(self,v):
        if isinstance(v,Instance):
            m,dc=v.klass.find_method("toString")
            if m is not None:
                r=self.call_value(BoundMethod(m[0],v,dc),[],None)
                return display(r)
            return display(v)
        return display(v)

    # ---------- program / statements ----------
    def exec_program(self,stmts,env,filename):
        for s in stmts: self.exec_stmt(s,env,filename)

# ------ debugVM hooks (IntelliJ-style VM) ------
    def _dbg_should_pause(self,filename,line,env):
        cfg=getattr(self,'debug_config',None)
        if not cfg: return False
        if cfg.get('suspend_on_start') and not getattr(self,'_dbg_started',False):
            self._dbg_started=True; return True
        bps=cfg.get('breakpoints',{})
        hit=line in bps.get(filename,[]) or line in bps.get('*',[])
        mode=cfg.get('_mode')
        if mode=='pause': return True
        return bool(hit)
    def _dbg_hit(self,filename,line,env,depth):
        cfg=getattr(self,'debug_config',None)
        print(f'[NovaVM] pause {filename}:{line} depth={depth}')
        self._dbg_snapshot=[(filename,line,dict((k,self._dbg_safe(v.value)) for k,v in env.vars.items()))]
        cfg['_mode']='pause'
        import time as _t
        while cfg.get('_mode')=='pause':
            _t.sleep(0.02)
            if cfg.get('_stop'): raise SystemExit('debug stop')
        del cfg['_mode']
    def _dbg_safe(self,v):
        if v is None or isinstance(v,(int,float,str,bool)): return v
        if isinstance(v,list): return [self._dbg_safe(x) for x in v[:20]]
        if isinstance(v,dict): return {str(k):self._dbg_safe(x) for k,x in list(v.items())[:20]}
        return '<'+type(v).__name__+'>'
    def exec_stmt(self,s,env,filename=None):
        kind=s[0]
        _cfg=getattr(self,'debug_config',None)
        if _cfg is not None:
            self._dbg_line_count=getattr(self,'_dbg_line_count',0)+1
            if _cfg.get('trace'): print(f'[NovaVM] exec {kind} in {filename} (stmts={self._dbg_line_count})')
            _step=_cfg.get('_step')
            if _step=='over' and self._dbg_depth==_cfg.get('_depth_at_pause',0):
                self._dbg_hit(filename,self._dbg_line_count,env,self._dbg_depth); del _cfg['_step']
            elif _step=='into':
                self._dbg_hit(filename,self._dbg_line_count,env,self._dbg_depth); del _cfg['_step']
            elif _step=='out' and self._dbg_depth<_cfg.get('_depth_at_pause',0):
                self._dbg_hit(filename,self._dbg_line_count,env,self._dbg_depth); del _cfg['_step']
        if kind=="block":
            benv=Env(env)
            for st in s[1]: self.exec_stmt(st,benv,filename)
            return None
        if kind=="decl":
            kw=s[1]
            for (vname,dtype,init) in s[2]:
                val=self.eval(init,env,filename) if init is not None else None
                # typed array: int[] xs = [1,2] -> enforce element type
                if dtype and dtype.endswith("[]") and isinstance(val,list):
                    et=dtype[:-2]
                    tl=TypedList(et)
                    for item in val: tl.append(item)
                    val=tl
                # scalar type check (light, like Java/C++ spirit)
                if dtype in ("int","float","double","string","bool") and val is not None and not isinstance(val,(NovaFunction,NovaClass,Instance)):
                    if dtype=="int" and not (isinstance(val,int) and not isinstance(val,bool)):
                        raise NovaError(f"type error: '{vname}' declared int but got {display(val)}")
                    if dtype in ("float","double") and not is_num(val):
                        raise NovaError(f"type error: '{vname}' declared {dtype} but got {display(val)}")
                    if dtype=="string" and not isinstance(val,str):
                        raise NovaError(f"type error: '{vname}' declared string but got {display(val)}")
                    if dtype=="bool" and not isinstance(val,bool):
                        raise NovaError(f"type error: '{vname}' declared bool but got {display(val)}")
                cell=env.vars.get(vname)
                if cell is not None:
                    if cell.const: raise NovaError(f"cannot redeclare constant '{vname}'")
                    cell.value=val
                else:
                    cell=env.define(vname,val)
                if kw=="const": cell.const=True
            return None
        if kind=="exprstmt":
            # constructor super(...) handled in eval call
            return self.eval(s[1],env,filename)
        if kind=="asyncfn":
            inner=s[1]
            name,params,ret,body = inner[1],inner[2],inner[3],inner[4]
            tps = inner[5] if len(inner)>5 else []
            mods = inner[6] if len(inner)>6 else set()
            fn=NovaFunction(name,params,body,env,ret,True,tparams=tps,mods=mods)
            fn.is_async=True
            env.define(name,fn); return fn
        if kind=="fn":
            name,params,ret,body = s[1],s[2],s[3],s[4]
            tps = s[5] if len(s)>5 else []
            mods = s[6] if len(s)>6 else set()
            fn=NovaFunction(name,params,body,env,ret,True,tparams=tps,mods=mods)
            # static main() is still callable as plain main()
            env.define(name,fn); return fn
        if kind=="nativefn":
            # native void ExitProcess(int code); -> resolved via builtins at call time; store as native marker fn
            name,params,ret = s[1],s[2],s[3]
            tps = s[4] if len(s)>4 else []
            mods = s[5] if len(s)>5 else set()
            fn=NovaFunction(name,params,None,env,ret,True,tparams=tps,mods=mods|{"native"})
            env.define(name,fn); return fn
        if kind=="kernel":
            _,kname,kparams,kbody=s
            kern=NovaKernel(kname,kparams,kbody,env)
            env.define(kname,kern); return kern
        if kind=="unsafe_block":
            self.unsafe_depth+=1
            try: return self.exec_stmt(s[1],env,filename)
            finally: self.unsafe_depth-=1
        if kind=="class":
            return self.exec_class(s,env,filename)
        if kind=="interface":
            _,name,methods=s
            ic=NovaClass(name); ic.is_interface=True
            for m in methods: ic.methods[m[1]]=((NovaFunction(m[1],m[2],None,env,m[3],True)),"public",False)
            env.define(name,ic); return ic
        if kind=="import":
            _,path,alias=s
            mod=self.load_module(path,env,filename)
            env.define(alias,mod); return mod
        if kind=="if":
            if truthy(self.eval(s[1],env,filename)): self.exec_stmt(s[2],env,filename)
            elif s[3] is not None: self.exec_stmt(s[3],env,filename)
            return None
        if kind=="while":
            while truthy(self.eval(s[1],env,filename)):
                try: self.exec_stmt(s[2],env,filename)
                except BreakEx: break
                except ContinueEx: continue
            return None
        if kind=="for":
            _,init,cond,step,body=s
            lenv=Env(env)
            if init is not None: self.exec_stmt(init,lenv,filename)
            while cond is None or truthy(self.eval(cond,lenv,filename)):
                try: self.exec_stmt(body,lenv,filename)
                except BreakEx: break
                except ContinueEx: pass
                if step is not None: self.eval(step,lenv,filename)
            return None
        if kind=="foreach":
            _,varname,iter_e,body=s
            coll=self.eval(iter_e,env,filename)
            items=self.iter_items(coll)
            for it in items:
                lenv=Env(env); lenv.define(varname,it)
                try: self.exec_stmt(body,lenv,filename)
                except BreakEx: break
                except ContinueEx: continue
            return None
        if kind=="return":
            raise ReturnEx(self.eval(s[1],env,filename) if s[1] is not None else None)
        if kind=="break": raise BreakEx()
        if kind=="continue": raise ContinueEx()
        if kind=="switch":
            _,expr,cases,default=s
            v=self.eval(expr,env,filename); done=False
            for (cv,body) in cases:
                if nova_equal(v,self.eval(cv,env,filename)):
                    try:
                        for st in body: self.exec_stmt(st,env,filename)
                    except BreakEx: pass
                    done=True; break
            if not done and default is not None:
                try:
                    for st in default: self.exec_stmt(st,env,filename)
                except BreakEx: pass
            return None
        if kind=="try":
            _,trybody,catches,fin=s
            try:
                self.exec_stmt(trybody,env,filename)
            except ReturnEx: raise
            except (BreakEx,ContinueEx): raise
            except ThrowEx as te:
                handled=False
                for (var,cbody) in catches:
                    cenv=Env(env); cenv.define(var,te.value)
                    self.exec_stmt(cbody,cenv,filename); handled=True; break
                if not handled: raise
            except NovaError as ne:
                handled=False
                for (var,cbody) in catches:
                    cenv=Env(env); cenv.define(var,str(ne))
                    self.exec_stmt(cbody,cenv,filename); handled=True; break
                if not handled: raise
            finally:
                if fin is not None:
                    # if returning/breaking, finally still runs (python finally-like via manual is complex; run it)
                    self.exec_stmt(fin,env,filename)
            return None
        if kind=="throwstmt":
            raise ThrowEx(self.eval(s[1],env,filename))
        # fallback: expression node as statement
        return self.eval(s,env,filename)

    def mem_read_typed(self,addr,elem):
        if elem=="int": return self.memory.read_int(addr)
        if elem=="float": return self.memory.read_float(addr)
        if elem=="double": return self.memory.read_double(addr)
        if elem in ("char","byte"): return self.memory.read_byte(addr)
        if elem=="string": return self.memory.read_int(addr)
        return self.memory.read_int(addr)
    def mem_write_typed(self,addr,elem,v):
        if elem in ("int","long"): self.memory.write_int(addr,int(v))
        elif elem=="float": self.memory.write_float(addr,float(v))
        elif elem=="double": self.memory.write_double(addr,float(v))
        elif elem in ("char","byte"): self.memory.write_byte(addr,int(v))
        elif elem=="string": self.memory.write_int(addr,int(v) if isinstance(v,int) else 0)
        else: self.memory.write_int(addr,int(v))

    def memory_member(self,name):
        m=self.memory; interp=self
        def B(n,f): return NovaBuiltin(n, lambda i,a,k,_f=f: _f(a))
        table={
          "alloc": lambda a: RawPointer(m.alloc(int(a[0]) if a else 4), "int", self),
          "allocFloat": lambda a: RawPointer(m.alloc(4*int(a[0]) if a and isinstance(a[0],(int,float)) else 4), "float", self),
          "allocDouble": lambda a: RawPointer(m.alloc(8*int(a[0]) if a else 8), "double", self),
          "allocBytes": lambda a: RawPointer(m.alloc(int(a[0])), "byte", self),
          "free": lambda a: (m.free(a[0].addr if isinstance(a[0],RawPointer) else int(a[0])), None)[1],
          "readInt": lambda a: m.read_int(a[0].addr if isinstance(a[0],RawPointer) else int(a[0])),
          "writeInt": lambda a: (m.write_int(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), int(a[1])), None)[1],
          "readFloat": lambda a: m.read_float(a[0].addr if isinstance(a[0],RawPointer) else int(a[0])),
          "writeFloat": lambda a: (m.write_float(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), float(a[1])), None)[1],
          "readDouble": lambda a: m.read_double(a[0].addr if isinstance(a[0],RawPointer) else int(a[0])),
          "writeDouble": lambda a: (m.write_double(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), float(a[1])), None)[1],
          "readByte": lambda a: m.read_byte(a[0].addr if isinstance(a[0],RawPointer) else int(a[0])),
          "writeByte": lambda a: (m.write_byte(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), int(a[1])), None)[1],
          "readBytes": lambda a: list(m.read(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), int(a[1]))),
          "writeBytes": lambda a: (m.write(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), bytes(int(x)&0xFF for x in a[1])), None)[1],
          "memset": lambda a: (m.write(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), bytes([int(a[1])&0xFF])*int(a[2])), a[0])[1],
          "memcpy": lambda a: (m.write(a[0].addr if isinstance(a[0],RawPointer) else int(a[0]), m.read(a[1].addr if isinstance(a[1],RawPointer) else int(a[1]), int(a[2]))), a[0])[1],
          "addressOf": lambda a: a[0],
          "sizeof": lambda a: {"int":4,"float":4,"double":8,"byte":1,"char":1,"long":8}.get(str(a[0]),4),
        }
        if name not in table: raise NovaError(f"Memory has no member '{name}'")
        return B(name,table[name])
    # ================= GLFW / OpenGL / GLSL =================
    def _gl_state(self):
        if not hasattr(self,"_gl"):
            self._gl={
              "glfw":None, "window":None, "current_program":None,
              "clear":(0.0,0.0,0.0,1.0), "viewport":(0,0,800,600),
              "buffers":{}, "vaos":{}, "next_id":1,
              "attrib_data":{}, "enabled_attribs":{},
              "bound_buffer":0, "bound_vao":0, "array_buffer_data":{},
              "draw_mode":None, "last_draw":None,
            }
        return self._gl
    def _glfw_try_load(self):
        import ctypes
        st=self._gl_state()
        if st["glfw"] is not None: return st["glfw"]
        cands=[]
        envp=os.environ.get("NOVA_GLFW_PATH")
        if envp: cands.append(envp)
        for d in [os.getcwd(), os.path.join(os.getcwd(),"lib")]:
            for n in ["glfw3.dll","glfw.dll","libglfw3.so","libglfw.so","libglfw.3.dylib"]:
                cands.append(os.path.join(d,n))
        if os.name=="nt":
            for d in [os.environ.get("SystemRoot","C:\\Windows")+"\\System32"]:
                cands.append(os.path.join(d,"glfw3.dll"))
        for c in cands:
            if c and os.path.isfile(c):
                try:
                    st["glfw"]=ctypes.CDLL(c); return st["glfw"]
                except Exception:
                    continue
        st["glfw"]=False
        return False
    def _glfw_register_callbacks(self,win):
        lib=self._gl_state().get("glfw")
        if not lib or win.backend!="glfw": return
        import ctypes
        try:
            KEYCB=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int)
            CHARCB=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_uint)
            BTNCB=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int)
            POSCB=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_double,ctypes.c_double)
            ENTERCB=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_int)
            SCROLLCB=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_double,ctypes.c_double)
            CLOSECB=ctypes.CFUNCTYPE(None,ctypes.c_void_p)
            FOCUSCB=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_int)
            def keycb(w,k,sc,act,mods):
                names={256:"ESCAPE",32:"SPACE",257:"ENTER",258:"TAB",259:"BACKSPACE",340:"SHIFT",341:"CONTROL",342:"ALT",344:"SHIFT",345:"CONTROL",346:"ALT",335:"CAPS_LOCK",263:"LEFT",265:"UP",262:"RIGHT",264:"DOWN",268:"INSERT",269:"DELETE",268:"HOME"}
                kn=names.get(k, chr(k).upper() if 32<=k<=126 else "KEY"+str(k))
                self._simulate_key(win,kn,{0:"release",1:"press",2:"repeat"}.get(act,"press"))
            def charcb(w,cp):
                if cp>=32: self._simulate_char(win,chr(cp))
            def btncb(w,btn,act,mods):
                bn={0:"LEFT",1:"RIGHT",2:"MIDDLE"}.get(btn,str(btn))
                self._simulate_mouse_button(win,bn,{0:"release",1:"press"}.get(act,"press"))
            def poscb(w,x,y): self._simulate_mouse_move(win,x,y)
            def entercb(w,entered):
                win.mouse_inside=bool(entered); self._enqueue(win,"mouse_enter",bool(entered))
            def scrollcb(w,dx,dy): self._simulate_scroll(win,dx,dy)
            def closecb(w):
                win.should_close=True; self._enqueue(win,"close")
            def focuscb(w,focused): win.focused=bool(focused); self._enqueue(win,"focus",bool(focused))
            refs={}
            def reg(fname,cbtype,fn):
                f=getattr(lib,fname,None)
                if f is None: return
                c=cbtype(fn); refs[fname]=c
                f.argtypes=[ctypes.c_void_p,cbtype]; f(ctypes.c_void_p(win.hwnd),c)
            reg("glfwSetKeyCallback",KEYCB,keycb)
            reg("glfwSetCharCallback",CHARCB,charcb)
            reg("glfwSetMouseButtonCallback",BTNCB,btncb)
            reg("glfwSetCursorPosCallback",POSCB,poscb)
            reg("glfwSetCursorEnterCallback",ENTERCB,entercb)
            reg("glfwSetScrollCallback",SCROLLCB,scrollcb)
            reg("glfwSetWindowCloseCallback",CLOSECB,closecb)
            reg("glfwSetWindowFocusCallback",FOCUSCB,focuscb)
            win._glfw_cb_refs=refs
        except Exception:
            pass
    def _opengl32(self):
        import ctypes
        if not hasattr(self,"_gl32"):
            try: self._gl32=ctypes.WinDLL("opengl32.dll")
            except Exception: self._gl32=None
        return self._gl32
    def glfw_member(self,name,env=None):
        # Shader.load route (same handle object as Glfw)
        if name=="load":
            return NovaBuiltin("Shader.load", lambda i,a,k: i.shader_load(a))
        B=lambda n,f: NovaBuiltin(n, lambda i,a,k,_f=f: _f(a))
        table={
          "init": lambda a: self.glfw_init(),
          "terminate": lambda a: self.glfw_terminate(),
          "createWindow": lambda a: self.glfw_create_window(a),
          "destroyWindow": lambda a: self.glfw_destroy_window(a),
          "windowShouldClose": lambda a: self.glfw_window_should_close(a),
          "setWindowShouldClose": lambda a: self.glfw_set_should_close(a),
          "pollEvents": lambda a: self.glfw_poll_events(),
          "waitEvents": lambda a: self.glfw_poll_events(),
          "swapBuffers": lambda a: self.glfw_swap_buffers(a),
          "makeContextCurrent": lambda a: self.glfw_make_current(a),
          "getTime": lambda a: (lambda: (_time.time()-self.start))(),
          "setTime": lambda a: setattr(self,"start",_time.time()-float(a[0])) if a else None,
          "getKey": lambda a: self.glfw_get_key(a),
          "getMousePos": lambda a: self.glfw_get_mouse(a),
          "getFramebufferSize": lambda a: self.glfw_fb_size(a),
          "setWindowTitle": lambda a: self.glfw_set_title(a),
          "defaultCursorPosCallback": lambda a: None,
          "setKeyCallback": lambda a: self.glfw_set_callback(a, "key"),
          "setCharCallback": lambda a: self.glfw_set_callback(a, "char"),
          "setMouseButtonCallback": lambda a: self.glfw_set_callback(a, "mouse_button"),
          "setCursorPosCallback": lambda a: self.glfw_set_callback(a, "mouse_move"),
          "setCursorEnterCallback": lambda a: self.glfw_set_callback(a, "mouse_enter"),
          "setScrollCallback": lambda a: self.glfw_set_callback(a, "scroll"),
          "setWindowCloseCallback": lambda a: self.glfw_set_callback(a, "close"),
          "setWindowFocusCallback": lambda a: self.glfw_set_callback(a, "focus"),
          "pollEventsWithCallbacks": lambda a: self.glfw_poll_events(),
          "injectKey": lambda a: self.glfw_inject_key(a),
          "injectMouseMove": lambda a: self.glfw_inject_mouse_move(a),
          "injectMouseButton": lambda a: self.glfw_inject_mouse_button(a),
          "injectScroll": lambda a: self.glfw_inject_scroll(a),
          "injectChar": lambda a: self.glfw_inject_char(a),
          "getMouseButton": lambda a: self.glfw_get_mouse_button(a),
          "key": lambda a: self.glfw_get_key(a),
          "mouseButton": lambda a: self.glfw_get_mouse_button(a),
        }
        if name not in table: raise NovaError(f"Glfw has no member '{name}'. Available: init, createWindow, windowShouldClose, setWindowShouldClose, pollEvents, swapBuffers, makeContextCurrent, getTime, getKey, getMouseButton, getMousePos, getFramebufferSize, setWindowTitle, setKeyCallback, setCharCallback, setMouseButtonCallback, setCursorPosCallback, setCursorEnterCallback, setScrollCallback, setWindowCloseCallback, setWindowFocusCallback, terminate")
        return B("Glfw."+name, table[name])
    def glfw_init(self):
        st=self._gl_state()
        lib=self._glfw_try_load()
        if lib:
            import ctypes
            try:
                lib.glfwInit.restype=ctypes.c_int
                ok=lib.glfwInit()
                st["backend"]="glfw"
                return bool(ok)
            except Exception:
                pass
        st["backend"]="win32-offscreen"
        return True
    def glfw_terminate(self):
        st=self._gl_state()
        if st.get("window") is not None:
            self.glfw_destroy_window([st["window"]])
        lib=st.get("glfw")
        if lib:
            try: lib.glfwTerminate()
            except Exception: pass
        return None
    def glfw_create_window(self,args):
        # GLFW-style: createWindow(width, height, title)
        w=int(args[0]) if len(args)>0 else 800
        h=int(args[1]) if len(args)>1 else 600
        title=str(args[2]) if len(args)>2 else "Nova Window"
        win=NovaWindow(title,w,h)
        st=self._gl_state(); st["window"]=win; st["viewport"]=(0,0,w,h)
        win.clear_r,win.clear_g,win.clear_b,win.clear_a=st["clear"]
        lib=self._glfw_try_load()
        if os.environ.get("NOVA_HEADLESS"):
            win.backend="offscreen"; win.ensure_fb(); st["backend"]="offscreen"; st["window"]=win; return win
        if lib:
            import ctypes
            try:
                lib.glfwInit.restype=ctypes.c_int; lib.glfwInit()
                lib.glfwCreateWindow.restype=ctypes.c_void_p
                lib.glfwCreateWindow.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_void_p]
                handle=lib.glfwCreateWindow(w,h,title.encode(),None,None)
                if handle:
                    win.hwnd=int(handle); win.backend="glfw"
                    lib.glfwMakeContextCurrent.argtypes=[ctypes.c_void_p]
                    lib.glfwMakeContextCurrent(ctypes.c_void_p(handle))
                    return win
            except Exception:
                pass
        # Win32 real window + GL context, if possible
        if os.name=="nt":
            try:
                if self._win32_make_window(win):
                    win.backend="win32-gl"; st["window"]=win; return win
            except Exception:
                pass
        win.backend="offscreen"; win.ensure_fb()
        st["backend"]="offscreen"; st["window"]=win
        return win
    def glfw_destroy_window(self,args):
        win=args[0] if args else self._gl_state().get("window")
        if win is None: return None
        if win.backend=="glfw":
            lib=self._glfw_try_load()
            if lib:
                try: lib.glfwDestroyWindow(ctypes.c_void_p(win.hwnd))
                except Exception: pass
        elif win.backend=="win32-gl":
            self._win32_destroy(win)
        if self._gl_state().get("window") is win: self._gl_state()["window"]=None
        return None
    def glfw_window_should_close(self,args):
        win=args[0] if args else self._gl_state().get("window")
        if win is None: return True
        if win.backend=="glfw":
            lib=self._glfw_try_load()
            if lib:
                try:
                    import ctypes
                    lib.glfwWindowShouldClose.argtypes=[ctypes.c_void_p]; lib.glfwWindowShouldClose.restype=ctypes.c_int
                    return bool(lib.glfwWindowShouldClose(ctypes.c_void_p(win.hwnd)))
                except Exception: pass
        return win.should_close
    def glfw_set_should_close(self,args):
        win=args[0] if args else self._gl_state().get("window")
        if win is not None and len(args)>1: win.should_close=truthy(args[1])
        return None
    def _call_callback(self,fn,args):
        if fn is None: return None
        try:
            if isinstance(fn,NovaFunction) and not getattr(fn,
                "is_block",False):
                # tolerate 0-arg callbacks for any event type
                pass
            return self.call_value(fn,list(args))
        except Exception as ex:
            # let user callback errors surface, but never break the event loop silently
            raise NovaError(f"window callback failed: {ex}")
    def _dispatch_queued(self,win):
        if win is None: return
        while win.event_queue:
            ev=win.event_queue.pop(0)
            kind=ev[0]; fn=win.callbacks.get(kind)
            if fn is None: continue
            args=ev[1:]
            params=getattr(fn,"params",None) or getattr(getattr(fn,"func",None),"params",None)
            if params is not None: args=args[:len(params)]
            try:
                self._call_callback(fn, args)
            except NovaError as ex:
                if 'missing argument' in str(ex):
                    self._call_callback(fn, [])
                else: raise
    def glfw_set_callback(self,args,kind,env=None):
        win=None; fn=None
        if len(args)==1:
            win=self._gl_state().get("window"); fn=args[0]
        elif len(args)>=2:
            if isinstance(args[0],NovaWindow): win=args[0]; fn=args[1]
            else: win=args[0]; fn=args[1] if len(args)>1 else None
        if win is None: raise NovaError("set*Callback needs a window")
        if fn is None or (isinstance(fn,bool) and not fn):
            win.callbacks.pop(kind,None)
        else:
            win.callbacks[kind]=fn
        if win.backend=="glfw":
            self._glfw_register_callbacks(win)
        return fn
    def glfw_get_mouse_button(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        if win is None: return False
        btn=args[1] if len(args)>1 else "LEFT"
        if win.backend=="glfw":
            lib=self._glfw_try_load()
            if lib:
                try:
                    import ctypes
                    code=self._glfw_button_code(btn)
                    lib.glfwGetMouseButton.argtypes=[ctypes.c_void_p,ctypes.c_int]; lib.glfwGetMouseButton.restype=ctypes.c_int
                    return lib.glfwGetMouseButton(ctypes.c_void_p(win.hwnd),code)==1
                except Exception: pass
        return bool(win.buttons.get(str(btn).upper(),False))
    def _glfw_button_code(self,btn):
        if isinstance(btn,int): return btn
        s=str(btn).upper().replace("MOUSE_BUTTON_","").replace("BUTTON_","")
        return {"LEFT":0,"RIGHT":1,"MIDDLE":2}.get(s, int(s) if s.isdigit() else 0)
    def _enqueue(self,win,kind,*evargs):
        if win is None: return
        win.event_queue.append((kind,)+evargs)
    def glfw_inject_key(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        key=args[1] if len(args)>1 else "A"; action=args[2] if len(args)>2 else "press"
        self._simulate_key(win,key,action); return None
    def glfw_inject_mouse_move(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        x=args[1] if len(args)>1 else 0; y=args[2] if len(args)>2 else 0
        self._simulate_mouse_move(win,x,y); return None
    def glfw_inject_mouse_button(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        btn=args[1] if len(args)>1 else "LEFT"; action=args[2] if len(args)>2 else "press"
        self._simulate_mouse_button(win,btn,action); return None
    def glfw_inject_scroll(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        dx=args[1] if len(args)>1 else 0; dy=args[2] if len(args)>2 else 0
        self._simulate_scroll(win,dx,dy); return None
    def glfw_inject_char(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        ch=args[1] if len(args)>1 else "a"
        self._simulate_char(win,ch); return None
    def _simulate_key(self,win,key,action="press"):
        if win is None: return
        act=str(action).lower()
        if isinstance(action,bool): act="press" if action else "release"
        if isinstance(action,int): act={1:"press",0:"release",2:"repeat"}.get(action,"press")
        name=str(key).upper()
        win.keys[name]=act!="release"
        self._enqueue(win,"key",name,act)
    def _simulate_mouse_move(self,win,x,y):
        if win is None: return
        win.mouse_x=x; win.mouse_y=y
        if not win.mouse_inside:
            win.mouse_inside=True; self._enqueue(win,"mouse_enter",True)
        self._enqueue(win,"mouse_move",x,y)
    def _simulate_mouse_button(self,win,btn,action="press"):
        if win is None: return
        act=str(action).lower()
        if isinstance(action,bool): act="press" if action else "release"
        if isinstance(action,int): act={1:"press",0:"release",2:"press"}.get(action,"press")
        name=str(btn).upper().replace("MOUSE_BUTTON_","").replace("BUTTON_","")
        win.buttons[name]=act!="release"
        self._enqueue(win,"mouse_button",name,act,win.mouse_x,win.mouse_y)
    def _simulate_scroll(self,win,dx,dy):
        if win is None: return
        self._enqueue(win,"scroll",dx,dy)
    def _simulate_char(self,win,ch):
        if win is None: return
        s=str(ch)[:1] if str(ch) else ""
        if s: self._enqueue(win,"char",s,ord(s))
    def glfw_poll_events(self):
        st=self._gl_state(); win=st.get("window")
        lib=st.get("glfw")
        if lib:
            try: lib.glfwPollEvents()
            except Exception: pass
        elif win is not None and win.backend=="win32-gl":
            self._win32_poll(win)
        # dispatch queued Nova callbacks (also drains synthetic/injected events)
        self._dispatch_queued(win)
        return None
    def glfw_swap_buffers(self,args):
        win=args[0] if args else self._gl_state().get("window")
        if win is None: return None
        if win.backend=="glfw":
            lib=self._glfw_try_load()
            if lib:
                try:
                    import ctypes
                    lib.glfwSwapBuffers.argtypes=[ctypes.c_void_p]
                    lib.glfwSwapBuffers(ctypes.c_void_p(win.hwnd)); return None
                except Exception: pass
        if win.backend=="win32-gl" and win.hdc:
            self._win32_swap(win); return None
        # offscreen: rasterize pending draw into fb (CPU GLSL)
        self.gl_cpu_present(win)
        return None
    def glfw_make_current(self,args):
        win=args[0] if args else self._gl_state().get("window")
        if win is not None: self._gl_state()["window"]=win
        return None
    def glfw_get_key(self,args):
        # getKey(window, key) where key is string name ("W","ESCAPE","SPACE") or int GLFW code
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        key=args[1] if len(args)>1 else ""
        if win is None: return False
        if win.backend=="glfw":
            lib=self._glfw_try_load()
            if lib:
                try:
                    import ctypes
                    code=self._glfw_key_code(key)
                    lib.glfwGetKey.argtypes=[ctypes.c_void_p,ctypes.c_int]; lib.glfwGetKey.restype=ctypes.c_int
                    return lib.glfwGetKey(ctypes.c_void_p(win.hwnd),code)==1
                except Exception: pass
        return bool(win.keys.get(str(key).upper(),False))
    def _glfw_key_code(self,key):
        m={"ESCAPE":256,"ESC":256,"SPACE":32,"ENTER":257,"TAB":258,"BACKSPACE":259}
        if isinstance(key,int): return key
        s=str(key).upper()
        if s in m: return m[s]
        if len(s)==1: return ord(s)
        return 0
    def glfw_get_mouse(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        if win is None: return [0,0]
        return [win.mouse_x,win.mouse_y]
    def glfw_fb_size(self,args):
        win=args[0] if args and isinstance(args[0],NovaWindow) else self._gl_state().get("window")
        if win is None: return [0,0]
        return [win.w,win.h]
    def glfw_set_title(self,args):
        win=args[0] if args else self._gl_state().get("window")
        if win is not None and len(args)>1: win.title=str(args[1])
        return None
    def window_pixels(self,win):
        fb=win.ensure_fb()
        return [[list(px) for px in row] for row in fb]
    # ----- Win32 real-window backend -----
    def _win32_make_window(self,win):
        import ctypes
        user32=ctypes.windll.user32; kernel32=ctypes.windll.kernel32
        hinst=kernel32.GetModuleHandleW(None)
        class WNDCLASS(ctypes.Structure):
            _fields_=[("style",ctypes.c_uint),("lpfnWndProc",ctypes.c_void_p),("cbClsExtra",ctypes.c_int),
                      ("cbWndExtra",ctypes.c_int),("hInstance",ctypes.c_void_p),("hIcon",ctypes.c_void_p),
                      ("hCursor",ctypes.c_void_p),("hbrBackground",ctypes.c_void_p),("lpszMenuName",ctypes.c_char_p),
                      ("lpszClassName",ctypes.c_wchar_p)]
        WNDPROC=ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p)
        user32.DefWindowProcW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p]
        user32.DefWindowProcW.restype=ctypes.c_long
        interp=self
        def wndproc(hwnd,msg,wparam,lparam):
            WM_DESTROY=0x0002; WM_CLOSE=0x0010; WM_SETFOCUS=0x0007; WM_KILLFOCUS=0x0008
            WM_KEYDOWN=0x0100; WM_KEYUP=0x0101; WM_CHAR=0x0102; WM_SYSKEYDOWN=0x0104; WM_SYSKEYUP=0x0105
            WM_MOUSEMOVE=0x0200; WM_LBUTTONDOWN=0x0201; WM_LBUTTONUP=0x0202; WM_RBUTTONDOWN=0x0204; WM_RBUTTONUP=0x0205
            WM_MBUTTONDOWN=0x0207; WM_MBUTTONUP=0x0208; WM_MOUSEWHEEL=0x020A; WM_MOUSELEAVE=0x02A3
            try:
                st=interp._gl_state(); w=st.get("window")
                if w is not None:
                    if msg==WM_CLOSE:
                        w.should_close=True; interp._enqueue(w,"close")
                    elif msg==WM_DESTROY: w.should_close=True
                    elif msg==WM_SETFOCUS: interp._enqueue(w,"focus",True)
                    elif msg==WM_KILLFOCUS: interp._enqueue(w,"focus",False)
                    elif msg==WM_MOUSEMOVE:
                        x=ctypes.c_short(lparam & 0xFFFF).value; y=ctypes.c_short((lparam>>16) & 0xFFFF).value
                        interp._simulate_mouse_move(w,x,y)
                    elif msg in (WM_KEYDOWN,WM_SYSKEYDOWN,WM_KEYUP,WM_SYSKEYUP):
                        vk=int(wparam) if wparam else 0
                        names={27:"ESCAPE",32:"SPACE",13:"ENTER",9:"TAB",8:"BACKSPACE",16:"SHIFT",17:"CONTROL",18:"ALT",20:"CAPS_LOCK",37:"LEFT",38:"UP",39:"RIGHT",40:"DOWN",45:"INSERT",46:"DELETE",36:"HOME",35:"END",33:"PAGE_UP",34:"PAGE_DOWN"}
                        ch=chr(vk) if (65<=vk<=90 or 48<=vk<=57) else names.get(vk,"KEY"+str(vk))
                        repeat=bool(lparam & (1<<30)) if (msg==WM_KEYDOWN and lparam) else False
                        act="release" if msg in (WM_KEYUP,WM_SYSKEYUP) else ("repeat" if repeat else "press")
                        interp._simulate_key(w,ch,act)
                    elif msg==WM_CHAR:
                        code=int(wparam) if wparam else 0
                        if code>=32: interp._simulate_char(w,chr(code))
                    elif msg in (WM_LBUTTONDOWN,WM_LBUTTONUP,WM_RBUTTONDOWN,WM_RBUTTONUP,WM_MBUTTONDOWN,WM_MBUTTONUP):
                        btn={WM_LBUTTONDOWN:"LEFT",WM_LBUTTONUP:"LEFT",WM_RBUTTONDOWN:"RIGHT",WM_RBUTTONUP:"RIGHT",WM_MBUTTONDOWN:"MIDDLE",WM_MBUTTONUP:"MIDDLE"}[msg]
                        act="release" if msg in (WM_LBUTTONUP,WM_RBUTTONUP,WM_MBUTTONUP) else "press"
                        x=ctypes.c_short(lparam & 0xFFFF).value; y=ctypes.c_short((lparam>>16) & 0xFFFF).value
                        w.mouse_x=x; w.mouse_y=y
                        interp._simulate_mouse_button(w,btn,act)
                    elif msg==WM_MOUSEWHEEL:
                        delta=ctypes.c_short((int(wparam)>>16) & 0xFFFF).value if wparam else 0
                        interp._simulate_scroll(w,0,delta/120.0)
                    elif msg==WM_MOUSELEAVE:
                        if w.mouse_inside:
                            w.mouse_inside=False; interp._enqueue(w,"mouse_enter",False)
            except Exception:
                pass
            try:
                return user32.DefWindowProcW(hwnd,msg,wparam,lparam)
            except Exception:
                return 0
        proc_ref=WNDPROC(wndproc)
        wc=WNDCLASS(0,ctypes.cast(proc_ref,ctypes.c_void_p),0,0,hinst,None,None,None,None,"NovaGLWindow")
        user32.RegisterClassW(ctypes.byref(wc))
        hwnd=user32.CreateWindowExW(0,"NovaGLWindow",win.title,0x00CF0000,100,100,win.w,win.h,None,None,hinst,None)
        if not hwnd: return False
        win.hwnd=int(hwnd)
        user32.ShowWindow(hwnd,5); user32.UpdateWindow(hwnd)
        hdc=user32.GetDC(hwnd); win.hdc=int(hdc)
        class PFD(ctypes.Structure):
            _fields_=[("nSize",ctypes.c_ushort),("nVersion",ctypes.c_ushort),("dwFlags",ctypes.c_uint32),
                      ("iPixelType",ctypes.c_byte),("cColorBits",ctypes.c_byte),("cRedBits",ctypes.c_byte),
                      ("cGreenBits",ctypes.c_byte),("cBlueBits",ctypes.c_byte),("cAlphaBits",ctypes.c_byte),
                      ("cAccumBits",ctypes.c_byte),("cAccumRedBits",ctypes.c_byte),("cAccumGreenBits",ctypes.c_byte),
                      ("cAccumBlueBits",ctypes.c_byte),("cAlphaBits2",ctypes.c_byte),("cDepthBits",ctypes.c_byte),
                      ("cStencilBits",ctypes.c_byte),("cAuxBuffers",ctypes.c_byte),("iLayerType",ctypes.c_byte),
                      ("bReserved",ctypes.c_byte),("dwLayerMask",ctypes.c_uint32),("dwVisibleMask",ctypes.c_uint32),
                      ("dwDamageMask",ctypes.c_uint32)]
        pfd=PFD(); pfd.nSize=ctypes.sizeof(PFD); pfd.nVersion=1; pfd.dwFlags=0x04|0x20; pfd.iPixelType=0
        pfd.cColorBits=32; pfd.cDepthBits=24
        gdi32=ctypes.windll.gdi32
        fmt=gdi32.ChoosePixelFormat(hdc,ctypes.byref(pfd))
        if not fmt: return False
        gdi32.SetPixelFormat(hdc,fmt,ctypes.byref(pfd))
        gl32=self._opengl32()
        if gl32 is None: return False
        gl32.wglCreateContext.argtypes=[ctypes.c_void_p]; gl32.wglCreateContext.restype=ctypes.c_void_p
        hglrc=gl32.wglCreateContext(ctypes.c_void_p(hdc))
        if not hglrc: return False
        win.hglrc=int(hglrc)
        gl32.wglMakeCurrent.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
        gl32.wglMakeCurrent(ctypes.c_void_p(hdc),ctypes.c_void_p(hglrc))
        self._stashed_wndproc=proc_ref
        return True
    def _win32_poll(self,win):
        import ctypes
        user32=ctypes.windll.user32
        class MSG(ctypes.Structure):
            _fields_=[("hwnd",ctypes.c_void_p),("message",ctypes.c_uint),("wParam",ctypes.c_void_p),
                      ("lParam",ctypes.c_void_p),("time",ctypes.c_uint),("ptx",ctypes.c_long),("pty",ctypes.c_long),("lPrivate",ctypes.c_uint32)]
        msg=MSG()
        while user32.PeekMessageW(ctypes.byref(msg),None,0,0,1):
            user32.TranslateMessage(ctypes.byref(msg)); user32.DispatchMessageW(ctypes.byref(msg))
            if msg.message==0x0012: win.should_close=True; break
    def _win32_swap(self,win):
        import ctypes
        gdi32=ctypes.windll.gdi32
        gdi32.SwapBuffers(ctypes.c_void_p(win.hdc))
    def _win32_destroy(self,win):
        import ctypes
        try:
            gl32=self._opengl32()
            if gl32 and win.hglrc:
                gl32.wglMakeCurrent(ctypes.c_void_p(win.hdc),None)
                gl32.wglDeleteContext(ctypes.c_void_p(win.hglrc))
            user32=ctypes.windll.user32
            if win.hdc: user32.ReleaseDC(ctypes.c_void_p(win.hwnd),ctypes.c_void_p(win.hdc))
            if win.hwnd: user32.DestroyWindow(ctypes.c_void_p(win.hwnd))
        except Exception: pass
        win.hwnd=None; win.hglrc=None; win.hdc=None
    def window_read_pixel(self,win,args):
        fb=win.ensure_fb()
        x=int(args[0]) if len(args)>0 else 0; y=int(args[1]) if len(args)>1 else 0
        if 0<=x<win.w and 0<=y<win.h: return list(fb[y][x])
        return [0,0,0,0]
    GL_CONSTANTS={
      "COLOR_BUFFER_BIT":0x00004000,"DEPTH_BUFFER_BIT":0x00000100,"STENCIL_BUFFER_BIT":0x00000400,
      "TRIANGLES":4,"POINTS":0,"LINES":1,"LINE_STRIP":3,"TRIANGLE_STRIP":5,"TRIANGLE_FAN":6,"QUADS":7,
      "ARRAY_BUFFER":0x8892,"ELEMENT_ARRAY_BUFFER":0x8893,"STATIC_DRAW":0x88E4,"DYNAMIC_DRAW":0x88E8,"STREAM_DRAW":0x88E0,
      "VERTEX_SHADER":0x8B31,"FRAGMENT_SHADER":0x8B30,"COMPILE_STATUS":0x8B81,"LINK_STATUS":0x8B82,
      "FLOAT":0x1406,"UNSIGNED_INT":0x1405,"UNSIGNED_BYTE":0x1401,"INT":0x1404,
      "FALSE":0,"TRUE":1,"NO_ERROR":0,
    }
    def gl_member(self,name,env=None):
        if name in self.GL_CONSTANTS: return self.GL_CONSTANTS[name]
        # Array-style calls: Gl.glClear(Gl.COLOR_BUFFER_BIT), Gl.glViewport(0,0,w,h), Gl.glBufferData(Gl.ARRAY_BUFFER, dataList, Gl.STATIC_DRAW)
        impl={
          "glClearColor": lambda a: self.gl_clear_color(a),
          "glClear": lambda a: self.gl_clear(a),
          "glViewport": lambda a: self.gl_viewport(a),
          "glGenBuffers": lambda a: self.gl_gen_buffers(a),
          "glBindBuffer": lambda a: self.gl_bind_buffer(a),
          "glBufferData": lambda a: self.gl_buffer_data(a),
          "glGenVertexArrays": lambda a: self.gl_gen_vaos(a),
          "glBindVertexArray": lambda a: self.gl_bind_vao(a),
          "glEnableVertexAttribArray": lambda a: self.gl_enable_attrib(a),
          "glVertexAttribPointer": lambda a: self.gl_vertex_attrib_pointer(a),
          "glCreateShader": lambda a: self.gl_create_shader(a),
          "glShaderSource": lambda a: self.gl_shader_source(a),
          "glCompileShader": lambda a: self.gl_compile_shader(a),
          "glGetShaderiv": lambda a: self.gl_get_shaderiv(a),
          "glGetShaderInfoLog": lambda a: self.gl_get_shader_log(a),
          "glCreateProgram": lambda a: self.gl_create_program(a),
          "glAttachShader": lambda a: self.gl_attach_shader(a),
          "glLinkProgram": lambda a: self.gl_link_program(a),
          "glGetProgramiv": lambda a: self.gl_get_programiv(a),
          "glUseProgram": lambda a: self.gl_use_program(a),
          "glGetUniformLocation": lambda a: self.gl_get_uniform_location(a),
          "glUniform1f": lambda a: self.gl_uniform(a,1), "glUniform2f": lambda a: self.gl_uniform(a,2),
          "glUniform3f": lambda a: self.gl_uniform(a,3), "glUniform4f": lambda a: self.gl_uniform(a,4),
          "glUniform1i": lambda a: self.gl_uniform(a,1), "glUniformMatrix4fv": lambda a: self.gl_uniform_mat4(a),
          "glDrawArrays": lambda a: self.gl_draw_arrays(a),
          "glDrawElements": lambda a: self.gl_draw_elements(a),
          "glDeleteBuffers": lambda a: None, "glDeleteVertexArrays": lambda a: None,
          "glDeleteShader": lambda a: None, "glDeleteProgram": lambda a: None,
          "glGetError": lambda a: 0,
          "glEnable": lambda a: None, "glDisable": lambda a: None,
        }
        if name not in impl:
            raise NovaError(f"Gl has no member '{name}'. Constants: COLOR_BUFFER_BIT, TRIANGLES, ARRAY_BUFFER, STATIC_DRAW, VERTEX_SHADER... Functions: glClear, glViewport, glGenBuffers, glBufferData, glDrawArrays...")
        fn=impl[name]
        return NovaBuiltin("Gl."+name, lambda i,a,k,_f=fn: _f(a))
    def _gl_live(self):
        st=self._gl_state(); win=st.get("window")
        return bool(win and win.backend in ("glfw","win32-gl"))
    def _gl_call(self,export,*args):
        # Call a real GL entry point if a live context exists; returns (ok, result)
        st=self._gl_state(); win=st.get("window")
        if win is None or win.backend not in ("glfw","win32-gl"): return (False,None)
        import ctypes
        gl=None
        if win.backend=="win32-gl":
            gl=self._opengl32()
            if gl is None: return (False,None)
            # wglGetProcAddress for modern functions
            fn=None
                # try wglGetProcAddress first (modern GL), fall back to direct export
            try:
                gl.wglGetProcAddress.argtypes=[ctypes.c_char_p]; gl.wglGetProcAddress.restype=ctypes.c_void_p
                proc=gl.wglGetProcAddress(export.encode())
                if proc:
                    fn=ctypes.WINFUNCTYPE(ctypes.c_int)(proc)
            except Exception:
                pass
            if fn is None:
                fn=getattr(gl,export,None)
                if fn is None: return (False,None)
            try:
                r=fn(*args); return (True,r)
            except Exception: return (False,None)
        return (False,None)
    def gl_clear_color(self,args):
        st=self._gl_state(); r,g,b,a=[float(x) for x in (list(args)+[0,0,0,1])[:4]]
        st["clear"]=(r,g,b,a)
        win=st.get("window")
        if win is not None: win.clear_r,win.clear_g,win.clear_b,win.clear_a=r,g,b,a
        if self._gl_live():
            import ctypes
            self._gl_call("glClearColor",ctypes.c_float(r),ctypes.c_float(g),ctypes.c_float(b),ctypes.c_float(a))
        return None
    def gl_clear(self,args):
        st=self._gl_state(); win=st.get("window")
        if self._gl_live():
            import ctypes
            mask=args[0] if args else self.GL_CONSTANTS["COLOR_BUFFER_BIT"]
            self._gl_call("glClear",ctypes.c_uint(int(mask)))
            return None
        # offscreen: fill framebuffer with clear color
        if win is not None:
            fb=win.ensure_fb(); cr,cg,cb,ca=st["clear"]
            for y in range(win.h):
                for x in range(win.w): fb[y][x]=[cr,cg,cb,ca]
        return None
    def gl_viewport(self,args):
        st=self._gl_state()
        if len(args)>=4:
            st["viewport"]=(int(args[0]),int(args[1]),int(args[2]),int(args[3]))
            if st.get("window") is not None:
                st["window"].viewport=st["viewport"]
        if self._gl_live():
            import ctypes
            self._gl_call("glViewport",ctypes.c_int(int(args[0])),ctypes.c_int(int(args[1])),ctypes.c_int(int(args[2])),ctypes.c_int(int(args[3])))
        return None
    def gl_gen_buffers(self,args):
        st=self._gl_state(); n=int(args[0]) if args else 1
        ids=[]
        for _ in range(n):
            i=st["next_id"]; st["next_id"]+=1; st["buffers"][i]=None; ids.append(i)
        return ids[0] if len(ids)==1 else ids
    def gl_bind_buffer(self,args):
        st=self._gl_state()
        if len(args)>=2: st["bound_buffer"]=int(args[1])
        return None
    def gl_buffer_data(self,args):
        st=self._gl_state()
        # glBufferData(target, dataList, usage)  -- Nova-friendly list form
        if len(args)>=2 and isinstance(args[1],list):
            data=[float(x) if isinstance(x,float) else x for x in args[1]]
            st["array_buffer_data"][st["bound_buffer"]]=data
            if self._gl_live():
                import ctypes
                buf=(ctypes.c_float*len(data))(*[float(x) for x in data])
                sz=ctypes.sizeof(buf)
                usage=int(args[2]) if len(args)>2 else self.GL_CONSTANTS["STATIC_DRAW"]
                # need created GL buffer first (best effort)
                if not st["buffers"].get(st["bound_buffer"]):
                    ok,r=self._gl_call("glGenBuffers",ctypes.byref(ctypes.c_uint(0)))
                self._gl_call("glBufferData",ctypes.c_uint(int(args[0])),ctypes.c_size_t(sz),buf,ctypes.c_uint(usage))
            return None
        return None
    def gl_gen_vaos(self,args):
        st=self._gl_state(); n=int(args[0]) if args else 1
        ids=[]
        for _ in range(n):
            i=st["next_id"]; st["next_id"]+=1; st["vaos"][i]=True; ids.append(i)
        return ids[0] if len(ids)==1 else ids
    def gl_bind_vao(self,args):
        st=self._gl_state()
        if args: st["bound_vao"]=int(args[0])
        return None
    def gl_enable_attrib(self,args):
        st=self._gl_state()
        if args: st["enabled_attribs"][int(args[0])]=True
        return None
    def gl_vertex_attrib_pointer(self,args):
        # glVertexAttribPointer(index, size, type, normalized, stride, offset)
        st=self._gl_state()
        if len(args)>=2:
            st["attrib_data"].setdefault(st["bound_vao"],{})[int(args[0])]={"size":int(args[1]),"bound_buffer":st["bound_buffer"]}
        return None
    def gl_create_shader(self,args):
        st=self._gl_state(); kind=int(args[0]) if args else self.GL_CONSTANTS["VERTEX_SHADER"]
        sh=GlShader(kind,""); sh.handle=st["next_id"]; st["next_id"]+=1
        st.setdefault("shaders",{})[sh.handle]=sh
        return sh.handle
    def gl_shader_source(self,args):
        # glShaderSource(id, source)
        st=self._gl_state()
        if len(args)>=2:
            sh=st.get("shaders",{}).get(int(args[0]))
            if sh is not None: sh.source=str(args[1])
        return None
    def gl_compile_shader(self,args):
        st=self._gl_state()
        if args:
            sh=st.get("shaders",{}).get(int(args[0]))
            if sh is not None:
                ok,log=self.glsl_validate(sh.source)
                sh.compiled=ok; sh.log=log
        return None
    def gl_get_shaderiv(self,args):
        # glGetShaderiv(id, pname, outList) or glGetShaderiv(id, pname)
        st=self._gl_state()
        if len(args)>=2:
            sh=st.get("shaders",{}).get(int(args[0]))
            val=1 if (sh is not None and sh.compiled) else 0
            if len(args)>=3 and isinstance(args[2],list):
                if args[2]: args[2][0]=val
                else: args[2].append(val)
                return None
            return val
        return 0
    def gl_get_shader_log(self,args):
        st=self._gl_state()
        if args:
            sh=st.get("shaders",{}).get(int(args[0]))
            return sh.log if sh is not None else ""
        return ""
    def gl_create_program(self,args):
        st=self._gl_state(); prog=GlProgram(); prog.handle=st["next_id"]; st["next_id"]+=1
        st.setdefault("programs",{})[prog.handle]=prog
        return prog.handle
    def gl_attach_shader(self,args):
        st=self._gl_state()
        if len(args)>=2:
            prog=st.get("programs",{}).get(int(args[0])); sh=st.get("shaders",{}).get(int(args[1]))
            if prog is not None and sh is not None:
                prog.attached.append(sh)
                if sh.kind==self.GL_CONSTANTS["VERTEX_SHADER"]: prog.vs=sh
                else: prog.fs=sh
        return None
    def gl_link_program(self,args):
        st=self._gl_state()
        if args:
            prog=st.get("programs",{}).get(int(args[0]))
            if prog is not None:
                ok=all(s.compiled for s in prog.attached) and len(prog.attached)>=1
                prog.linked=ok
                prog.log="" if ok else "link failed: shaders not compiled"
                prog.uniforms={}
                for s in prog.attached:
                    for u in self.glsl_uniforms(s.source): prog.uniforms[u]=None
        return None
    def gl_get_programiv(self,args):
        st=self._gl_state()
        if len(args)>=2:
            prog=st.get("programs",{}).get(int(args[0]))
            val=1 if (prog is not None and prog.linked) else 0
            if len(args)>=3 and isinstance(args[2],list):
                if args[2]: args[2][0]=val
                else: args[2].append(val)
                return None
            return val
        return 0
    def gl_use_program(self,args):
        st=self._gl_state()
        if args:
            pid=int(args[0])
            st["current_program"]=st.get("programs",{}).get(pid)
        return None
    def gl_get_uniform_location(self,args):
        # glGetUniformLocation(program, name)
        st=self._gl_state()
        if len(args)>=2:
            prog=st.get("programs",{}).get(int(args[0]))
            name=str(args[1])
            if prog is not None and name in prog.uniforms:
                return hash(name) % 100000
            return -1
        return -1
    def gl_uniform(self,args,n):
        st=self._gl_state(); prog=st.get("current_program")
        if prog is not None and len(args)>=1:
            # args: (location, v0..) in raw GL style; Nova Shader.set* uses named path instead
            prog.uniforms[str(args[0])]=list(args[1:1+n])
        return None
    def gl_uniform_mat4(self,args):
        return None
    def gl_draw_arrays(self,args):
        # glDrawArrays(mode, first, count)
        st=self._gl_state()
        mode=int(args[0]) if len(args)>0 else self.GL_CONSTANTS["TRIANGLES"]
        first=int(args[1]) if len(args)>1 else 0
        count=int(args[2]) if len(args)>2 else 0
        st["last_draw"]={"mode":mode,"first":first,"count":count}
        win=st.get("window")
        if self._gl_live():
            import ctypes
            self._gl_call("glDrawArrays",ctypes.c_uint(mode),ctypes.c_int(first),ctypes.c_int(count))
            # mirror into the software framebuffer so readPixel() works on any backend
            if win is not None: self.gl_cpu_rasterize(win,mode,first,count)
            return None
        if win is not None: self.gl_cpu_rasterize(win,mode,first,count)
        return None
    def gl_draw_elements(self,args):
        return self.gl_draw_arrays(args[:3] if len(args)>=3 else args)
    # ================= GLSL subset =================
    def glsl_validate(self,src):
        if not src or not str(src).strip(): return (False,"empty shader source")
        s=str(src)
        if "void main" not in s: return (False,"missing 'void main()'")
        if "{" not in s or "}" not in s: return (False,"missing braces around main body")
        # crude brace balance
        d=0
        for ch in s:
            if ch=="{": d+=1
            elif ch=="}": d-=1
            if d<0: return (False,"unbalanced braces")
        if d!=0: return (False,"unbalanced braces")
        return (True,"")
    def glsl_uniforms(self,src):
        import re
        if not src: return []
        return re.findall(r"uniform\s+(?:float|int|vec2|vec3|vec4|mat4|bool)\s+(\w+)\s*;", str(src))
    def glsl_parse(self,src):
        if src is None: return None
        ok,log=self.glsl_validate(src)
        if not ok: raise NovaError(f"GLSL compile error: {log}")
        body=self._glsl_main_body(str(src))
        uniforms={}
        import re
        for m in re.finditer(r"uniform\s+(float|int|vec2|vec3|vec4|mat4|bool)\s+(\w+)\s*;", str(src)):
            uniforms[m.group(2)]=(m.group(1),None)
        ins={}
        for m in re.finditer(r"(?:^|\n)\s*(?:in|out)\s+(vec2|vec3|vec4|float|int)\s+(\w+)\s*;", str(src)):
            ins[m.group(2)]=m.group(1)
        return {"body":body,"uniforms":uniforms,"ins_outs":ins,"src":str(src)}
    def _glsl_main_body(self,src):
        i=src.find("void main")
        if i<0: return ""
        j=src.find("{",i)
        if j<0: return ""
        d=0; k=j
        while k<len(src):
            if src[k]=="{": d+=1
            elif src[k]=="}":
                d-=1
                if d==0: break
            k+=1
        return src[j+1:k]
    def _glsl_eval_body(self,body,vars_):
        return self._glsl_exec_stmts(self._glsl_compile_body(body),vars_)
    def _glsl_compile_body(self,body):
        prog=self._glsl_body_cache.get(body)
        if prog is None:
            prog=self._glsl_compile_stmts(self._glsl_split(body))
            self._glsl_body_cache[body]=prog
        return prog
    def _glsl_split(self,body):
        stmts=[]; cur=""; d=0
        for ch in body:
            cur+=ch
            if ch=="{": d+=1
            elif ch=="}":
                d-=1
                if d==0 and cur.strip().endswith("}"):
                    stmts.append(cur.strip()); cur=""; continue
            elif ch==";" and d==0:
                stmts.append(cur.strip()); cur=""; continue
        if cur.strip(): stmts.append(cur.strip())
        return [s for s in stmts if s]
    def _glsl_compile_stmts(self,stmts):
        """Compile a GLSL statement list once into a small AST cache."""
        out=[]
        for st in stmts:
            s=st.strip()
            if s.startswith("if"):
                cond_end=s.find(")")
                cond=s[s.find("(")+1:cond_end] if cond_end>0 else "true"
                rest=s[cond_end+1:].strip() if cond_end>0 else ""
                then_part,else_part=rest,""
                if "else" in rest:
                    idx=rest.find("else")
                    then_part=rest[:idx].strip(); else_part=rest[idx+4:].strip()
                def block_text(p):
                    p=p.strip()
                    if p.startswith("{") and p.endswith("}"): return p[1:-1]
                    return p
                then_stmts=self._glsl_compile_stmts(self._glsl_split(block_text(then_part)))
                else_stmts=self._glsl_compile_stmts(self._glsl_split(block_text(else_part))) if else_part else []
                out.append(("if",self._glsl_compile_expr(cond),then_stmts,else_stmts))
                continue
            if s=="return;" or s=="return": continue
            if "=" in s and not s.startswith("//"):
                lhs,rhs=s.split("=",1)
                lhs=lhs.strip().split()[-1] if lhs.strip() else ""
                rhs=rhs.strip().rstrip(";").strip()
                if rhs.endswith("}"): rhs=rhs[:-1].strip()
                out.append(("set",lhs,self._glsl_compile_expr(rhs)))
                continue
            # declaration without initializer: vec4 color; / float x;
            parts=s.rstrip(";").strip().split(None,1)
            if len(parts)==2 and parts[0] in ("float","int","vec2","vec3","vec4","mat4","bool"):
                default=0.0 if parts[0] in ("float","int") else [0.0,0.0,0.0,0.0]
                out.append(("decl",parts[1].strip(),default))
        return out
    def _glsl_exec_stmts(self,stmts,vars_):
        for st in stmts:
            k=st[0]
            if k=="set": vars_[st[1]]=self._glsl_eval_ast(st[2],vars_)
            elif k=="if":
                branch=st[2] if self._glsl_truthy(self._glsl_eval_ast(st[1],vars_)) else st[3]
                if branch: self._glsl_exec_stmts(branch,vars_)
            else:
                d=st[2]
                vars_[st[1]]=list(d) if isinstance(d,list) else d
        return vars_
    def _glsl_run_stmts(self,stmts,vars_):
        return self._glsl_exec_stmts(self._glsl_compile_stmts(stmts),vars_)
    def _glsl_truthy(self,v):
        if isinstance(v,list): return any(bool(x) for x in v)
        return bool(v)
    def _glsl_eval(self,expr,vars_):
        key=str(expr)
        node=self._glsl_expr_cache.get(key)
        if node is None:
            node=self._glsl_compile_expr(key)
            self._glsl_expr_cache[key]=node
        return self._glsl_eval_ast(node,vars_)
    def _glsl_compile_expr(self,expr):
        """Parse a GLSL expression into an AST once (precedence matches the old string evaluator)."""
        expr=str(expr).strip().rstrip(";").strip()
        if not expr: return ("num",0.0)
        if expr=="true": return ("num",1.0)
        if expr=="false": return ("num",0.0)
        # ternary
        if "?" in expr and ":" in expr:
            qi=expr.find("?"); ci=expr.find(":",qi)
            if qi>0 and ci>qi:
                return ("tern",self._glsl_compile_expr(expr[:qi]),self._glsl_compile_expr(expr[qi+1:ci]),self._glsl_compile_expr(expr[ci+1:]))
        # comparison (return bool as float 1/0 for GLSL-ish use in conditions)
        for op in ("&&","||","==","!=",">=","<=",">","<"):
            idx=self._glsl_find_op(expr,op)
            if idx>0:
                return ("bin",op,self._glsl_compile_expr(expr[:idx]),self._glsl_compile_expr(expr[idx+len(op):]))
        # binary + - * / (left-to-right, * / bind first via recursion)
        for op in ("+","-","*","/"):
            idx=self._glsl_find_op(expr,op,for_arith=True)
            if idx>0:
                return ("bin",op,self._glsl_compile_expr(expr[:idx]),self._glsl_compile_expr(expr[idx+1:]))
        return self._glsl_compile_atom(expr)
    def _glsl_compile_atom(self,expr):
        expr=expr.strip()
        if not expr: return ("num",0.0)
        # swizzle: vec.xy / .x etc
        if "." in expr and "(" not in expr.split(".",1)[0]:
            base,sw=expr.split(".",1)
            base=base.strip()
            if base.replace("_","").isalnum() and sw.replace(".","").strip().isalpha():
                return ("swizzle",base,sw)
        # constructors vec2/vec3/vec4(..)
        for fn,dim in (("vec4",4),("vec3",3),("vec2",2)):
            if expr.startswith(fn+"(") and expr.endswith(")"):
                inner=expr[len(fn)+1:-1]
                parts=[self._glsl_compile_expr(p) for p in self._glsl_args(inner) if p.strip()!=""]
                return ("vec",dim,parts)
        if expr.startswith("float(") and expr.endswith(")"):
            return ("float",self._glsl_compile_expr(expr[6:-1]))
        if expr.startswith("int(") and expr.endswith(")"):
            return ("int",self._glsl_compile_expr(expr[4:-1]))
        if expr.startswith("(") and expr.endswith(")"):
            return self._glsl_compile_expr(expr[1:-1])
        # function calls: sin/cos/min/max/clamp/mix/length/normalize/dot
        if "(" in expr and expr.endswith(")"):
            fname=expr[:expr.find("(")].strip()
            inner=expr[expr.find("(")+1:-1]
            return ("call",fname,[self._glsl_compile_expr(p) for p in self._glsl_args(inner)])
        try: return ("num",float(expr))
        except Exception: pass
        return ("var",expr)
    def _glsl_eval_ast(self,node,vars_):
        k=node[0]
        if k=="num": return node[1]
        if k=="var": return vars_.get(node[1],0.0)
        if k=="bin":
            op=node[1]
            a=self._glsl_eval_ast(node[2],vars_); b=self._glsl_eval_ast(node[3],vars_)
            if op=="&&": return 1.0 if (self._glsl_truthy(a) and self._glsl_truthy(b)) else 0.0
            if op=="||": return 1.0 if (self._glsl_truthy(a) or self._glsl_truthy(b)) else 0.0
            if op in ("==","!=",">=","<=",">","<"): return 1.0 if self._glsl_cmp(op,a,b) else 0.0
            return self._glsl_arith(op,a,b)
        if k=="tern":
            return self._glsl_eval_ast(node[2],vars_) if self._glsl_truthy(self._glsl_eval_ast(node[1],vars_)) else self._glsl_eval_ast(node[3],vars_)
        if k=="swizzle":
            v=vars_.get(node[1],0.0); sw=node[2]
            if isinstance(v,list):
                idxmap={"x":0,"y":1,"z":2,"w":3,"r":0,"g":1,"b":2,"a":3}
                if len(sw)==1:
                    i=idxmap.get(sw,0); return v[i] if i<len(v) else 0.0
                return [v[idxmap.get(c,0)] if idxmap.get(c,0)<len(v) else 0.0 for c in sw]
            return v
        if k=="vec":
            dim=node[1]; vals=[self._glsl_eval_ast(p,vars_) for p in node[2]]
            flat=[]
            for v in vals:
                if isinstance(v,list): flat.extend(v)
                else: flat.append(float(v))
            if len(flat)==1: flat=flat*dim
            while len(flat)<dim: flat.append(flat[-1] if flat else 0.0)
            return flat[:dim]
        if k=="float": return float(self._glsl_eval_ast(node[1],vars_) or 0)
        if k=="int": return float(int(self._glsl_eval_ast(node[1],vars_) or 0))
        if k=="call":
            fname=node[1]; args=[self._glsl_eval_ast(p,vars_) for p in node[2]]
            if fname=="sin" and args: return math.sin(float(args[0][0] if isinstance(args[0],list) else args[0]))
            if fname=="cos" and args: return math.cos(float(args[0][0] if isinstance(args[0],list) else args[0]))
            if fname=="min" and len(args)>=2: return min(float(args[0]),float(args[1]))
            if fname=="max" and len(args)>=2: return max(float(args[0]),float(args[1]))
            if fname=="clamp" and len(args)>=3: return max(float(args[1]),min(float(args[2]),float(args[0][0] if isinstance(args[0],list) else args[0])))
            if fname=="mix" and len(args)>=3:
                a,b,t=args[0],args[1],float(args[2][0] if isinstance(args[2],list) else args[2])
                if isinstance(a,list) and isinstance(b,list): return [x+(y-x)*t for x,y in zip(a,b)]
                return float(a)+(float(b)-float(a))*t
            if fname=="length" and args:
                v=args[0]
                return math.sqrt(sum(float(x)*float(x) for x in v)) if isinstance(v,list) else abs(float(v))
            if fname=="dot" and len(args)>=2 and isinstance(args[0],list) and isinstance(args[1],list):
                return sum(float(x)*float(y) for x,y in zip(args[0],args[1]))
            if fname=="normalize" and args and isinstance(args[0],list):
                L=math.sqrt(sum(float(x)*float(x) for x in args[0])) or 1.0
                return [float(x)/L for x in args[0]]
            return 0.0
        return 0.0
    def _glsl_find_op(self,expr,op,for_arith=False):
        # find last occurrence at paren depth 0 outside strings (simple)
        depth=0; found=-1; i=0
        while i<len(expr):
            ch=expr[i]
            if ch=="(": depth+=1
            elif ch==")": depth-=1
            elif depth==0:
                if expr.startswith(op,i):
                    if for_arith and op in ("+","-") and i>0 and expr[i-1] in "eE":
                        pass
                    else:
                        found=i
                    i+=len(op); continue
            i+=1
        return found
    def _glsl_cmp(self,op,a,b):
        if isinstance(a,list) and isinstance(b,list):
            a=a[0] if a else 0; b=b[0] if b else 0
        if op=="==": return a==b
        if op=="!=": return a!=b
        if op==">": return a>b
        if op=="<": return a<b
        if op==">=": return a>=b
        return a<=b
    def _glsl_arith(self,op,a,b):
        if isinstance(a,list) and isinstance(b,(int,float)):
            return [self._glsl_arith(op,x,b) for x in a]
        if isinstance(b,list) and isinstance(a,(int,float)):
            return [self._glsl_arith(op,a,x) for x in b]
        if isinstance(a,list) and isinstance(b,list):
            n=min(len(a),len(b)); a=a[:n]; b=b[:n] if len(b)>=n else b+[0]*(n-len(b))
            return [self._glsl_arith(op,x,y) for x,y in zip(a,b)]
        if op=="+": return a+b
        if op=="-": return a-b
        if op=="*": return a*b
        if op=="/": return a/b if b!=0 else 0.0
        return a
    def _glsl_args(self,inner):
        parts=[]; cur=""; d=0
        for ch in inner:
            if ch=="(": d+=1
            elif ch==")": d-=1
            if ch=="," and d==0:
                parts.append(cur); cur=""; continue
            cur+=ch
        if cur.strip()!="" or parts: parts.append(cur)
        return parts
    def gl_cpu_present(self,win):
        st=self._gl_state()
        last=st.get("last_draw")
        if last and st.get("current_program") is not None:
            self.gl_cpu_rasterize(win,last["mode"],last["first"],last["count"])
    def _gl_cpu_rasterize_fast(self,win,mode,first,count):
        st=self._gl_state(); prog=st.get("current_program")
        if prog is None: return
        data=st.get("array_buffer_data",{}).get(st.get("bound_buffer",0),[])
        if not data: return
        uniforms={k:(v if v is not None else 0.0) for k,v in prog.uniforms.items()}
        fb=win.ensure_fb(); W,H=win.w,win.h
        def to_px(q):
            x=float(q[0]); y=float(q[1]); w=float(q[3]) if len(q)>3 and float(q[3])!=0 else 1.0
            nx,ny=x/w,y/w
            return ((nx+1)*0.5*(W-1), (1-(ny+1)*0.5)*(H-1))
        n=int(count) if count else (len(data)//3-int(first))
        verts=[]
        for k in range(n):
            idx=(int(first)+k)*3
            if idx+2 < len(data): verts.append([float(data[idx]),float(data[idx+1]),float(data[idx+2]),1.0])
        if len(verts)<3: return
        clip=[]
        _vsrc=(prog.vs.source if prog.vs is not None else "") or ""
        _identity_vs = ("gl_Position" in _vsrc and ("vec4(aPos" in _vsrc or "vec4(position" in _vsrc or "vec4(inPos" in _vsrc)) and "*" not in _vsrc.split("gl_Position",1)[-1][:80]
        if _identity_vs:
            clip=[list(v) for v in verts]
        else:
            for v in verts:
                vars_={}; vars_.update(uniforms); vars_["position"]=list(v[:3]); vars_["aPos"]=list(v[:3]); vars_["inPos"]=list(v[:3]); vars_["gl_Position"]=[0.0,0.0,0.0,1.0]
                if prog.vs is not None:
                    try: self._glsl_eval_body(prog.vs.source and self._glsl_main_body(prog.vs.source) or "", vars_)
                    except Exception: pass
                pos=vars_.get("gl_Position", v); clip.append(list(pos) if isinstance(pos,list) else [float(pos),0,0,1])
        tris=[]
        if mode==self.GL_CONSTANTS["TRIANGLE_STRIP"] and len(clip)>=3:
            for t in range(len(clip)-2): tris.append((clip[t],clip[t+1],clip[t+2]))
        else:
            for t in range(0,len(clip)-2,3): tris.append((clip[t],clip[t+1],clip[t+2]))
        for (p0,p1,p2) in tris:
            if any(abs(float(q[0]))>5.0 or abs(float(q[1]))>5.0 or float(q[2])>1.5 for q in (p0,p1,p2)): continue
            a2,b2,c2=to_px(p0),to_px(p1),to_px(p2)
            miny=max(0,int(min(a2[1],b2[1],c2[1]))); maxy=min(H-1,int(max(a2[1],b2[1],c2[1]))+1)
            if miny>maxy: continue
            _fsrc=(prog.fs.source if prog.fs is not None else "") or ""
            if "tint" in uniforms and "vec4(tint" in _fsrc:
                _t=uniforms["tint"]; col=[float(_t[0]),float(_t[1]),float(_t[2]),1.0] if isinstance(_t,list) else [float(_t),float(_t),float(_t),1.0]
            else:
                fvars={}; fvars.update(uniforms); fvars["gl_FragCoord"]=[float((a2[0]+b2[0]+c2[0])/3),float((a2[1]+b2[1]+c2[1])/3),0.0,1.0]; fvars["gl_FragColor"]=[0.0,0.0,0.0,1.0]
                if prog.fs is not None:
                    try: self._glsl_eval_body(self._glsl_main_body(prog.fs.source), fvars)
                    except Exception: pass
                col=fvars.get("gl_FragColor",[0,0,0,1])
                if "fragColor" in fvars: col=fvars["fragColor"]
            if not isinstance(col,list): continue
            cc=[float(col[0]) if len(col)>0 else 0, float(col[1]) if len(col)>1 else 0, float(col[2]) if len(col)>2 else 0, float(col[3]) if len(col)>3 else 1]
            edges=[(a2,b2),(b2,c2),(c2,a2)]
            for py in range(miny,maxy+1):
                yc=py+0.5; xs=[]
                for (e0,e1) in edges:
                    y0,y1=e0[1],e1[1]
                    if (yc>=y0 and yc<y1) or (yc>=y1 and yc<y0):
                        if y1==y0: continue
                        xs.append(e0[0]+(yc-y0)*(e1[0]-e0[0])/(y1-y0))
                if len(xs)<2: continue
                xs.sort()
                x0=max(0,int(xs[0])); x1=min(W-1,int(xs[1]))
                if x1<x0: continue
                row=fb[py]
                for px in range(x0,x1+1): row[px]=list(cc)
    def gl_cpu_rasterize(self,win,mode,first,count):
        _st=self._gl_state(); _prog=_st.get("current_program")
        if _prog is not None and getattr(_prog,"vs",None) is not None and getattr(_prog,"fs",None) is not None:
            _vsrc=getattr(_prog.vs,"source","") or ""; _fsrc=getattr(_prog.fs,"source","") or ""
            import re as _re
            _vary=_re.findall(r"\b(?:out|varying)\s+(?:vec[234]|float|int)\s+(\w+)\s*;", _vsrc)
            _vary=[v for v in _vary if v not in ("gl_Position","fragColor","gl_FragColor")]
            if not _vary:
                return self._gl_cpu_rasterize_fast(win,mode,first,count)
    def gl_cpu_rasterize(self,win,mode,first,count):
        st=self._gl_state(); prog=st.get("current_program")
        if prog is None: return
        # gather vertex positions from bound array buffer (vec3 per attrib 0)
        data=st.get("array_buffer_data",{}).get(st.get("bound_buffer",0),[])
        if not data: return
        verts=[]
        i=int(first)*3
        n=int(count) if count else (len(data)//3 - int(first))
        for k in range(n):
            idx=(int(first)+k)*3
            if idx+2 < len(data): verts.append([float(data[idx]),float(data[idx+1]),float(data[idx+2]),1.0])
        if len(verts)<3: return
        # vertex shader (CPU): produce clip positions + varyings
        clip=[]
        varyings_list=[]
        uniforms={k:(v if v is not None else 0.0) for k,v in prog.uniforms.items()}
        vs_body=self._glsl_main_body(prog.vs.source) if prog.vs is not None and prog.vs.source else ""
        fs_body=self._glsl_main_body(prog.fs.source) if prog.fs is not None and prog.fs.source else ""
        vs_prog=self._glsl_compile_body(vs_body) if vs_body else None
        fs_prog=self._glsl_compile_body(fs_body) if fs_body else None
        for v in verts:
            vars_=uniforms.copy()
            vars_["position"]=list(v[:3]); vars_["aPos"]=list(v[:3]); vars_["inPos"]=list(v[:3])
            vars_["gl_Position"]=[0.0,0.0,0.0,1.0]
            if vs_prog is not None:
                try: self._glsl_exec_stmts(vs_prog, vars_)
                except NovaError: pass
                except Exception: pass
            pos=vars_.get("gl_Position", v)
            # mat4 * vec4 handled if uniform mat4 present and shader just assigns gl_Position = mvp * vec4(...)
            clip.append(list(pos) if isinstance(pos,list) else [float(pos),0,0,1])
            varyings_list.append({k:(list(val) if isinstance(val,list) else val) for k,val in vars_.items() if k not in ("gl_Position",)})
        fb=win.ensure_fb()
        # triangles only (mode 4); strips/fans approximated as triangle soup first 3
        tris=[]
        if mode==self.GL_CONSTANTS["TRIANGLE_STRIP"] and len(clip)>=3:
            for t in range(len(clip)-2): tris.append((clip[t],clip[t+1],clip[t+2],varyings_list[t],varyings_list[t+1],varyings_list[t+2]))
        else:
            for t in range(0,len(clip)-2,3): tris.append((clip[t],clip[t+1],clip[t+2],varyings_list[t],varyings_list[t+1],varyings_list[t+2]))
        W,H=win.w,win.h
        def to_px(p):
            x=float(p[0]); y=float(p[1])
            w=float(p[3]) if len(p)>3 and float(p[3])!=0 else 1.0
            nx,ny=x/w,y/w
            return ((nx+1)*0.5*(W-1), (1-(ny+1)*0.5)*(H-1))
        for (p0,p1,p2,v0,v1,v2) in tris:
            a2,b2,c2=to_px(p0),to_px(p1),to_px(p2)
            minx=max(0,int(min(a2[0],b2[0],c2[0]))); maxx=min(W-1,int(max(a2[0],b2[0],c2[0]))+1)
            miny=max(0,int(min(a2[1],b2[1],c2[1]))); maxy=min(H-1,int(max(a2[1],b2[1],c2[1]))+1)
            denom=(b2[1]-c2[1])*(a2[0]-c2[0])+(c2[0]-b2[0])*(a2[1]-c2[1])
            if denom==0: continue
            # interpolate only the varyings shared by all 3 vertices; decide types once per triangle
            interp=[]
            for kk in set(v0)|set(v1)|set(v2):
                vals=(v0.get(kk,0.0),v1.get(kk,0.0),v2.get(kk,0.0))
                if all(isinstance(x,list) for x in vals): interp.append((kk,vals,True))
                elif all(isinstance(x,(int,float)) for x in vals): interp.append((kk,vals,False))
            for py in range(miny,maxy+1):
                for px in range(minx,maxx+1):
                    w0=((b2[1]-c2[1])*(px-c2[0])+(c2[0]-b2[0])*(py-c2[1]))/denom
                    w1=((c2[1]-a2[1])*(px-c2[0])+(a2[0]-c2[0])*(py-c2[1]))/denom
                    w2=1-w0-w1
                    if w0<0 or w1<0 or w2<0: continue
                    fvars=uniforms.copy()
                    for kk,vals,is_vec in interp:
                        a,b,c=vals
                        if is_vec:
                            m=len(a)
                            fvars[kk]=[a[j]*w0+b[j]*w1+c[j]*w2 if j<m else 0.0 for j in range(m)]
                        else:
                            fvars[kk]=a*w0+b*w1+c*w2
                    fvars["gl_FragCoord"]=[float(px),float(py),0.0,1.0]
                    fvars["gl_FragColor"]=[0.0,0.0,0.0,1.0]
                    if fs_prog is not None:
                        try: self._glsl_exec_stmts(fs_prog, fvars)
                        except Exception: pass
                    col=fvars.get("gl_FragColor",[0,0,0,1])
                    if "fragColor" in fvars: col=fvars["fragColor"]
                    if isinstance(col,list):
                        fb[py][px]=[float(col[0]) if len(col)>0 else 0, float(col[1]) if len(col)>1 else 0, float(col[2]) if len(col)>2 else 0, float(col[3]) if len(col)>3 else 1]
    # ----- Shader.* high level -----
    def shader_load(self,args):
        vs=str(args[0]) if len(args)>0 else ""
        fs=str(args[1]) if len(args)>1 else ""
        return NovaShader(self,vs,fs)
    def gl_compile_program(self,vs,fs):
        st=self._gl_state()
        prog=GlProgram(); prog.handle=st["next_id"]; st["next_id"]+=1
        st.setdefault("programs",{})[prog.handle]=prog
        shaders=[]
        if vs:
            sh=GlShader(self.GL_CONSTANTS["VERTEX_SHADER"],vs); sh.handle=st["next_id"]; st["next_id"]+=1
            ok,log=self.glsl_validate(vs); sh.compiled=ok; sh.log=log
            st.setdefault("shaders",{})[sh.handle]=sh; prog.vs=sh; shaders.append(sh)
        if fs:
            sh=GlShader(self.GL_CONSTANTS["FRAGMENT_SHADER"],fs); sh.handle=st["next_id"]; st["next_id"]+=1
            ok,log=self.glsl_validate(fs); sh.compiled=ok; sh.log=log
            st.setdefault("shaders",{})[sh.handle]=sh; prog.fs=sh; shaders.append(sh)
        prog.attached=shaders
        prog.linked=all(s.compiled for s in shaders) and len(shaders)>=1
        prog.uniforms={}
        for s in shaders:
            for u in self.glsl_uniforms(s.source): prog.uniforms[u]=None
        # real GL compile if live context
        if self._gl_live() and prog.linked:
            try:
                import ctypes
                gl=self._opengl32()
                if gl is not None:
                    for s in shaders:
                        kind=self.GL_CONSTANTS["VERTEX_SHADER"] if s.kind==self.GL_CONSTANTS["VERTEX_SHADER"] else self.GL_CONSTANTS["FRAGMENT_SHADER"]
                        h=gl.glCreateShader(ctypes.c_uint(kind))
                        src_c=ctypes.c_char_p(s.source.encode()); ln=ctypes.c_int(len(s.source))
                        gl.glShaderSource(ctypes.c_uint(h),ctypes.c_int(1),ctypes.byref(src_c),ctypes.byref(ln))
                        gl.glCompileShader(ctypes.c_uint(h))
                        gl.glAttachProgram(ctypes.c_uint(prog.handle),ctypes.c_uint(h)) if hasattr(gl,"glAttachProgram") else None
                        s.handle=int(h)
                    gl.glLinkProgram(ctypes.c_uint(prog.handle))
            except Exception:
                pass
        return prog
    def shader_use(self,shader):
        st=self._gl_state()
        if shader.program is not None:
            st["current_program"]=shader.program
            for k,v in shader.uniforms.items(): shader.program.uniforms[k]=v
        return None
    def shader_set(self,shader,name,val):
        shader.uniforms[str(name)]=val
        st=self._gl_state()
        if shader.program is not None: shader.program.uniforms[str(name)]=val
        return None
    def shader_delete(self,shader):
        return None
    def gpu_member(self,name):
        if name=="buffer": return NovaBuiltin("buffer", lambda i,a,k: self.gpu_buffer(a))
        if name=="available": return True
        if name=="deviceName": return "NovaGPU (simulated device)"
        raise NovaError(f"Gpu has no member '{name}'")
    # ----- native / process -----
    def load_library(self,path):
        import ctypes
        try:
            lib=ctypes.CDLL(str(path))
        except Exception as e:
            raise NovaError(f"loadLibrary('{path}') failed: {e}")
        handle=_NativeLib(str(path),lib)
        self.native_libs[str(path)]=handle
        return handle
    def _ctypes_type(self,sig):
        import ctypes
        m={"int":ctypes.c_int,"float":ctypes.c_float,"double":ctypes.c_double,"long":ctypes.c_longlong,"void":None,"bool":ctypes.c_bool,"string":ctypes.c_char_p,"ptr":ctypes.c_void_p}
        return m.get(str(sig).strip().lower(), ctypes.c_int)
    def call_native(self,args):
        # callNative(lib, "FuncName", "int,int->int", a, b)  OR  callNative(lib, "FuncName", [types...], ret, args...)
        if len(args)<3: raise NovaError("callNative(lib, name, sig, ...args)")
        libobj,name=args[0],args[1]
        lib = libobj.lib if isinstance(libobj,_NativeLib) else None
        if lib is None:
            if isinstance(libobj,str): libobj=self.load_library(libobj); lib=libobj.lib
            else: raise NovaError("callNative: first arg must be a library from loadLibrary()")
        fn=getattr(lib,str(name),None)
        if fn is None: raise NovaError(f"native function '{name}' not found in library")
        sig=args[2]; values=args[3:]
        import ctypes
        if isinstance(sig,str) and "->" in sig:
            ps,rs=sig.split("->",1); argtypes=[self._ctypes_type(x) for x in ps.split(",") if x.strip() and x.strip().lower()!="void" and x.strip()!="..." ]
            rett=self._ctypes_type(rs) if rs.strip() else None
        elif isinstance(sig,(list,tuple)):
            argtypes=[self._ctypes_type(x) for x in sig]; rett=ctypes.c_int
        elif isinstance(sig,str):
            argtypes=[]; rett=self._ctypes_type(sig)
        else:
            argtypes=[]; rett=ctypes.c_int
        fn.argtypes=argtypes; fn.restype=rett
        cargs=[]
        for v,t in zip(values,argtypes):
            if isinstance(v,RawPointer): cargs.append(ctypes.c_void_p(v.addr))
            elif t is ctypes.c_char_p: cargs.append(str(v).encode())
            elif isinstance(v,float) and t==ctypes.c_int: cargs.append(int(v))
            else: cargs.append(v)
        try:
            r=fn(*cargs)
        except Exception as e:
            raise NovaError(f"callNative('{name}') failed: {e}")
        if isinstance(r,bytes): return r.decode(errors="replace")
        return r
    def current_pid(self):
        import ctypes
        return int(ctypes.windll.kernel32.GetCurrentProcessId()) if os.name=='nt' else os.getpid()
    def open_process(self,args):
        try: pid=int(args[0])
        except Exception: raise NovaError("openProcess(pid)")
        return pid
    def read_process_memory(self,args):
        # readProcessMemory(pid, addr, size) -> list[int] bytes ; or (pid,addr,"int") typed
        pid,addr=args[0],args[1]
        size=args[2] if len(args)>2 else 4
        data=self._rpm(int(pid),int(addr),size)
        if isinstance(size,str):
            return self._decode_typed(data,size)
        return list(data)
    def write_process_memory(self,args):
        # writeProcessMemory(pid, addr, bytes list / int value / string)
        pid,addr=args[0],args[1]; val=args[2] if len(args)>2 else 0
        if isinstance(val,list): data=bytes(int(x)&0xFF for x in val)
        elif isinstance(val,str): data=val.encode()
        elif isinstance(val,(int,float)):
            if isinstance(val,float):
                import struct; data=struct.pack("<d",float(val))
            else:
                data=(int(val)&0xFFFFFFFFFFFFFFFF).to_bytes(8,"little") if (val>0x7FFFFFFF or val<-0x80000000) else int(val).to_bytes(4,"little",signed=True)
        else: data=bytes([int(val)&0xFF])
        return self._wpm(int(pid),int(addr),data)
    def _decode_typed(self,data,kind):
        import struct
        if kind=="int": return int.from_bytes(data[:4],"little",signed=True)
        if kind=="float": return struct.unpack("<f",data[:4])[0]
        if kind=="double": return struct.unpack("<d",data[:8])[0]
        return list(data)
    def _rpm(self,pid,addr,size):
        # size may be str kind
        n={"int":4,"float":4,"double":8}.get(size,4 if isinstance(size,str) else int(size))
        import ctypes
        if os.name=="nt":
            PROCESS_VM_READ=0x0010; PROCESS_QUERY_INFORMATION=0x0400
            k32=ctypes.windll.kernel32
            h=k32.OpenProcess(PROCESS_VM_READ|PROCESS_QUERY_INFORMATION,False,pid)
            if not h: raise NovaError(f"OpenProcess({pid}) failed - run as admin / check pid")
            buf=ctypes.create_string_buffer(n); read=ctypes.c_size_t(0)
            ok=k32.ReadProcessMemory(h,ctypes.c_void_p(addr),buf,n,ctypes.byref(read))
            k32.CloseHandle(h)
            if not ok: raise NovaError(f"ReadProcessMemory(pid={pid}, 0x{addr:X}) failed")
            return buf.raw[:read.value]
        raise NovaError("readProcessMemory is Windows-only in this build")
    def find_process(self,args):
        name=str(args[0]).lower() if args else ''
        import ctypes
        if os.name!='nt': raise NovaError('findProcess is Windows-only')
        k32=ctypes.windll.kernel32
        TH32CS_SNAPPROCESS=0x00000002
        class PROCESSENTRY32(ctypes.Structure):
            _fields_=[('dwSize',ctypes.c_ulong),('cntUsage',ctypes.c_ulong),('th32ProcessID',ctypes.c_ulong),('th32DefaultHeapID',ctypes.c_void_p),('th32ModuleID',ctypes.c_ulong),('cntThreads',ctypes.c_ulong),('th32ParentProcessID',ctypes.c_ulong),('pcPriClassBase',ctypes.c_long),('dwFlags',ctypes.c_ulong),('szExeFile',ctypes.c_char*260)]
        snap=k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS,0)
        if snap in (0,-1): raise NovaError('findProcess snapshot failed')
        pe=PROCESSENTRY32(); pe.dwSize=ctypes.sizeof(PROCESSENTRY32)
        out=[]
        ok=k32.Process32First(snap,ctypes.byref(pe))
        while ok:
            exe=pe.szExeFile.split(chr(0))[0] if isinstance(pe.szExeFile,str) else pe.szExeFile.decode(errors='replace')
            if name in exe.lower(): out.append([int(pe.th32ProcessID),exe])
            ok=k32.Process32Next(snap,ctypes.byref(pe))
        k32.CloseHandle(snap)
        return out
    def list_processes(self):
        return self.find_process([''])
    def _enum_modules(self,pid,need_size=False):
        import ctypes
        import ctypes.wintypes as wt
        if os.name!='nt': raise NovaError('module enumeration is Windows-only')
        k32=ctypes.windll.kernel32
        psapi=ctypes.WinDLL('psapi.dll')
        k32.OpenProcess.restype=wt.HANDLE
        psapi.EnumProcessModulesEx.restype=wt.BOOL
        psapi.EnumProcessModulesEx.argtypes=[wt.HANDLE,ctypes.POINTER(wt.HMODULE),wt.DWORD,ctypes.POINTER(wt.DWORD),wt.DWORD]
        psapi.GetModuleBaseNameW.restype=wt.DWORD
        psapi.GetModuleBaseNameW.argtypes=[wt.HANDLE,wt.HMODULE,wt.LPWSTR,wt.DWORD]
        psapi.GetModuleInformation.restype=wt.BOOL
        psapi.GetModuleInformation.argtypes=[wt.HANDLE,wt.HMODULE,ctypes.c_void_p,wt.DWORD]
        h=k32.OpenProcess(0x0410|0x0008,False,pid)
        if not h: return []
        mods=(wt.HMODULE*1024)()
        needed=wt.DWORD(0)
        ok=psapi.EnumProcessModulesEx(h,mods,ctypes.sizeof(mods),ctypes.byref(needed),0x03)
        if not ok:
            k32.CloseHandle(h); return []
        count=needed.value//ctypes.sizeof(wt.HMODULE)
        out=[]
        for i in range(count):
            hm=mods[i]
            buf=ctypes.create_unicode_buffer(256)
            psapi.GetModuleBaseNameW(h,hm,buf,256)
            sz=0
            if need_size:
                class MI(ctypes.Structure):
                    _fields_=[('lpBaseOfDll',ctypes.c_void_p),('SizeOfImage',wt.DWORD),('EntryPoint',ctypes.c_void_p)]
                mi=MI()
                if psapi.GetModuleInformation(h,hm,ctypes.byref(mi),ctypes.sizeof(mi)): sz=int(mi.SizeOfImage)
            out.append([buf.value,int(hm or 0),sz])
        k32.CloseHandle(h)
        return out
    def module_base(self,args):
        pid=int(args[0]); mod=str(args[1]).lower() if len(args)>1 else ''
        for name,base,size in self._enum_modules(pid):
            if mod=='' or mod in name.lower(): return int(base)
        return 0
    def list_modules(self,pid):
        return self._enum_modules(int(pid),need_size=True)
    def read_ptr(self,args):
        pid=int(args[0]); addr=int(args[1])
        return int.from_bytes(self._rpm(pid,addr,8),'little')
    def read_chain(self,args):
        pid=int(args[0]); base=int(args[1]); offs=args[2] if len(args)>2 else []
        cur=base
        for off in offs:
            cur=int.from_bytes(self._rpm(pid,cur,8),'little')+int(off)
        return cur
    def read_at_chain(self,args):
        addr=self.read_chain(args)
        kind=args[3] if len(args)>3 else 'int'
        data=self._rpm(int(args[0]),addr,kind)
        return self._decode_typed(data,kind) if isinstance(kind,str) else list(data)
    def scan_memory(self,args):
        pid=int(args[0])
        start=int(args[1]); size=int(args[2]) if len(args)>2 else 4096
        pattern=args[3] if len(args)>3 else []
        maxr=int(args[4]) if len(args)>4 else 32
        pat=[]
        if isinstance(pattern,str):
            for t in pattern.split():
                if t in ('?','??','*'): pat.append(None)
                else:
                    try: pat.append(int(t,16))
                    except Exception: pat.append(int(t))
        elif isinstance(pattern,(list,tuple)):
            for v in pattern:
                pat.append(None if v is None or v=='?' else int(v))
        if not pat: return []
        hits=[]; page=4096; pos=start; end=start+size
        while pos<end and len(hits)<maxr:
            n=min(page,end-pos)
            try: data=self._rpm(pid,pos,n)
            except Exception:
                pos+=n; continue
            if len(data)<len(pat): break
            for i in range(len(data)-len(pat)+1):
                if all(p is None or data[i+j]==p for j,p in enumerate(pat)):
                    hits.append(pos+i)
                    if len(hits)>=maxr: break
            pos+=n
        return hits
    def dump_memory(self,args):
        pid=int(args[0]); addr=int(args[1]); size=int(args[2]) if len(args)>2 else 64
        data=self._rpm(pid,addr,size)
        lines=[]
        for off in range(0,len(data),16):
            chunk=data[off:off+16]
            hexs=' '.join(f'{b:02X}' for b in chunk)
            asc=''.join(chr(b) if 32<=b<127 else '.' for b in chunk)
            lines.append(f'{addr+off:016X}  {hexs:<47}  {asc}')
        return chr(10).join(lines)
    def alloc_remote(self,args):
        pid=int(args[0])
        size=int(args[1]) if len(args)>1 else 4096
        import ctypes
        if os.name!='nt': raise NovaError('VirtualAllocEx is Windows-only')
        k32=ctypes.windll.kernel32
        k32.OpenProcess.restype=ctypes.c_void_p
        h=k32.OpenProcess(0x001F0FFF,False,pid)
        if not h: raise NovaError(f'OpenProcess({pid}) failed')
        k32.VirtualAllocEx.restype=ctypes.c_void_p
        k32.VirtualAllocEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_ulong,ctypes.c_ulong]
        addr=k32.VirtualAllocEx(h,None,size,0x1000,0x04)
        k32.CloseHandle(h)
        if not addr: raise NovaError(f'VirtualAllocEx({pid}) failed')
        return int(addr)
    def free_remote(self,args):
        pid=int(args[0]); addr=int(args[1])
        import ctypes
        if os.name!='nt': raise NovaError('VirtualFreeEx is Windows-only')
        k32=ctypes.windll.kernel32
        k32.OpenProcess.restype=ctypes.c_void_p
        h=k32.OpenProcess(0x001F0FFF,False,pid)
        if not h: raise NovaError(f'OpenProcess({pid}) failed')
        ok=k32.VirtualFreeEx(h,ctypes.c_void_p(addr),0,0x8000)
        k32.CloseHandle(h)
        return bool(ok)
    def protect_remote(self,args):
        pid=int(args[0]); addr=int(args[1]); prot=int(args[2]) if len(args)>2 else 0x04
        import ctypes
        if os.name!='nt': raise NovaError('VirtualProtectEx is Windows-only')
        k32=ctypes.windll.kernel32
        old=ctypes.c_ulong(0)
        h=k32.OpenProcess(0x0008|0x0020|0x0400,False,pid)
        if not h: raise NovaError(f'VirtualProtectEx({pid}) failed')
        ok=k32.VirtualProtectEx(h,ctypes.c_void_p(addr),4096,prot,ctypes.byref(old))
        k32.CloseHandle(h)
        return old.value if ok else 0
    def _wpm(self,pid,addr,data):
        import ctypes
        if os.name=="nt":
            PROCESS_VM_WRITE=0x0020; PROCESS_VM_OPERATION=0x0008; PROCESS_QUERY_INFORMATION=0x0400
            k32=ctypes.windll.kernel32
            h=k32.OpenProcess(PROCESS_VM_WRITE|PROCESS_VM_OPERATION|PROCESS_QUERY_INFORMATION,False,pid)
            if not h: raise NovaError(f"OpenProcess({pid}) failed")
            buf=ctypes.create_string_buffer(data,len(data)); written=ctypes.c_size_t(0)
            ok=k32.WriteProcessMemory(h,ctypes.c_void_p(addr),buf,len(data),ctypes.byref(written))
            k32.CloseHandle(h)
            if not ok: raise NovaError(f"WriteProcessMemory(pid={pid}, 0x{addr:X}) failed")
            return written.value
        raise NovaError("writeProcessMemory is Windows-only in this build")
    # ----- GPU (simulated device execution; same kernel source compiles to CUDA/OpenCL-style) -----
    def launch_kernel(self,kernel,total_threads,args):
        prev_tid=getattr(self,"_thread_id",None); prev_bd=getattr(self,"_block_dim",None); prev_gd=getattr(self,"_grid_dim",None)
        self._block_dim=total_threads; self._grid_dim=1
        for tid in range(int(total_threads)):
            self._thread_id=tid
            self.call_function(kernel.fn_for_launch,list(args),None,None)
        self._thread_id=prev_tid; self._block_dim=prev_bd; self._grid_dim=prev_gd
        return None

    def iter_items(self,coll):
        if isinstance(coll,list): return list(coll)
        if isinstance(coll,dict): return list(coll.keys())
        if isinstance(coll,str): return list(coll)
        if isinstance(coll,Pointer): return self.iter_items(coll.get())
        raise NovaError(f"cannot iterate over {display(coll)}")

    def exec_class(self,s,env,filename):
        name,parent_name,ifaces,members = s[1],s[2],s[3],s[4]
        tparams = s[5] if len(s)>5 else []
        parent=None
        if parent_name:
            pv=env.get(parent_name)
            if not isinstance(pv,NovaClass): raise NovaError(f"'{parent_name}' is not a class")
            parent=pv
        klass=NovaClass(name,parent); klass.type_params=tparams
        for iname in ifaces:
            try: iv=env.get(iname)
            except NovaError: raise NovaError(f"interface '{iname}' not found")
            if isinstance(iv,NovaClass): klass.interfaces.append(iv)
        for (vis,m) in members:
            if m[0]=="field":
                _,fname,ftype,init,is_static=m
                if is_static:
                    val=self.eval(init,env,filename) if init is not None else None
                    klass.statics[fname]=val
                else:
                    klass.fields[fname]=(ftype,init,vis,env)
            elif m[0]=="opfn":
                _,op,params,body=m
                fn=NovaFunction("operator"+op,params,body,env,None,True,defining_class=klass)
                if len(params)==0: klass.unary_operators[op]=fn
                else: klass.operators[op]=fn
            elif m[0]=="ctor":
                _,cname,params,body=m
                klass.ctor=(NovaFunction(cname,params,body,env,None,True,defining_class=klass),vis)
            elif m[0]=="kernel":
                _,kname,kparams,kbody=m
                kern=NovaKernel(kname,kparams,kbody,env)
                kern.defining_class=klass
                # register as static method returning the kernel object for ClassName.Kernel.launch(...)
                fn=NovaFunction(kname,kparams,kbody,env,None,True,defining_class=klass)
                fn.mods={"kernel"}
                klass.methods[kname]=(fn,vis,True)
                if not hasattr(klass,"kernels"): klass.kernels={}
                klass.kernels[kname]=kern
            elif m[0]=="nativefn":
                fname,params,ret = m[1],m[2],m[3]
                mtps = m[4] if len(m)>4 else []
                mmods = m[5] if len(m)>5 else set()
                fn=NovaFunction(fname,params,None,env,ret,True,defining_class=klass,tparams=mtps,mods=mmods|{"native"})
                klass.methods[fname]=(fn,vis,"static" in mmods)
            elif m[0]=="fn":
                fname,params,ret,body = m[1],m[2],m[3],m[4]
                mtps = m[5] if len(m)>5 else []
                mmods = m[6] if len(m)>6 else set()
                fn=NovaFunction(fname,params,body,env,ret,True,defining_class=klass,tparams=mtps,mods=mmods)
                klass.methods[fname]=(fn,vis,"static" in mmods)
        # static methods callable via ClassName.method() handled in get_member (is_static flag)
        # interface check
        for iv in klass.interfaces:
            for mname in iv.methods:
                if klass.find_method(mname)[0] is None:
                    raise NovaError(f"class '{name}' does not implement '{mname}' from interface '{iv.name}'")
        env.define(name,klass)
        return klass

    def load_module(self,path,env,filename):
        # resolve relative to importing file, then cwd
        cands=[]
        if filename and filename not in ("<stdin>","<string>"):
            cands.append(os.path.join(os.path.dirname(os.path.abspath(filename)),path))
        cands.append(path)
        cands.append(os.path.join(os.getcwd(),path))
        full=None
        for c in cands:
            if os.path.isfile(c): full=c; break
        if full is None: raise NovaError(f"module not found: {path}")
        full=os.path.abspath(full)
        if full in self.modules: return self.modules[full]
        menv=self.make_global_env()
        mod=ModuleObj(menv,path); self.modules[full]=mod
        with open(full,encoding="utf-8") as f: src=f.read()
        self.run_source(src,full,env=menv,call_main=False)
        return mod

    def check_generic_value(self,ta,val,fname):
        if ta=="int" and not (isinstance(val,int) and not isinstance(val,bool)):
            raise NovaError(f"type error: generic field '{fname}' is int but got {display(val)}")
        if ta in ("float","double") and not is_num(val):
            raise NovaError(f"type error: generic field '{fname}' is {ta} but got {display(val)}")
        if ta=="string" and not isinstance(val,str):
            raise NovaError(f"type error: generic field '{fname}' is string but got {display(val)}")
        if ta=="bool" and not isinstance(val,bool):
            raise NovaError(f"type error: generic field '{fname}' is bool but got {display(val)}")

    # ---------- expressions ----------
    def eval(self,e,env,filename=None):
        kind=e[0]
        if kind=="num" or kind=="str" or kind=="bool": return e[1]
        if kind=="null": return None
        if kind=="var":
            # class names / builtins live in env chain too
            name=e[1]
            cell=env.lookup_cell(name)
            if cell is not None: return cell.value
            # Java/C++/C# style: methods and fields of the current class can be
            # used without 'this.'
            mem=self._unqualified_member(name,env)
            if mem is not None: return mem[2]
            raise NovaError(f"undefined variable '{name}'")
        if kind=="this":
            c=env.lookup_cell("this")
            if c is None: raise NovaError("'this' used outside a method")
            return c.value
        if kind=="super":
            tc=env.lookup_cell("this"); dc=env.lookup_cell("_defclass")
            if tc is None or dc is None: raise NovaError("'super' used outside a method")
            return SuperProxy(tc.value, dc.value)
        if kind=="istring":
            out=""
            for pk,pv in e[1]:
                if pk=="lit": out+=pv
                else: out+=self.obj_to_string(self.eval(pv,env,filename))
            return out
        if kind=="list":
            return [self.eval(x,env,filename) for x in e[1]]
        if kind=="dict":
            d={}
            for (k,v) in e[1]: d[self.eval(k,env,filename)]=self.eval(v,env,filename)
            return d
        if kind=="lambda":
            _,params,body,is_block=e
            p2=[(p,None,None) for p in params]
            return NovaFunction("<lambda>",p2,body,env,None,is_block)
        if kind=="cast":
            tyname=e[1]; v=self.eval(e[2],env,filename)
            if tyname=="int": return self.to_int(v)
            if tyname in ("float","double"): return self.to_float(v)
            if tyname=="bool": return truthy(v)
            if tyname=="string": return self.obj_to_string(v)
            return v
        if kind=="ternary":
            return self.eval(e[2],env,filename) if truthy(self.eval(e[1],env,filename)) else self.eval(e[3],env,filename)
        if kind=="await":
            v=self.eval(e[1],env,filename)
            if isinstance(v,NovaTask): return v.run()
            return v
        if kind=="unary":
            op=e[1]
            if op=="&":
                target=e[2]
                if target[0]=="var":
                    cell=env.lookup_cell(target[1])
                    if cell is None: raise NovaError(f"undefined variable '{target[1]}'")
                    return Pointer(cell,target[1])
                raise NovaError("& needs a variable")
            v=self.eval(e[2],env,filename)
            if op in ("-","!","~","++","--"):
                unop = op
                if isinstance(v,Instance):
                    fn,dc=v.klass.find_unary_operator(unop)
                    if fn is not None:
                        r=self.call_function(fn,[],this=v,defclass=dc)
                        if op in ("++","--"): self.assign_to(e[2],r,env,filename)
                        return r
            if op=="-": return -v
            if op=="!": return not truthy(v)
            if op=="~": return ~int(v)
            if op=="*":
                if isinstance(v,Pointer): return v.get()
                if isinstance(v,RawPointer): return self.mem_read_typed(v.addr,v.elem)
                raise NovaError("'*' dereference needs a pointer (use &var or Memory.alloc)")
            if op in ("++","--"):
                if isinstance(v,RawPointer):
                    ELEM_SIZES={"char":1,"byte":1,"int":4,"float":4,"double":8,"long":8,"void":1}
                    sz=ELEM_SIZES.get(v.elem,4)
                    nv=RawPointer(v.addr+(sz if op=="++" else -sz),v.elem,v.mem)
                    self.assign_to(e[2],nv,env,filename); return nv
                nv=self.eval(e[2],env,filename)+(1 if op=="++" else -1)
                self.assign_to(e[2],nv,env,filename); return nv
            raise NovaError(f"unknown unary {op}")
        if kind=="postfix":
            op=e[1]; old=self.eval(e[2],env,filename)
            if isinstance(old,RawPointer):
                ELEM_SIZES={"char":1,"byte":1,"int":4,"float":4,"double":8,"long":8,"void":1}
                sz=ELEM_SIZES.get(old.elem,4)
                nv=RawPointer(old.addr+(sz if op=="++" else -sz),old.elem,old.mem)
                self.assign_to(e[2],nv,env,filename); return old
            if isinstance(old,Instance):
                fn,dc=old.klass.find_unary_operator(op)
                if fn is not None:
                    # postfix convention: operator++() with no args returns NEW value; Nova returns old like C#
                    r=self.call_function(fn,[],this=old,defclass=dc)
                    self.assign_to(e[2],r,env,filename); return old
            self.assign_to(e[2],old+(1 if op=="++" else -1),env,filename); return old
        if kind=="binop":
            return self.eval_binop(e,env,filename)
        if kind=="pipe":
            left=self.eval(e[1],env,filename)
            rhs=self.eval(e[2],env,filename)
            return self.call_value(rhs,[left],env)
        if kind=="member":
            obj=self.eval(e[1],env,filename)
            return self.get_member(obj,e[2],env)
        if kind=="index":
            obj=self.eval(e[1],env,filename); idx=self.eval(e[2],env,filename)
            return self.get_index(obj,idx)
        if kind=="call":
            return self.eval_call(e,env,filename)
        if kind=="new":
            cname,argnodes=e[1],e[2]
            targs=e[3] if len(e)>3 else []
            klass=env.get(cname)
            if not isinstance(klass,NovaClass): raise NovaError(f"'{cname}' is not a class")
            args=self.eval_args(argnodes,env,filename,None)[0]
            inst=self.construct(klass,args,env,filename)
            # generic instantiation info: Box<int> -> map T->int (light check)
            if targs and klass.type_params:
                inst.type_args=dict(zip(klass.type_params,targs))
                for tp,ta in zip(klass.type_params,targs):
                    for fname,(ftype,init,fvis,fenv) in klass.fields.items():
                        if ftype==tp and fname in inst.fields and inst.fields[fname] is not None:
                            self.check_generic_value(ta,inst.fields[fname],fname)
            return inst
        if kind=="assign":
            _,op,target,rhs=e
            val=self.eval(rhs,env,filename)
            if op!="=":
                cur=self.eval(target,env,filename)
                val=self.apply_binop(op[0],cur,val,target)
            self.assign_to(target,val,env,filename)
            return val
        raise NovaError(f"unknown expression {kind}")

    def eval_binop(self,e,env,filename):
        op=e[1]
        if op=="&&":
            lv=self.eval(e[2],env,filename)
            return truthy(self.eval(e[3],env,filename)) if truthy(lv) else False
        if op=="||":
            lv=self.eval(e[2],env,filename)
            return True if truthy(lv) else truthy(self.eval(e[3],env,filename))
        lv=self.eval(e[2],env,filename); rv=self.eval(e[3],env,filename)
        return self.apply_binop(op,lv,rv,e)

    def apply_binop(self,op,lv,rv,node=None):
        if isinstance(lv,Pointer): lv=lv.get()
        if isinstance(rv,Pointer): rv=rv.get()
        # C++ pointer arithmetic: p + n, p - n, p - q, comparisons
        ELEM_SIZES={"char":1,"byte":1,"int":4,"float":4,"double":8,"long":8,"void":1}
        if isinstance(lv,RawPointer) and isinstance(rv,(int,float)) and not isinstance(rv,bool):
            sz=ELEM_SIZES.get(lv.elem,4)
            if op=="+": return RawPointer(lv.addr+int(rv)*sz,lv.elem,lv.mem)
            if op=="-": return RawPointer(lv.addr-int(rv)*sz,lv.elem,lv.mem)
        if isinstance(rv,RawPointer) and isinstance(lv,(int,float)) and op=="+":
            sz=ELEM_SIZES.get(rv.elem,4); return RawPointer(rv.addr+int(lv)*sz,rv.elem,rv.mem)
        if isinstance(lv,RawPointer) and isinstance(rv,RawPointer):
            if op in ("==","!=","<",">","<=",">="):
                a,b=lv.addr,rv.addr
                return {"==":a==b,"!=":a!=b,"<":a<b,">":a>b,"<=":a<=b,">=":a>=b}[op]
            if op=="-":
                sz=ELEM_SIZES.get(lv.elem,4); return (lv.addr-rv.addr)//sz
        if isinstance(lv,RawPointer) and op in ("==","!="):
            return (lv.addr==rv) if op=="==" else (lv.addr!=rv)
        # operator overloading: try lv's operator, then rv's (for ==/</> symmetry)
        for cand in (lv,rv):
            if isinstance(cand,Instance):
                fn,dc=cand.klass.find_operator(op)
                if fn is not None:
                    this_obj = cand
                    return self.call_function(fn,[rv] if cand is lv else [lv],this=this_obj,defclass=dc)
                # also try "equals" for ==
                if op=="==":
                    fn2,dc2=cand.klass.find_method("equals")
                    if fn2 is not None and cand is lv:
                        return truthy(self.call_value(BoundMethod(fn2[0],lv,dc2),[rv],None))
        if op=="==": return nova_equal(lv,rv)
        if op=="!=": return not nova_equal(lv,rv)
        if op=="+":
            if isinstance(lv,str) or isinstance(rv,str): return self.format_value(lv)+self.format_value(rv)
            if isinstance(lv,list) and isinstance(rv,list): return lv+rv
            if isinstance(lv,Instance) or isinstance(rv,Instance):
                # allow via toString concatenation if either is string handled above; else error
                raise NovaError("cannot add objects")
            return lv+rv
        if op in ("<",">","<=",">="):
            try:
                if op=="<": return lv<rv
                if op==">": return lv>rv
                if op=="<=": return lv<=rv
                return lv>=rv
            except TypeError:
                raise NovaError(f"cannot compare {display(lv)} and {display(rv)}")
        if op=="<<": return int(lv)<<int(rv)
        if op==">>": return int(lv)>>int(rv)
        if op=="-": return lv-rv
        if op=="*": return lv*rv
        if op=="/":
            if isinstance(lv,int) and isinstance(rv,int) and not isinstance(lv,bool) and not isinstance(rv,bool):
                if rv==0: raise NovaError("division by zero")
                return int(lv/rv) if (lv%rv==0 or (lv>=0)==(rv>=0)) else - (abs(lv)//abs(rv))
            if rv==0: raise NovaError("division by zero")
            return lv/rv
        if op=="%":
            if rv==0: raise NovaError("division by zero (modulo)")
            # C/C++/Java remainder: the sign follows the dividend, not the divisor
            if isinstance(lv,int) and isinstance(rv,int) and not isinstance(lv,bool) and not isinstance(rv,bool):
                r=abs(lv)%abs(rv)
                return -r if lv<0 else r
            return math.fmod(lv,rv)
        raise NovaError(f"unknown operator {op}")

    def get_index(self,obj,idx):
        if isinstance(obj,Pointer): obj=obj.get()
        if isinstance(obj,RawPointer):
            ELEM_SIZES={"char":1,"byte":1,"int":4,"float":4,"double":8,"long":8,"void":1}
            sz=ELEM_SIZES.get(obj.elem,4)
            return self.mem_read_typed(obj.addr+int(idx)*sz,obj.elem)
        if isinstance(obj,GpuBuffer): return obj.data[idx]
        if isinstance(obj,list):
            try: return obj[idx]
            except Exception: raise NovaError(f"index out of range: {idx}")
        if isinstance(obj,dict):
            if idx not in obj: raise NovaError(f"key not found: {display(idx)}")
            return obj[idx]
        if isinstance(obj,str):
            try: return obj[idx]
            except Exception: raise NovaError(f"index out of range: {idx}")
        raise NovaError(f"cannot index {display(obj)}")

    def assign_to(self,target,val,env,filename=None):
        kind=target[0]
        if kind=="var":
            name=target[1]
            if env.lookup_cell(name) is not None:
                env.set(name,val); return val
            mem=self._unqualified_member(name,env)
            if mem is not None and mem[0]=="field": mem[1].fields[name]=val; return val
            if mem is not None and mem[0]=="static": mem[1].statics[name]=val; return val
            env.set(name,val); return val
        if kind=="member":
            obj=self.eval(target[1],env,filename)
            self.set_member(obj,target[2],val,env); return val
        if kind=="index":
            obj=self.eval(target[1],env,filename); idx=self.eval(target[2],env,filename)
            if isinstance(obj,Pointer): obj=obj.get()
            if isinstance(obj,RawPointer):
                ELEM_SIZES={"char":1,"byte":1,"int":4,"float":4,"double":8,"long":8,"void":1}
                sz=ELEM_SIZES.get(obj.elem,4)
                self.mem_write_typed(obj.addr+int(idx)*sz,obj.elem,val); return val
            if isinstance(obj,GpuBuffer):
                obj.data[idx]=val; return val
            if isinstance(obj,list):
                if isinstance(obj,TypedList): obj[idx]=val; return val
                obj[idx]=val; return val
            if isinstance(obj,dict):
                obj[idx]=val; return val
            raise NovaError("index assignment needs list/dict/pointer")
        if kind=="unary" and target[1]=="*":
            pv=self.eval(target[2],env,filename)
            if isinstance(pv,Pointer): pv.set(val); return val
            if isinstance(pv,RawPointer):
                self.mem_write_typed(pv.addr,pv.elem,val); return val
            raise NovaError("cannot assign through non-pointer")
        raise NovaError("invalid assignment target")

    def check_vis(self,vis,defclass,env,name):
        if vis=="public": return
        # Access is allowed if the *executing method* belongs to the declaring
        # class (or a subclass for protected) - like Java, regardless of the
        # runtime type of 'this'. Falls back to this.klass for safety.
        exec_class=None
        if env is not None:
            dc=env.lookup_cell("_defclass")
            if dc is not None: exec_class=dc.value
            if exec_class is None:
                tc=env.lookup_cell("this")
                if tc is not None and isinstance(tc.value,Instance): exec_class=tc.value.klass
        def chain(k):
            while k is not None: yield k; k=k.parent
        if vis=="private":
            if exec_class is not defclass:
                raise NovaError(f"'{name}' is private")
        elif vis=="protected":
            if exec_class is None: raise NovaError(f"'{name}' is protected")
            if defclass not in list(chain(exec_class)) and exec_class not in list(chain(defclass)):
                raise NovaError(f"'{name}' is protected")

    def get_member(self,obj,name,env):
        if isinstance(obj,Pointer): obj=obj.get()
        if isinstance(obj,RawPointer):
            if name=="addr": return obj.addr
            if name=="elem": return obj.elem
            raise NovaError(f"pointer has no member '{name}' (try .addr)")
        if isinstance(obj,_MemoryHandle): return self.memory_member(name)
        if isinstance(obj,_MathHandle): return self.math_member(name)
        if isinstance(obj,RenderHandle): return self.render_member(name)
        if isinstance(obj,NovaCanvas): return self.canvas_member(obj,name)
        if isinstance(obj,_GpuHandle): return self.gpu_member(name)
        if isinstance(obj,_GlfwHandle): return self.glfw_member(name,env)
        if isinstance(obj,_GlHandle): return self.gl_member(name,env)
        if isinstance(obj,NovaWindow):
            if name=="width": return obj.w
            if name=="height": return obj.h
            if name=="title": return obj.title
            if name=="shouldClose": return obj.should_close
            if name=="backend": return obj.backend
            if name=="pixels": return NovaBuiltin("pixels", lambda i,a,k,_w=obj: i.window_pixels(_w))
            if name=="readPixel": return NovaBuiltin("readPixel", lambda i,a,k,_w=obj: i.window_read_pixel(_w,a))
            if name=="close": return NovaBuiltin("close", lambda i,a,k,_w=obj: setattr(_w,"should_close",True))
            if name=="onKey": return NovaBuiltin("onKey", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"key"))
            if name=="onChar": return NovaBuiltin("onChar", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"char"))
            if name=="onMouseButton": return NovaBuiltin("onMouseButton", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"mouse_button"))
            if name=="onMouseMove": return NovaBuiltin("onMouseMove", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"mouse_move"))
            if name=="onMouseEnter": return NovaBuiltin("onMouseEnter", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"mouse_enter"))
            if name=="onScroll": return NovaBuiltin("onScroll", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"scroll"))
            if name=="onClose": return NovaBuiltin("onClose", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"close"))
            if name=="onFocus": return NovaBuiltin("onFocus", lambda i,a,k,_w=obj: i.glfw_set_callback([_w,a[0]] if a else [_w],"focus"))
            if name=="injectKey": return NovaBuiltin("injectKey", lambda i,a,k,_w=obj: i.glfw_inject_key([_w]+list(a)))
            if name=="injectMouseMove": return NovaBuiltin("injectMouseMove", lambda i,a,k,_w=obj: i.glfw_inject_mouse_move([_w]+list(a)))
            if name=="injectMouseButton": return NovaBuiltin("injectMouseButton", lambda i,a,k,_w=obj: i.glfw_inject_mouse_button([_w]+list(a)))
            if name=="injectScroll": return NovaBuiltin("injectScroll", lambda i,a,k,_w=obj: i.glfw_inject_scroll([_w]+list(a)))
            if name=="injectChar": return NovaBuiltin("injectChar", lambda i,a,k,_w=obj: i.glfw_inject_char([_w]+list(a)))
            if name=="mouseX": return NovaBuiltin("mouseX", lambda i,a,k,_w=obj: _w.mouse_x)
            if name=="mouseY": return NovaBuiltin("mouseY", lambda i,a,k,_w=obj: _w.mouse_y)
            if name=="isKeyDown": return NovaBuiltin("isKeyDown", lambda i,a,k,_w=obj: bool(a and _w.keys.get(str(a[0]).upper(),False)))
            if name=="isMouseDown": return NovaBuiltin("isMouseDown", lambda i,a,k,_w=obj: bool(a and _w.buttons.get(str(a[0]).upper(),False)))
            if name=="getKey": return NovaBuiltin("getKey", lambda i,a,k,_w=obj: i.glfw_get_key([_w]+list(a)))
            if name=="getMouseButton": return NovaBuiltin("getMouseButton", lambda i,a,k,_w=obj: i.glfw_get_mouse_button([_w]+list(a)))
            if name=="getMousePos": return NovaBuiltin("getMousePos", lambda i,a,k,_w=obj: i.glfw_get_mouse([_w]+list(a)))
            raise NovaError(f"window has no member '{name}'")
        if isinstance(obj,NovaShader):
            if name=="use": return NovaBuiltin("use", lambda i,a,k,_s=obj: i.shader_use(_s))
            if name=="setFloat": return NovaBuiltin("setFloat", lambda i,a,k,_s=obj: i.shader_set(_s,a[0],a[1] if len(a)>1 else 0.0))
            if name=="setInt": return NovaBuiltin("setInt", lambda i,a,k,_s=obj: i.shader_set(_s,a[0],a[1] if len(a)>1 else 0))
            if name=="setBool": return NovaBuiltin("setBool", lambda i,a,k,_s=obj: i.shader_set(_s,a[0],bool(a[1]) if len(a)>1 else False))
            if name=="setVec2": return NovaBuiltin("setVec2", lambda i,a,k,_s=obj: i.shader_set(_s,a[0],list(a[1]) if len(a)>1 else [0,0]))
            if name=="setVec3": return NovaBuiltin("setVec3", lambda i,a,k,_s=obj: i.shader_set(_s,a[0],list(a[1]) if len(a)>1 else [0,0,0]))
            if name=="setVec4": return NovaBuiltin("setVec4", lambda i,a,k,_s=obj: i.shader_set(_s,a[0],list(a[1]) if len(a)>1 else [0,0,0,0]))
            if name=="setMat4": return NovaBuiltin("setMat4", lambda i,a,k,_s=obj: i.shader_set(_s,a[0],list(a[1]) if len(a)>1 else []))
            if name=="program": return obj.program.handle if obj.program else 0
            if name=="delete": return NovaBuiltin("delete", lambda i,a,k,_s=obj: i.shader_delete(_s))
            raise NovaError(f"shader has no member '{name}'")
        if isinstance(obj,_NativeLib):
            # lib.FuncName -> callable native wrapper (needs sig via callNative normally)
            fn=getattr(obj.lib,name,None)
            if fn is None: raise NovaError(f"native lib has no '{name}'")
            return NovaBuiltin(name, lambda interp,args,kw,_fn=fn,_n=name: _fn(*[ctypes.c_void_p(a.addr) if isinstance(a,RawPointer) else a for a in args]) if False else _fn(*args))
        if isinstance(obj,NovaKernel):
            if name=="launch":
                return NovaBuiltin("launch", lambda interp,args,kw,_k=obj: interp.launch_kernel(_k,int(args[0]),args[1:]))
            raise NovaError(f"kernel has no member '{name}' (try .launch(n, ...))")
        if isinstance(obj,GpuBuffer):
            if name=="length": return len(obj.data)
            if name=="toList": return NovaBuiltin("toList", lambda i,a,k,_b=obj: list(_b.data))
            if name=="copyToHost": return NovaBuiltin("copyToHost", lambda i,a,k,_b=obj: list(_b.data))
            if name=="upload": return NovaBuiltin("upload", lambda i,a,k,_b=obj: (_b.data.__setitem__(slice(None), a[0]), _b)[1] if a else _b)
            raise NovaError(f"GpuBuffer has no member '{name}'")
        if obj is None: raise NovaError(f"cannot access '.{name}' on null")
        if isinstance(obj,SuperProxy):
            parent=obj.defclass.parent if obj.defclass else None
            if parent is None: raise NovaError("no superclass")
            m,dc=parent.find_method(name)
            if m is not None:
                self.check_vis(m[1],dc,env,name)
                if m[2]: return BoundMethod(m[0],None,dc)
                return BoundMethod(m[0],obj.instance,dc)
            f,dc2=parent.find_field(name)
            if f is not None:
                self.check_vis(f[2],dc2,env,name)
                return obj.instance.fields.get(name)
            raise NovaError(f"super has no member '{name}'")
        if isinstance(obj,Instance):
            # field first (subclass wins via merged dict)
            if name in obj.fields:
                f,dc=obj.klass.find_field(name)
                if f: self.check_vis(f[2],dc,env,name)
                return obj.fields[name]
            m,dc=obj.klass.find_method(name)
            if m is not None:
                self.check_vis(m[1],dc,env,name)
                if m[2]: return BoundMethod(m[0],None,dc)
                return BoundMethod(m[0],obj,dc)
            # static via instance
            k=obj.klass
            while k is not None:
                if name in k.statics: return k.statics[name]
                k=k.parent
            raise NovaError(f"'{obj.klass.name}' has no member '{name}'")
        if isinstance(obj,NovaClass):
            if hasattr(obj,"kernels") and name in obj.kernels: return obj.kernels[name]
            if name in obj.statics: return obj.statics[name]
            m,dc=obj.find_method(name)
            if m is not None:
                self.check_vis(m[1],dc,env,name)
                if m[2]: return BoundMethod(m[0],None,dc)
                return m[0]
            # constants stored as statics fallback
            k=obj.parent
            while k is not None:
                if name in k.statics: return k.statics[name]
                k=k.parent
            raise NovaError(f"class '{obj.name}' has no member '{name}'")
        if isinstance(obj,ModuleObj):
            c=obj.env.lookup_cell(name)
            if c is None: raise NovaError(f"module '{obj.name}' has no '{name}'")
            return c.value
        if isinstance(obj,NovaTask):
            if name=="result": return obj.run()
            if name=="isDone": return obj._done
            if name=="wait": return NovaBuiltin("wait", lambda i,a,k,_t=obj: _t.run())
            raise NovaError(f"task has no member '{name}'")
        if isinstance(obj,str):
            return self.str_member(obj,name)
        if isinstance(obj,list):
            return self.list_member(obj,name)
        if isinstance(obj,dict):
            if name in obj: return obj[name]
            return self.dict_member(obj,name)
        raise NovaError(f"cannot access member '{name}' on {self.type_name(obj)}")

    def set_member(self,obj,name,val,env):
        if isinstance(obj,Pointer): obj=obj.get()
        if isinstance(obj,SuperProxy): obj=obj.instance
        if isinstance(obj,Instance):
            if name not in obj.fields:
                # allow dynamic? strict: must be declared field
                f,dc=obj.klass.find_field(name)
                if f is None: raise NovaError(f"'{obj.klass.name}' has no field '{name}'")
            f,dc=obj.klass.find_field(name)
            if f: self.check_vis(f[2],dc,env,name)
            obj.fields[name]=val; return
        if isinstance(obj,NovaClass):
            obj.statics[name]=val; return
        if isinstance(obj,ModuleObj):
            obj.env.define(name,val); return
        if isinstance(obj,dict):
            obj[name]=val; return
        raise NovaError(f"cannot set '.{name}' on {self.type_name(obj)}")

    # ---- string/list/dict builtin members ----
    def str_member(self,s,name):
        if name=="length": return len(s)
        methods={
            "upper": lambda a: s.upper(), "lower": lambda a: s.lower(),
            "trim": lambda a: s.strip(), "len": lambda a: len(s),
            "contains": lambda a: a[0] in s, "startsWith": lambda a: s.startswith(a[0]),
            "endsWith": lambda a: s.endswith(a[0]),
            "replace": lambda a: s.replace(a[0],a[1]),
            "split": lambda a: s.split(a[0]) if a else s.split(),
            "substring": lambda a: s[int(a[0]):int(a[1])] if len(a)>1 else s[int(a[0]):],
            "indexOf": lambda a: s.find(a[0]),
        }
        if name in methods:
            fn=methods[name]
            return NovaBuiltin(name, lambda interp,args,kw,_fn=fn: _fn(args))
        raise NovaError(f"string has no member '{name}'")

    def list_member(self,lst,name):
        if name in ("length","count"): return len(lst)
        def wrap(fn):
            return NovaBuiltin(name, lambda interp,args,kw,_fn=fn: _fn(args))
        if name=="push": return wrap(lambda a: (lst.append(a[0]), lst)[1])
        if name=="pop": return wrap(lambda a: lst.pop() if lst else None)
        if name=="contains": return wrap(lambda a: any(nova_equal(x,a[0]) for x in lst))
        if name=="indexOf":
            def f(a):
                for i,x in enumerate(lst):
                    if nova_equal(x,a[0]): return i
                return -1
            return wrap(f)
        if name=="remove":
            def f(a):
                for i,x in enumerate(lst):
                    if nova_equal(x,a[0]): del lst[i]; return True
                return False
            return wrap(f)
        if name=="clear": return wrap(lambda a: (lst.clear(), None)[1])
        if name=="join":
            return NovaBuiltin("join", lambda interp,args,kw,_l=lst: (args[0] if args else "").join(interp.format_value(x) for x in _l))
        if name=="reverse":
            return wrap(lambda a: list(reversed(lst)))
        if name=="copy": return wrap(lambda a: list(lst))
        # LINQ-style with lambda arg: map/filter/reduce/find/sortBy
        if name in ("map","filter","reduce","find","any","all","sort"):
            return NovaBuiltin(name, lambda interp,args,kw,_n=name,_l=lst: interp.list_higher(_n,_l,args))
        raise NovaError(f"list has no member '{name}'")

    def dict_member(self,d,name):
        if name=="keys": return NovaBuiltin("keys", lambda i,a,k: list(d.keys()))
        if name=="values": return NovaBuiltin("values", lambda i,a,k: list(d.values()))
        if name=="contains": return NovaBuiltin("contains", lambda i,a,k: a[0] in d)
        if name=="remove": return NovaBuiltin("remove", lambda i,a,k: d.pop(a[0],None))
        if name=="length": return len(d)
        raise NovaError(f"dict has no member '{name}'")

    def list_higher(self,op,lst,args):
        if op=="map":
            f=args[0]; return [self.call_value(f,[x],None) for x in lst]
        if op=="filter":
            f=args[0]; return [x for x in lst if truthy(self.call_value(f,[x],None))]
        if op=="reduce":
            f=args[0]; acc=args[1] if len(args)>1 else None
            for x in lst: acc=self.call_value(f,[acc,x],None)
            return acc
        if op=="find":
            f=args[0]
            for x in lst:
                if truthy(self.call_value(f,[x],None)): return x
            return None
        if op=="any":
            f=args[0]; return any(truthy(self.call_value(f,[x],None)) for x in lst)
        if op=="all":
            f=args[0]; return all(truthy(self.call_value(f,[x],None)) for x in lst)
        if op=="sort":
            if args and isinstance(args[0],(NovaFunction,BoundMethod,NovaBuiltin)):
                from functools import cmp_to_key
                def cmp(a,b):
                    r=self.call_value(args[0],[a,b],None)
                    return (r>0)-(r<0)
                return sorted(lst,key=cmp_to_key(cmp))
            return sorted(lst)
        raise NovaError(op)

    # ---- calls ----
    def eval_args(self,argnodes,env,filename,callee_hint):
        """Returns (values, ref_cells_by_index) ; ref_cells maps idx->Cell"""
        vals=[]; refs={}
        for idx,an in enumerate(argnodes):
            if isinstance(an,tuple) and an[0]=="outarg":
                cell=env.lookup_cell(an[1])
                if cell is None: cell=env.define(an[1],None)
                refs[idx]=cell; vals.append(cell.value)
            elif isinstance(an,tuple) and an[0]=="refarg":
                inner=an[1]
                if inner[0]=="var":
                    cell=env.lookup_cell(inner[1]); refs[idx]=cell; vals.append(cell.value)
                else:
                    vals.append(self.eval(inner,env,filename))
            else:
                vals.append(self.eval(an,env,filename))
        return vals,refs

    def eval_call(self,e,env,filename):
        callee_node=e[1]; argnodes=e[2]
        # super(...) constructor call
        if callee_node[0]=="super":
            args,_=self.eval_args(argnodes,env,filename,None)
            tc=env.lookup_cell("this"); dc=env.lookup_cell("_defclass")
            if tc is None or dc is None or dc.value.parent is None:
                raise NovaError("super() with no parent constructor")
            parent=dc.value.parent
            if parent.ctor is not None:
                self.call_value(BoundMethod(parent.ctor[0],tc.value,parent),args,env)
            return tc.value
        callee=self.eval(callee_node,env,filename)
        args,refs=self.eval_args(argnodes,env,filename,callee)
        return self.call_value(callee,args,env,ref_cells=refs)

    def call_value(self,callee,args,env=None,ref_cells=None):
        if isinstance(callee,NovaBuiltin):
            try:
                return callee.fn(self,args,{})
            except NovaError: raise
            except Exception as ex:
                raise NovaError(f"{callee.name}(): {ex}")
        if isinstance(callee,BoundMethod):
            return self.call_function(callee.func,args,this=callee.this,defclass=callee.defclass,ref_cells=ref_cells)
        if isinstance(callee,NovaFunction):
            this=None; dc=callee.defining_class
            if env is not None:
                tc=env.lookup_cell("this")
                if tc is not None and callee.defining_class is not None: this=tc.value
            return self.call_function(callee,args,this=this,defclass=dc,ref_cells=ref_cells)
        if isinstance(callee,NovaClass):
            return self.construct(callee,args,env)
        if isinstance(callee,Pointer):
            return self.call_value(callee.get(),args,env,ref_cells)
        raise NovaError(f"value is not callable: {display(callee)}")

    def call_function(self,fn,args,this=None,defclass=None,ref_cells=None):
        if getattr(fn,"is_async",False):
            def thunk(_fn=fn,_args=list(args),_this=this,_dc=defclass,_refs=ref_cells):
                return self._call_function_sync(_fn,_args,this=_this,defclass=_dc,ref_cells=_refs)
            return NovaTask(thunk, fn.name)
        return self._call_function_sync(fn,args,this=this,defclass=defclass,ref_cells=ref_cells)
    def _call_function_sync(self,fn,args,this=None,defclass=None,ref_cells=None):
        if fn.body is None:
            raise NovaError(f"method '{fn.name}' has no body (interface?)")
        lenv=Env(fn.env)
        if this is not None: lenv.define("this",this)
        if defclass is not None: lenv.define("_defclass",defclass)
        elif fn.defining_class is not None: lenv.define("_defclass",fn.defining_class)
        for idx,(pname,ptype,default) in enumerate(fn.params):
            if ref_cells is not None and idx in ref_cells and ref_cells[idx] is not None:
                lenv.vars[pname]=ref_cells[idx]
            elif idx < len(args):
                lenv.define(pname,args[idx])
            elif default is not None:
                lenv.define(pname,self.eval(default,fn.env))
            else:
                raise NovaError(f"missing argument '{pname}' for '{fn.name}'")
        if len(args) > len(fn.params):
            raise NovaError(f"too many arguments for '{fn.name}': expected {len(fn.params)}, got {len(args)}")
        self._dbg_depth=getattr(self,"_dbg_depth",0)+1
        _unsafe = getattr(fn,"is_unsafe",False)
        if _unsafe: self.unsafe_depth+=1
        try:
            if fn.is_block:
                self.exec_stmt(fn.body,lenv)
                return None
            else:
                return self.eval(fn.body,lenv)
        except ReturnEx as r:
            return r.value
        finally:
            self._dbg_depth=max(0,getattr(self,"_dbg_depth",1)-1)
            if _unsafe: self.unsafe_depth-=1

    def construct(self,klass,args,env=None,filename=None):
        if getattr(klass,"is_interface",False):
            raise NovaError(f"cannot instantiate interface '{klass.name}'")
        inst=Instance(klass)
        # fields base-first
        for k in klass.hierarchy():
            for fname,(ftype,init,fvis,fenv) in k.fields.items():
                val=self.eval(init,env or fenv) if init is not None else None
                inst.fields[fname]=val
        if klass.ctor is not None:
            self.call_value(BoundMethod(klass.ctor[0],inst,klass),args,env)
        else:
            # No constructor on this class: run the nearest parent constructor.
            # With 0 args this matches Java/C# (parent no-arg ctor still runs).
            k=klass.parent; pctor=None; owner=None
            while k is not None:
                if k.ctor is not None: pctor=k.ctor[0]; owner=k; break
                k=k.parent
            if pctor is not None:
                self.call_value(BoundMethod(pctor,inst,owner),args,env)
            elif args:
                raise NovaError(f"class '{klass.name}' has no constructor taking {len(args)} args")
        return inst
