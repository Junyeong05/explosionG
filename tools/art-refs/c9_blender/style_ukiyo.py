"""c11 그림체 키트 `ukiyo` v2 — 에도 목판화 (니시키에: 구니요시 · 호쿠사이 · 스리모노).

v1 (종이 오려 붙이기 같다는 평) 에서 바꾼 것
- 먹판(key block) 과 색판을 따로 낸다: 색은 렌더 본 그림, 먹선은 Freestyle 을 '렌더 패스' 로 따로 받아
  (컴포지터 File Output) 후처리가 칼로 판 선처럼 다듬는다 (날카로운 가장자리 · 굵기 흔들림 · 끝 가늘게)
- 색은 바랜 에도 물감 (쪽 · 베로 · 주 · 단 · 황벽 · 쥐색 · 바랜 풀색) 을 납작하게. 입체는 보카시(띠 물빠짐) 로만
- 무늬판: 청해파 · 삼잎 · 귀갑 · 비늘 · 가노코 · 줄 · 새끼줄 · 당초 (numpy 로 굽는 반복 타일)
- 그림은 화지 한 장 (사각 · 부채) 위에 찍힌다: 후처리 (style_ukiyo_post) 가 종이 · 이치몬지 보카시 ·
  하늘 · 달 · 가라즈리(민 무늬 누름) · 제목 칸 · 낙관을 만든다. 설정은 CFG -> PNG 메타데이터 'Note'
먹 (SUMI) 색 재질은 먹판으로 간다 (털 결 · 주름 · 수염 같은 가는 획은 메시로 만들고 SUMI 로 칠함).
"""
import bpy, math, json, os, tempfile, uuid, colorsys
import numpy as np
import rig
from rig import _nodes, _m, _mix, lin4, hex3, _MATS

# ------------------------------------------------------------------ 에도 판화 물감 (바랜 빛)
SUMI = '#1c1915'
PAPER = '#ebe0c6'
AI = '#2e4566'        # 쪽 (짙은 남)
BERO = '#3f6585'      # 베로 아이 (프러시안 블루, 바램)
SORA = '#8aa3b0'      # 옅은 쪽
SHU = '#bf5434'       # 주홍
TAN = '#d0773f'       # 단 (연단 주황)
BENI = '#a43a3c'      # 연지
KIHADA = '#d8b25c'    # 황벽 노랑
OCHRE = '#b48444'     # 황토
TAISHA = '#7f4e32'    # 대자 (붉은 갈색)
KUSA = '#6b8459'      # 바랜 풀색
AOTAKE = '#5b7d70'    # 청죽
NEZUMI = '#86817a'    # 쥐색
USUZUMI = '#b3ab9b'   # 옅은 먹
GOFUN = '#efe7d4'     # 호분 흰빛
MURASAKI = '#6a5674'  # 바랜 보라

CFG = {}
finish_kw = {'no_outline': True}

# ------------------------------------------------------------------ 무늬판 (numpy -> Blender 이미지)
_TILE = 256


def _grid(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    return (x + 0.5) / n, (y + 0.5) / n


def _stack_circles(X, Y):
    """반 칸 엇갈린 원 줄: 아래 줄 원이 위 줄을 덮는 청해파 배치. (가장 위 원의 중심 y, 거리)"""
    best = np.full(X.shape, -1e9, np.float32); dist = np.zeros_like(X)
    for j in range(-2, 5):
        cy = j * 0.5
        for i in range(-2, 3):
            cx = i * 2.0 + (1.0 if j % 2 else 0.0)
            d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
            take = (d < 1.0) & (cy > best)
            best = np.where(take, cy, best); dist = np.where(take, d, dist)
    return best, dist


def _pat_seigaiha(n, rings=4, line=0.24):
    """청해파: 겹친 반원 동심원. 타일 = 가로 2, 세로 1 (R=1) -> pat_scale 을 (s, 2s) 로."""
    x, y = _grid(n)
    best, dist = _stack_circles(x * 2.0, y * 1.0)
    f = (dist * rings) % 1.0
    return ((f > 1 - line) | (dist > 0.96)).astype(np.float32)


def _pat_uroko(n, line=0.14):
    """비늘: 엇갈린 둥근 비늘 테 + 안쪽 짧은 호 (용 비늘)."""
    x, y = _grid(n)
    X, Y = x * 2.0, y * 1.0
    best, dist = _stack_circles(X, Y)
    inner = (dist > 0.5) & (dist < 0.5 + line * 0.7) & (Y > best + 0.2)
    return ((dist > 1 - line) | inner).astype(np.float32)


def _seg(px, py, ax, ay, bx, by, w):
    vx, vy = bx - ax, by - ay
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy), 0, 1)
    return np.hypot(px - ax - t * vx, py - ay - t * vy) < w


