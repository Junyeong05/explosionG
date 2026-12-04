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
    ('flat', 'CLEAN ICON', '깔끔한 평면 아이콘',
     '무난하게 쓸 현대 게임 아이콘 결. 또렷한 면 서너 단, 빛 쪽 테 하나, 깊이에 따라 굵기가 바뀌는 가는 선.',
     '면 서너 단 + 날카로운 경계, 빛 쪽 하이라이트 테, 색 적게, 현대 · SF 기계에 강함'),
    ('pixel', '3D → PIXEL', '3D → 픽셀',
     '3D 를 작게 렌더해 픽셀로 (Dead Cells 방식). 작은 떼 · 레트로 무기에 무난하게.',
     '또렷한 픽셀 덩어리, 색상 옮겨 가는 명암, 1px 어두운 테'),
    ('gameicon', 'GAME ITEM ICON', '게임 아이템 아이콘',
     '디아블로 · 패스 오브 엑자일 · 하스스톤 같은 칠한 아이템 아이콘. 평면 아이콘보다 "게임" 쪽으로.',
     '원근 3/4 영웅 각도, 무채색 몸에 색 하나, 쇠 반짝 · 빛나는 심, 테 빛과 검은 후광'),
    ('noir', 'HARD SHADOW', '하드 섀도 코믹',
     '헬보이 (마이크 미뇰라) · Hades. 통짜 검은 그늘이 형태 절반을 먹고, 별색 하나만.',
     '검정 덩어리 + 빛 두 단, 별색 하나 (피 빨강 · 유황 노랑 · 유령 청록), 별색 역광 테'),
    ('poster', 'CONSTRUCTIVIST', '구성주의 포스터',
     '1920~40년대 선전 포스터. 빨강 · 검정 · 크림, 올려다보는 대각선 구도.',
     '잉크 넷 + 망점, 빨간 원 · 쐐기 · 빛줄기 위에, 판 어긋남'),
    ('popart', 'POP ART', '팝아트 망점',
     '리히텐슈타인 · 60년대 미국 전쟁 코믹 인쇄. 벤데이 점과 폭발 별.',
     '바랜 원색 셋 + 먹, 벤데이 점, 붓 먹선, 폭발 별 · 속도선'),
    ('blueprint', 'BLUEPRINT', '청사진 도면',
     '기계 설계 도면. 파란 청사진 종이 위 흰 선, 치수 · 지시선 · 빨간 연필 고침.',
     '청사진 종이 조각, 선 굵기 단계 · 점선, 치수 화살표 · 번호 동그라미, 기계에만'),
    ('codex', 'AZTEC CODEX', '아즈텍 코덱스',
     '아즈텍 · 믹스텍 그림책. 광물 안료 평면 색에 고른 검은 선, 깃털 뱀 · 해.',
     '청록 · 진사 빨강 · 황토 평면, 아몬드 눈 · 깃털 · 계단 무늬, 사슴 가죽 책 쪽'),
    ('egypt', 'EGYPTIAN', '이집트 벽화',
     '무덤 벽화 · 색칠한 부조. 옆모습, 흙 안료, 상형문자.',
     '석회 벽 조각 위, 이집트 파랑 · 황토 · 금, 색 블록 띠, 상형문자 줄'),
    ('nouveau', 'ART NOUVEAU', '아르누보',
     '무하 포스터 · 라리크 장신구. 채찍 곡선과 무늬 후광, 차분한 색에 금.',
     '갈색 손 선, S 자 채찍 곡선, 모자이크 후광, 세이지 · 장미 · 금'),
]
DEMO = [('arm_dragon', 'sumi'), ('arm_dragonling', 'pen'), ('arm_cows', 'dancheong'), ('arm_knight', 'oil'),
        ('arm_c_horses', 'greek'), ('arm_tsunami', 'ukiyo'), ('arm_su_unicorn', 'glass'), ('arm_c_bus', 'flat')]
ALIAS = {('pen', 'arm_dragonling'): 'arm_dragon'}   # 펜 비룡을 와이번으로


def pack(path):
    im = Image.open(path).convert('RGBA')
    k = 256 / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=88, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


import glob
MAP = json.load(open(os.path.join(HERE, 'style-map.json'), encoding='utf-8'))
names = {m['id']: m['name'] for m in MAP}
names.update({'arm_su_wolf': '늑대', 'arm_dragon': '드래곤', 'arm_pistol': '권총', 'arm_bomb_jp': '호로쿠 화약 폭탄',
              'arm_bull_kr': '황소', 'arm_satellite_laser': '위성 레이저', 'arm_satellite': '위성 레이저'})
trads = []
for key, tag, name, desc, cues in TRADS:
    fs = sorted(glob.glob(os.path.join(ART, 'c11', key, 'arm_*.png')))
    fs.sort(key=lambda f: (IDS.index(os.path.basename(f)[:-4]) if os.path.basename(f)[:-4] in IDS else 9, f))
    icons = [{'id': os.path.basename(f)[:-4], 'src': pack(f)} for f in fs]
    v1 = [{'id': os.path.basename(f)[:-4], 'src': pack(f)} for f in sorted(glob.glob(os.path.join(ART, 'c11', key + '_v1', 'arm_*.png')))]
    if icons:
        trads.append({'key': key, 'tag': tag, 'name': name, 'desc': desc, 'cues': cues, 'icons': icons, 'v1': v1})
demo = []
for i, st in DEMO:
    p = os.path.join(ART, 'c11', st, ALIAS.get((st, i), i) + '.png')
    if os.path.exists(p):
        demo.append({'id': i, 'style': st, 'name': names.get(i, i), 'src': pack(p)})
before = []
for i, st in (('arm_pistol', 'ink'), ('arm_su_wolf', 'gothic')):
    p = os.path.join(ART, 'c10', st, i + '.png')
    if os.path.exists(p):
        before.append({'id': i, 'style': {'ink': '코믹 잉크', 'gothic': '다크 고딕'}[st], 'src': pack(p)})

tpl = open(os.path.join(HERE, 'tpl.html'), encoding='utf-8').read()
data = json.dumps({'trads': trads, 'before': before, 'demo': demo, 'names': names, 'map': MAP, 'styleOrder': [t[0] for t in TRADS]}, ensure_ascii=False).replace('<', '\\u003c')
html = tpl.replace('/*DATA*/null', data)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('trads', [t['key'] + ':' + str(len(t['icons'])) + '/' + str(len(t['v1'])) for t in trads], 'demo', len(demo), os.path.getsize(OUT), 'bytes')
