# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for THE QUEST FOR YOU.
# Builds a single-file, double-click executable that bundles the code,
# the level data and all five provided music tracks.
#
#   pyinstaller TheQuestForYou.spec
#
# On Windows this produces  dist/TheQuestForYou.exe
# On Linux/macOS it produces dist/TheQuestForYou (used here to validate packaging).

block_cipher = None

datas = [
    ('assets/music/level1.mp3', 'assets/music'),
    ('assets/music/level2.mp3', 'assets/music'),
    ('assets/music/boss.mp3', 'assets/music'),
    ('assets/music/level3.mp3', 'assets/music'),
    ('assets/music/final_scene.mp3', 'assets/music'),
    ('levels/level1.json', 'levels'),
    ('levels/level2.json', 'levels'),
    ('levels/boss.json', 'levels'),
    ('levels/level3.json', 'levels'),
]

hiddenimports = [
    'settings', 'paths', 'sprites', 'game', 'audio', 'boss', 'enemy',
    'level', 'camera', 'particles', 'player', 'ui', 'save_system', 'selftest',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['numpy', 'PIL', 'tkinter'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TheQuestForYou',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # windowed: no console pops up on double-click
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
