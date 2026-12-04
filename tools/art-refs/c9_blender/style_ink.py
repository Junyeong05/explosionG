"""c10 그림체 키트 ink — 코믹 잉크 셀 (Borderlands 3 · Ravenswatch · Sable).

알아보는 점
- 굵은 먹 외곽선 (뒤집은 껍질) + 안쪽 꺾인 모서리 · 재질 경계에도 먹선 (Freestyle, 굵기 흔들림)
- 그늘은 먹 사선 해칭 (화면 기준, 손으로 그은 듯 흔들림), 가장 어두운 데는 교차 해칭
- 2~3 단 평면 색: 그늘 / 바탕 / 밝음. 색은 누렇게 바래고 채도 낮춤, 강한 색 하나만 살림
- 때 · 얼룩 (물체 좌표 잡음) + 칠 벗겨진 밝은 자국
"""
import bpy, colorsys, math
import rig
from rig import _nodes, _m, _mix, lin4, hex3, _MATS

INK = '#0d0b0a'
STEPS = (0.30, 0.70)
HATCH_N = 24.0

# ------------------------------------------------------------------ 색 바꾸기
def _grime(rgb, accent=False):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    # 누런 쪽으로 조금 (때 낀 칠)
    d = ((0.10 - h + 0.5) % 1.0) - 0.5
    lim = 0.025 if s > 0.3 else 0.07
    h = (h + max(-lim, min(lim, d))) % 1.0
    s = s * (0.92 if accent else 0.55)
    v = v * 0.88
    return colorsys.hsv_to_rgb(h, min(1, s), min(1, v))

def _shade(rgb, vm, sm=1.0, hue_to=None, amt=0.0, vadd=0.0):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    if hue_to is not None:
        d = ((hue_to - h + 0.5) % 1.0) - 0.5
        h = (h + max(-amt, min(amt, d))) % 1.0
    return colorsys.hsv_to_rgb(h, max(0, min(1, s * sm)), max(0, min(1, v * vm + vadd)))

def _tones(base, accent):
    b = _grime(hex3(base), accent)
    sh = _shade(b, 0.42, 1.05, 0.06, 0.03)          # 그늘: 어둡고 갈색 쪽
    li = _shade(b, 1.14, 0.85, 0.12, 0.02, 0.05)     # 밝음: 바랜 노르스름
    return sh, b, li

def _is_accent(base):
    h, s, v = colorsys.rgb_to_hsv(*hex3(base))
    # 따뜻하고 진한 색(주황 · 황토 · 빨강) 만 강조로 살림
    return s > 0.5 and v > 0.45 and (h < 0.13 or h > 0.95)