def _pat_asanoha(n, line=0.028):
    """삼잎: 정삼각 격자의 변 + 꼭짓점에서 무게중심으로. 타일 1 x sqrt3 -> pat_scale (s, s/1.732)."""
    x, y = _grid(n)
    s3 = math.sqrt(3)
    X, Y = x * 1.0, y * s3
    m = np.zeros_like(X, dtype=bool)
    h = s3 / 2
    for row in range(-1, 3):
        off = 0.5 if row % 2 else 0.0
        by0 = row * h
        for i in range(-2, 3):
            bx0 = i + off
            for (a, b, c) in (((bx0, by0), (bx0 + 1, by0), (bx0 + 0.5, by0 + h)),
                              ((bx0 + 0.5, by0 + h), (bx0 + 1.5, by0 + h), (bx0 + 1, by0))):
                gx, gy = (a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3
                for p, q in ((a, b), (b, c), (c, a)):
                    m |= _seg(X, Y, p[0], p[1], q[0], q[1], line)
                for p in (a, b, c):
                    m |= _seg(X, Y, p[0], p[1], gx, gy, line * 0.75)
    return m.astype(np.float32)


def _pat_kikko(n, line=0.045):
    """귀갑: 육각 이중 테. 타일 3 x sqrt3."""
    x, y = _grid(n)
    s3 = math.sqrt(3)
    X, Y = x * 3.0, y * s3
    best = np.full(X.shape, 9.0, np.float32)
    for cx, cy in ((0, 0), (3, 0), (0, s3), (3, s3), (1.5, s3 / 2), (-1.5, s3 / 2), (4.5, s3 / 2),
                   (1.5, -s3 / 2), (1.5, 1.5 * s3)):
        dx, dy = np.abs(X - cx), np.abs(Y - cy)
        hexd = np.maximum(dx * (s3 / 2) + dy * 0.5, dy) / (s3 / 2)   # 꼭짓점이 옆 (평평한 위아래)
        best = np.minimum(best, hexd)
    m = (best > 1 - line * 1.6) | ((best > 0.8 - line) & (best < 0.8 + line * 0.6))
    return m.astype(np.float32)


def _pat_kanoko(n, k=5):
    """가노코 (홀치기 점): 마름모 격자의 네모 점, 가운데 빈."""
    x, y = _grid(n)
    u = (x * k + y * k) % 1.0 - 0.5; v = (x * k - y * k) % 1.0 - 0.5
    d = np.maximum(np.abs(u), np.abs(v))
    return ((d < 0.3) & (d > 0.11)).astype(np.float32)


def _pat_shima(n, k=6):
    """줄무늬: 굵은 줄 + 가는 줄."""
    x, y = _grid(n)
    f = (x * k) % 1.0
    return ((f < 0.3) | ((f > 0.55) & (f < 0.62))).astype(np.float32)


def _pat_rope(n, k=4, line=0.45):
    """새끼줄 꼬임: 사선 띠 (uv: u 길이, v 둘레)."""
    x, y = _grid(n)
    return (((x * k + y) % 1.0) < line).astype(np.float32)


def _pat_grain(n, k=6, line=0.1, seed=3):
    """나뭇결: 흔들리는 가는 줄 (가로)."""
    rng = np.random.default_rng(seed)
    x, y = _grid(n)
    ph = sum(np.sin(2 * np.pi * (x * a + rng.random())) * b for a, b in ((1, 0.05), (2, 0.025), (3, 0.012)))
    f = ((y + ph) * k) % 1.0
    return (f < line).astype(np.float32)


def _pat_karakusa(n, line=0.035):
    """당초 (덩굴 소용돌이): 사인 줄기 + 위아래 번갈아 붙은 말림."""
    x, y = _grid(n)
    m = np.abs(y - 0.5 - 0.18 * np.sin(2 * np.pi * x)) < line
    for cx, cy, sg in ((0.25, 0.5 + 0.18 + 0.14, 1), (0.75, 0.5 - 0.18 - 0.14, -1)):
        d = np.hypot(x - cx, y - cy)
        a = (np.arctan2(y - cy, x - cx) * sg) % (2 * np.pi)
        r = 0.115 * (1 - a / (2 * np.pi) * 0.75)
        m |= (np.abs(d - r) < line * 0.8)
    return m.astype(np.float32)


def _pat_stripe(n, k=5, line=0.22):
    """물결 줄 (물 · 구름 줄기)."""
    x, y = _grid(n)
    f = ((y + 0.04 * np.sin(2 * np.pi * x)) * k) % 1.0
    return (f < line).astype(np.float32)


PATTERNS = {'seigaiha': _pat_seigaiha, 'uroko': _pat_uroko, 'asanoha': _pat_asanoha, 'kikko': _pat_kikko,
            'kanoko': _pat_kanoko, 'shima': _pat_shima, 'rope': _pat_rope, 'grain': _pat_grain,
            'karakusa': _pat_karakusa, 'stripe': _pat_stripe}


def _pat_image(kind):
    name = 'PAT_' + kind
    im = bpy.data.images.get(name)
    if im is not None:
        return im
    a = PATTERNS[kind](_TILE)[::-1]          # Blender 이미지는 아래 줄부터
    im = bpy.data.images.new(name, _TILE, _TILE, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    rgba = np.stack([a, a, a, np.ones_like(a)], -1).astype(np.float32)
    im.pixels.foreach_set(rgba.ravel())
    im.update(); im.pack()
    return im


# ------------------------------------------------------------------ 색
def _shade(rgb, vm, sm=1.0):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    return colorsys.hsv_to_rgb(h, max(0, min(1, s * sm)), max(0, min(1, v * vm)))


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(int(max(0, min(1, v)) * 255) for v in rgb)


# ------------------------------------------------------------------ 재질: 납작한 색판 + 보카시 + 무늬판
def toon(name, base, *a, pat=None, pat_col=None, pat_amt=1.0, pat_scale=4.0, pat_map='xz', pat_rot=0.0,
         pat_off=(0.0, 0.0), boka=None, boka2=None, edge=0.0, edge_col=None, **_):
    """base: 색판 색 (hex). 빛 명암 없음.
    pat  : 무늬판 이름, pat_map 'xz' | 'xy' | 'zy' | 'uv', pat_scale 숫자 또는 (sx, sy)
    boka : (축 'x'|'y'|'z'|'u'|'v', 시작, 끝, 색, 세기) 시작 0 -> 끝에서 세기 만큼 그 색 (부드러운 띠)
    edge : 화면을 비스듬히 향한 면 (윤곽 쪽) 을 edge_col 로 물빠짐."""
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
        return _m(N, L, 'MULTIPLY', _m(N, L, 'MULTIPLY', f, f), _m(N, L, 'SUBTRACT', 3.0, _m(N, L, 'MULTIPLY', f, 2.0)))

    for bk in (boka, boka2):
        if bk:
            ax, lo, hi, bc, amt = bk
            col = _mix(N, L, _m(N, L, 'MULTIPLY', smooth01(ax, lo, hi), amt), col, bc)
    if edge > 0:
        geo = N.new('ShaderNodeNewGeometry')
        vt = N.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'
        vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
        L.new(geo.outputs['Normal'], vt.inputs[0])
        cz = N.new('ShaderNodeSeparateXYZ'); L.new(vt.outputs[0], cz.inputs[0])
        facing = _m(N, L, 'SUBTRACT', 1.0, _m(N, L, 'ABSOLUTE', cz.outputs[2]))
        f = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', facing, 0.5), 0.45)
        f = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', f, 0.0), 1.0)
        ec = edge_col or _hex(_shade(hex3(base), 0.72, 1.05))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', f, edge), col, ec)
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
        L.new(_m(N, L, 'ADD', _m(N, L, 'MULTIPLY', a_, sx), pat_off[0]), cv.inputs[0])
        L.new(_m(N, L, 'ADD', _m(N, L, 'MULTIPLY', b_, sy), pat_off[1]), cv.inputs[1])
        L.new(cv.outputs[0], tx.inputs['Vector'])
        k = _m(N, L, 'GREATER_THAN', tx.outputs['Color'], 0.5)
        pc = pat_col or _hex(_shade(hex3(base), 0.6, 1.1))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', k, pat_amt), col, pc)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def sumi(name='sumi'):
    """먹판으로 가는 재질 (후처리가 색판에서 떼어 먹선으로)."""
    return toon(name, SUMI)


def glow(name, color, core=None):
    return toon(name, color)


# ------------------------------------------------------------------ 먹판 (Freestyle -> 따로 받는 패스)
def after_build(objs):
    col = bpy.data.collections.get('noline') or bpy.data.collections.new('noline')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        if not o.get('outline', True) and o.name not in col.objects:
            col.objects.link(o)


def _brush(st, base, tmin, tmax, orient=40.0, taper=(0.2, 0.2), wob=0.5):
    st.color = lin4(SUMI)[:3]
    st.thickness = base
    st.thickness_position = 'CENTER'
    st.caps = 'ROUND'
    # 붓 각도: 방향에 따라 굵고 가늘게 (먹판 선의 '들어가고 빠지는' 맛)
    cm = st.thickness_modifiers.new('brush', 'CALLIGRAPHY')
    cm.orientation = orient
    cm.thickness_min = tmin
    cm.thickness_max = tmax
    cm.blend = 'MIX'
    # 획 끝 가늘게
    tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE')
    tm.mapping = 'CURVE'
    cv = tm.curve
    pts = cv.curves[0].points
    pts[0].location = (0.0, taper[0]); pts[1].location = (1.0, taper[1])
    pts.new(0.1, 1.0); pts.new(0.85, 1.0)
    cv.update()
    tm.blend = 'MULTIPLY'
    tm.value_min = 0.0; tm.value_max = 1.0
    if wob:
        gm = st.geometry_modifiers.new('wob', 'PERLIN_NOISE_1D')
        gm.frequency = 5.0; gm.amplitude = wob; gm.octaves = 2


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.as_render_pass = True
    fs.crease_angle = math.radians(CFG.get('crease', 120))
    fs.use_culling = False
    fs.use_smoothness = True
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    k = max(sc.render.resolution_x, sc.render.resolution_y) / 1024.0
    li, lo = CFG.get('line', (1.0, 1.0))
    a = fs.linesets.new('inner')
    a.select_by_visibility = True; a.visibility = 'VISIBLE'
    a.select_by_edge_types = True
    a.select_silhouette = True; a.select_border = True; a.select_crease = True
    a.select_material_boundary = True; a.select_external_contour = False
    a.select_by_collection = True
    a.collection = bpy.data.collections['noline']; a.collection_negation = 'EXCLUSIVE'
    _brush(a.linestyle, 3.4 * k * li, 1.3 * k * li, 5.0 * k * li, 40.0, (0.2, 0.2), 0.3 * k)
    b = fs.linesets.new('contour')
    b.select_by_visibility = True; b.visibility = 'VISIBLE'
    b.select_by_edge_types = True
    b.select_silhouette = False; b.select_border = False; b.select_crease = False
    b.select_external_contour = True
    b.select_by_collection = True
    b.collection = bpy.data.collections['noline']; b.collection_negation = 'EXCLUSIVE'
    _brush(b.linestyle, 5.6 * k * lo, 1.6 * k * lo, 8.0 * k * lo, 40.0, (0.25, 0.25), 0.4 * k)
    # 컴포지터: 색판 = 합성 결과 (선 없음), 먹판 = Freestyle 패스 -> 따로 파일
    sc.use_nodes = True
    nt = sc.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    comp = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], comp.inputs['Image'])
    if 'Alpha' in comp.inputs:
        nt.links.new(rl.outputs['Alpha'], comp.inputs['Alpha'])
    fo = nt.nodes.new('CompositorNodeOutputFile')
    d = os.path.join(tempfile.gettempdir(), 'ukiyo_lines')
    os.makedirs(d, exist_ok=True)
    tok = uuid.uuid4().hex[:10]
    fo.base_path = d
    fo.format.file_format = 'PNG'; fo.format.color_mode = 'RGBA'; fo.format.color_depth = '8'
    fo.file_slots[0].path = 'L_' + tok + '_'
    nt.links.new(rl.outputs['Freestyle'], fo.inputs[0])
    sc.frame_current = 1
    CFG['lines'] = os.path.join(d, 'L_' + tok + '_0001.png')
    # 설정은 옆 파일로 (도장 메모는 512 바이트에서 잘림), 메모에는 그 파일 경로만
    cj = os.path.join(d, 'C_' + tok + '.json')
    with open(cj, 'w', encoding='utf-8') as f:
        json.dump(CFG, f)
    # 후처리 설정 -> PNG 메타데이터
    sc.render.use_stamp = False
    for kk in ('date', 'time', 'render_time', 'frame', 'frame_range', 'memory', 'hostname', 'camera', 'lens',
               'scene', 'marker', 'filename', 'sequencer_strip'):
        try:
            setattr(sc.render, 'use_stamp_' + kk, False)
        except Exception:
            pass
    sc.render.use_stamp_note = True
    sc.render.stamp_note_text = json.dumps({'cfg': cj})
    sc.eevee.taa_render_samples = 32
