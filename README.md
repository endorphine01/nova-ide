<div align="center">

![Nova IDE](nova_icon.png)

# Nova IDE

**A JetBrains-style code editor for the Nova programming language — C++ power, C# features, Java simplicity.**

Run, debug, theme, and export Nova programs to `.exe` / `.dll` — with native memory access,
GPU kernels, GLFW/OpenGL/GLSL, and Discord Rich Presence built in.

[Language examples](examples/) · [Build / export](#build--export-programs) · [Discord RPC](#discord-rich-presence) · [License](LICENSE)

</div>

---

## ✨ Highlights

- **JetBrains New UI layout** — slim top bar, left/right tool-window stripes, floating near-black panels, compact spacing
- **Full editor** — tabs, syntax highlighting, breakpoints (click a line number), breadcrumbs, Structure pane
- **Debugger** — Resume / Step Over / Step Into / Step Out, variables, call stack, watches, breakpoints
- **Run configurations** — VM options (`-Xmx512m -Xms64m`), heap, stack frames, debug port, suspend-on-start, trace, strict types
- **Themes** — Darcula, Dracula, One Dark, Light, Solarized Dark, High Contrast, Monokai, plus a custom theme editor with JSON export
- **Search Everywhere** — one popup for files, classes, symbols, actions and text (`Ctrl+Shift+F` style tabs)
- **Git tool window** — status, stage/unstage, commit, branch switching, fetch/pull/push, project-tree status colors
- **Console** — toggleable bottom console (`Ctrl+\``) with a `nova>` prompt that runs snippets
- **Build ▸ .exe / .dll** — export the current program as a standalone Windows executable or DLL
- **Discord Rich Presence** — shows `Coding in Nova IDE` + your current file + elapsed timer (optional, off by default)
- **Resizable panels** — drag panel edges; sizes persist between sessions
- **Segmented status bar** — branch, Ln/Col, encoding, indent, theme, VM options, problem count

## 🚀 Quick start

### Option A — ready-made exe (Windows)

Download `NovaIDE.exe` from [Releases](../../releases) and double-click it — no Python needed.
It opens as a native, maximized window (no console window).

> Tip: create a Desktop shortcut to the exe for a single taskbar icon.

### Option B — run from source

Requires **Python 3.10+** (Windows: `python` or `py`).

```powershell
git clone https://github.com/endorphine01/nova-ide.git
cd nova-ide
python backend/server.py 8791
# open http://127.0.0.1:8791/
```

To launch the windowed desktop app instead of a browser tab:

```powershell
python ide_app.py
```

## 🗣️ The Nova language

Nova blends the best of three languages into one easy syntax:

| From | Nova gets |
|---|---|
| **C++** | Typed functions, `ref`/`out` params, pointers & pointer arithmetic, `unsafe` blocks, `Memory.*` raw heap, operator overloading, hex/binary literals, casts |
| **C#** | Lambdas `x => x * 2`, LINQ-style `map` / `filter` / `reduce` / `find` / `any` / `all` / `sort`, pipeline `\|>`, interpolated strings `$"..."`, generics, `async`/`await` |
| **Java** | `public class`, `extends`/`implements`, interfaces, constructors, `super`, `this`, `toString()`, typed arrays `int[]`, `public static void main(String[] args)` |

Both the Java-style and the classic `fn` syntax work side by side.

```nova
public class Main {
    private void greet(String name) {
        print($"Hello, {name}!");
    }
    public static void main(String[] args) {
        Main m = new Main();
        m.greet("Nova");
    }
}
```

### Command line

```sh
python -m nova_lang run examples/hello.nova
python -m nova_lang repl            # interactive playground
python -m nova_lang check file.nova # parse-check only
python -m nova_lang compile file.nova --exe   # standalone bundle / .exe
```

### Standout features

- **Raw memory (C++ level):** typed pointers (`int*`, `float*`, `byte*`, …), `Memory.alloc*`,
  `readInt`/`writeInt`/`memset`/`memcpy`, plus native calls via `loadLibrary` / `callNative`
- **Process memory toolkit:** `findProcess`, `moduleBase`, `readPtr`, `readChain`,
  `scanMemory`/`findPattern`, `dumpMemory`, remote alloc/protect — see `examples/process_memory.nova`
- **GPU compute kernels:** `kernel void Add(...)`, `threadId()`, `GpuBuffer`, `.launch(...)`
  (simulated device — CPU-backed, great for learning/parallel algorithms)
- **2D render library:** `Render.canvas(w, h)`, `rect`, `roundRect`/`roundedRect`, `circle`, `ellipse`, `ring`,
  `line`, `polyline`, `polygon`, `triangle`, `arc`, gradients, `save("out.png")` to PNG — see `examples/render.nova`.
  On Windows, Run opens the drawing in its own native window (press `Esc` to close). Auto-created
  canvases crop to the drawn content, so a 20 x 20 rect opens an exact 20 x 20 window and a
  40 x 20 rect opens a 40 x 20 window. Add a 6th argument to make the window resizable:
  `Render.rect(2, 2, 40, 20, "#ff0000", true)` (`false` is the default).
  Colors accept names (`"red"`), hex (`"#ff0000"`, `"ff0000"`, `"0xff0000"`, `0xFF0000`,
  `0xFF0000FF`), `rgb(...)`, and lists.
- **Built-in math:** `sin`/`cos`/`tan`/`log`/`sqrt`/`gcd`/... as globals and `Math.*`, with IDE completion
- **GLFW + OpenGL + GLSL:** real `glfw3.dll` if present, a native Win32/OpenGL window on Windows,
  and an always-available offscreen framebuffer with a CPU GLSL subset — plus keyboard/mouse callbacks.
  See `examples/glfw_triangle.nova`, `examples/glsl_shader.nova`, `examples/glfw_callbacks.nova`

Runnable examples live in [`examples/`](examples/) — start with `hello.nova`, `java_style.nova`,
`linq.nova`, `memory.nova`, `gpu.nova`, and `process_memory.nova`.

## ⌨️ IDE guide

| Action | Shortcut / where |
|---|---|
| Run | `F5` or the green ▶ in the top bar |
| Debug | `Shift+F5` or the orange bug button |
| Toggle console | `Ctrl+\`` or click the active Console tab |
| Search Everywhere | Search icon in the top bar |
| Breakpoint | Click a line number in the editor gutter |
| Step while debugging | `F9` resume · `F8` over · `F7` into · `Shift+F8` out |
| Settings | Gear button — VM/debugger options **and** Discord RPC |

**Layout:** top toolbar (New / Run config / Run / Debug / Build), Project tree + Git on the left,
editor in the center, Run/Debug/Problems/Output/Console/Git at the bottom, Structure + VM on the right.

**Hover tooltips** appear after ~1 second on toolbar icons (e.g. `Debug 'Main'  Shift+F9`) —
fully custom dark tooltips, never the plain browser ones.

## 🎨 Themes

Built-in: **Darcula, Dracula, One Dark, Light, Solarized Dark, High Contrast, Monokai**.
The palette button opens the theme editor — pick any color (background, panel, foreground,
keywords, strings, numbers, comments, classes, functions, accent), Apply, and export as JSON.
Custom themes and VM settings persist in `localStorage`.

## 💬 Discord Rich Presence

Optional. To show a card like *"Coding in Nova IDE · hello.nova · 4:20:46"* on your Discord profile:

1. Create an app at [discord.com/developers/applications](https://discord.com/developers/applications) and copy its **Application ID** (Rich Presence does **not** need a client secret).
2. Optional artwork: in the app's **Rich Presence → Artwork**, upload [`nova_logo.png`](discord_assets/nova_logo.png) as key `nova_logo` and [`nova_icon.png`](discord_assets/nova_icon.png) as key `nova_icon` (ready-made 512×512 files are in `discord_assets/`).
3. In Nova IDE: gear button → **Discord Rich Presence** → tick **Enable Discord RPC**, paste the Application ID, and press **OK**.

Defaults: details `Coding in Nova IDE`, state `{file}` (your current file name, updated live when you switch files). All texts, image keys, and buttons are editable in Settings.

## 🔨 Build / export programs

Top bar **Build ▾**:

- **Build .exe** — bundles the Nova runtime + your program into one standalone executable (via PyInstaller)
- **Build .dll** — native C++ wrapper exporting `nova_bundle()` / `nova_version()`; needs MSVC Build Tools or MinGW (`cl`/`gcc`/`clang`) on `PATH`

Output lands in `build_export/` next to the IDE.

### Building NovaIDE.exe yourself

```powershell
pyinstaller --noconfirm --onefile --windowed --name NovaIDE --icon nova.ico `
  --add-data "index.html;." --add-data "ide.css;." --add-data "ide.js;." `
  --add-data "nova.ico;." --add-data "nova_fonts;nova_fonts" `
  --add-data "nova_icons;nova_icons" --add-data "examples;examples" `
  --add-data "backend;backend" `
  --hidden-import backend.server --collect-submodules nova_lang `
  --collect-submodules webview ide_app.py
```

The exe opens a native pywebview window; if pywebview is unavailable it falls back to your default browser.

## 🗂️ Project structure

```
nova-ide/
├── index.html / ide.css / ide.js   # IDE frontend (JetBrains New UI)
├── ide_app.py                      # windowed desktop entrypoint (pywebview)
├── backend/server.py               # stdlib HTTP backend (/api/run, /api/debug, /api/git, /api/build, /api/rpc, …)
├── nova_lang/                      # lexer, parser, interpreter, compiler
├── examples/                       # 22 runnable .nova programs
├── nova_fonts/                     # Nova Mono / Nova Sans (OFL)
├── nova_icons/                     # Google Material Symbols (bundled)
├── discord_assets/                 # ready-to-upload Rich Presence artwork
└── dist/                           # built NovaIDE.exe (when built locally)
```

## 📜 License

Apache License 2.0 — see [LICENSE](LICENSE).

Fonts: Nova Mono / Nova Sans are OFL-licensed builds (see `nova_fonts/`). Icons: Google Material Symbols.
JetBrains UI is re-created from scratch — no proprietary JetBrains assets are included.