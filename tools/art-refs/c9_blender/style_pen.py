"""c11 그림체 키트 pen — 펜 · 흑연 다크 판타지 삽화 (Berserk · Ian Miller · Fighting Fantasy).

Blender 는 '값'만 그린다. 색을 칠하지 않고 세 통로에 정보를 실어 보낸다:
- R = Freestyle 펜 선 (빨강으로 그림 -> 후처리가 선 덮임으로 읽음)
- G = 밝기 (재질 밝기 x 해 x 가림(AO) x 그림자 x 결 잡음)
- B = 표지: 0 보통 · 0.25 마른 피(세피아) · 0.5 먹 채움 · 1 종이 흰 점(눈빛)
후처리(style_pen_post)가 밝기를 펜 해칭 · 교차 해칭 · 흑연 문지름 · 먹 튐으로 바꾼다.

알아보는 점
- 회색조만 (마른 피 갈색 한 점)
- 형태를 따라가는 가는 해칭 다발 + 가장 어두운 데 교차 해칭, 흑연 번짐
- 가늘고 떨리는 윤곽선 (굵은 스티커 테 없음)
- 앙상하고 섬뜩한 형태: 드러난 뼈 · 너무 많은 이빨 · 눈 · 녹슨 톱날 · 넝마
"""
import bpy, math, colorsys, os
from mathutils import Vector
import rig
from rig import _nodes, _m, hex3, _MATS

# 몸처럼 둥글게 다듬을 재질 (Subdivision + 매끈 음영)
SOFT = set()

VIS = True
BOARD = os.environ.get('C11_CUT') == 'board'   # c11 판 컷
# 해: 카메라 기준 왼쪽 위에서 비스듬히 (앞에서 덜 비춰 그늘 · 반그늘이 넓게 = 해칭 거리가 생김)
L_PEN = Vector((-0.85, 0.95, 0.38)).normalized()
FLAG = {'blood': 0.25, 'ink': 0.5, 'ground': 0.75, 'white': 1.0}


def _lum(h):
    r, g, b = hex3(h) if isinstance(h, str) else h
    return 0.3 * r + 0.59 * g + 0.11 * b


def _noise(N, L, tc, scale, detail=4.0, rough=0.6, dist=0.0):
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nz.inputs['Roughness'].default_value = rough
    if 'Distortion' in nz.inputs:
        nz.inputs['Distortion'].default_value = dist
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    return nz.outputs['Fac']


