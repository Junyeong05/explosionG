"""c11 그림체 키트 flat — 무난하고 쓸 만한 현대 게임 아이콘 삽화.

(Into the Breach 유닛 · Slay the Spire 유물 · 어른스러운 아이템 아이콘 결) 현대 · SF · 기계 무기를 넓게 받칠 기본 결.

알아보는 점
- 판판한 값 네 단 (깊은 그늘 · 그늘 · 바탕 · 밝음), 날카로운 경계. 그늘은 남보라 쪽, 밝음은 노랑 쪽으로 색을 돌림
- 쇠는 '하늘 비침' 띠 (위 면 밝게 · 옆 어두운 띠 · 아래 되비침) 를 단으로 끊어 그림 + 짧은 반짝 한 줄
- 맞닿음 · 겹침 그늘(AO) 과 해 그림자를 한 단 어둡게 (판판한 그림 그림자)
- 선: 안쪽은 가는 색 선 (그 재질의 어두운 색, 멀수록 가늘게). 바깥 윤곽은 후처리가 그림
  (빛 쪽 가늘고 그늘 쪽 · 아래 굵게) — 고른 스티커 테가 아님
- 후처리(style_flat_post): 빛 쪽 윤곽 안에 밝은 테 한 줄 + 밑에 아주 흐린 어두운 그림자 타원

재질 인자 (samples_flat 에서 씀)
  toon(name, base, shadow=None, light=None, spec=0.0, metal=False, ao=True, soft=False, line=None, deep=None)
  metal: 하늘 비침 띠 · spec: 반짝 단 세기(0..1) · soft: Subdivision (몸 · 생물) · line: 안쪽 선 색
"""
import bpy, math, colorsys
from mathutils import Vector
import rig
from rig import _nodes, _m, hex3, lin4, _MATS, _hsv_shift

SOFT = {}
# 램프 문턱 (빛 x 가림 값): 깊은 그늘 | 그늘 | 바탕 | 밝음
T_DEEP, T_SH, T_LI = 0.10, 0.30, 0.66
L_FLAT = Vector((-0.55, 0.95, 0.72)).normalized()


def _tones(base, shadow=None, light=None, deep=None):
    b = hex3(base)
    sh = hex3(shadow) if shadow else _hsv_shift(b, 0.68, 0.05, 1.08, 0.62)
    li = hex3(light) if light else _hsv_shift(b, 0.12, 0.03, 0.86, 1.16, 0.07)
    dp = hex3(deep) if deep else _hsv_shift(sh, 0.70, 0.04, 1.05, 0.62)
    return dp, sh, b, li


def toon(name, base, shadow=None, light=None, spec=0.0, metal=False, ao=True, soft=False, line=None,
         deep=None, glint=None, **kw):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    dp, sh, b, li = _tones(base, shadow, light, deep)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    if metal:
        # 하늘 비침: 카메라 공간 법선 y 를 단으로 끊음
        gm = N.new('ShaderNodeNewGeometry')
        vt = N.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'
        vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
        L.new(gm.outputs['Normal'], vt.inputs[0])
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(vt.outputs[0], sp.inputs[0])
        rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'
        e = rp.color_ramp.elements
        e[0].position = 0.0; e[0].color = (0.30, 0.30, 0.30, 1)     # 아래 되비침
        e[1].position = 0.42; e[1].color = (0.0, 0.0, 0.0, 1)       # 옆 어두운 띠
        e3 = e.new(0.56); e3.color = (0.45, 0.45, 0.45, 1)
        e4 = e.new(0.80); e4.color = (1.0, 1.0, 1.0, 1)             # 위 하늘
        L.new(_m(N, L, 'ADD', _m(N, L, 'MULTIPLY', sp.outputs[1], 0.5), 0.5), rp.inputs[0])
        bwr = N.new('ShaderNodeRGBToBW'); L.new(rp.outputs[0], bwr.inputs[0])
        lv = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', lv, 0.62), _m(N, L, 'MULTIPLY', bwr.outputs[0], 0.42))
    if ao:
        aon = N.new('ShaderNodeAmbientOcclusion')
        aon.inputs['Distance'].default_value = 0.14
        aon.samples = 8
        k = _m(N, L, 'LESS_THAN', aon.outputs['AO'], 0.62)
        lv = _m(N, L, 'MULTIPLY', lv, _m(N, L, 'SUBTRACT', 1.0, _m(N, L, 'MULTIPLY', k, 0.55)))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(dp)
    els[1].position = T_DEEP; els[1].color = lin4(sh)
    e = els.new(T_SH); e.color = lin4(b)
    e = els.new(T_LI); e.color = lin4(li)
    L.new(lv, ramp.inputs[0])
    col = ramp.outputs[0]
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.16
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        gk = _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.5), spec)
        gc = hex3(glint) if glint else tuple(li[i] + (1.0 - li[i]) * 0.65 for i in range(3))
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L.new(gk, mx.inputs['Factor'])
        L.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin4(gc)
        col = mx.outputs[2]
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    lc = hex3(line) if line else _hsv_shift(sh, 0.70, 0.04, 1.1, 0.3)
    m.line_color = lin4(lc)   # Freestyle 재질 색 (선형)
    if soft:
        SOFT[name] = soft if isinstance(soft, int) and soft > 1 else 1
    _MATS[name] = m
    return m


