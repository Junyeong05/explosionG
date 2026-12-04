"""c9 Blender 공통 장비: 장면 · 카메라 · 빛 · 툰 재질 · 외곽선 · 모델링 도구.

문법 (모든 무기 같게)
- 정사영 카메라, 빛은 카메라 기준 왼쪽 위 앞 (해 하나, 그림자 없음)
- 툰: Diffuse -> Shader to RGB -> ColorRamp(Constant) 3단 (그늘/바탕/밝음) + 모서리 반짝 단 + 선택적 반짝 하나
- 결 층: 물체 좌표 이음선(panel) · 나뭇결(grain) · 무늬 띠(bands) · 그을음(grad) · 화면 해칭(hatch)
- 외곽선: inverted hull (Solidify 뒤집기 + 뒷면 가리기), 굵기 = 물건 크기 x OUTLINE_K (한 굵기)
- 색은 hex(sRGB) 로 적고 노드에는 선형으로 넣는다 (Standard 변환이라 적은 색 그대로 나옴)
"""
import bpy, bmesh, math, colorsys
from mathutils import Vector, Matrix, Euler

# ---------------------------------------------------------------- 공통 상수
L_CAM = Vector((-0.7, 1.3, 0.8)).normalized()   # 빛 쪽 (카메라 공간: x 오른쪽, y 위, z 보는 사람 쪽)
STEPS = (0.24, 0.64)                             # 램프 문턱: 그늘 | 바탕 | 밝음
HL_STEP = 0.86                                   # 이 위는 모서리 반짝 (위 · 왼쪽 위 모따기)
OUTLINE_K = 0.030                                # 외곽선 굵기 / 물건 가장 긴 변
NAVY = '#0e1019'
# c10 그림체 키트 (style_<키>.py 모듈). None 이면 c9 그대로. render_all.py --style 로 정한다.
# 모듈이 가질 수 있는 것: toon(name, base, **kw) · glow(name, color, core=None) · after_build(objs) · finish_kw (dict) · after_finish(cam)
STYLE = None
BROWN = '#180f0a'

# ---------------------------------------------------------------- 색
def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hex3(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

def lin4(h):
    r, g, b = hex3(h) if isinstance(h, str) else h
    return (srgb2lin(r), srgb2lin(g), srgb2lin(b), 1.0)

def _hsv_shift(rgb, dh_target, dh_amt, s_mul, v_mul, v_add=0.0):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    # 색상을 목표 쪽으로 조금 돌림 (그늘은 남보라, 빛은 노랑 쪽)
    d = ((dh_target - h + 0.5) % 1.0) - 0.5
    h = (h + max(-dh_amt, min(dh_amt, d))) % 1.0
    s = max(0, min(1, s * s_mul))
    v = max(0, min(1, v * v_mul + v_add))
    return colorsys.hsv_to_rgb(h, s, v)

def tones(base, shadow=None, light=None):
    """base hex -> (shadow, base, light) sRGB 튜플."""
    b = hex3(base)
    sh = hex3(shadow) if shadow else _hsv_shift(b, 0.70, 0.04, 1.12, 0.48)
    li = hex3(light) if light else _hsv_shift(b, 0.13, 0.025, 0.80, 1.22, 0.1)
    return sh, b, li

# ---------------------------------------------------------------- 장면
def clear_scene():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                 bpy.data.cameras, bpy.data.node_groups, bpy.data.images, bpy.data.curves):
        for it in list(coll):
            coll.remove(it)
    _MATS.clear()

def setup_scene(res=1024, samples=24):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples = samples
    sc.render.film_transparent = True
    sc.render.filter_size = 1.0
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0
    sc.view_settings.gamma = 1
    sc.render.use_freestyle = False
    w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W')
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0, 0, 0, 1)
    bg.inputs[1].default_value = 0.0
    sc.world = w
    return sc

# ---------------------------------------------------------------- 재질
_MATS = {}

def _nodes(m):
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return nt, out

def _m(N, L, op, a, b=None):
    """수학 노드 하나: a, b 는 소켓 또는 숫자."""
    n = N.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]

