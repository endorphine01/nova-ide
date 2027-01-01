# Nova — a language with C++ power, C# features, Java simplicity

Nova mixes the best of three languages into one easy syntax:

| From | Nova gets |
|---|---|
| **C++** | Typed functions, references & pointers (`&x`, `*p`), `ref`/`out` params |
| **C#** | Lambdas `x => x * 2`, LINQ-style `map`/`filter`/`reduce`, pipeline `|>`, interpolated strings `$"..."` |
| **Java** | Classes, inheritance (`extends`), interfaces, `private`/`protected`/`public`, `super`, `toString()`, typed arrays `int[]`, operator overloading `operator +` |

Everything runs on a simple interpreter written in Python — no compiler needed.

## Quick start

```sh
python -m nova_lang run examples/hello.nova
python -m nova_lang repl          # interactive playground
python -m nova_lang check file.nova
```

> Requires Python 3.10+. On Windows use `python` or `py`.

## Hello World

```nova
fn main() {
    print("Hello from Nova!");
}
```

## Variables

```nova
int x = 10;            // Java/C++ typed
float pi = 3.14;       // also: double, bool, string
var name = "Nova";     // C# var
let count = 5;         // inferred, like let
const MAX = 100;       // constant
```

## Functions — pick your style

```nova
int add(int a, int b) { return a + b; }     // C++/Java style
fn greet(name, greeting = "Hello") {         // C# style + default args
    return $"{greeting}, {name}!";
}
fn main() {
    print(add(2, 3));
    print(greet("C++", "Hi"));
}
```

Pointers & references (C++ power, safe by design):

```nova
let a = 10;
let p = &a;        // p points to a
*p = 99;           // a is now 99
print(*pp->x);     // -> works too
```

