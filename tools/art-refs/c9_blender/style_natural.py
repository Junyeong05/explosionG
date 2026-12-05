"""c12 그림체 키트 natural — 19세기 박물학 도판 (손으로 채색한 동판 조각).

알아보는 점
- 동판 조각선: 형태를 감싸며 도는 가늘고 고른 평행선 (어두울수록 굵어지고, 가장 어두운 데만 엇갈림 · 점각)
- 그 위 옅은 수채 (손 채색): 올리브 · 황토 · 녹청 · 갈색 · 주홍 몇 가지, 가장자리에 물감 고임
- 갈색 잉크의 가늘고 깔끔한 윤곽 (pen 처럼 떨리지 않음), 표본처럼 정면 · 옆 · 위 (그림 번호 · 학명)
- pen 과 다른 점: 회색 흑연 · 엉킨 해칭 · 먹 튐 없음. 고른 조각선 + 색 + 미색 종이

Blender 는 '값'만 그린다 (pen 과 같은 꼴, 통로만 다름):
- R = Freestyle 윤곽 (빨강으로 그림 -> 후처리가 덮임으로 읽음)
- G = 조각선 먹 (재질 셰이더가 물체 좌표 평행선을 어둠만큼 굵게 그림)
- B = 수채 물감 번호 (WASH 표, (번호 + 0.5) / len)
후처리(style_natural_post)가 종이 · 수채 · 잉크 색으로 바꾸고, 카드 컷은 도판 한 장 (판 자국 · 그림 번호 · 학명),
판 컷은 종이빛 오린 둘레.
"""
import bpy, math, os
from mathutils import Vector
import rig
from rig import _nodes, _m, _MATS

BOARD = os.environ.get('C11_CUT') == 'board'

# 수채 물감 (sRGB). 후처리도 같은 표를 쓴다 (style_natural_post.WASH 와 순서 같게)
WASH = ['none', 'olive', 'ochre', 'verdigris', 'sepia', 'carmine', 'slate', 'rose', 'umber', 'gamboge', 'rust',
        'bone', 'violet']
WI = {k: i for i, k in enumerate(WASH)}
# 아무 색 -> 가까운 물감 (c9 모델을 이 키트로 구울 때)
WASH_HEX = {'olive': '#8f9858', 'ochre': '#c99a4b', 'verdigris': '#5f9c8c', 'sepia': '#8b6a4a',
            'carmine': '#c0493a', 'slate': '#8a9bb0', 'rose': '#d79c86', 'umber': '#5e4535',
            'gamboge': '#dcc477', 'rust': '#c76a3a', 'bone': '#ece3cc', 'violet': '#8f7fb8'}

# 조각선 굵기: 화면을 가로지르는 선 수 (after_finish 에서 물체 크기로 정함)
LINES = 44 if BOARD else 92
_FREQ = []          # 재질마다 Value 노드 (선 빈도)
SOFT = set()
CAPTION = {}        # 카드 컷 쪽지 (학명 · 도판 번호): samples 가 build 안에서 정함
L_ENG = Vector((-0.6, 0.75, 0.9)).normalized()   # 빛: 왼쪽 위 (그늘이 오른쪽 아래로 넓게)


def caption(name, plate='', figs=None):
    CAPTION.clear()
    CAPTION.update(name=name, plate=plate, figs=figs or '')


def _nearest(hx):
    if isinstance(hx, str) and hx in WI:
        return hx
    r, g, b = rig.hex3(hx) if isinstance(hx, str) else hx
    best, bd = 'sepia', 9
    for k, h in WASH_HEX.items():
        R, G, B = rig.hex3(h)
        d = (r - R) ** 2 + (g - G) ** 2 + (b - B) ** 2
        if d < bd:
            best, bd = k, d
    return best


def _noise(N, L, vec, scale, detail=2.0):
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    L.new(vec, nz.inputs['Vector'])
    return nz.outputs['Fac']