def _mix(N, L, fac, c1, c2):
    """색 섞기: fac(소켓/숫자), c1 소켓, c2 소켓 또는 hex/튜플."""
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    if isinstance(fac, (int, float)):
        mx.inputs['Factor'].default_value = fac
    else:
        L.new(fac, mx.inputs['Factor'])
    L.new(c1, mx.inputs[6])
    if isinstance(c2, (str, tuple)):
        mx.inputs[7].default_value = lin4(c2)
    else:
        L.new(c2, mx.inputs[7])
    return mx.outputs[2]

def _darker(rgb, k):
    return _hsv_shift(rgb, 0.70, 0.02, 1.05, k)

def toon(name, base, *a, **kw):
    """툰 재질 (그림체 키트가 있으면 키트가 바꿔 만든다). 원래 재질은 toon_base."""
    if STYLE is not None and hasattr(STYLE, 'toon'):
        return STYLE.toon(name, base, *a, **kw)
    return toon_base(name, base, *a, **kw)

def toon_base(name, base, shadow=None, light=None, spec=0.0, hatch=0.0, hatch_n=48, hatch_base=0.0,
         steps=None, two_tone=False, outline=None, hl=True, panel=None, grain=0.0, bands=None, grad=None):
    """툰 재질: 그늘 / 바탕 / 밝음 + 모서리 반짝 단(hl) 의 끊어진 단계.
    spec   : 반짝(흰빛) 세기 (금속)
    hatch  : 그늘에 화면 사선 해칭 (판화 · 먹), hatch_base: 바탕 단에도 가는 해칭
    panel  : (축 'x'|'z'|'xz', 간격, 굵기[, 밀기]) 물체 좌표 이음선 (판 이음 · 패널 선)
    grain  : 나뭇결 줄 (0..1)
    bands  : (축, 간격, 굵기, 색) 굵은 무늬 띠 (우키요에 깃 무늬 등)
    grad   : (축, 시작, 끝, 색, 세기) 3단으로 끊은 그을음 · 물빠짐
    """
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    sh, b, li = tones(base, shadow, light)
    t1, t2 = steps or STEPS
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(sh)
    els[1].position = t1; els[1].color = lin4(b)
    if not two_tone:
        e = els.new(t2); e.color = lin4(li)
        if hl:
            hc = tuple(li[i] + (1.0 - li[i]) * 0.5 for i in range(3))
            e = els.new(HL_STEP); e.color = lin4(hc)
    L.new(lv, ramp.inputs[0])
    col = ramp.outputs[0]
    obj = None
    def coord(ax):
        nonlocal obj
        if obj is None:
            tc = N.new('ShaderNodeTexCoord')
            obj = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], obj.inputs[0])
        return obj.outputs['XYZ'.index(ax.upper())]
    def lines(axes, spacing, width, off=0.0):
        mask = None
        for ax in axes:
            c = _m(N, L, 'ADD', coord(ax), off)
            f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, spacing))
            k = _m(N, L, 'LESS_THAN', f, width / spacing)
            mask = k if mask is None else _m(N, L, 'MAXIMUM', mask, k)
        return mask
    if grain > 0:
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = 2.4
        wv.inputs['Distortion'].default_value = 2.2
        wv.inputs['Detail'].default_value = 1.0
        tc2 = N.new('ShaderNodeTexCoord'); L.new(tc2.outputs['Object'], wv.inputs['Vector'])
        k = _m(N, L, 'GREATER_THAN', wv.outputs['Fac'], 0.9)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', k, grain * 0.75), col, _darker(sh, 0.9))
    if panel:
        ax, sp, w = panel[:3]
        off = panel[3] if len(panel) > 3 else 0.0
        col = _mix(N, L, _m(N, L, 'MULTIPLY', lines(ax, sp, w, off), 0.9), col, _darker(sh, 0.6))
    if bands:
        ax, sp, w, bc = bands
        col = _mix(N, L, lines(ax, sp, w), col, bc)
    if grad:
        ax, lo, hi, gc, amt = grad
        f = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', coord(ax), lo), hi - lo)
        f = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', f, 0.0), 0.999)
        f = _m(N, L, 'DIVIDE', _m(N, L, 'FLOOR', _m(N, L, 'MULTIPLY', f, 3.0)), 2.0)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', _m(N, L, 'MINIMUM', f, 1.0), amt), col, gc)
    if hatch > 0 or hatch_base > 0:
        tc = N.new('ShaderNodeTexCoord')
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sep.inputs[0])
        fr = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', _m(N, L, 'ADD', sep.outputs[0], sep.outputs[1]), hatch_n))
        k = _m(N, L, 'MULTIPLY', _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', fr, 0.4),
                                       _m(N, L, 'LESS_THAN', lv, t1)), hatch)
        if hatch_base > 0:
            kb = _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', fr, 0.2), _m(N, L, 'LESS_THAN', lv, t2))
            k = _m(N, L, 'MAXIMUM', k, _m(N, L, 'MULTIPLY', kb, hatch_base))
        col = _mix(N, L, k, col, outline or NAVY)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.18
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        gr = N.new('ShaderNodeValToRGB'); gr.color_ramp.interpolation = 'CONSTANT'
        gr.color_ramp.elements[0].color = (0, 0, 0, 1)
        gr.color_ramp.elements[1].position = 0.55
        gr.color_ramp.elements[1].color = (spec, spec, spec, 1)
        L.new(gbw.outputs[0], gr.inputs[0])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'SCREEN'
        mix.inputs['Factor'].default_value = 1.0
        L.new(col, mix.inputs[6]); L.new(gr.outputs[0], mix.inputs[7])
        col = mix.outputs[2]
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m