# ------------------------------------------------------------------ 재질
def toon(name, base, shadow=None, light=None, spec=0.0, hatch=0.0, hatch_n=48, hatch_base=0.0,
         steps=None, two_tone=False, outline=None, hl=True, panel=None, grain=0.0, bands=None, grad=None,
         accent=None, **_):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    acc = _is_accent(base) if accent is None else accent
    sh, b, li = _tones(base, acc)
    t1, t2 = STEPS
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(sh)
    els[1].position = t1; els[1].color = lin4(b)
    e = els.new(t2); e.color = lin4(li)
    L.new(lv, ramp.inputs[0])
    col = ramp.outputs[0]

    tc = N.new('ShaderNodeTexCoord')
    # --- 때 · 얼룩 (물체 좌표 잡음, 덩어리 + 잔 점)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.2
    nz.inputs['Detail'].default_value = 6.0; nz.inputs['Roughness'].default_value = 0.65
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    gk = _m(N, L, 'GREATER_THAN', nz.outputs['Fac'], 0.60)
    dirt = _shade(sh, 0.8, 0.9)
    col = _mix(N, L, _m(N, L, 'MULTIPLY', gk, 0.55), col, dirt)
    sp = N.new('ShaderNodeTexNoise'); sp.inputs['Scale'].default_value = 26.0
    sp.inputs['Detail'].default_value = 2.0
    L.new(tc.outputs['Object'], sp.inputs['Vector'])
    sk = _m(N, L, 'GREATER_THAN', sp.outputs['Fac'], 0.70)
    col = _mix(N, L, _m(N, L, 'MULTIPLY', sk, 0.9), col, INK)
    # 칠 벗겨짐 (밝은 쪽만, 밝은 바랜 색)
    ch = N.new('ShaderNodeTexNoise'); ch.inputs['Scale'].default_value = 14.0
    ch.inputs['Detail'].default_value = 3.0
    L.new(tc.outputs['Object'], ch.inputs['Vector'])
    ck = _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', ch.outputs['Fac'], 0.68), _m(N, L, 'GREATER_THAN', lv, t1))
    chip = _shade(li, 1.15, 0.5, None, 0, 0.08)
    col = _mix(N, L, _m(N, L, 'MULTIPLY', ck, 0.85), col, chip)

    # --- 나뭇결: 먹 줄 (물결 띠)
    if grain > 0:
        wv_ = N.new('ShaderNodeTexWave'); wv_.wave_type = 'BANDS'; wv_.bands_direction = 'Z'
        wv_.inputs['Scale'].default_value = 3.0
        wv_.inputs['Distortion'].default_value = 3.0
        wv_.inputs['Detail'].default_value = 1.5
        L.new(tc.outputs['Object'], wv_.inputs['Vector'])
        col = _mix(N, L, _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', wv_.outputs['Fac'], 0.88), 0.8), col, INK)
    # --- 이음선 (원래 panel 을 먹으로)
    if panel:
        ax, spc, w = panel[:3]
        off = panel[3] if len(panel) > 3 else 0.0
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
        mask = None
        for a in ax:
            c = _m(N, L, 'ADD', sep.outputs['XYZ'.index(a.upper())], off)
            f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, spc))
            k = _m(N, L, 'LESS_THAN', f, w * 1.1 / spc)
            mask = k if mask is None else _m(N, L, 'MAXIMUM', mask, k)
        col = _mix(N, L, mask, col, INK)
    if bands:
        ax, spc, w, bc = bands
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
        f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', sep.outputs['XYZ'.index(ax.upper())], spc))
        col = _mix(N, L, _m(N, L, 'LESS_THAN', f, w / spc), col, _shade(_grime(hex3(bc)), 0.8))

    # --- 먹 해칭 (화면 사선, 끊긴 획 · 흔들림 · 굵기 바뀜)
    win = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], win.inputs[0])
    wob = N.new('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 5.0
    wob.inputs['Detail'].default_value = 1.0
    L.new(tc.outputs['Window'], wob.inputs['Vector'])
    wv = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', wob.outputs['Fac'], 0.5), 0.06)
    hn = HATCH_N
    u = _m(N, L, 'ADD', _m(N, L, 'ADD', win.outputs[0], _m(N, L, 'MULTIPLY', win.outputs[1], 0.8)), wv)
    fr = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', u, hn))
    u2 = _m(N, L, 'ADD', _m(N, L, 'SUBTRACT', win.outputs[0], win.outputs[1]), wv)
    fr2 = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', u2, hn * 0.85))
    # 획 끊기: 획 번호마다 다른 잡음 -> 길고 짧은 획
    idx = _m(N, L, 'FLOOR', _m(N, L, 'MULTIPLY', u, hn))
    cv = N.new('ShaderNodeCombineXYZ')
    L.new(_m(N, L, 'MULTIPLY', idx, 0.37), cv.inputs[0])
    L.new(_m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', win.outputs[0], win.outputs[1]), 7.0), cv.inputs[1])
    dn = N.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 1.0
    dn.inputs['Detail'].default_value = 0.0
    L.new(cv.outputs[0], dn.inputs['Vector'])
    dash = _m(N, L, 'GREATER_THAN', dn.outputs['Fac'], 0.36)
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 9.0
    L.new(tc.outputs['Window'], wn.inputs['Vector'])
    wid = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', wn.outputs['Fac'], 0.3), 0.28)   # 0.28..0.58
    hk = _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', fr, wid), dash)
    amt = 1.0
    k_sh = _m(N, L, 'MULTIPLY', hk, _m(N, L, 'LESS_THAN', lv, t1))
    band = _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', lv, t1 + 0.12), _m(N, L, 'GREATER_THAN', lv, t1 - 0.001))
    k_b = _m(N, L, 'MULTIPLY', _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', fr, _m(N, L, 'MULTIPLY', wid, 0.5)), dash), band)
    k_x = _m(N, L, 'MULTIPLY', _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', fr, 0.66), dash), _m(N, L, 'LESS_THAN', lv, 0.04))
    k = _m(N, L, 'MAXIMUM', _m(N, L, 'MAXIMUM', k_sh, k_b), k_x)
    col = _mix(N, L, _m(N, L, 'MULTIPLY', k, amt), col, INK)

    # --- 반짝: 흰 점 대신 바랜 밝은 색의 날카로운 띠 (쇠)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.22
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        gk2 = _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.5)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', gk2, min(1.0, spec)), col, _shade(li, 1.2, 0.35, None, 0, 0.15))
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m

def glow(name, color, core=None):
    # 빛나는 것은 강조 색: 살짝만 바래게, 가운데는 밝게
    r, g, b = hex3(color)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    c2 = colorsys.hsv_to_rgb(h, s * 0.85, v * 0.95)
    hx = '#%02x%02x%02x' % tuple(int(x * 255) for x in c2)
    return rig.glow_base(name, hx, core)

# ------------------------------------------------------------------ 외곽선 · 먹선
# 바깥 굵은 먹선은 후처리(style_ink_post)가 알파를 불려 그린다: 뒤집은 껍질은 Freestyle 의 안쪽 선을 가려서 끔
finish_kw = {'no_outline': True}

def after_build(objs):
    # 원래 외곽선 없는 잔 부품(리벳 · 통풍 살 · 무늬)은 먹선에서 뺌 -> 납작한 색 조각으로
    col = bpy.data.collections.get('noink') or bpy.data.collections.new('noink')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        if not o.get('outline', True):
            col.objects.link(o)

def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(128)
    fs.use_culling = False
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    ls = fs.linesets.new('ink')
    ls.select_by_visibility = True
    ls.visibility = 'VISIBLE'
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_material_boundary = True
    ls.select_external_contour = False
    ls.select_by_collection = True
    ls.collection = bpy.data.collections['noink']
    ls.collection_negation = 'EXCLUSIVE'
    st = ls.linestyle
    st.color = lin4(INK)[:3]
    st.thickness = 8.0
    st.thickness_position = 'CENTER'
    st.caps = 'ROUND'
    tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE')
    tm.mapping = 'CURVE'
    cv = tm.curve
    pts = cv.curves[0].points
    pts[0].location = (0.0, 0.25); pts[1].location = (1.0, 0.25)
    pts.new(0.5, 1.0)
    cv.update()
    tm.blend = 'MULTIPLY'
    tm.value_min = 0.0; tm.value_max = 1.0
    gm = st.geometry_modifiers.new('wob', 'PERLIN_NOISE_1D')
    gm.frequency = 6.0; gm.amplitude = 1.2
