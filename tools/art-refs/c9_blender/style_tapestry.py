"""c12 그림체 키트: 바이외 태피스트리 자수 (tapestry) — 11세기 노르만 양모 자수.

알아보는 점
- 바탕은 표백 안 한 아마 천 (가는 평직 결), 그림은 양모 실 자수
- 채움은 '놓고 누르기' (laid and couched): 한 방향으로 길게 깐 실 + 그 위를 가로질러 누른 실 줄
- 윤곽 · 속 선은 줄기 땀 (stem stitch): 비스듬한 짧은 땀이 겹쳐 꼰 밧줄처럼
- 납작한 옆모습, 얼굴 · 손 · 하늘은 천 그대로 (윤곽만), 말 다리는 앞뒤 색이 다름
- 양모 여덟 빛깔 (바랜 테라코타 · 황토 · 올리브 · 세이지 · 회청 · 남 · 짙은 청록), 명암 없음
- 위아래 띠 (비스듬한 막대로 칸 나눔) · 라틴어 글귀 'HIC …' (카드 컷)
어두운 판과 떨어뜨리는 것은 공통 테가 아니라 천 조각 둘레 + 실 땀 테 (style_tapestry_post).

렌더는 키 색 평면 (명암 · 외곽선 없음). 키 색 -> 실 색 · 땀 종류는 WOOL 표 (후처리가 같은 표를 씀).
모델은 samples_tapestry.py: XZ 평면의 납작한 면 · 띠, 카메라 정옆 (0°, 0°).
"""
try:
    import bpy
    import rig
    from rig import _nodes, lin4, _MATS
except ImportError:          # 시스템 파이썬 (후처리가 WOOL 표만 읽음)
    bpy = None

# 이름: (렌더 키 색, 실 색, 땀)  — 땀: laid (놓고 누르기) · stem (줄기 땀) · linen (천 그대로)
WOOL = {
    'LINEN': ('#e2d6b8', '#e2d6b8', 'linen'),
    'TERRA': ('#a24a30', '#a14b31', 'laid'),     # 바랜 테라코타
    'OCHRE': ('#c69a48', '#c49a4c', 'laid'),     # 황토 · 담황
    'OLIVE': ('#7a7a3a', '#77783c', 'laid'),     # 올리브
    'SAGE':  ('#93a37f', '#94a37e', 'laid'),     # 세이지 (옅은 초록)
    'BLUE':  ('#5a7090', '#5d7290', 'laid'),     # 회청
    'NAVY':  ('#2f3a58', '#323d5a', 'laid'),     # 남
    'TEAL':  ('#3d5c55', '#3e5b53', 'laid'),     # 짙은 청록
    # 줄기 땀 (윤곽 · 속 선 · 글귀): 키는 채움과 안 겹치는 색
    'S_NAVY':  ('#ff00ff', '#232b42', 'stem'),
    'S_TERRA': ('#ff8000', '#8a3a25', 'stem'),
    'S_OLIVE': ('#80ff00', '#4f552a', 'stem'),
    'S_OCHRE': ('#ffff00', '#b88c3e', 'stem'),
    'S_TEAL':  ('#00ffff', '#2b463f', 'stem'),
    'S_BLUE':  ('#0080ff', '#4a6283', 'stem'),
}
K = {k: v[0] for k, v in WOOL.items()}     # 모델이 쓰는 키 색 (이름 -> hex)


def flat(hx):
    """그림자 · 빛 없는 평면 키 색."""
    key = 'tp_' + hx
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def toon(name, base, *a, **kw):
    # 자수에는 명암이 없다: c9 모델을 구워도 황토 실 채움으로
    return flat(K['OCHRE'])


def glow(name, color, core=None):
    return flat(K['TERRA'])


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    # 키 색을 섞지 않게 거의 계단 (후처리가 실 결 · 가장자리를 만든다)
    sc.render.filter_size = 0.35