def glow(name, color, core=None):
    if STYLE is not None and hasattr(STYLE, 'glow'):
        return STYLE.glow(name, color, core)
    return glow_base(name, color, core)

def glow_base(name, color, core=None):
    """빛나는 면 (용암 · 렌즈 · 눈). core 가 있으면 빛 받는 쪽을 core 색으로."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    if core:
        # 화면을 향한 면일수록 core (프레넬 반대)
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
        ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
        ramp.color_ramp.elements[0].color = lin4(core)
        ramp.color_ramp.elements[1].position = 0.45
        ramp.color_ramp.elements[1].color = lin4(color)
        L.new(lw.outputs['Facing'], ramp.inputs[0])
        L.new(ramp.outputs[0], em.inputs[0])
    else:
        em.inputs[0].default_value = lin4(color)
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m

def outline_mat(color=NAVY):
    name = 'OUTLINE_' + color
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(color)
    nt.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = True
    _MATS[name] = m
    return m

# ---------------------------------------------------------------- 메시 도구
def _link(bm, name, mat, smooth=None, bevel=0.0, bevel_angle=35, sharp_angle=40, outline=True):
    if smooth:
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if e.is_manifold and e.calc_face_angle(0) > math.radians(sharp_angle):
                e.smooth = False
            if e.is_boundary:
                e.smooth = False
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = 1
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(bevel_angle)
        md.use_clamp_overlap = True
        md.harden_normals = False
        md.mark_sharp = True
    ob['outline'] = outline
    return ob

def _xf(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    M = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    if scale:
        M = M @ Matrix.Diagonal(Vector((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)

def box(size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.015, name='box', taper=None, shear=None, **kw):
    """size (x,y,z). taper=(sx,sy) 윗면 비율, shear=(dx,dy) 윗면 밀기."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        if v.co.z > 0:
            if taper:
                v.co.x *= taper[0]; v.co.y *= taper[1]
            if shear:
                v.co.x += shear[0] / size[0]; v.co.y += shear[1] / size[1]
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    _xf(bm, loc, rot)
    return _link(bm, name, mat, bevel=bevel, **kw)

