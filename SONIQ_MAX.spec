# -*- mode: python ; coding: utf-8 -*-
import os

from PyInstaller.utils.hooks import collect_all

datas = [('soniq_icon.ico', '.')]
if os.path.isfile('custom_category_map.csv'):
    datas.append(('custom_category_map.csv', '.'))
if os.path.isfile('vst/bin/SoniqVSTPlugin.dll'):
    datas.append(('vst/bin/SoniqVSTPlugin.dll', 'vst/bin'))
if os.path.isfile('vst/bin/SoniqMaxDSP.dll'):
    datas.append(('vst/bin/SoniqMaxDSP.dll', 'vst/bin'))

binaries = []
hiddenimports = []
tmp_ret = collect_all('customtkinter')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('pystray')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('pycaw')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('comtypes')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('soundcard')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('sounddevice')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('numpy')
datas += [d for d in tmp_ret[0] if '\\tests\\' not in d[0] and '/tests/' not in d[0]]
binaries += tmp_ret[1]
hiddenimports += [
    m for m in tmp_ret[2]
    if not m.startswith(('numpy.testing', 'numpy.tests', 'numpy.f2py', 'numpy.distutils'))
    and '.tests' not in m
]
hiddenimports += ['audio_bridge']



a = Analysis(
    ['app_desktop.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    excludes=[
        'torch', 'transformers', 'pandas', 'matplotlib', 'IPython', 'jupyter',
        'pyarrow', 'datasets', 'safetensors',
        'scipy', 'soundfile',
        'numpy.testing', 'numpy.tests', 'numpy.f2py', 'numpy.distutils',
        'pytest', 'test', 'unittest'
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SONIQ_MAX',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['soniq_icon.ico'],
    version='version_info.txt',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='SONIQ_MAX',
)