`ref` / `out` parameters (C# style):

```nova
fn swap(ref a, ref b) { let t = a; a = b; b = t; }
fn divide(int a, int b, out q, out r) { q = a / b; r = a % b; }

let x = 1; let y = 2;
swap(ref x, ref y);
int q = 0; int r = 0;
divide(17, 5, out q, out r);
```

## Classes (Java-simple OOP)

```nova
interface Shape { float area(); }

class Animal {
    private string name;
    protected int legs;
    Animal(string n) { this.name = n; this.legs = 4; }
    public string describe() { return $"{this.name} has {this.legs} legs"; }
}

class Dog extends Animal implements Shape {
    Dog(string n) { super(n); }
    public float area() { return 42.0; }
}

fn main() {
    let d = new Dog("Rex");
    print(d.describe());
    print(d.area());
}
```

Features: `public`/`private`/`protected`, `static` fields (`Counter.total`),
constructors, method overriding, `super(...)` / `super.method()`, `this`,
and `toString()` used automatically by `print`.

## Lambdas & LINQ-style pipelines (C# flavor)

```nova
let nums = [1, 2, 3, 4, 5, 6];
print(nums.filter(x => x % 2 == 0));        // [2, 4, 6]
print(nums.map(x => x * 2));                // [2, 4, 6, 8, 10, 12]
print(nums.reduce((a, b) => a + b, 0));     // 21
print(5 |> (x => x * x) |> (x => x + 1));   // 26  pipeline
```

## Collections & strings

```nova
let xs = [3, 1, 2];
xs.push(4);
print(xs.join("-"));              // 3-1-2
let m = {"name": "Nova"};
m["year"] = 2026;
print("hello".upper());           // HELLO
```

String/list/dict members: `length`, `upper()`, `lower()`, `trim()`, `split()`,
`contains()`, `push()`, `pop()`, `keys()`, `values()`, `map/find/any/all/sort`, ...

## Control flow & errors

`if/else`, `while`, `for (int i = 0; i < 5; i++)`, `foreach (x in xs)`,
`switch/case/default`, and `try/catch/finally` + `throw`:

```nova
try { throw "oops"; } catch (e) { print("caught:", e); }
```

## Modules

```nova
// mathlib.nova
fn square(x) { return x * x; }
```
```nova
import "mathlib.nova" as math;
print(math.square(9));   // 81
```

## Built-ins

`print`, `len`, `str`, `int`, `float`, `bool`, `type`, `input`/`readLine`,
`range`, `min`, `max`, `abs`, `sqrt`, `pow`, `floor`, `ceil`, `random`,
`clock`, `push`, `keys`, `values`, `assert`, `exit`.

## Examples

| File | Shows |
|---|---|
| `examples/hello.nova` | Hello world + interpolation |
| `examples/basics.nova` | Types, loops, branches |
| `examples/functions.nova` | Typed/`fn`, defaults, recursion, `ref`/`out` |
| `examples/classes.nova` | OOP, interfaces, inheritance, `static` |
| `examples/pointers.nova` | `&`, `*`, `->` |
| `examples/linq.nova` | Lambdas, pipelines, closures |
| `examples/collections.nova` | Lists, dicts, strings |
| `examples/errors.nova` | `try/catch`, `throw`, `switch` |
| `examples/import_demo.nova` | Modules |
| `examples/typed_arrays.nova` | Typed arrays `int[]` etc. |
| `examples/operators.nova` | Operator overloading |
| `examples/generics.nova` | Generics `Box<T>`, `identity<T>` |
| `examples/async.nova` | `async`/`await`, Tasks, `alo()` |
| `examples/java_style.nova` | `public class`, `private void`, `static void main(String[] args)` |
| `examples/memory.nova` | `unsafe`, `int*` pointers, `Memory.*`, `memset/memcpy` |
| `examples/native.nova` | `loadLibrary`/`callNative`, process memory R/W |
| `examples/process_memory.nova` | `findProcess`/`moduleBase`/`readChain`/`scanMemory`/`dumpMemory`/`allocRemote` |
| `examples/gpu.nova` | `kernel void`, `.launch()`, `GpuBuffer` |
| `examples/glfw_triangle.nova` | GLFW window + OpenGL triangle + `readPixel` |
| `examples/glfw_callbacks.nova` | Mouse/keyboard callbacks + injected events |
| `examples/glsl_shader.nova` | GLSL vertex/fragment shaders, uniforms, gradient |

## Project layout

```
nova_lang/lexer.py        tokeniser
nova_lang/parser.py       recursive-descent parser
nova_lang/interpreter.py  tree-walking interpreter
nova_lang/__main__.py     CLI: run / repl / check / compile
nova_lang/compiler.py     single-file bundle + optional .exe (PyInstaller)
playground/               browser playground (index.html + nova.js)
examples/                 runnable .nova programs
```

## Typed arrays

`int[]`, `float[]`, `string[]`, `bool[]` — element type is enforced at runtime:

```nova
int[] scores = [95, 80, 72];
scores.push(100);          // ok
scores[0] = 99;            // ok
// scores.push("oops");    // NovaError: expected int in int[]
```

## Operator overloading

Define `operator +`, `-`, `*`, `/`, `%`, `==`, `!=`, `<`, `>`, unary `-`/`!`, `++`/`--` inside a class:

```nova
class Vec {
    int x; int y;
    Vec(int px, int py) { this.x = px; this.y = py; }
    operator + (Vec o) { return new Vec(this.x + o.x, this.y + o.y); }
    operator == (Vec o) { return this.x == o.x && this.y == o.y; }
    operator ++ () { return new Vec(this.x + 1, this.y + 1); }
}
let v = new Vec(1, 2) + new Vec(3, 4);   // (4, 6)
```

Also: defining `equals(other)` makes `==` use it, and `toString()` is used by `print`.

## Compiling to a standalone program

```sh
python -m nova_lang compile program.nova            # -> program.py (single file, no Nova install needed)
python program.py

python -m nova_lang compile program.nova --exe      # -> program.exe (needs: pip install pyinstaller)
```

The `.py` bundle embeds the full Nova runtime + your source, so it runs anywhere Python 3.10+ is present.

## Generics

```nova
class Box<T> {
    T value;
    Box(T v) { this.value = v; }
    T get() { return this.value; }
}
fn identity<T>(T x) { return x; }

let b = new Box<int>(42);   // type args checked against T fields
print(b.get());
print(identity("hi"));
```

Also: `Pair<K, V>`, generic methods, and ternary `cond ? a : b`.

## Async / Await

```nova
async fn fetchUser(int id) { return $"user#{id}"; }

fn main() {
    let t = fetchUser(7);          // Task, not run yet
    print(await t);                // runs it -> "user#7"
    print(alo(fetchUser(1), fetchUser(2)));  // [user#1, user#2]
    print(fetchUser(3).result);    // blocking .result
}
```

Built-ins: `delay(ms)` (Task), `task(fn, ...args)`, `alo(...tasks)`, `Task.isDone` / `.result` / `.wait()`.

## Web Playground

Open [`playground/index.html`](playground/index.html) in a browser (or serve the folder) — a full Nova interpreter in JavaScript with 12 built-in examples. Imports aren't supported there; everything else runs.

## Java-style syntax (primary)

Nova now parses native Java/C#-style declarations — all the old `fn` syntax still works:

```nova
public class Program {
    private int counter;
    public Program(int start) { this.counter = start; }
    public void Increment() { this.counter++; }
    private string Describe() { return $"counter = {this.counter}"; }
    public static void main(String[] args) {
        Program p = new Program(10);
        p.Increment();
        print(p.Describe());   // private is enforced
    }
}
```

Modifiers `public/private/protected/static/final/native/unsafe/kernel` work at top level and inside classes, in any order. Entry point: `public static void main(String[] args)` inside any class (or a plain top-level `fn main()`).

## C++ memory & unsafe

```nova
public static unsafe void Run() {
    int* p = Memory.alloc(20);     // 5 ints on the heap
    unsafe {
        for (int i = 0; i < 5; i++) { *(p + i) = i * 10; }   // pointer arithmetic
        print(p[2]);               // 20
        p++;                       // -> next int
        print(*p);                 // 10
        Memory.memset(p, 0, 8);
        Memory.memcpy(p, q, 16);
        float* f = Memory.allocFloat(2);
    }
}
```

`Memory` API: `alloc/allocFloat/allocDouble/allocBytes`, `readInt/writeInt`, `readFloat/writeFloat`, `readDouble/writeDouble`, `readByte/writeByte`, `readBytes/writeBytes`, `memset`, `memcpy`, `free`, `sizeof("int")`. Typed pointers: `int*`, `float*`, `double*`, `byte*`, `long*`. Hex/binary literals: `0xFF`, `0b1010`.

## Native interop & process memory

```nova
var k32 = loadLibrary("kernel32.dll");
int pid = callNative(k32, "GetCurrentProcessId", "void->int");
long addr = callNative(k32, "VirtualAlloc", "long,int,int,int->long", 0, 4096, 0x1000, 0x40);
writeProcessMemory(pid, addr, 12345);
print(readProcessMemory(pid, addr, "int"));   // 12345
```

- `loadLibrary(path)` — any .dll/.so via ctypes
- `callNative(lib, "Func", "int,float->double", args...)` — typed signatures
- `readProcessMemory(pid, addr, size|"int"|"float"|"double")`, `writeProcessMemory(pid, addr, value|bytes)`, `openProcess(pid)` — Windows (Win32 API). Use responsibly, on processes you own.

**Raw process-memory toolkit** (all genuine Win32 `ReadProcessMemory`/`WriteProcessMemory`):

- `findProcess("notepad")` / `listProcesses()` — find pids by exe name (Toolhelp snapshot)
- `moduleBase(pid, "python")` / `listModules(pid)` — loaded DLL base addresses + sizes (PSAPI `EnumProcessModulesEx`)
- `readPtr(pid, addr)` — read a 64-bit pointer; `readChain(pid, base, [off1, off2])` — walk a pointer chain; `readAtChain(pid, base, offsets, "int"|"float")` — read the final value
- `scanMemory(pid, addr, size, "DE AD ?? EF", maxHits)` / `findPattern(...)` — AOB pattern scan with `??` wildcards (also accepts a byte list)
- `dumpMemory(pid, addr, size)` — hex + ASCII dump (like a debugger)
- `allocRemote(pid, size)` / `freeRemote(pid, addr)` / `protectRemote(pid, addr, prot)` — `VirtualAllocEx`/`VirtualFreeEx`/`VirtualProtectEx` in another process
- `currentPid()` — pid of the running Nova process

```nova
int pid = findProcess("notepad")[0][0];
long base = moduleBase(pid, "notepad.exe");
print(dumpMemory(pid, base, 64));
var hits = scanMemory(pid, base, 8192, "48 8B ?? EC", 16);
```

See [examples/process_memory.nova](examples/process_memory.nova) for a full live demo.

## GPU kernels

```nova
public class GpuDemo {
    kernel void Add(float[] a, float[] b, float[] c) {
        int i = threadId();
        c[i] = a[i] + b[i];
    }
    public static void main(String[] args) {
        GpuBuffer da = Gpu.buffer([1.0, 2.0]);
        GpuBuffer db = Gpu.buffer([10.0, 20.0]);
        GpuBuffer dc = Gpu.buffer(2);
        GpuDemo.Add.launch(2, da, db, dc);
        print(dc.toList());      // [11.0, 22.0]
    }
}
```

Inside kernels: `threadId()`, `blockDim()`, `gridDim()`. Buffers: `Gpu.buffer(list|size)`, `.toList()`, `.copyToHost()`, indexing `buf[i]`.

> Honest note: kernels currently execute on a simulated NovaGPU device (same kernel source/semantics, CPU-backed). The syntax and launch model mirror CUDA/OpenCL so real GPU codegen is a drop-in backend later — don't expect native GPU TFLOPS from the interpreter yet.

## GLFW windowing + OpenGL + GLSL

Real windows and shaders, three backends tried in order (same Nova code):

1. **glfw3.dll** via ctypes — if a GLFW library is present (cwd, `lib/`, System32, or `NOVA_GLFW_PATH`)
2. **Win32 window + wglCreateContext** — real OpenGL window on Windows even without GLFW installed
3. **Offscreen framebuffer + CPU GLSL** — always works (headless/CI); pixels readable via `window.readPixel(x, y)`

```nova
public class GlfwDemo {
    public static void main(String[] args) {
        Glfw.init();
        var window = Glfw.createWindow(640, 480, "Nova GLFW Window");
        Glfw.makeContextCurrent(window);
        print("backend:", window.backend);   // glfw | win32-gl | offscreen

        string vs = "void main() { gl_Position = vec4(aPos, 1.0); }";
        string fs = "out vec4 fragColor; uniform vec3 tint;" +
                    "void main() { fragColor = vec4(tint, 1.0); }";
        var shader = Shader.load(vs, fs);
        shader.use();
        shader.setVec3("tint", [1.0, 0.25, 0.1]);

        int vbo = Gl.glGenBuffers(1);
        Gl.glBindBuffer(Gl.ARRAY_BUFFER, vbo);
        Gl.glBufferData(Gl.ARRAY_BUFFER, [-0.5,-0.5,0.0, 0.5,-0.5,0.0, 0.0,0.5,0.0], Gl.STATIC_DRAW);
        Gl.glVertexAttribPointer(0, 3, Gl.FLOAT, Gl.FALSE, 12, 0);
        Gl.glEnableVertexAttribArray(0);

        while (!Glfw.windowShouldClose(window)) {
            Glfw.pollEvents();
            Gl.glClearColor(0.07, 0.13, 0.17, 1.0);
            Gl.glClear(Gl.COLOR_BUFFER_BIT);
            Gl.glDrawArrays(Gl.TRIANGLES, 0, 3);
            Glfw.swapBuffers(window);
            if (Glfw.getKey(window, "ESCAPE")) { break; }
        }
        print(window.readPixel(320, 240));   // [1.0, 0.25, 0.1, 1.0]
    }
}
```

**Glfw API:** `init`, `terminate`, `createWindow(w, h, title)`, `destroyWindow`, `windowShouldClose`, `pollEvents`, `swapBuffers`, `makeContextCurrent`, `getTime`, `getKey(win, "W"/"ESCAPE"/"SPACE")`, `getMousePos`, `getFramebufferSize`, `getMouseButton(win, "LEFT")`.


**Mouse + keyboard callbacks** — register a Nova lambda/function, events fire during `Glfw.pollEvents()`:

- `Glfw.setKeyCallback(win, (key, action) => {...})` — key is `"W"/"ESCAPE"/"SPACE"...`, action is `"press"/"release"/"repeat"`
- `Glfw.setCharCallback(win, (ch, code) => {...})` — typed characters
- `Glfw.setMouseButtonCallback(win, (button, action, x, y) => {...})` — button `"LEFT"/"RIGHT"/"MIDDLE"`
- `Glfw.setCursorPosCallback(win, (x, y) => {...})` — mouse movement
- `Glfw.setCursorEnterCallback(win, (entered) => {...})` — cursor entered/left
- `Glfw.setScrollCallback(win, (dx, dy) => {...})` — mouse wheel
- `Glfw.setWindowCloseCallback(win, () => {...})`, `Glfw.setWindowFocusCallback(win, (focused) => {...})`

Shorthand: `window.onKey(fn)`, `window.onChar(fn)`, `window.onMouseButton(fn)`, `window.onMouseMove(fn)`, `window.onMouseEnter(fn)`, `window.onScroll(fn)`, `window.onClose(fn)`, `window.onFocus(fn)` (one handler per event type, last wins; pass `null` to unregister). Polling still works: `getKey`, `getMouseButton`, `getMousePos`. For headless tests, `Glfw.injectKey/injectMouseMove/injectMouseButton/injectScroll/injectChar` fire synthetic events through the same queue.

**Gl API:** constants (`COLOR_BUFFER_BIT`, `TRIANGLES`, `ARRAY_BUFFER`, `STATIC_DRAW`, `VERTEX_SHADER`, ...) and functions: `glClearColor/glClear/glViewport`, `glGenBuffers/glBindBuffer/glBufferData`, `glGenVertexArrays/glBindVertexArray/glEnableVertexAttribArray/glVertexAttribPointer`, `glCreateShader/glShaderSource/glCompileShader/glGetShaderiv/glGetShaderInfoLog`, `glCreateProgram/glAttachShader/glLinkProgram/glGetProgramiv/glUseProgram`, `glGetUniformLocation/glUniform1f..4f/glUniformMatrix4fv`, `glDrawArrays/glDrawElements`.

**Shader API:** `Shader.load(vs, fs)`, `.use()`, `.setFloat/.setInt/.setBool/.setVec2/.setVec3/.setVec4/.setMat4(name, value)`.

**GLSL subset (CPU backend):** `void main()`, `uniform/in/out` decls, `gl_Position`, `gl_FragColor`/`out vec4`, vec2/3/4 constructors, swizzles (`.xy`, `.xyz`, `.w`), arithmetic, comparisons, ternary, simple `if/else`, built-ins `sin/cos/min/max/clamp/mix/length/dot/normalize`, varying interpolation across triangles. The same GLSL source is compiled on a real GL context when a window exists; unsupported constructs degrade gracefully rather than crashing.

> The pixel buffer mirrors every draw, so `readPixel` works identically on all backends — handy for tests and headless rendering.
## Honest limitations

Nova is an **interpreter**, not a native compiler — so it feels like C#/
Java at runtime speed, not true C++ native speed. Pointers are safe
references (no raw memory / manual frees), and the type system is
lightweight (declarations are checked loosely). It's designed for
learning and prototyping how a "best of all three" language could look.
