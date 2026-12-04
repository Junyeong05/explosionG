# c11 문화권 그림체 비교 페이지: py -3 -I tools/art-refs/c11_page/build.py → docs/design/concept-art/c11/index.html
# 그림: docs/design/concept-art/c11/<키>/arm_*.png (c9_blender/run.py --style <키> --set c11 --final)
import base64, io, json, os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ART = os.path.join(ROOT, 'docs', 'design', 'concept-art')
OUT = os.path.join(ART, 'c11', 'index.html')
IDS = ['arm_dragon', 'arm_su_wolf', 'arm_pistol']

TRADS = [
    ('ukiyo', 'UKIYO-E', '우키요에 목판화',
     '에도 시대 목판화 (쿠니요시 · 호쿠사이). 판으로 찍은 평면 색, 붓 같은 굵기 변하는 먹선, 물결 · 비늘 무늬.',
     '쪽빛 · 주홍 · 황토 평면 색, 굵기 변하는 먹 윤곽, 무늬 채움, 종이 결'),
    ('sumi', 'SUMI-E', '수묵화',
     '먹 하나로 농담만 써서 그리는 동양화. 마른 붓 자국 · 번짐, 빨간 낙관 하나.',
     '먹 농담 · 마른 붓 · 번짐, 한지 조각 위에, 빨간 낙관'),
    ('dancheong', 'DANCHEONG', '단청 · 민화',
     '절 천장 · 민화의 오방색. 검은 바탕에 녹청 · 주홍 · 군청, 흰 선으로 테를 그어 또렷하게.',
     '녹청 · 주홍 · 군청 + 흰 테 선, 비늘 · 구름 무늬, 칠한 나무 결'),
    ('oil', 'FANTASY OIL', '서양 판타지 유화',
     '고전 D&D · 매직 카드 그림. 선 없이 빛으로 형태를 만들고, 붓 자국이 남은 유화.',
     '선 없음, 따뜻한 빛 + 역광 테, 붓 자국 · 캔버스 결, 뿔 · 날개 · 가시'),
    ('pen', 'PEN · GRAPHITE', '펜 · 흑연 다크 판타지',
     '흑백 펜 해칭과 연필 번짐 (베르세르크 · 옛 게임북 삽화). 앙상하고 기괴한 생김새.',
     '흑백만, 가는 펜 해칭 · 교차 해칭, 연필 번짐, 먹 튄 자국'),
    ('greek', 'BLACK-FIGURE', '그리스 흑회식 도기',
     '고대 그리스 항아리 그림. 주황 흙 위에 검은 옆모습, 긁어 낸 가는 선으로 근육 · 비늘.',
     '깨진 도기 조각 위, 검은 옆모습 실루엣, 긁어 낸 주황 선, 미앤더 무늬'),
    ('glass', 'STAINED GLASS', '중세 스테인드글라스',
     '고딕 성당 창. 보석 색 유리 조각을 납선으로 이어 붙이고, 뒤에서 빛이 비쳐 나와요.',
     '보석 색 유리 조각, 고른 납선, 뒤에서 비치는 빛, 문장(紋章) 짐승 자세'),
]


def pack(path):
    im = Image.open(path).convert('RGBA')
    k = 256 / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=88, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


trads = []
for key, tag, name, desc, cues in TRADS:
    icons = []
    for i in IDS:
        p = os.path.join(ART, 'c11', key, i + '.png')
        if os.path.exists(p):
            icons.append({'id': i, 'src': pack(p)})
    if icons:
        trads.append({'key': key, 'tag': tag, 'name': name, 'desc': desc, 'cues': cues, 'icons': icons})
before = []
for i, st in (('arm_pistol', 'ink'), ('arm_su_wolf', 'gothic')):
    p = os.path.join(ART, 'c10', st, i + '.png')
    if os.path.exists(p):
        before.append({'id': i, 'style': {'ink': '코믹 잉크', 'gothic': '다크 고딕'}[st], 'src': pack(p)})

tpl = open(os.path.join(HERE, 'tpl.html'), encoding='utf-8').read()
data = json.dumps({'trads': trads, 'before': before}, ensure_ascii=False).replace('<', '\\u003c')
html = tpl.replace('/*DATA*/null', data)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('trads', [t['key'] + ':' + str(len(t['icons'])) for t in trads], 'before', len(before), os.path.getsize(OUT), 'bytes')
