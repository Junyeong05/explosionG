"""Blender 안에서 돌림: 무기들을 렌더해 raw PNG 로 저장.

  blender.exe -b --factory-startup -P render_all.py -- [--raw DIR] [--res 1024] [id ...]

id 를 안 주면 20개 전부. 다듬기(자르기 · 256 줄이기 · 대조표)는 post.py (시스템 파이썬).
"""
import sys, os, time, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig, weapons, glob
importlib.reload(rig); importlib.reload(weapons)
# 묶음 파일 weapons_<묶음>.py 의 WEAPONS 도 합친다 (12-04 시작 무기 26 부터)
for _f in sorted(glob.glob(os.path.join(HERE, 'weapons_*.py'))):
    _m = importlib.import_module(os.path.basename(_f)[:-3])
    importlib.reload(_m)
    weapons.WEAPONS.update(_m.WEAPONS)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
import tempfile
raw = os.path.join(tempfile.gettempdir(), 'c9_blender', 'raw')
res = 1024
ids = []
style = None
i = 0
while i < len(argv):
    if argv[i] == '--raw':
        raw = argv[i + 1]; i += 2
    elif argv[i] == '--style':
        style = argv[i + 1]; i += 2
    elif argv[i] == '--res':
        res = int(argv[i + 1]); i += 2
    else:
        ids.append(argv[i]); i += 1
ids = ids or list(weapons.WEAPONS)
# c10 그림체 키트: style_<키>.py (rig.STYLE) + 샘플 모델 samples_<키>.py 의 WEAPONS 도 합침
if style:
    rig.STYLE = importlib.import_module('style_' + style)
    importlib.reload(rig.STYLE)
    try:
        _sm = importlib.import_module('samples_' + style)
        importlib.reload(_sm)
        weapons.WEAPONS.update(_sm.WEAPONS)
    except ModuleNotFoundError:
        pass
os.makedirs(raw, exist_ok=True)

for wid in ids:
    t = time.time()
    build, view, oc, *rest = weapons.WEAPONS[wid]
    rig.clear_scene()
    rig.setup_scene(res)
    build()
    rig.finish(view=view, outline=oc, res=res, tilt=rest[0] if rest else 0.0)
    rig.render(os.path.join(raw, wid + '.png'))
    print(f'@@ {wid} {time.time() - t:.1f}s', flush=True)
