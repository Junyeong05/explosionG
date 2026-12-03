"""Blender 안에서 돌림: 적 16 + 바닥 2 를 raw PNG 로.

  blender.exe -b --factory-startup -P render_stage.py -- [--raw DIR] [--res 768] [id ...]

id: tok_<갈래> · beast_<갈래> · bg_mid · bg_full. 안 주면 전부. 다듬기는 stage_post.py.
"""
import sys, os, time, importlib, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig, enemies, stage_bg
importlib.reload(rig); importlib.reload(enemies); importlib.reload(stage_bg)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
raw = os.path.join(tempfile.gettempdir(), 'c9_stage', 'raw')
res = 768
ids = []
i = 0
while i < len(argv):
    if argv[i] == '--raw':
        raw = argv[i + 1]; i += 2
    elif argv[i] == '--res':
        res = int(argv[i + 1]); i += 2
    else:
        ids.append(argv[i]); i += 1
ids = ids or (list(enemies.ENEMIES) + list(stage_bg.BGS))
os.makedirs(raw, exist_ok=True)

for wid in ids:
    t = time.time()
    rig.clear_scene()
    if wid in stage_bg.BGS:
        stage_bg.BGS[wid]()
    else:
        build, view, oc, size = enemies.ENEMIES[wid]
        rig.setup_scene(res, samples=32)
        build()
        rig.finish(view=view, outline=oc, res=res)
    rig.render(os.path.join(raw, wid + '.png'))
    print(f'@@ {wid} {time.time() - t:.1f}s', flush=True)