def cyl(r, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, n=10, r2=None, bevel=0.0, smooth=True,
        name='cyl', axis='Z', **kw):
    """원기둥 (r2 주면 원뿔대). axis 로 방향: 'X' 는 X 축을 따라."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    pre = {'Z': (0, 0, 0), 'X': (0, 90, 0), 'Y': (90, 0, 0)}[axis]
    _xf(bm, rot=pre)
    _xf(bm, loc, rot)
    return _link(bm, name, mat, smooth=smooth, bevel=bevel, **kw)

def prism(pts, depth, mat=None, y=0.0, bevel=0.015, name='prism', plane='XZ', loc=(0, 0, 0), rot=(0, 0, 0),
          **kw):
    """2D 다각형(옆 윤곽) 을 깊이 방향으로 밀어낸 판. plane='XZ' 면 Y 로 두께."""
    bm = bmesh.new()
    vs = []
    for p in pts:
        if plane == 'XZ':
            vs.append(bm.verts.new((p[0], y - depth / 2, p[1])))
        elif plane == 'XY':
            vs.append(bm.verts.new((p[0], p[1], y - depth / 2)))
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    d = Vector((0, depth, 0)) if plane == 'XZ' else Vector((0, 0, depth))
    bmesh.ops.translate(bm, vec=d, verts=nv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _xf(bm, loc, rot)
    return _link(bm, name, mat, bevel=bevel, **kw)

def slab(pts, depth, mat=None, y=0.0, inset=0.35, bevel=0.0, name='slab', loc=(0, 0, 0), rot=(0, 0, 0), **kw):
    """옆 윤곽을 가운데가 두툼한 마름모 단면(앞뒤 면이 안쪽으로 줄어듦)으로 — 칼날 · 깃 · 판.
    inset: 앞뒤 면을 윤곽 중심 쪽으로 줄이는 비율."""
    bm = bmesh.new()
    n = len(pts)
    cx = sum(p[0] for p in pts) / n; cz = sum(p[1] for p in pts) / n
    mid = [bm.verts.new((p[0], y, p[1])) for p in pts]
    fr = [bm.verts.new((cx + (p[0] - cx) * (1 - inset), y - depth / 2, cz + (p[1] - cz) * (1 - inset))) for p in pts]
    bk = [bm.verts.new((cx + (p[0] - cx) * (1 - inset), y + depth / 2, cz + (p[1] - cz) * (1 - inset))) for p in pts]
    bm.faces.new(fr[::-1]); bm.faces.new(bk)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fr[i], fr[j], mid[j], mid[i]))
        bm.faces.new((mid[i], mid[j], bk[j], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _xf(bm, loc, rot)
    return _link(bm, name, mat, bevel=bevel, **kw)

def hull(points, mat=None, bevel=0.0, name='hull', loc=(0, 0, 0), rot=(0, 0, 0), smooth=False, **kw):
    """점들의 볼록 껍질 = 깎은 면 덩어리."""
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    junk = {g for g in res['geom_interior'] + res['geom_unused'] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(junk), context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1.0), verts=bm.verts, edges=bm.edges)
    _xf(bm, loc, rot)
    return _link(bm, name, mat, bevel=bevel, smooth=smooth, **kw)

def _ring(c, axis, r, n, phase=0.0, sq=(1.0, 1.0)):
    axis = Vector(axis).normalized()
    up = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(up).normalized(); w = axis.cross(u).normalized()
    out = []
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        out.append(Vector(c) + u * math.cos(a) * r * sq[0] + w * math.sin(a) * r * sq[1])
    return out

def limb(p0, p1, r0, r1, mat=None, n=6, name='limb', sq=(1.0, 1.0), phase=None, **kw):
    """두 점 사이 굵기 줄어드는 각진 기둥 (다리 · 팔 · 목)."""
    ax = Vector(p1) - Vector(p0)
    ph = math.pi / n if phase is None else phase
    pts = _ring(p0, ax, r0, n, ph, sq) + _ring(p1, ax, r1, n, ph, sq)
    return hull(pts, mat, name=name, **kw)

def chunk(center, size, mat=None, top=(1, 1), bot=(1, 1), shift=(0, 0), name='chunk', rot=(0, 0, 0), jitter=0.0,
          seed=0, **kw):
    """윗면/아랫면 비율이 다른 상자 모양 껍질 (몸통 · 머리)."""
    import random
    rnd = random.Random(seed)
    sx, sy, sz = size
    pts = []
    for zf, (tx, ty), (dx, dy) in ((-1, bot, (0, 0)), (1, top, shift)):
        for xf in (-1, 1):
            for yf in (-1, 1):
                p = Vector((xf * sx / 2 * tx + dx, yf * sy / 2 * ty + dy, zf * sz / 2))
                if jitter:
                    p += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1) * 0.3, rnd.uniform(-1, 1))) * jitter
                pts.append(p)
    return hull(pts, mat, name=name, loc=center, rot=rot, **kw)

def rock(center, size, mat=None, seed=0, n=16, flat=0.0, name='rock', rot=(0, 0, 0), corner=0.36, **kw):
    """깎은 면 돌덩이: 상자 안 무작위 점들의 껍질 (점이 많을수록 면이 잘다).
    flat: 위아래를 잘라 판판한 면을 남기는 비율."""
    import random
    rnd = random.Random(seed)
    sx, sy, sz = size
    pts = []
    for i in range(n):
        # 상자와 공 사이: 모서리를 조금 깎은 모양
        while True:
            p = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
            if abs(p.x) ** 3 + abs(p.y) ** 3 + abs(p.z) ** 3 < 1.6:
                break
        if flat:
            p.z = max(-1 + flat, min(1 - flat, p.z))
        pts.append((p.x * sx / 2, p.y * sy / 2, p.z * sz / 2))
    for xf in (-1, 1):
        for yf in (-1, 1):
            for zf in (-1, 1):
                pts.append((xf * sx * corner, yf * sy * corner, zf * sz * corner))
    return hull(pts, mat, name=name, loc=center, rot=rot, **kw)

def torus(R, r, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, n=8, m=5, name='torus', sq=1.0, **kw):
    """고리 (사슬 · 닻 고리). sq>1 이면 길쭉한 고리."""
    bm = bmesh.new()
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c = Vector((math.cos(a) * R * sq, math.sin(a) * R, 0))
        t = Vector((-math.sin(a) * sq, math.cos(a), 0)).normalized()
        rings.append([bm.verts.new(p) for p in _ring(c, t, r, m, math.pi / m)])
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((A[j], A[k], B[k], B[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _xf(bm, loc, rot)
    return _link(bm, name, mat, smooth=True, sharp_angle=60, **kw)

def loft(secs, mat=None, n=8, name='loft', axis='X', jitter=0.0, seed=0, smooth=False, cap=True, **kw):
    """단면들을 이은 관 (몸통 · 동체 · 원뿔 산).
    secs: [((x,y,z), ra, rb), ...]. axis 'X': 단면이 YZ 평면 (ra=y 반지름, rb=z), 'Z': XY 평면."""
    import random
    rnd = random.Random(seed)
    bm = bmesh.new()
    rings = []
    for c, ra, rb in secs:
        ring = []
        for i in range(n):
            a = math.pi / n + 2 * math.pi * i / n
            j = 1 + (rnd.uniform(-1, 1) * jitter if jitter else 0)
            if axis == 'X':
                p = (c[0], c[1] + math.cos(a) * ra * j, c[2] + math.sin(a) * rb * j)
            else:
                p = (c[0] + math.cos(a) * ra * j, c[1] + math.sin(a) * rb * j, c[2])
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            k = (i + 1) % n
            bm.faces.new((A[i], A[k], B[k], B[i]))
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=smooth, **kw)

def mirror_y(ob, y_axis=0.0):
    """Y 반대쪽 짝 (네 다리의 반대편 등)."""
    me = ob.data.copy()
    for v in me.vertices:
        v.co.y = 2 * y_axis - v.co.y
    me.flip_normals()
    o2 = bpy.data.objects.new(ob.name + '_m', me)
    bpy.context.scene.collection.objects.link(o2)
    for md in ob.modifiers:
        if md.type == 'BEVEL':
            n = o2.modifiers.new(md.name, 'BEVEL')
            for a in ('width', 'segments', 'limit_method', 'angle_limit', 'use_clamp_overlap', 'mark_sharp'):
                setattr(n, a, getattr(md, a))
    o2['outline'] = ob.get('outline', True)
    return o2

def rivets(p0, p1, n, mat, r=0.026, axis='Y', name='rivet'):
    """p0 -> p1 사이 리벳 줄 (작은 육각 머리, 외곽선 없음). axis = 머리가 향하는 축."""
    p0, p1 = Vector(p0), Vector(p1)
    for i in range(n):
        t = i / (n - 1) if n > 1 else 0.5
        cyl(r, r * 0.9, tuple(p0.lerp(p1, t)), axis=axis, mat=mat, n=6, smooth=False, name=name, outline=False)

def vent(center, w, h, n, mat, depth=0.02, axis='Y', name='vent'):
    """가로 살 n 개 통풍구 (Y 면 위, 외곽선 없음)."""
    c = Vector(center)
    for i in range(n):
        z = c.z + h * ((i + 0.5) / n - 0.5)
        box((w, depth, h / n * 0.45), (c.x, c.y, z), mat=mat, bevel=0, name=name, outline=False)

def squash(sx=1.0, sy=1.0, sz=1.0):
    """지금 장면의 모든 메시를 원점 기준으로 늘이고 줄임 (외곽선 붙이기 전에, 메시 자체를 바꿈)."""
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        M = ob.matrix_world.copy()
        Mi = M.inverted()
        S = Matrix.Diagonal(Vector((sx, sy, sz, 1)))
        ob.data.transform(Mi @ S @ M)

def recolor(ob, mat):
    ob.data.materials.clear(); ob.data.materials.append(mat)
    return ob

# ---------------------------------------------------------------- 카메라 · 빛 · 외곽선 · 렌더
def _mesh_points(objs, cam_rot=None):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        pts.extend(mw @ v.co for v in me.vertices)
        ev.to_mesh_clear()
    return pts

def finish(view=(8, 14), outline=NAVY, res=1024, outline_k=None, pad=0.04, tilt=0.0):
    """카메라 · 빛 · 외곽선을 붙이고 화면을 맞춘다. view=(고도°, 방위°).
    tilt>0 이면 물건을 앞(+X)이 위로 가게 기울임 (긴 총을 작은 원 받침에 채우려고)."""
    sc = bpy.context.scene
    objs = [o for o in sc.objects if o.type == 'MESH']
    if STYLE is not None:
        if hasattr(STYLE, 'after_build'):
            STYLE.after_build(objs)
        kw = getattr(STYLE, 'finish_kw', {})
        outline = kw.get('outline', outline)
        outline_k = kw.get('outline_k', outline_k)
        if kw.get('no_outline'):
            for o in objs:
                o['outline'] = False
    if tilt:
        R0 = Matrix.Rotation(math.radians(-tilt), 4, 'Y')
        for o in objs:
            o.matrix_world = R0 @ o.matrix_world
    el, az = math.radians(view[0]), math.radians(view[1])
    # 카메라: -Y 쪽에서 +Y 를 봄, az>0 이면 오른쪽(+X) 으로 돌아 앞쪽이 조금 보임
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    rot = (-d).to_track_quat('-Z', 'Y')
    R = rot.to_matrix()
    # 물건 크기 (외곽선 굵기 정하기)
    pts = _mesh_points(objs)
    cam_pts = [R.transposed() @ p for p in pts]
    xs = [p.x for p in cam_pts]; ys = [p.y for p in cam_pts]
    ext = max(max(xs) - min(xs), max(ys) - min(ys))
    th = ext * (outline_k or OUTLINE_K)
    om = outline_mat(outline)
    for ob in objs:
        if not ob.get('outline', True):
            continue
        if ob.data.materials and ob.data.materials[0] and ob.data.materials[0].name.startswith('OUTLINE_'):
            continue
        nslots = len(ob.data.materials)
        ob.data.materials.append(om)
        md = ob.modifiers.new('outline', 'SOLIDIFY')
        md.thickness = th * ob.get('ol_mul', 1.0)
        md.offset = 1.0
        md.use_flip_normals = True
        md.use_rim = False
        md.use_even_offset = False   # True 면 뾰족한 끝에서 외곽선이 가시처럼 튀어나옴
        md.use_quality_normals = True
        md.material_offset = nslots
    # 다시 재서 화면 맞춤 (외곽선 포함)
    pts = _mesh_points(objs)
    cam_pts = [R.transposed() @ p for p in pts]
    xs = [p.x for p in cam_pts]; ys = [p.y for p in cam_pts]; zs = [p.z for p in cam_pts]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    camd = bpy.data.cameras.new('cam'); camd.type = 'ORTHO'
    camd.ortho_scale = max(w, h) * (1 + pad * 2)
    camd.clip_start = 0.01; camd.clip_end = 1000
    cam = bpy.data.objects.new('cam', camd); sc.collection.objects.link(cam)
    dist = (max(zs) - min(zs)) + 20
    centre = R @ Vector((cx, cy, (max(zs) + min(zs)) / 2))
    cam.location = centre + d * dist
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = rot
    sc.camera = cam
    if w >= h:
        sc.render.resolution_x = res; sc.render.resolution_y = max(64, int(res * h / w))
    else:
        sc.render.resolution_y = res; sc.render.resolution_x = max(64, int(res * w / h))
    # 해: 카메라 공간 L_CAM 쪽에서
    Lw = R @ L_CAM
    ld = bpy.data.lights.new('key', 'SUN'); ld.energy = math.pi; ld.use_shadow = False; ld.angle = 0.0
    ld.specular_factor = 1.0
    lo = bpy.data.objects.new('key', ld); sc.collection.objects.link(lo)
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    if STYLE is not None and hasattr(STYLE, 'after_finish'):
        STYLE.after_finish(cam)
    return cam

def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
