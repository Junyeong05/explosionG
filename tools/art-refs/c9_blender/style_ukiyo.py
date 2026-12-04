"""c11 그림체 키트 `ukiyo` — 우키요에 목판화 (에도: 구니요시 · 호쿠사이).

알아보는 점
- 색판: 납작한 색 (남 · 프러시안 블루 · 주홍 · 황토 · 먹 · 뼈빛 · 바랜 녹색). 빛 명암 없음
- 보카시: 색판 안의 부드러운 물빠짐 띠 (축 방향 그러데이션 + 윤곽 쪽으로 짙어짐) 만이 입체를 말한다
- 먹판(key block): 붓처럼 굵기가 바뀌는 먹선 (Freestyle, 붓 각도 calligraphy + 획 끝 가늘게).
  바깥 윤곽은 굵게, 안쪽 선은 가늘게. 뒤집은 껍질 외곽선은 끔 (스티커 테 금지)
- 무늬판: 청해파 · 비늘 · 나뭇결 · 물결 줄 (numpy 로 만든 반복 무늬, 물체 좌표나 UV 로 붙임)
- 후처리(style_ukiyo_post): 색판 어긋남 · 종이 결 · 판목 결 · 바렌 얼룩
"""
import bpy, math, colorsys
import numpy as np
import rig
from rig import _nodes, _m, _mix, lin4, hex3, _MATS

SUMI = '#1b1712'
PAPER = '#efe4c8'

# 에도 판화 물감
INDIGO = '#22385a'      # 쪽 (아이)
PRUSSIAN = '#2f5d8a'    # 베로 아이 (프러시안 블루)
VERMIL = '#c4452c'      # 주홍 (beni-gara / shu)
BENI = '#a8282f'        # 연지
OCHRE = '#cf9b3e'       # 황토 (오도)
BONE = '#e9dcbc'        # 뼈빛 · 호분
GREEN = '#5f7f5a'       # 바랜 녹색
SKIN = '#e2b48c'

finish_kw = {'no_outline': True}

# ------------------------------------------------------------------ 무늬판 (numpy -> Blender 이미지)
_TILE = 256

def _pat_seigaiha(n, rings=3, line=0.16):
    """청해파: 겹친 반원 동심원. 타일 = 가로 2R, 세로 R (반 칸씩 엇갈린 두 줄)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    X = x * 2.0; Y = y * 1.0          # R = 1 단위 (타일 가로 2, 세로 1)
    best = np.full(X.shape, 1e9, np.float32); dist = np.zeros_like(X)
    # 중심 후보: 줄 j (y = j * 0.5), 줄마다 x 를 1 씩 엇갈림
    for j in range(-1, 4):
        cy = j * 0.5
        for i in range(-1, 3):
            cx = i * 2.0 + (1.0 if j % 2 else 0.0)
            d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
            inside = d < 1.0
            take = inside & (cy < best)
            best = np.where(take, cy, best)
            dist = np.where(take, d, dist)
    f = (dist * rings) % 1.0
    m = (f < line) | (dist > 0.96)
    return m.astype(np.float32)

def _pat_scales(n, line=0.0):
    """비늘: 아래로 겹친 반원 테 하나 (용 비늘). 위아래를 뒤집은 청해파 한 겹."""
    m = _pat_seigaiha(n, rings=1, line=line)
    return m[::-1].copy()

def _pat_grain(n, k=9, line=0.16, seed=3):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    ph = sum(np.sin(2 * np.pi * (x * a + rng.random())) * b for a, b in ((1, 0.06), (2, 0.03), (3, 0.015)))
    f = ((y + ph) * k) % 1.0
    return (f < line).astype(np.float32)

def _pat_stripe(n, k=6, line=0.18):
    """평행 물결 줄 (물 · 구름 줄기)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    f = ((y + 0.05 * np.sin(2 * np.pi * x)) * k) % 1.0
    return (f < line).astype(np.float32)

def _pat_bars(n, k=4, line=0.14):
    """곧은 줄 (용 배 마디 · 술)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    return (((y * k) % 1.0) < line).astype(np.float32)

def _pat_asanoha(n, line=0.035):
    """삼잎 무늬: 육각 격자 안의 별 선 (간단판: 세 방향 선 + 중심 방사)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    s3 = math.sqrt(3)
    X = x * 2.0; Y = y * s3
    m = np.zeros_like(X, dtype=bool)
    for a in (0, 60, 120):
        r = math.radians(a)
        u = X * math.cos(r) + Y * math.sin(r)
        m |= (np.abs(((u * 2) % 1.0) - 0.5) > 0.5 - line * 2)
    return m.astype(np.float32)