def toon(name, base, *a, kind=None, flag=0.0, soft=False, tex=1.0, ao=True, spec=0.0, rad=None, band=True, **kw):
    """값 재질. kind: metal(녹 얼룩) · fur(결 줄) · bone(잔 얼룩) · leather(갈라짐) · cloth · flesh."""
    if name in _MATS:
        return _MATS[name]
    if isinstance(flag, str):
        flag = FLAG[flag]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    alb = _lum(base)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    # 빛: 바닥 0.08 + 해
    light = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bw.outputs[0], 0.92), 0.08)
    if ao:
        aon = N.new('ShaderNodeAmbientOcclusion')
        aon.inputs['Distance'].default_value = 0.18
        aon.samples = 8
        light = _m(N, L, 'MULTIPLY', light, _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', aon.outputs['AO'], 0.45), 0.55))
    v = _m(N, L, 'MULTIPLY', light, alb)
    tc = N.new('ShaderNodeTexCoord')
    if kind and tex > 0:
        if kind == 'metal':
            # 녹 얼룩 (큰 덩어리) + 잔 구멍
            f = _noise(N, L, tc, 3.5, 8.0, 0.7)
            blot = _m(N, L, 'MULTIPLY', _m(N, L, 'MAXIMUM', _m(N, L, 'SUBTRACT', f, 0.5), 0.0), 2.2 * tex)
            p = _noise(N, L, tc, 40.0, 2.0, 0.5)
            pit = _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', p, 0.66), 0.35 * tex)
            k = _m(N, L, 'MINIMUM', _m(N, L, 'ADD', blot, pit), 0.7)
        elif kind == 'fur':
            # 털 결: 늘인 잡음 줄
            mp = N.new('ShaderNodeMapping')
            mp.inputs['Scale'].default_value = (2.0, 2.0, 14.0)
            L.new(tc.outputs['Object'], mp.inputs['Vector'])
            nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5.0
            nz.inputs['Detail'].default_value = 6.0
            L.new(mp.outputs[0], nz.inputs['Vector'])
            k = _m(N, L, 'MULTIPLY', _m(N, L, 'MAXIMUM', _m(N, L, 'SUBTRACT', nz.outputs['Fac'], 0.45), 0.0), 1.6 * tex)
        elif kind == 'leather':
            vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'
            vo.inputs['Scale'].default_value = 14.0
            L.new(tc.outputs['Object'], vo.inputs['Vector'])
            k = _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', vo.outputs['Distance'], 0.06), 0.45 * tex)
        else:   # bone · cloth · flesh: 잔 얼룩
            f = _noise(N, L, tc, 6.0 if kind != 'cloth' else 9.0, 5.0, 0.65)
            k = _m(N, L, 'MULTIPLY', _m(N, L, 'MAXIMUM', _m(N, L, 'SUBTRACT', f, 0.52), 0.0), 1.4 * tex)
        v = _m(N, L, 'MULTIPLY', v, _m(N, L, 'SUBTRACT', 1.0, k))
    if rad:
        # 점 (x, z) 에서 멀수록 어둡게 (막 날개: 손목에서 뒷가장자리로)
        cx, cz, r0, r1, amt = rad
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
        dx = _m(N, L, 'SUBTRACT', sep.outputs[0], cx); dz = _m(N, L, 'SUBTRACT', sep.outputs[2], cz)
        dd = _m(N, L, 'SQRT', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', dx, dx), _m(N, L, 'MULTIPLY', dz, dz)))
        f = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', dd, r0), r1 - r0), 0.0), 1.0)
        v = _m(N, L, 'MULTIPLY', v, _m(N, L, 'SUBTRACT', 1.0, _m(N, L, 'MULTIPLY', f, amt)))
    if kind == 'metal' and band:
        # 쇠 비침 띠 (삽화식): 위를 보는 면은 하늘빛 밝게, 옆은 어두운 띠, 아래는 되비침
        gm = N.new('ShaderNodeNewGeometry')
        vt = N.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'
        vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
        L.new(gm.outputs['Normal'], vt.inputs[0])
        sp_ = N.new('ShaderNodeSeparateXYZ'); L.new(vt.outputs[0], sp_.inputs[0])
        rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'EASE'
        e = rp.color_ramp.elements
        e[0].position = 0.0; e[0].color = (0.75, 0.75, 0.75, 1)
        e[1].position = 0.42; e[1].color = (0.28, 0.28, 0.28, 1)
        e3 = e.new(0.62); e3.color = (0.55, 0.55, 0.55, 1)
        e4 = e.new(0.8); e4.color = (1.0, 1.0, 1.0, 1)
        # 카메라 공간 y (위) -1..1 -> 0..1
        L.new(_m(N, L, 'ADD', _m(N, L, 'MULTIPLY', sp_.outputs[1], 0.5), 0.5), rp.inputs[0])
        bwr = N.new('ShaderNodeRGBToBW'); L.new(rp.outputs[0], bwr.inputs[0])
        v = _m(N, L, 'MULTIPLY', v, _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bwr.outputs[0], 0.8), 0.35))
    if spec > 0:
        # 쇠 반짝: 날카로운 밝은 띠 (종이 흰색으로 남김)
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.25
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        gk = _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.45)
        v = _m(N, L, 'MINIMUM', _m(N, L, 'ADD', v, _m(N, L, 'MULTIPLY', gk, spec)), 1.0)
    cc = N.new('ShaderNodeCombineColor')
    cc.inputs[0].default_value = 0.0
    L.new(v, cc.inputs[1])
    cc.inputs[2].default_value = flag
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(cc.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    if soft:
        SOFT.add(name)
    _MATS[name] = m
    return m


def glow(name, color=None, core=None):
    """빛나는 것 = 종이 흰 점 (어두운 눈구멍 속 바늘 끝 빛)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = (0.0, 1.0, 1.0, 1.0)
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


finish_kw = {'no_outline': True}


def after_build(objs):
    SOFT_ = SOFT
    col = bpy.data.collections.get('noline') or bpy.data.collections.new('noline')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        if o.get('noline'):
            col.objects.link(o)
        mats = [s.name for s in o.data.materials if s]
        if mats and mats[0] in SOFT_:
            for p in o.data.polygons:
                p.use_smooth = True
            md = o.modifiers.new('sub', 'SUBSURF')
            md.levels = 2; md.render_levels = 2


def after_finish(cam):
    sc = bpy.context.scene
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = cam.rotation_quaternion.to_matrix() @ L_PEN
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    # 그림자 켜기 (날개 · 갈비 그늘이 몸에 떨어지게)
    for ld in bpy.data.lights:
        ld.use_shadow = True
        ld.angle = math.radians(2.0)
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(118)
    fs.use_culling = False
    fs.use_smoothness = True
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)

    def lineset(name, thick, sil):
        ls = fs.linesets.new(name)
        ls.select_by_visibility = VIS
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
        # 끝이 가늘어지는 획
        tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE')
        tm.mapping = 'CURVE'
        cv = tm.curve
        pts = cv.curves[0].points
        pts[0].location = (0.0, 0.15); pts[1].location = (1.0, 0.2)
        pts.new(0.25, 0.9); pts.new(0.7, 1.0)
        cv.update()
        tm.blend = 'MULTIPLY'
        # 떨리는 굵기
        nm = st.thickness_modifiers.new('jit', 'NOISE')
        nm.amplitude = thick * 0.4; nm.period = 9.0; nm.blend = 'ADD'
        # 획 끝이 조금 넘치게 + 떨림
        bs = st.geometry_modifiers.new('over', 'BACKBONE_STRETCHER'); bs.backbone_length = 5.0
        gm = st.geometry_modifiers.new('wob', 'PERLIN_NOISE_1D'); gm.frequency = 9.0; gm.amplitude = 1.3
        # 긴 획을 끊어 여러 번 그은 듯
        st.use_split_length = True; st.split_length = 150.0
        st.use_length_min = True; st.length_min = 6.0
        return ls

    if BOARD:
        # 판 컷 (28px 받침): 굵은 펜 윤곽, 잔 주름 선은 짧은 건 버림
        lineset('contour', 9.5, True)
        cr = lineset('crease', 4.2, False)
        cr.linestyle.length_min = 30.0
    else:
        lineset('contour', 3.4, True)
        lineset('crease', 1.7, False)
