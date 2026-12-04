"""한 번에: Blender 렌더 -> 다듬기 -> 대조표.

  py -3 -I run.py [--blender PATH] [--work DIR] [--final] [id ...]

--work : raw 렌더 · 대조표를 둘 곳 (기본: 임시 폴더/c9_blender)
--final: 다듬은 PNG 를 docs/design/concept-art/c9/blender/ 에도 씀
BLENDER 환경변수나 --blender 로 blender.exe 경로.
"""
import os, sys, subprocess, argparse, time, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'docs', 'design', 'concept-art', 'c9', 'blender'))

ap = argparse.ArgumentParser()
ap.add_argument('--blender', default=os.environ.get('BLENDER', 'blender'))
ap.add_argument('--work', default=os.path.join(tempfile.gettempdir(), 'c9_blender'))
ap.add_argument('--final', action='store_true')
ap.add_argument('--style', help='c10 그림체 키트 키 (style_<키>.py). --final 이면 c10/<키>/ 에 씀')
ap.add_argument('--set', default='c10', help='--style 결과 폴더 (c10 · c11 …)')
ap.add_argument('ids', nargs='*')
a = ap.parse_args()
if a.style:
    FINAL = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'docs', 'design', 'concept-art', a.set, a.style))
sty = ['--style', a.style] if a.style else []

raw = os.path.join(a.work, 'raw')
out = os.path.join(a.work, 'out')
t = time.time()
p = subprocess.run([a.blender, '-b', '--factory-startup', '-P', os.path.join(HERE, 'render_all.py'), '--',
                    '--raw', raw] + sty + a.ids, capture_output=True, text=True, encoding='utf-8', errors='replace')
for line in p.stdout.splitlines():
    if line.startswith('@@') or 'Error' in line or 'Traceback' in line or line.startswith('  File'):
        print(line)
if p.returncode or 'Traceback' in p.stdout + p.stderr:
    print((p.stdout + p.stderr)[-3000:]); sys.exit(1)
print(f'render {time.time() - t:.1f}s')
post = [sys.executable, '-I', os.path.join(HERE, 'post.py'), '--raw', raw, '--out', out,
        '--sheet', os.path.join(a.work, 'sheet.png')] + sty + a.ids
subprocess.run(post, check=True)
if a.final:
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'post.py'), '--raw', raw, '--out', FINAL] + sty + a.ids,
                   check=True)
    print('final ->', FINAL)
