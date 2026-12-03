# 손으로 받은 AI 그림 가져오기: python -I tools/art-refs/c9_import.py <받은 폴더>
# arm_*.png 를 잘라 · 여백 3% · 긴 변 256 으로 c9/ai/ 에 (원본은 c9/ai/raw/, 저장소 밖)
import glob, os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from c9_ai import OUT, RAW, W, tidy

src = sys.argv[1]
os.makedirs(RAW, exist_ok=True)
n = 0
for p in sorted(glob.glob(os.path.join(src, 'arm_*.png'))):
    wid = os.path.basename(p)[:-4]
    if wid not in W:
        print('skip (모르는 이름)', wid)
        continue
    raw = os.path.join(RAW, wid + '.png')
    if os.path.exists(raw) and os.path.getmtime(raw) >= os.path.getmtime(p):
        continue
    shutil.copy2(p, raw)
    tidy(open(p, 'rb').read(), os.path.join(OUT, wid + '.png'))
    n += 1
    print('ok', wid)
print('imported', n)
