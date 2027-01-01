# Nova lexer - turns source text into tokens
KEYWORDS = {
    "fn","class","extends","implements","interface","new","this","super",
    "if","else","while","for","foreach","in","of","return","break","continue",
    "let","var","const","int","float","double","bool","string","void","auto","long","short","byte","char","uint","ulong",
    "true","false","null","public","private","protected","static","import","from","as","try","catch","finally","switch","case","default","throw","out","ref","operator","async","await","task","final","unsafe","kernel","native","extern",
}
class Tok:
    __slots__=("type","value","line","col","end")
    def __init__(self, typ, val, line, col=1, end=None):
        self.type=typ; self.value=val; self.line=line; self.col=col; self.end=end if end is not None else col
    def __repr__(self): return f"{self.type}({self.value!r})@{self.line}"

MULTI = ["==","!=","<=",">=","&&","||","++","--","+=","-=","*=","/=","%=","=>","|>","->","::","<<",">>"]
SINGLE = set("+-*/%<>=!&|?:;,.(){}[]~")

def lex(src, filename="<stdin>"):
    toks=[]; i=0; line=1; n=len(src); line_start=0
    def _col(pos):
        return pos - line_start + 1
    def err(msg):
        raise SyntaxError(f"{filename}:{line}: {msg}")
    while i<n:
        c=src[i]
        if c=="\n": line+=1; i+=1; line_start=i; continue
        if c in " \t\r": i+=1; continue
        _ts=i
        if src.startswith("//",i):
            while i<n and src[i]!="\n": i+=1
            continue
        if src.startswith("/*",i):
            j=src.find("*/",i+2)
            if j<0: err("unterminated /* comment")
            line+=src.count("\n",i,j); line_start=src.rfind("\n",i,j)+1; i=j+2; continue
        if src.startswith('$"',i) or src.startswith("$'",i):
            quote=src[i+1]; i+=2; parts=[]; buf=""
            closed=False
            while i<n:
                ch=src[i]
                if ch==quote: i+=1; closed=True; break
                if ch=="\\" and i+1<n:
                    esc={"n":"\n","t":"\t","\\":"\\",'"':'"',"'":"'"}
                    buf+=esc.get(src[i+1],src[i+1]); i+=2; continue
                if ch=="{":
                    if buf: parts.append(("lit",buf)); buf=""
                    depth=1; j=i+1; expr=""
                    while j<n and depth>0:
                        if src[j]=="{": depth+=1
                        elif src[j]=="}":
                            depth-=1
                            if depth==0: break
                        expr+=src[j]; j+=1
                    if depth!=0: err("unterminated { in interpolated string")
                    parts.append(("expr",expr)); i=j+1; continue
                if ch=="\n": line+=1
                buf+=ch; i+=1
            if not closed: err("unterminated interpolated string")
            if buf: parts.append(("lit",buf))
            toks.append(Tok("ISTRING",parts,line, _col(_ts), _col(i))); continue
        if c=='"' or c=="'":
            quote=c; i+=1; buf=""; closed=False
            while i<n:
                ch=src[i]
                if ch==quote: i+=1; closed=True; break
                if ch=="\\" and i+1<n:
                    esc={"n":"\n","t":"\t","\\":"\\",'"':'"',"'":"'","0":"\0"}
                    buf+=esc.get(src[i+1],src[i+1]); i+=2; continue
                if ch=="\n": err("unterminated string")
                buf+=ch; i+=1
            if not closed: err("unterminated string")
            toks.append(Tok("STRING",buf,line, _col(_ts), _col(i))); continue
        if c.isdigit():
            # hex 0xFF / binary 0b1010 / octal 0o17 (C++ style)
            if src.startswith(("0x","0X"),i):
                j=i+2
                while j<n and (src[j] in "0123456789abcdefABCDEF_"): j+=1
                toks.append(Tok("INT", int(src[i:j].replace("_",""),16), line, _col(_ts), _col(j))); i=j; continue
            if src.startswith(("0b","0B"),i):
                j=i+2
                while j<n and (src[j] in "01_"): j+=1
                toks.append(Tok("INT", int(src[i:j].replace("_",""),2), line, _col(_ts), _col(j))); i=j; continue
            if src.startswith(("0o","0O"),i):
                j=i+2
                while j<n and (src[j] in "01234567_"): j+=1
                toks.append(Tok("INT", int(src[i:j].replace("_",""),8), line, _col(_ts), _col(j))); i=j; continue
            j=i
            while j<n and (src[j].isdigit() or src[j]=="_"): j+=1
            isfloat=False
            if j<n and src[j]=="." and j+1<n and src[j+1].isdigit():
                isfloat=True; j+=1
                while j<n and src[j].isdigit(): j+=1
            text=src[i:j].replace("_","")
            toks.append(Tok("FLOAT" if isfloat else "INT", float(text) if isfloat else int(text), line, _col(_ts), _col(j))); i=j; continue
        if c.isalpha() or c=="_":
            j=i
            while j<n and (src[j].isalnum() or src[j]=="_"): j+=1
            word=src[i:j]
            toks.append(Tok(word if word in KEYWORDS else "IDENT", word, line, _col(_ts), _col(j))); i=j; continue
        matched=False
        for m in MULTI:
            if src.startswith(m,i):
                toks.append(Tok(m,m,line, _col(_ts), _col(_ts+len(m)))); i+=len(m); matched=True; break
        if matched: continue
        if c in SINGLE:
            toks.append(Tok(c,c,line, _col(_ts), _col(_ts+1))); i+=1; continue
        err(f"unexpected character {c!r}")
    toks.append(Tok("EOF",None,line, _col(n), _col(n)))
    return toks