def _lines(N, L, P, axis, freq, w, wob=0.35):
    """평행 조각선: P(물체 좌표) . axis * freq 의 줄, 굵기 w (0..1 = 줄 사이 덮임)."""
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'DOT_PRODUCT'
    L.new(P, vm.inputs[0]); vm.inputs[1].default_value = Vector(axis).normalized()
    u = _m(N, L, 'MULTIPLY', vm.outputs['Value'], freq)
    # 끌이 형태를 따라 살짝 휘는 결 (아주 느린 흔들림)
    u = _m(N, L, 'ADD', u, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', _noise(N, L, P, 1.6), 0.5), wob * 2))
    s = _m(N, L, 'MULTIPLY', _m(N, L, 'ABSOLUTE', _m(N, L, 'SUBTRACT', _m(N, L, 'FRACT', u), 0.5)), 2.0)
    # s: 줄 가운데 1, 사이 0. 덮임 = s > 1 - w (부드러운 가장자리)
    return _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', _m(N, L, 'DIVIDE', _m(N, L, 'ADD', _m(N, L, 'SUBTRACT', s, 1.0), w), 0.16), 0.0), 1.0)


def mat(name, wash='none', tone=0.75, axis=(0.55, 0.25, 1.0), axis2=(1.0, -0.2, -0.45), cross=0.62, stip=0.0,
        rim=0.30, soft=False, scales=None, ink=None, flat=0.0, split=()):
    """조각 + 수채 재질.
    wash : 물감 이름 (WASH) — 판 위 색
    tone : 조각가가 본 밝기 (1 흰 종이 · 0.3 짙은 갈색 몸). 어두울수록 조각선이 굵다
    axis : 조각선이 가로지르는 방향 (물체 좌표). 원통을 따라 axis 를 두면 둘레를 감는 고리가 된다
    cross: 이 어둠 위에서 둘째 방향 (axis2) 엇갈림
    stip : 반그늘 점각 세기 (버섯 갓 · 부드러운 살)
    scales: (크기) 비늘 무늬 (물고기, XZ 평면, +X 머리)
    ink  : 0..1 고정 먹 (눈 · 이빨 끝 같은 까만 칠)
    flat : 0..1 빛 대신 평평한 밝기 섞기 (날개 막처럼 얇은 것)
    split: [(물감, axis, 문턱), ...] P.axis > 문턱 인 곳은 그 물감 (물고기 붉은 배 · 짙은 등)
    """
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    code = (WI[_nearest(wash)] + 0.5) / len(WASH)
    if ink is not None:
        v = ink
        g = None
    else:
        dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
        s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
        bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
        lit = _m(N, L, 'MINIMUM', bw.outputs[0], 1.0)
        if flat:
            lit = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', lit, 1 - flat), 0.8 * flat)
        aon = N.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = 0.15; aon.samples = 8
        lit = _m(N, L, 'MULTIPLY', lit, _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', aon.outputs['AO'], 0.35), 0.65))
        # 어둠 = 빛이 덜 닿은 만큼 + 바탕이 짙은 만큼
        D = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 1.0, lit), 0.78), (1 - tone) * 0.55)
        # 윤곽 쪽 (비스듬한 면) 은 선이 짙어 둥글게 보임
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
        D = _m(N, L, 'ADD', D, _m(N, L, 'MULTIPLY', _m(N, L, 'POWER', lw.outputs['Facing'], 2.0), rim))
        tc = N.new('ShaderNodeTexCoord')
        P = tc.outputs['Object']
        fq = N.new('ShaderNodeValue'); fq.outputs[0].default_value = 30.0
        _FREQ.append(fq)
        F = fq.outputs[0]
        # 선 굵기: 어둠 0.18 아래는 종이 (빛 쪽은 비움), 위로 갈수록 굵게
        wv = _m(N, L, 'MULTIPLY', _m(N, L, 'MAXIMUM', _m(N, L, "SUBTRACT", D, 0.24), 0.0), 0.95)
        # 선마다 부풀고 가늘어지는 끌 자국
        sw = _m(N, L, 'ADD', 0.75, _m(N, L, 'MULTIPLY', _noise(N, L, P, 7.0, 1.0), 0.5))
        wv = _m(N, L, 'MULTIPLY', wv, sw)
        g = _lines(N, L, P, axis, F, _m(N, L, 'MINIMUM', wv, 0.78))
        if cross < 1.0:
            w2 = _m(N, L, 'MULTIPLY', _m(N, L, 'MAXIMUM', _m(N, L, 'SUBTRACT', D, cross), 0.0), 1.5)
            F2 = _m(N, L, 'MULTIPLY', F, 0.92)
            g = _m(N, L, 'MAXIMUM', g, _lines(N, L, P, axis2, F2, _m(N, L, 'MINIMUM', w2, 0.55), 0.2))
        if stip > 0:
            # 점각: 반그늘에 잔 점 (선 사이에)
            vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'
            L.new(P, vo.inputs['Vector'])
            L.new(_m(N, L, 'MULTIPLY', F, 1.25), vo.inputs['Scale'])
            mid = _m(N, L, 'MULTIPLY', _m(N, L, 'MAXIMUM', _m(N, L, 'SUBTRACT', D, 0.08), 0.0), stip)
            dot = _m(N, L, 'LESS_THAN', vo.outputs['Distance'], _m(N, L, 'MINIMUM', mid, 0.32))
            g = _m(N, L, 'MAXIMUM', g, dot)
        if scales:
            g = _m(N, L, 'MAXIMUM', g, _scales(N, L, P, scales, D))
        v = g
    cc = N.new('ShaderNodeCombineColor')
    cc.inputs[0].default_value = 0.0
    if isinstance(v, (int, float)):
        cc.inputs[1].default_value = v
    else:
        L.new(v, cc.inputs[1])
    if split:
        tc2 = N.new('ShaderNodeTexCoord')
        cv = code
        for wn, ax, thr in split:
            vm = N.new('ShaderNodeVectorMath'); vm.operation = 'DOT_PRODUCT'
            L.new(tc2.outputs['Object'], vm.inputs[0]); vm.inputs[1].default_value = Vector(ax).normalized()
            d = _m(N, L, 'ADD', vm.outputs['Value'], _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', _noise(N, L, tc2.outputs['Object'], 2.5, 3.0), 0.5), 0.16))
            k = _m(N, L, 'GREATER_THAN', d, thr)
            c2 = (WI[_nearest(wn)] + 0.5) / len(WASH)
            cv = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', cv, _m(N, L, 'SUBTRACT', 1.0, k)), _m(N, L, 'MULTIPLY', k, c2))
        L.new(cv, cc.inputs[2])
    else:
        cc.inputs[2].default_value = code
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(cc.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    if soft:
        SOFT.add(name)
    _MATS[name] = m
    return m


def _scales(N, L, P, s, D):
    """비늘: 열마다 반 칸 어긋난 활 (머리 쪽 +X 로 열림, 꼬리 쪽으로 볼록)."""
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(P, sep.inputs[0])
    a = _m(N, L, 'DIVIDE', sep.outputs[0], s)
    col = _m(N, L, 'FLOOR', a)
    zz = _m(N, L, 'ADD', _m(N, L, 'DIVIDE', sep.outputs[2], s * 0.9), _m(N, L, 'MULTIPLY', _m(N, L, 'MODULO', col, 2.0), 0.5))
    fz = _m(N, L, 'SUBTRACT', _m(N, L, 'FRACT', zz), 0.5)
    fx = _m(N, L, 'SUBTRACT', _m(N, L, 'FRACT', a), 1.0)
    d = _m(N, L, 'SQRT', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', fx, fx), _m(N, L, 'MULTIPLY', fz, fz)))
    lw = _m(N, L, 'ADD', 0.022, _m(N, L, 'MULTIPLY', D, 0.04))
    arc = _m(N, L, 'LESS_THAN', _m(N, L, 'ABSOLUTE', _m(N, L, 'SUBTRACT', d, 0.72)), lw)
    return arc


def toon(name, base, *a, **kw):
    """다른 모델 (c9 weapons) 을 이 키트로 구울 때: 색 -> 가까운 물감, 밝기 -> tone."""
    r, g, b = rig.hex3(base) if isinstance(base, str) else base
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    return mat(name, _nearest(base), tone=min(0.95, 0.35 + lum * 0.7))


def glow(name, color=None, core=None):
    return mat(name, 'gamboge', tone=1.0, cross=1.0)


finish_kw = {'no_outline': True}


def after_build(objs):
    col = bpy.data.collections.get('noline') or bpy.data.collections.new('noline')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        if o.get('noline'):
            col.objects.link(o)
        mats = [s.name for s in o.data.materials if s]
        if mats and mats[0] in SOFT:
            for p in o.data.polygons:
                p.use_smooth = True
            md = o.modifiers.new('sub', 'SUBSURF')
            md.levels = 2; md.render_levels = 2


def after_finish(cam):
    sc = bpy.context.scene
    # 선 빈도: 화면 긴 변에 LINES 줄
    fq = LINES / max(cam.data.ortho_scale, 1e-3)
    for n in _FREQ:
        try:
            n.outputs[0].default_value = fq
        except ReferenceError:
            pass
    _FREQ.clear()
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = cam.rotation_quaternion.to_matrix() @ L_ENG
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    for ld in bpy.data.lights:
        ld.use_shadow = True
        ld.angle = math.radians(3.0)
    sc.eevee.taa_render_samples = 32
    sc.render.filter_size = 1.0
    # 쪽지 (학명 · 도판 번호) 는 PNG 메타데이터 (Note) 로 후처리에 넘김
    sc.render.use_stamp = False
    sc.render.use_stamp_note = True
    sc.render.stamp_note_text = '|'.join((CAPTION.get('name', ''), CAPTION.get('plate', ''), CAPTION.get('figs', '')))
    CAPTION.clear()
    # Freestyle: 갈색 잉크의 가늘고 고른 윤곽 (떨림 없음, 끝만 살짝 가늘게)
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(125)
    fs.use_culling = False
    fs.use_smoothness = True
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)

    def lineset(name, thick, sil, lmin=4.0):
        ls = fs.linesets.new(name)
        ls.select_by_visibility = True
        ls.visibility = 'VISIBLE'
        ls.select_by_edge_types = True
        ls.select_silhouette = sil
        ls.select_border = sil
        ls.select_external_contour = sil
        ls.select_crease = not sil
        ls.select_material_boundary = not sil
        ls.select_by_collection = True
        ls.collection = bpy.data.collections['noline']
        ls.collection_negation = 'EXCLUSIVE'
        st = ls.linestyle
        st.color = (1.0, 0.0, 0.0)
        st.alpha = 1.0
        st.thickness = thick
        st.thickness_position = 'CENTER'
        st.caps = 'ROUND'
        st.chaining = 'PLAIN'
        st.use_same_object = True
        tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE')
        tm.mapping = 'CURVE'
        pts = tm.curve.curves[0].points
        pts[0].location = (0.0, 0.45); pts[1].location = (1.0, 0.45)
        pts.new(0.2, 1.0); pts.new(0.8, 1.0)
        tm.curve.update()
        tm.blend = 'MULTIPLY'
        st.use_length_min = True; st.length_min = lmin
        return ls

    if BOARD:
        lineset('contour', 10.0, True)
        lineset('crease', 4.0, False, lmin=40.0)
    else:
        lineset('contour', 3.6, True)
        lineset('crease', 1.8, False)
