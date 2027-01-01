# Nova parser - turns tokens into an AST (plain tuples/dicts)
from .lexer import lex

class Parser:
    def __init__(self, toks, filename="<stdin>"):
        self.toks=toks; self.i=0; self.filename=filename
    def peek(self, k=0):
        j=min(self.i+k, len(self.toks)-1); return self.toks[j]
    def cur(self): return self.toks[self.i]
    def advance(self):
        t=self.toks[self.i]
        if self.i < len(self.toks)-1: self.i+=1
        return t
    def match(self, *types):
        if self.cur().type in types: return self.advance()
        return None
    def expect(self, typ):
        t=self.cur()
        if t.type!=typ:
            e=SyntaxError(f"{self.filename}:{t.line}: expected '{typ}' but found '{t.value}'"); e.nova_line=t.line; e.nova_col=getattr(t,'col',1); e.nova_end=getattr(t,'end',getattr(t,'col',1)); e.nova_value=str(t.value); raise e
        return self.advance()
    def err(self,msg):
        t=self.cur(); e=SyntaxError(f"{self.filename}:{t.line}: {msg}"); e.nova_line=t.line; e.nova_col=getattr(t,'col',1); e.nova_end=getattr(t,'end',getattr(t,'col',1)); e.nova_value=str(t.value); raise e

    # ---- program / top level ----
    def parse_program(self):
        stmts=[]
        while self.cur().type!="EOF":
            stmts.append(self.parse_top())
        return ("program", stmts)
    def _skip_modifiers(self):
        # Java-style modifiers: public/private/protected/static/final/native/unsafe (any order, repeats ok)
        mods=set()
        while self.cur().type in ("public","private","protected","static","final","native","unsafe","kernel","extern"):
            mods.add(self.advance().type)
        return mods

    def parse_top(self):
        if self.cur().type=="import":
            return self.parse_import()
        mods=self._skip_modifiers()
        if self.cur().type=="interface":
            return self.parse_interface(mods)
        if self.cur().type=="class":
            c=self.parse_class(mods)
            return c
        if "kernel" in mods:
            return self.parse_kernel()
        if self.cur().type=="async" or "unsafe" in mods and self.cur().type!="fn" and not self._looks_like_typed_fn():
            pass  # fallthrough below handles async-fn; unsafe fn handled by typed-fn path
        if self.cur().type=="async":
            self.advance()
            f=self.parse_function(mods)
            return ("asyncfn", f)
        # typed function: int add(int a, int b) { }  or fn ...
        if self.cur().type=="async":
            self.advance()
            f=self.parse_function()
            return ("asyncfn", f)
        if self.cur().type=="fn" or self._looks_like_typed_fn():
            return self.parse_function()
        return self.parse_statement()

    def parse_import(self):
        self.expect("import")
        # import "math" as m   /   import "math"
        name=self.expect("STRING").value
        alias=None
        if self.match("as"): alias=self.expect("IDENT").value
        self.match(";")
        return ("import", name, alias or name.split("/")[-1].split("\\")[-1].replace(".nova",""))

    def _looks_like_typed_fn(self):
        # type IDENT ( ...   (type may be a class/generic name like T or Vec)
        t0=self.cur()
        if t0.type in ("int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong"):
            if self.peek(1).type=="IDENT":
                # allow Type<...> IDENT (
                k=1
                if self.peek(2).type=="<":
                    d=0; k=2
                    while True:
                        ty=self.toks[min(self.i+k,len(self.toks)-1)].type
                        if ty=="<": d+=1
                        elif ty==">":
                            d-=1
                            if d==0: break
                        k+=1
                    k+=1
                return self.toks[min(self.i+k,len(self.toks)-1)].type=="(" or self.peek(1).type=="IDENT" and self.peek(2).type=="("
        if t0.type=="IDENT":
            # Generic/class return type: IDENT IDENT (   or IDENT<...> IDENT (
            if self.peek(1).type=="IDENT":
                return self.peek(2).type=="("
            if self.peek(1).type=="<":
                d=0; k=1
                while True:
                    ty=self.toks[min(self.i+k,len(self.toks)-1)].type
                    if ty=="<": d+=1
                    elif ty==">":
                        d-=1
                        if d==0: break
                    k+=1
                k+=1
                return self.toks[min(self.i+k,len(self.toks)-1)].type=="IDENT"
        return False

    def parse_type(self):
        # returns type name string or None
        TYPES={"int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong","long","short","byte","char","uint","ulong"}
        t=self.cur()
        if t.type in TYPES:
            self.advance(); s=t.value
            while self.match("["):
                self.expect("]"); s+="[]"
            return s
        if t.type=="IDENT":
            # class type, maybe generic Box<int>, maybe array
            self.advance(); s=t.value
            if self.cur().type=="<":
                self.advance(); args=[]
                while True:
                    args.append(self.parse_type() or self.expect("IDENT").value)
                    if not self.match(","): break
                self.expect(">"); s+="{"+",".join(args)+"}"
            while self.match("["):
                self.expect("]"); s+="[]"
            return s
        return None

    def parse_function(self, mods=None):
        mods=mods or set()
        # allow modifiers INSIDE (e.g. method handled by caller passing vis) - also tolerate here
        inner=self._skip_modifiers(); mods=mods|inner
        ret=None
        if self.match("fn"): pass
        else: ret=self.parse_type()
        # pointer return: int* foo()
        if self.cur().type=="*": self.advance(); ret=(ret or "auto")+"*"
        name=self.expect("IDENT").value
        tparams=[]
        if self.cur().type=="<": tparams=self.parse_type_params()
        self.expect("(")
        params=self.parse_params()
        self.expect(")")
        if ret is None and self.match("->"): ret=self.parse_type()
        if self.cur().type==";":
            self.advance()
            return ("nativefn", name, params, ret, tparams, mods)
        body=self.parse_block()
        return ("fn", name, params, ret, body, tparams, mods)

    def parse_params(self):
        params=[]
        if self.cur().type==")": return params
        while True:
            ptype=None
            save=self.i
            # C# style ref/out parameter marker (just name follows)
            if self.cur().type in ("out","ref"):
                self.advance()
            # optional type (incl. String[] args / String args[] / Box<T> x)
            if self.cur().type in ("int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong"):
                ptype=self.parse_type()
            elif self.cur().type=="IDENT" and (self.peek(1).type=="IDENT" or self.peek(1).type=="<" or self.peek(1).type=="["):
                ptype=self.parse_type()
            # Java: String[] args / String args[] ; C++: int* p / int *p
            if self.cur().type=="*":
                self.advance(); ptype=(ptype or "auto")+"*"
            pname=self.expect("IDENT").value
            while self.cur().type=="[":
                self.advance(); self.expect("]"); ptype=(ptype or "auto")+"[]"
            default=None
            if self.match("="): default=self.parse_expression()
            params.append((pname,ptype,default))
            if not self.match(","): break
        return params

    def parse_interface(self, mods=None):
        self.expect("interface"); name=self.expect("IDENT").value
        self.expect("{"); methods=[]
        while self.cur().type!="}":
            self.match("public"); self.match("static")
            ret=None
            if self.cur().type!="fn": ret=self.parse_type()
            else: self.advance()
            mname=self.expect("IDENT").value
            self.expect("("); params=self.parse_params(); self.expect(")")
            if ret is None and self.match("->"): ret=self.parse_type()
            self.match(";")
            methods.append(("fn",mname,params,ret,None,[]))
        self.expect("}")
        return ("interface", name, methods)

    def parse_type_params(self):
        # <T> or <K, V> ; assumes current token is '<'
        self.expect("<"); params=[]
        while True:
            params.append(self.expect("IDENT").value)
            if not self.match(","): break
        self.expect(">")
        return params

    def parse_class(self, mods=None):
        self.expect("class"); name=self.expect("IDENT").value
        tparams=[]
        if self.cur().type=="<": tparams=self.parse_type_params()
        parent=None; ifaces=[]
        if self.match("extends"): parent=self.expect("IDENT").value
        if self.match("implements"):
            while True:
                ifaces.append(self.expect("IDENT").value)
                if not self.match(","): break
        self.expect("{")
        members=[]
        while self.cur().type!="}":
            mods=self._skip_modifiers()
            vis="public"
            for m in ("public","private","protected"):
                if m in mods: vis=m
            is_static="static" in mods
            if "kernel" in mods:
                members.append((vis, self.parse_kernel(mods)))
                continue
            if self.cur().type=="fn":
                members.append((vis, self.parse_function(mods)))
                continue
            # constructor: ClassName(...) { }
            if self.cur().type=="IDENT" and self.cur().value==name and self.peek(1).type=="(":
                cname=self.advance().value
                self.expect("("); params=self.parse_params(); self.expect(")")
                body=self.parse_block()
                members.append((vis, ("ctor",cname,params,body)))
                continue
            # operator method: operator + (Vec other) { ... } / operator == (...) / operator - () unary
            if self.cur().type=="operator":
                self.advance()
                optok=self.cur()
                if optok.type not in ("+","-","*","/","%","==","!=","<",">","<=",">=","&&","||","!","++","--"):
                    self.err(f"expected operator symbol after 'operator', found '{optok.value}'")
                self.advance(); op=optok.type
                # optional return type before ( : operator int + (...) unlikely; '(' expected
                self.expect("("); params=self.parse_params(); self.expect(")")
                if self.match("->"): self.parse_type()
                body=self.parse_block()
                members.append((vis, ("opfn", op, params, body)))
                continue
            # typed method: int getX() { }  / public void Name() { } / private int* p()
            if self._method_ahead():
                members.append((vis, self.parse_function(mods)))
                continue
            # field: type name (= expr)? ;   or  name (= expr)? ; (auto)
            ftype=None
            if self.cur().type in ("int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong","IDENT"):
                # only consume as type if next is IDENT
                if self.peek(1).type=="IDENT":
                    ftype=self.parse_type()
            # pointer field: int* p;
            if self.cur().type=="*":
                self.advance(); ftype=(ftype or "auto")+"*"
            fname=self.expect("IDENT").value
            # Java array field: int xs[]
            while self.cur().type=="[":
                self.advance(); self.expect("]"); ftype=(ftype or "auto")+"[]"
            init=None
            if self.match("="): init=self.parse_expression()
            self.expect(";")
            members.append((vis, ("field", fname, ftype, init, is_static)))
        self.expect("}")
        return ("class", name, parent, ifaces, members, tparams)

    def _method_ahead(self):
        # at TYPE[*] IDENT (  or TYPE IDENT* (   -> method; TYPE IDENT ; / = -> field
        TYPES={"int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong"}
        i=self.i
        def ty(k): return self.toks[min(i+k,len(self.toks)-1)].type
        def vl(k): return self.toks[min(i+k,len(self.toks)-1)].value
        if ty(0) in TYPES or ty(0)=="IDENT":
            k=1
            # skip <...> generics
            if ty(k)=="<":
                d=0
                while True:
                    t=ty(k)
                    if t=="<": d+=1
                    elif t==">":
                        d-=1
                        if d==0: break
                    k+=1
                k+=1
            if ty(k)=="*": k+=1
            # now expect IDENT (name)
            if ty(k)!="IDENT": return False
            k+=1
            if ty(k)=="*": k+=1; return ty(k)=="("
            # Java: Type name[] ( -> param-less? no: fields have [] too; method has '('
            if ty(k)=="[": return False  # field like int xs[];
            if ty(k)=="<": return True   # generic method name<T>(
            return ty(k)=="("
        return False

    def parse_kernel(self, mods=None):
        # kernel void Add(float[] a, float[] b, float[] c) { c[threadId()] = a[threadId()] + b[threadId()]; }
        if self.match("fn"): pass
        else: self.parse_type()  # return type, usually void
        if self.cur().type=="*": self.advance()
        name=self.expect("IDENT").value
        self.expect("("); params=self.parse_params(); self.expect(")")
        body=self.parse_block()
        return ("kernel", name, params, body)

    # ---- statements ----
    def parse_block(self):
        self.expect("{")
        stmts=[]
        while self.cur().type!="}":
            if self.cur().type=="EOF": self.err("unterminated block")
            stmts.append(self.parse_statement())
        self.expect("}")
        return ("block", stmts)

    def parse_statement(self):
        t=self.cur()
        if t.type in ("public","private","protected","static","final","native","unsafe","kernel","extern"):
            mods=self._skip_modifiers()
            if self.cur().type=="class": return self.parse_class(mods)
            if self.cur().type=="interface": return self.parse_interface(mods)
            if "kernel" in mods: return self.parse_kernel(mods)
            if self.cur().type=="{":
                # unsafe { ... } block
                b=self.parse_block()
                return ("unsafe_block", b)
            if self.cur().type=="fn" or self._looks_like_typed_fn() or self.cur().type in ("int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong"):
                return self.parse_function(mods)
            # modifier before a declaration: final int X = 1; / static int counter;
            if self.peek(1).type=="IDENT" or self.cur().type in ("int","float","double","bool","string","auto"):
                dtype=self.parse_type()
                if self.cur().type=="*": self.advance(); dtype=(dtype or "auto")+"*"
                decls=[]
                while True:
                    if self.cur().type=="*": self.advance(); dtype=(dtype or "auto")+"*"
                    vname=self.expect("IDENT").value
                    while self.cur().type=="[":
                        self.advance(); self.expect("]"); dtype=(dtype or "auto")+"[]"
                    init=None
                    if self.match("="): init=self.parse_expression()
                    decls.append((vname,dtype,init))
                    if not self.match(","): break
                self.expect(";")
                return ("decl","var",decls)
            self.err("unexpected modifiers here")
        if t.type=="async":
            self.advance(); f=self.parse_function(); return ("asyncfn", f)
        if t.type=="{": return self.parse_block()
        if t.type=="class": return self.parse_class()
        if t.type=="interface": return self.parse_interface()
        if t.type=="fn" or (self._looks_like_typed_fn() and self._fn_followed_by_block()):
            return self.parse_function()
        if t.type=="import": return self.parse_import()
        if t.type in ("let","var","const","final"):
            kw=self.advance().type
            decls=[]
            # optional type then name
            while True:
                dtype=None
                if self.cur().type in ("int","float","double","bool","string","auto") or (self.cur().type=="IDENT" and self.peek(1).type=="IDENT"):
                    dtype=self.parse_type()
                if self.cur().type=="*":
                    self.advance(); dtype=(dtype or "auto")+"*"
                vname=self.expect("IDENT").value
                while self.cur().type=="[":
                    self.advance(); self.expect("]"); dtype=(dtype or "auto")+"[]"
                init=None
                if self.match("="): init=self.parse_expression()
                decls.append((vname,dtype,init))
                if not self.match(","): break
            self.expect(";")
            return ("decl", kw, decls)
        if t.type in ("int","float","double","bool","string","auto","long","short","byte","char","uint","ulong") and ((self.peek(1).type=="IDENT" and self._decl_ahead()) or (self.peek(1).type=="[" and self.peek(2).type=="]" and self.peek(3).type=="IDENT") or (self.peek(1).type=="*" )):
            dtype=self.parse_type()
            if self.cur().type=="*": self.advance(); dtype=(dtype or "auto")+"*"
            decls=[]
            while True:
                if self.cur().type=="*": self.advance(); dtype=(dtype or "auto")+"*"
                vname=self.expect("IDENT").value
                while self.cur().type=="[":
                    self.advance(); self.expect("]"); dtype=(dtype or "auto")+"[]"
                init=None
                if self.match("="): init=self.parse_expression()
                decls.append((vname,dtype,init))
                if not self.match(","): break
            self.expect(";")
            return ("decl","var",decls)
        # class-typed declaration: Program p = new Program(10);  /  GpuBuffer da = ...;
        if t.type=="IDENT" and ((self.peek(1).type=="IDENT" and self.peek(2).type in ("=",";",",")) or (self.peek(1).type=="<" ) or (self.peek(1).type=="[" and self.peek(2).type=="]" and self.peek(3).type=="IDENT")):
            dtype=self.parse_type()
            if self.cur().type=="*": self.advance(); dtype=(dtype or "auto")+"*"
            decls=[]
            while True:
                if self.cur().type=="*": self.advance(); dtype=(dtype or "auto")+"*"
                vname=self.expect("IDENT").value
                while self.cur().type=="[":
                    self.advance(); self.expect("]"); dtype=(dtype or "auto")+"[]"
                init=None
                if self.match("="): init=self.parse_expression()
                decls.append((vname,dtype,init))
                if not self.match(","): break
            self.expect(";")
            return ("decl","var",decls)
        if t.type=="if":
            self.advance(); self.expect("("); cond=self.parse_expression(); self.expect(")")
            then=self.parse_statement()
            els=None
            if self.match("else"): els=self.parse_statement()
            return ("if",cond,then,els)
        if t.type=="while":
            self.advance(); self.expect("("); cond=self.parse_expression(); self.expect(")")
            body=self.parse_statement(); return ("while",cond,body)
        if t.type=="for":
            self.advance(); self.expect("(")
            init=None; cond=None; step=None
            if self.cur().type!=";":
                init=self.parse_for_init()
            self.expect(";")
            if self.cur().type!=";": cond=self.parse_expression()
            self.expect(";")
            if self.cur().type!=")": step=self.parse_simple()
            self.expect(")")
            body=self.parse_statement()
            return ("for",init,cond,step,body)
        if t.type=="foreach":
            self.advance(); self.expect("(")
            varname=self.expect("IDENT").value
            if not (self.match("in") or self.match("of")): self.err("expected 'in' in foreach")
            iterable=self.parse_expression(); self.expect(")")
            body=self.parse_statement()
            return ("foreach",varname,iterable,body)
        if t.type=="return":
            self.advance()
            val=None
            if self.cur().type!=";": val=self.parse_expression()
            self.expect(";"); return ("return",val)
        if t.type=="break": self.advance(); self.expect(";"); return ("break",)
        if t.type=="continue": self.advance(); self.expect(";"); return ("continue",)
        if t.type=="try":
            self.advance(); trybody=self.parse_block()
            catches=[]
            while self.match("catch"):
                var=None
                self.expect("("); var=self.expect("IDENT").value; self.expect(")")
                catches.append((var,self.parse_block()))
            fin=None
            if self.match("finally"): fin=self.parse_block()
            return ("try",trybody,catches,fin)
        if t.type=="throw":
            self.advance(); e=self.parse_expression(); self.expect(";"); return ("throwstmt",e)
        if t.type=="switch":
            self.advance(); self.expect("("); expr=self.parse_expression(); self.expect(")")
            self.expect("{"); cases=[]; default=None
            while self.cur().type!="}":
                if self.match("case"):
                    val=self.parse_expression(); self.expect(":")
                    body=[]
                    while self.cur().type not in ("case","default","}"):
                        body.append(self.parse_statement())
                    cases.append((val,body))
                elif self.match("default"):
                    self.expect(":"); body=[]
                    while self.cur().type not in ("case","default","}"):
                        body.append(self.parse_statement())
                    default=body
                else: self.err("expected case/default in switch")
            self.expect("}")
            return ("switch",expr,cases,default)
        if t.type=="out":
            # out declaration handled in expression primaries via call args; statement-level just parse expr
            e=self.parse_expression(); self.expect(";"); return ("exprstmt",e)
        # expression statement / assignment
        e=self.parse_simple()
        self.expect(";")
        return ("exprstmt",e)

    def _fn_followed_by_block(self):
        # scan: TYPE IDENT ( ... ) then {  (not ; or =)
        # simple: find matching ) from index of '('
        j=self.i+2
        if j>=len(self.toks): return False
        depth=0
        while j<len(self.toks):
            ty=self.toks[j].type
            if ty=="(": depth+=1
            elif ty==")":
                depth-=1
                if depth==0: break
            j+=1
        nxt=self.toks[j+1].type if j+1<len(self.toks) else "EOF"
        return nxt in ("{","->")

    def _decl_ahead(self):
        # at TYPE IDENT ... or TYPE [ ] IDENT ...
        if self.peek(1).type=="[":
            after=self.peek(4).value if self.peek(4).type=="IDENT" else None
            return self.peek(4).type=="IDENT" and self.peek(5).type in ("=",";",",")
        after=self.peek(2).type
        return after in ("=",";",",")

    def parse_for_init(self):
        # NOTE: does NOT consume the ';' separator - the for-loop parser does
        if self.cur().type in ("let","var","const"):
            kw=self.advance().type
            decls=[]
            while True:
                dtype=None
                if self.cur().type in ("int","float","double","bool","string","auto") or (self.cur().type=="IDENT" and self.peek(1).type=="IDENT"):
                    dtype=self.parse_type()
                vname=self.expect("IDENT").value
                init=None
                if self.match("="): init=self.parse_expression()
                decls.append((vname,dtype,init))
                if not self.match(","): break
            return ("decl", kw, decls)
        if self.cur().type in ("int","float","double","bool","string","auto","long","short","byte","char","uint","ulong") and self.peek(1).type=="IDENT" and self._decl_ahead():
            dtype=self.parse_type()
            decls=[]
            while True:
                vname=self.expect("IDENT").value
                init=None
                if self.match("="): init=self.parse_expression()
                decls.append((vname,dtype,init))
                if not self.match(","): break
            return ("decl","var",decls)
        return ("exprstmt", self.parse_simple())

    def parse_simple(self):
        # handles assignment & compound assignment & ++/--
        e=self.parse_expression()
        if self.cur().type in ("=","+=","-=","*=","/=","%="):
            op=self.advance().type
            rhs=self.parse_expression()
            return ("assign",op,e,rhs)
        return e

    # ---- expressions (precedence climbing) ----
    def parse_expression(self):
        e=self.parse_pipe()
        if self.cur().type=="?":
            self.advance()
            a=self.parse_expression(); self.expect(":"); b=self.parse_expression()
            return ("ternary", e, a, b)
        return e
    def parse_pipe(self):
        e=self.parse_lambda_or_or()
        while self.cur().type=="|>":
            self.advance()
            rhs=self.parse_lambda_or_or()
            e=("pipe",e,rhs)
        return e
    def parse_lambda_or_or(self):
        # check lambda: IDENT => ...  or (params) => ...  or () => ...
        save=self.i
        params=None
        if self.cur().type=="IDENT" and self.peek(1).type=="=>":
            params=[self.advance().value]; self.advance()
        elif self.cur().type=="(":
            # try scan to matching ) then =>
            j=self.i; depth=0; ok=False
            while j<len(self.toks):
                ty=self.toks[j].type
                if ty=="(": depth+=1
                elif ty==")":
                    depth-=1
                    if depth==0:
                        if j+1<len(self.toks) and self.toks[j+1].type=="=>": ok=True
                        break
                j+=1
            if ok:
                self.advance(); params=[]
                if self.cur().type!=")":
                    while True:
                        # optional type
                        if self.cur().type in ("int","float","double","bool","string","auto"):
                            self.parse_type()
                        elif self.cur().type=="IDENT" and self.peek(1).type=="IDENT":
                            self.parse_type()
                        params.append(self.expect("IDENT").value)
                        if not self.match(","): break
                self.expect(")"); self.expect("=>")
        if params is not None:
            if self.cur().type=="{":
                body=self.parse_block()
                return ("lambda",params,body,True)
            body=self.parse_expression()
            return ("lambda",params,body,False)
        self.i=save
        return self.parse_or()
    def parse_or(self):
        e=self.parse_and()
        while self.cur().type=="||":
            self.advance(); r=self.parse_and(); e=("binop","||",e,r)
        return e
    def parse_and(self):
        e=self.parse_equality()
        while self.cur().type=="&&":
            self.advance(); r=self.parse_equality(); e=("binop","&&",e,r)
        return e
    def parse_equality(self):
        e=self.parse_compare()
        while self.cur().type in ("==","!="):
            op=self.advance().type; r=self.parse_compare(); e=("binop",op,e,r)
        return e
    def parse_compare(self):
        e=self.parse_shift()
        while self.cur().type in ("<",">","<=",">="):
            op=self.advance().type; r=self.parse_shift(); e=("binop",op,e,r)
        return e
    def parse_shift(self):
        e=self.parse_add()
        while self.cur().type in ("<<",">>"):
            op=self.advance().type; r=self.parse_add(); e=("binop",op,e,r)
        return e
    def parse_add(self):
        e=self.parse_mul()
        while self.cur().type in ("+","-"):
            op=self.advance().type; r=self.parse_mul(); e=("binop",op,e,r)
        return e
    def parse_mul(self):
        e=self.parse_unary()
        while self.cur().type in ("*","/","%"):
            op=self.advance().type; r=self.parse_unary(); e=("binop",op,e,r)
        return e
    def parse_unary(self):
        if self.cur().type=="await":
            self.advance(); e=self.parse_unary(); return ("await", e)
        if self.cur().type in ("-","!","~","++","--","*","&"):
            op=self.advance().type
            e=self.parse_unary()
            return ("unary",op,e)
        return self.parse_postfix()
    def parse_postfix(self):
        e=self.parse_primary()
        while True:
            t=self.cur()
            if t.type==".":
                self.advance(); name=self.expect("IDENT").value
                e=("member",e,name)
            elif t.type=="->":
                self.advance(); name=self.expect("IDENT").value
                e=("member",e,name)
            elif t.type=="[":
                self.advance(); idx=self.parse_expression(); self.expect("]")
                e=("index",e,idx)
            elif t.type=="(":
                args=self.parse_args()
                e=("call",e,args)
            elif t.type in ("++","--"):
                op=self.advance().type; e=("postfix",op,e)
            else: break
        return e
    def parse_args(self):
        self.expect("("); args=[]
        if self.cur().type==")":
            self.advance(); return args
        while True:
            if self.match("out"):
                name_tok=self.cur()
                if name_tok.type=="IDENT":
                    self.advance(); args.append(("outarg",name_tok.value))
                else: self.err("expected variable name after 'out'")
            elif self.match("ref"):
                e=self.parse_expression(); args.append(("refarg",e))
            else:
                args.append(self.parse_expression())
            if not self.match(","): break
        self.expect(")")
        return args
    def parse_primary(self):
        t=self.cur()
        # C++-style cast: int(x) / float(x) / string(x) / bool(x) / double(x)
        if t.type in ("int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong") and self.peek(1).type=="(":
            tyname=self.advance().value; self.expect("("); e=self.parse_expression(); self.expect(")")
            return ("cast", tyname, e)
        if t.type=="INT": self.advance(); return ("num",t.value)
        if t.type=="FLOAT": self.advance(); return ("num",t.value)
        if t.type=="STRING": self.advance(); return ("str",t.value)
        if t.type=="ISTRING":
            self.advance()
            parts=[]
            for kind,val in t.value:
                if kind=="lit": parts.append(("lit",val))
                else:
                    sub=Parser(lex(val,self.filename),self.filename)
                    parts.append(("expr",sub.parse_expression()))
            return ("istring",parts)
        if t.type=="true": self.advance(); return ("bool",True)
        if t.type=="false": self.advance(); return ("bool",False)
        if t.type=="null": self.advance(); return ("null",)
        if t.type=="this": self.advance(); return ("this",)
        if t.type=="super":
            self.advance()
            # super(...) call or super.member
            return ("super",)
        if t.type=="new":
            self.advance()
            cname=self.expect("IDENT").value
            targs=[]
            if self.cur().type=="<":
                self.advance()
                while True:
                    targs.append(self.parse_type())
                    if not self.match(","): break
                self.expect(">")
            args=[]
            if self.cur().type=="(": args=self.parse_args()
            return ("new",cname,args,targs)
        if t.type=="(":
            self.advance(); e=self.parse_expression(); self.expect(")"); return e
        if t.type=="[":
            self.advance(); elems=[]
            if self.cur().type!="]":
                while True:
                    elems.append(self.parse_expression())
                    if not self.match(","): break
                    if self.cur().type=="]": break
            self.expect("]"); return ("list",elems)
        if t.type=="{":
            # dict literal: {k: v, ...}  -- empty {} is empty dict in expr context
            self.advance(); pairs=[]
            if self.cur().type!="}":
                while True:
                    k=self.parse_expression(); self.expect(":"); v=self.parse_expression()
                    pairs.append((k,v))
                    if not self.match(","): break
                    if self.cur().type=="}": break
            self.expect("}"); return ("dict",pairs)
        if t.type=="IDENT":
            self.advance(); return ("var",t.value)
        self.err(f"unexpected token '{t.value}' in expression")

def parse(src, filename="<stdin>"):
    toks=lex(src,filename)
    p=Parser(toks,filename)
    return p.parse_program()