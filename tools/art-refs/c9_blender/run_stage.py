"""적 16 + 바닥 2: Blender 렌더 -> 다듬기 -> 대조표.

  set BLENDER=<blender.exe>
  py -3 -I run_stage.py --work DIR [--final] [id ...]

--final: docs/design/concept-art/c9/stage/ 에 tok_* · beast_* · bg_mid · bg_full · _sheet.png
"""
import os, sys, subprocess, argparse, time, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'docs', 'design', 'concept-art', 'c9', 'stage'))

ap = argparse.ArgumentParser()
ap.add_argument('--blender', default=os.environ.get('BLENDER', 'blender'))
ap.add_argument('--work', default=os.path.join(tempfile.gettempdir(), 'c9_stage'))
ap.add_argument('--final', action='store_true')
ap.add_argument('ids', nargs='*')
a = ap.parse_args()

raw = os.path.join(a.work, 'raw')
t = time.time()
p = subprocess.run([a.blender, '-b', '--factory-startup', '-P', os.path.join(HERE, 'render_stage.py'), '--',
                    '--raw', raw] + a.ids, capture_output=True, text=True, encoding='utf-8', errors='replace')
for line in p.stdout.splitlines():
    if line.startswith('@@') or 'Error' in line or 'Traceback' in line or line.startswith('  File'):
        print(line)
if p.returncode or 'Traceback' in p.stdout + p.stderr:
    print((p.stdout + p.stderr)[-3000:]); sys.exit(1)
print(f'render {time.time() - t:.1f}s')
out = FINAL if a.final else os.path.join(a.work, 'out')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'stage_post.py'), '--raw', raw, '--out', out,
                '--sheet', os.path.join(out, '_sheet.png')], check=True)
