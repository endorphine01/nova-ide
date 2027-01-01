# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = ['nova_lang', 'nova_lang.lexer', 'nova_lang.parser', 'nova_lang.interpreter', 'nova_lang.compiler', 'backend.server']
hiddenimports += collect_submodules('nova_lang')
hiddenimports += collect_submodules('webview')


a = Analysis(
    ['ide_app.py'],
    pathex=[],
    binaries=[],
    datas=[('index.html', '.'), ('ide.css', '.'), ('ide.js', '.'), ('nova.ico', '.'), ('nova_fonts', 'nova_fonts'), ('nova_icons', 'nova_icons'), ('examples', 'examples'), ('backend', 'backend')],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='NovaIDE',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['nova.ico'],
)
