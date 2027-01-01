# Nova IDE

An IntelliJ IDEA / PyCharm-style IDE for the Nova language, running in the browser.

## Start

```powershell
cd "E:\nova ide"
python backend/server.py 8791
# open http://127.0.0.1:8791/
```

## Layout

- **Top toolbar** — New file, Run (F5), run configuration (Main / Debug VM / Custom VM), Debug (Shift+F5), Stop, theme picker, theme editor, VM settings
- **Left tool window (Project)** — collapsible project tree of every file in the workspace; click to open in a tab
- **Center editor** — tabs, syntax-highlighted Nova code, line numbers (click a number to toggle a breakpoint), breadcrumbs, cursor position
- **Bottom tool windows** — Run output, Debug (Variables / Call Stack / Watches / Breakpoints), Problems, Output log
- **Right tool window** — Structure (classes/functions in the current file) and VM parameters
- **Debug toolbar** — Resume (F9), Step Over (F8), Step Into (F7), Step Out (Shift+F8), Stop (Shift+F5); shown while debugging
- **Status bar** — branch, Ln/Col, encoding, indent, theme, VM options, problem count

## Themes

Built-in: Darcula, Dracula, One Dark, Light, Solarized Dark, High Contrast, Monokai.
Palette button opens the **theme editor**: pick any color (background, panel, foreground, keywords, strings, numbers, comments, classes, functions, accent), Apply, and Export JSON. Custom themes + VM settings persist in localStorage.

## Debugger & VM parameters

VM settings (gear button, or the VM tab on the right) mirror IntelliJ's Run/Debug configuration:

- VM options string (e.g. `-Xmx512m -Xms64m`) — shown in the status bar and debug console header
- Heap max (MB), stack frames, debug port (5005), debugger engine (Nova VM / JDWP), suspend-on-start, trace execution, strict types

Set a breakpoint by clicking a line number in the gutter, then **Debug**. The Nova VM pauses, shows variables and the call stack, and lets you step over/into/out. Trace mode prints each executed statement to the debug output. Note: the current VM pauses at statement granularity (the interpreter has no source-line mapping yet), so variables/stack reflect the live frame at pause/step points.

## Files

- `index.html`, `ide.css`, `ide.js` — the IDE frontend
- `backend/server.py` — stdlib HTTP server: `/api/files`, `/api/file`, `/api/run`, `/api/debug/start`, `/api/debug/step`
- `nova_lang/` — the Nova interpreter (lexer/parser/interpreter), with debug hooks (`debug_config`, `_dbg_hit`, `_dbg_snapshot`)
- `examples/` — 21 runnable Nova programs