def glow(name, color, core=None):
    m = rig.glow_base(name, color, core)
    c = hex3(color)
    m.line_color = lin4(_hsv_shift(c, 0.0, 0.0, 1.0, 0.45))
    return m


finish_kw = {'no_outline': True}


def after_build(objs):
    col = bpy.data.collections.get('noline') or bpy.data.collections.new('noline')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        if o.get('noline') or not o.get('outline', True):
            col.objects.link(o)
        mats = [s.name for s in o.data.materials if s]
        if mats and mats[0] in SOFT:
            for p in o.data.polygons:
                p.use_smooth = True
            md = o.modifiers.new('sub', 'SUBSURF')
            md.levels = SOFT[mats[0]]; md.render_levels = SOFT[mats[0]]


def after_finish(cam):
    sc = bpy.context.scene
    R = cam.rotation_quaternion.to_matrix()
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = R @ L_FLAT
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    for ld in bpy.data.lights:
        ld.use_shadow = True
        ld.angle = math.radians(0.6)
    # 깊이 범위 (멀수록 선을 가늘게)
    objs = [o for o in sc.objects if o.type == 'MESH']
    pts = rig._mesh_points(objs)
    fwd = R @ Vector((0, 0, -1))
    ds = [(p - cam.location).dot(fwd) for p in pts] or [0, 1]
    dmin, dmax = min(ds), max(ds)
    ext = cam.data.ortho_scale
    px = sc.render.resolution_x / ext if sc.render.resolution_x >= sc.render.resolution_y else \
        sc.render.resolution_y / ext
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(112)
    fs.use_culling = False
    fs.use_smoothness = True
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    res = max(sc.render.resolution_x, sc.render.resolution_y)
    k = res / 1024.0

    def lineset(name, thick, kind):
        ls = fs.linesets.new(name)
        ls.select_by_visibility = True
        ls.visibility = 'VISIBLE'
        ls.select_by_edge_types = True
        for t in ('silhouette', 'border', 'crease', 'material_boundary', 'external_contour', 'contour'):
            setattr(ls, 'select_' + t, False)
        if kind == 'sil':
            ls.edge_type_combination = 'AND'
            ls.select_silhouette = True
            ls.select_external_contour = True; ls.exclude_external_contour = True
        elif kind == 'border':
            ls.edge_type_combination = 'AND'
            ls.select_border = True
            ls.select_external_contour = True; ls.exclude_external_contour = True
        else:
            ls.select_crease = True
        ls.select_by_collection = True
        ls.collection = bpy.data.collections['noline']
        ls.collection_negation = 'EXCLUSIVE'
        st = ls.linestyle
        st.color = (0.05, 0.05, 0.07)
        st.thickness = thick * k
        st.thickness_position = 'CENTER'
        st.caps = 'ROUND'
        st.chaining = 'PLAIN'
        st.use_same_object = True
        cm = st.color_modifiers.new('mat', 'MATERIAL')
        cm.material_attribute = 'LINE'
        cm.blend = 'MIX'; cm.influence = 1.0
        dm = st.thickness_modifiers.new('far', 'DISTANCE_FROM_CAMERA')
        dm.range_min = dmin; dm.range_max = max(dmax, dmin + 1e-3)
        dm.value_min = 1.0; dm.value_max = 0.5
        dm.mapping = 'LINEAR'; dm.blend = 'MULTIPLY'
        tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE')
        tm.mapping = 'CURVE'
        cv = tm.curve
        p = cv.curves[0].points
        p[0].location = (0.0, 0.35); p[1].location = (1.0, 0.35)
        p.new(0.18, 1.0); p.new(0.82, 1.0)
        cv.update()
        tm.blend = 'MULTIPLY'
        st.use_length_min = True; st.length_min = 4.0 * k
        return ls

    lineset('sil', 6.0, 'sil')
    lineset('border', 4.0, 'border')
    lineset('crease', 3.2, 'crease')
