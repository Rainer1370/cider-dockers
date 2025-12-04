# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

import os

name = f"cider"

main_window_handler_a = Analysis(
    ["cider/controller/main_window_handler.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)


migrator_a = Analysis(
    ["scripts/migrator.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

post_updater_a = Analysis(
    ["scripts/post_updater.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

MERGE( (main_window_handler_a, 'main_window_handler', 'main_window_handler'), (migrator_a, 'migrator', 'migrator'), ( post_updater_a, 'post_updater', 'post_updater' ) )

main_window_handler_pyz = PYZ(main_window_handler_a.pure)
migrator_pyz = PYZ(migrator_a.pure)
post_updater_pyz = PYZ(post_updater_a.pure)

exe = EXE(
    main_window_handler_pyz,
    main_window_handler_a.scripts,
    [],
    exclude_binaries=True,
    name=name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

exe_migrator = EXE(
    migrator_pyz,
    migrator_a.scripts,
    [],
    exclude_binaries=True,
    name="migrator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

exe_post_updater = EXE(
    post_updater_pyz,
    post_updater_a.scripts,
    [],
    exclude_binaries=True,
    name="post_updater",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    exe_migrator,
    exe_post_updater,
    main_window_handler_a.binaries + migrator_a.binaries + post_updater_a.binaries,
    main_window_handler_a.datas + migrator_a.datas + post_updater_a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=name,
)