PATTERNS = {'bars': _pat_bars, 'seigaiha': _pat_seigaiha, 'scales': _pat_scales, 'grain': _pat_grain, 'stripe': _pat_stripe,
            'asanoha': _pat_asanoha}

def _pat_image(kind):
    name = 'PAT_' + kind
    im = bpy.data.images.get(name)
    if im is not None:
        return im
    a = PATTERNS[kind](_TILE)
    im = bpy.data.images.new(name, _TILE, _TILE, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'   # 먼저: 바꾸면 버퍼가 다시 만들어짐
    rgba = np.stack([a, a, a, np.ones_like(a)], -1).astype(np.float32)
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.pack()
    return im

# ------------------------------------------------------------------ 색
def _shade(rgb, vm, sm=1.0, hue_to=None, amt=0.0):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    if hue_to is not None:
        d = ((hue_to - h + 0.5) % 1.0) - 0.5
        h = (h + max(-amt, min(amt, d))) % 1.0
    return colorsys.hsv_to_rgb(h, max(0, min(1, s * sm)), max(0, min(1, v * vm)))

def _edgecol(base):
    # 윤곽 보카시: 같은 색을 짙게, 남색 쪽으로 조금
    return _shade(hex3(base), 0.62, 1.1, 0.62, 0.05)

# ------------------------------------------------------------------ 재질: 납작한 색판 + 보카시 + 무늬판
def toon(name, base, shadow=None, light=None, spec=0.0, edge=0.55, edge_col=None, boka=None, boka2=None,
         pat=None, pat_col=None, pat_amt=1.0, pat_scale=4.0, pat_map='xz', pat_rot=0.0, shine=0.0, shine_col=None,
         **_):
    """base: 색판 색. boka=(축|'u'|'v', 시작, 끝, 색, 세기) 부드러운 물빠짐 띠.
    edge: 윤곽 쪽으로 짙어지는 보카시 세기. pat: 무늬판 이름 (pat_map 'xz' | 'xy' | 'zy' | 'uv').
    shine: 쇠 · 놋쇠의 빛 받는 면에 칼로 판 밝은 판 (한 단)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = lin4(base)
    col = rgb.outputs[0]
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    uvs = None
    def coord(ax):
        nonlocal uvs
        if ax in 'uv':
            if uvs is None:
                uvs = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], uvs.inputs[0])
            return uvs.outputs[0 if ax == 'u' else 1]
        return sep.outputs['xyz'.index(ax.lower())]
    def smooth01(ax, lo, hi):
        f = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', coord(ax), lo), hi - lo)
        f = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', f, 0.0), 1.0)
        # smoothstep
        return _m(N, L, 'MULTIPLY', _m(N, L, 'MULTIPLY', f, f), _m(N, L, 'SUBTRACT', 3.0, _m(N, L, 'MULTIPLY', f, 2.0)))
    # 무늬판 (색판 위에 찍힘, 보카시 아래)
    if pat:
        img = _pat_image(pat)
        tx = N.new('ShaderNodeTexImage'); tx.image = img; tx.extension = 'REPEAT'; tx.interpolation = 'Linear'
        cv = N.new('ShaderNodeCombineXYZ')
        if pat_map == 'uv':
            a_, b_ = coord('u'), coord('v')
        else:
            a_, b_ = coord(pat_map[0]), coord(pat_map[1])
        if pat_rot:
            c, s = math.cos(math.radians(pat_rot)), math.sin(math.radians(pat_rot))
            a2 = _m(N, L, 'SUBTRACT', _m(N, L, 'MULTIPLY', a_, c), _m(N, L, 'MULTIPLY', b_, s))
            b2 = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', a_, s), _m(N, L, 'MULTIPLY', b_, c))
            a_, b_ = a2, b2
        sx, sy = pat_scale if isinstance(pat_scale, (tuple, list)) else (pat_scale, pat_scale)
        L.new(_m(N, L, 'MULTIPLY', a_, sx), cv.inputs[0])
        L.new(_m(N, L, 'MULTIPLY', b_, sy), cv.inputs[1])
        L.new(cv.outputs[0], tx.inputs['Vector'])
        k = _m(N, L, 'GREATER_THAN', tx.outputs['Color'], 0.5)
        pc = pat_col or '#%02x%02x%02x' % tuple(int(v * 255) for v in _shade(hex3(base), 0.55, 1.1))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', k, pat_amt), col, pc)
    # 축 보카시 (부드러운 띠)
    for bk in (boka, boka2):
        if bk:
            ax, lo, hi, bc, amt = bk
            col = _mix(N, L, _m(N, L, 'MULTIPLY', smooth01(ax, lo, hi), amt), col, bc)
    # 윤곽 보카시: 화면을 비스듬히 향한 면일수록 짙게 (구니요시 해골의 회색 물빠짐)
    if edge > 0:
        # 정사영에서 LayerWeight 가 안 먹어서: 법선을 카메라 공간으로 -> 1 - |n.z|
        geo = N.new('ShaderNodeNewGeometry')
        vt = N.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'
        vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
        L.new(geo.outputs['Normal'], vt.inputs[0])
        cz = N.new('ShaderNodeSeparateXYZ'); L.new(vt.outputs[0], cz.inputs[0])
        facing = _m(N, L, 'SUBTRACT', 1.0, _m(N, L, 'ABSOLUTE', cz.outputs[2]))
        f = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', facing, 0.45), 0.5)
        f = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', f, 0.0), 1.0)
        ec = edge_col or _edgecol(base)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', f, edge), col, ec)
    # 쇠 · 놋쇠: 빛 받는 면에 밝은 판 한 단 (명암이 아니라 칼로 판 반짝 띠)
    if shine > 0 or spec > 0.3:
        amt = shine or 0.9
        dif = N.new('ShaderNodeBsdfDiffuse')
        s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
        bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
        k = _m(N, L, 'GREATER_THAN', bw.outputs[0], 0.86)
        sc = shine_col or '#%02x%02x%02x' % tuple(int(min(1, v * 1.25 + 0.08) * 255) for v in hex3(base))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', k, amt), col, sc)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m

def glow(name, color, core=None):
    # 판화에 빛은 없다: 납작한 색판 (불씨 · 눈)
    return toon(name, color, edge=0.0)

# ------------------------------------------------------------------ 먹판 (Freestyle)
def after_build(objs):
    col = bpy.data.collections.get('noline') or bpy.data.collections.new('noline')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        if not o.get('outline', True):
            col.objects.link(o)

def _brush(st, base, tmin, tmax, orient=40.0, wob=0.8):
    st.color = lin4(SUMI)[:3]
    st.thickness = base
    st.thickness_position = 'CENTER'
    st.caps = 'ROUND'
    cm = st.thickness_modifiers.new('brush', 'CALLIGRAPHY')
    cm.orientation = orient
    cm.thickness_min = tmin
    cm.thickness_max = tmax
    cm.blend = 'MIX'
    tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE')
    tm.mapping = 'CURVE'
    cv = tm.curve
    pts = cv.curves[0].points
    pts[0].location = (0.0, 0.35); pts[1].location = (1.0, 0.3)
    pts.new(0.18, 1.0); pts.new(0.75, 0.95)
    cv.update()
    tm.blend = 'MULTIPLY'
    tm.value_min = 0.0; tm.value_max = 1.0
    if wob:
        gm = st.geometry_modifiers.new('wob', 'PERLIN_NOISE_1D')
        gm.frequency = 4.0; gm.amplitude = wob

LINE_SCALE = 1.0

def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(100)
    fs.use_culling = False
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    k = LINE_SCALE * sc.render.resolution_x / 1024.0 if sc.render.resolution_x >= sc.render.resolution_y else \
        LINE_SCALE * sc.render.resolution_y / 1024.0
    # 안쪽 선 (가늘게)
    a = fs.linesets.new('inner')
    a.select_by_visibility = True; a.visibility = 'VISIBLE'
    a.select_by_edge_types = True
    a.select_silhouette = True; a.select_border = True; a.select_crease = True
    a.select_material_boundary = True; a.select_external_contour = False
    a.select_by_collection = True
    a.collection = bpy.data.collections['noline']; a.collection_negation = 'EXCLUSIVE'
    _brush(a.linestyle, 5.0 * k, 2.0 * k, 7.5 * k, 35.0, 0.6)
    # 바깥 윤곽 (굵게: 먹판의 큰 획)
    b = fs.linesets.new('contour')
    b.select_by_visibility = True; b.visibility = 'VISIBLE'
    b.select_by_edge_types = True
    b.select_silhouette = False; b.select_border = False; b.select_crease = False
    b.select_external_contour = True
    b.select_by_collection = True
    b.collection = bpy.data.collections['noline']; b.collection_negation = 'EXCLUSIVE'
    _brush(b.linestyle, 11.0 * k, 4.0 * k, 15.0 * k, 35.0, 0.9)
