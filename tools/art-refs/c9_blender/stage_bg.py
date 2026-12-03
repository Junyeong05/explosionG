"""c9 싸움터 바닥 둘 (bg_mid · bg_full): 위에서 똑바로 내려다본 정사영 툰 렌더, 720x1280.

1 논리 단위 = 2 px = Blender 1 단위. 논리 (x, y 아래로) -> 월드 (x-180, 320-y). 카메라 위쪽 = +Y.
해는 무기와 같은 카메라 기준 왼쪽 위 (L_CAM). 평평한 바닥은 '바탕' 단, 위로 기운 모따기는 '밝음', 아래는 '그늘'.
어둡고 대비 낮게: 세 단 색을 서로 가깝게 둔다. 그을음 · 윗 HUD 가라앉히기는 stage_post.py.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import rig
from rig import lin4, _m, _mix, _nodes, hex3, outline_mat, NAVY

LINE = 560.0            # 방어선 (논리 y)
WALL = (552.5, 567.5)   # 벽 띠
GROUND_TOP = 2.2        # 바닥 돌 윗면 z

def W(x, y, z=0.0):
    return (x - 180.0, 320.0 - y, z)

# ---------------------------------------------------------------- 재질
_G = {}

def gtoon(name, base, shadow, light, mott=0.0, mott_dark=None, mott_light=None, mott_scale=0.05,
          aniso=(1, 1, 1), speck=0.0, speck_col=None, steps=(0.24, 0.64)):
    """툰 3단 + 두 단으로 끊은 얼룩(noise) + 잔 점. 좌표 = 물체 좌표 (= 월드, 논리 단위)."""
    if name in _G:
        return _G[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    dif = N.new('ShaderNodeBsdfDiffuse')
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(shadow)
    els[1].position = steps[0]; els[1].color = lin4(base)
    e = els.new(steps[1]); e.color = lin4(light)
    L.new(bw.outputs[0], ramp.inputs[0])
    col = ramp.outputs[0]
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = aniso
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    if mott > 0:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = mott_scale
        nz.inputs['Detail'].default_value = 3.0; nz.inputs['Roughness'].default_value = 0.55
        L.new(mp.outputs[0], nz.inputs['Vector'])
        if mott_dark:
            k = _m(N, L, 'GREATER_THAN', nz.outputs['Fac'], 0.57)
            col = _mix(N, L, _m(N, L, 'MULTIPLY', k, mott), col, mott_dark)
        if mott_light:
            k = _m(N, L, 'LESS_THAN', nz.outputs['Fac'], 0.42)
            col = _mix(N, L, _m(N, L, 'MULTIPLY', k, mott), col, mott_light)
    if speck > 0:
        nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 1.6
        nz2.inputs['Detail'].default_value = 0.0
        L.new(tc.outputs['Object'], nz2.inputs['Vector'])
        k = _m(N, L, 'GREATER_THAN', nz2.outputs['Fac'], 0.66)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', k, speck), col, speck_col)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _G[name] = m
    return m

# ---------------------------------------------------------------- 메시 묶음
class Bucket:
    """재질 하나 = 메시 하나에 볼록 덩어리를 모아 넣는다 (돌 수백 개)."""
    def __init__(self):
        self.bms = {}
        self.mats = {}
        self.ol = {}

    def bm(self, mat, outline=0.0):
        k = mat.name + ('#ol%.2f' % outline if outline else '')
        if k not in self.bms:
            self.bms[k] = bmesh.new(); self.mats[k] = mat; self.ol[k] = outline
        return self.bms[k]

    def hull(self, pts, mat, outline=0.0):
        bm = self.bm(mat, outline)
        vs = [bm.verts.new(p) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=vs)
        junk = {g for g in res['geom_interior'] + res['geom_unused'] if isinstance(g, bmesh.types.BMVert)}
        if junk:
            bmesh.ops.delete(bm, geom=list(junk), context='VERTS')

    def link(self):
        for k, bm in self.bms.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(k)
            bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(k, me)
            bpy.context.scene.collection.objects.link(ob)
            me.materials.append(self.mats[k])
            if self.ol[k]:
                add_outline(ob, self.ol[k])
        self.bms = {}

def add_outline(ob, th, color=NAVY):
    n = len(ob.data.materials)
    ob.data.materials.append(outline_mat(color))
    md = ob.modifiers.new('outline', 'SOLIDIFY')
    md.thickness = th; md.offset = 1.0; md.use_flip_normals = True; md.use_rim = False
    md.use_even_offset = False; md.use_quality_normals = True; md.material_offset = n

# ---------------------------------------------------------------- 다각형 도구 (논리 좌표 2D)
def centroid(p):
    return (sum(a[0] for a in p) / len(p), sum(a[1] for a in p) / len(p))

def scale2(p, k, c=None):
    c = c or centroid(p)
    return [(c[0] + (a[0] - c[0]) * k, c[1] + (a[1] - c[1]) * k) for a in p]

def inset2(p, d):
    """볼록 다각형을 d 만큼 안으로 (모서리 길이와 무관하게 대략)."""
    c = centroid(p)
    r = min(math.hypot(a[0] - c[0], a[1] - c[1]) for a in p)
    return scale2(p, max(0.1, 1 - d / max(r, 1e-3)), c)

def rot2(p, deg, c=None):
    c = c or centroid(p)
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    return [(c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca) for x, y in p]

def clip(p, n, d):
    """n·x <= d 쪽만 남김."""
    out = []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        da = n[0] * a[0] + n[1] * a[1] - d
        db = n[0] * b[0] + n[1] * b[1] - d
        if da <= 0:
            out.append(a)
        if da * db < 0:
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out

def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def stone(B, poly, mat, top=GROUND_TOP, ch=1.4, rise=0.55, tilt=(0.0, 0.0), outline=0.0):
    """논리 다각형 -> 모따기 판석. tilt=(x 기울기, y 기울기) 윗면 높이 차 (단위/단위)."""
    c = centroid(poly)
    def z(x, y, base):
        return base + (x - c[0]) * tilt[0] + (y - c[1]) * tilt[1]
    pts = [W(x, y, 0.0) for x, y in poly]
    pts += [W(x, y, z(x, y, top - rise)) for x, y in poly]
    pts += [W(x, y, z(x, y, top)) for x, y in inset2(poly, ch)]
    B.hull(pts, mat, outline)

def seg(B, a, b, w, z, mat):
    """바닥 위 가는 금 (논리 좌표)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    q = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    B.hull([W(x, y, z) for x, y in q] + [W(x, y, z + 0.05) for x, y in q], mat)

def crack(B, rnd, x, y, length, mat, z=GROUND_TOP + 0.02, w=0.7):
    a = rnd.uniform(0, math.pi * 2)
    p = (x, y)
    for i in range(rnd.randint(2, 4)):
        a += rnd.uniform(-0.8, 0.8)
        q = (p[0] + math.cos(a) * length / 3, p[1] + math.sin(a) * length / 3)
        seg(B, p, q, w, z, mat)
        if rnd.random() < 0.3:
            b = a + rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.2)
            seg(B, q, (q[0] + math.cos(b) * length / 5, q[1] + math.sin(b) * length / 5), w * 0.8, z, mat)
        p = q

def pebble(B, rnd, x, y, s, mat, ol=0.5):
    pts = []
    n = rnd.randint(7, 10)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.3, 0.3)
        r = s * rnd.uniform(0.6, 1.0)
        pts.append((x + math.cos(a) * r, y + math.sin(a) * r * rnd.uniform(0.7, 1.0)))
    h = GROUND_TOP + s * rnd.uniform(0.5, 0.9)
    P = [W(px, py, GROUND_TOP) for px, py in pts]
    P += [W(px, py, GROUND_TOP + (h - GROUND_TOP) * 0.6) for px, py in scale2(pts, 0.85)]
    c = centroid(pts)
    cx, cy = c[0] + rnd.uniform(-0.25, 0.25) * s, c[1] + rnd.uniform(-0.25, 0.25) * s
    P += [W(cx + (px - c[0]) * 0.4, cy + (py - c[1]) * 0.4, h) for px, py in pts[::2]]
    B.hull(P, mat, ol)

# ---------------------------------------------------------------- 장면
def setup():
    sc = rig.setup_scene(720, samples=32)
    sc.render.resolution_x = 720; sc.render.resolution_y = 1280
    sc.render.film_transparent = False
    camd = bpy.data.cameras.new('cam'); camd.type = 'ORTHO'
    camd.sensor_fit = 'VERTICAL'; camd.ortho_scale = 640
    camd.clip_start = 1; camd.clip_end = 1000
    cam = bpy.data.objects.new('cam', camd); sc.collection.objects.link(cam)
    cam.location = (0, 0, 300); cam.rotation_euler = (0, 0, 0)
    sc.camera = cam
    Lw = rig.L_CAM
    ld = bpy.data.lights.new('key', 'SUN'); ld.energy = math.pi; ld.use_shadow = False; ld.angle = 0.0
    lo = bpy.data.objects.new('key', ld); sc.collection.objects.link(lo)
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    _G.clear()
    return sc

def underlay(B, mat, y0, y1):
    B.hull([W(x, y, z) for x in (-4, 364) for y in (y0, y1) for z in (-2, 0)], mat)

def wall(B, rnd):
    """방어선: 돌 벽 한 줄 + 쇠 갓 레일 (위 가장자리 = 레일 가운데 y=560)."""
    st = gtoon('wall_st', '#272a32', '#17191f', '#30333c', mott=0.5, mott_dark='#22252c', mott_scale=0.12)
    st2 = gtoon('wall_st2', '#24272e', '#16181d', '#2d3039', mott=0.5, mott_dark='#202229', mott_scale=0.12)
    iron = gtoon('rail', '#2b2f39', '#15171d', '#3a3f4a')
    plate = gtoon('rail_pl', '#23262e', '#121419', '#30343e')
    rv = gtoon('rail_rv', '#33373f', '#16181d', '#454a55')
    shade = gtoon('wall_sh', '#0c0d11', '#0c0d11', '#0c0d11')
    y0, y1 = WALL
    x = -4.0
    i = 0
    while x < 364:
        w = rnd.uniform(20, 32)
        stone(B, rect(x + 0.5, y0, x + w - 0.5, y1), st if i % 2 else st2, top=GROUND_TOP + 7.0, ch=1.8, rise=1.0,
              outline=0.7)
        x += w; i += 1
    # 적 쪽 가장자리 낮은 갓돌 (성가퀴 박자)
    xx = 4.0
    while xx < 360:
        stone(B, rect(xx, y0 - 0.5, xx + 26, y0 + 5.0), st2, top=GROUND_TOP + 10.5, ch=1.6, rise=1.4, outline=0.7)
        xx += 40
    # 쇠 갓 레일
    B.hull([W(xx, yy, z) for xx in (-4, 364) for yy in (LINE - 3.2, LINE + 3.2) for z in (GROUND_TOP + 6.6, GROUND_TOP + 8.6)]
           + [W(xx, yy, GROUND_TOP + 9.6) for xx in (-4, 364) for yy in (LINE - 2.0, LINE + 2.0)], iron, 0.6)
    for xx in range(18, 360, 60):
        B.hull([W(xx + dx, LINE + dy, z) for dx in (-2.4, 2.4) for dy in (-6.6, 6.6)
                for z in (GROUND_TOP + 6.9, GROUND_TOP + 10.1)], plate, 0.5)
        for dy in (-4.4, 4.4):
            B.hull([W(xx + 1.1 * math.cos(a), LINE + dy + 1.1 * math.sin(a), z)
                    for a in [k * math.pi / 3 for k in range(6)] for z in (GROUND_TOP + 10.0, GROUND_TOP + 10.6)], rv)
    for xx in range(48, 360, 60):
        for dx in (-9, 0, 9):
            B.hull([W(xx + dx + 0.9 * math.cos(a), LINE + 0.9 * math.sin(a), z)
                    for a in [k * math.pi / 3 for k in range(6)] for z in (GROUND_TOP + 9.4, GROUND_TOP + 10.0)], rv)
    # 벽 뒤 그늘 띠 (두 단)
    B.hull([W(xx, yy, z) for xx in (-4, 364) for yy in (y1, y1 + 3.0) for z in (GROUND_TOP + 0.1, GROUND_TOP + 0.2)],
           shade)

def deck(B, rnd):
    """벽 뒤 갑판: 가로 널빤지 + 끝 리벳. 받침이 아무 x 에나 올라가니 고르게 차분하게."""
    pl = [gtoon('plank%d' % k, b, '#0e0f13', '#17191f', mott=0.6, mott_dark='#101216', mott_scale=0.08,
                aniso=(0.12, 1.0, 1.0)) for k, b in enumerate(('#13151b', '#121419', '#14161c'))]
    rv = gtoon('deck_rv', '#1b1e25', '#0e0f13', '#22252d')
    underlay(B, gtoon('deck_gap', '#0b0c0f', '#0b0c0f', '#0b0c0f'), WALL[1] - 1, 644)
    y = WALL[1] + 0.4
    row = 0
    while y < 640:
        h = 9.0
        x = -rnd.uniform(0, 60)
        while x < 364:
            w = rnd.uniform(70, 120)
            stone(B, rect(x + 0.35, y + 0.35, x + w - 0.35, y + h - 0.35), pl[rnd.randrange(3)], top=GROUND_TOP,
                  ch=0.6, rise=0.25)
            for xe in (x + 3.0, x + w - 3.0):
                if -2 < xe < 362:
                    B.hull([W(xe + 0.8 * math.cos(a), y + h / 2 + 0.8 * math.sin(a), z)
                            for a in [k * math.pi / 3 for k in range(6)] for z in (GROUND_TOP, GROUND_TOP + 0.5)], rv)
            x += w
        y += h; row += 1

def flag_mats(prefix, bases, shadow, light, md, ml, speck_col):
    return [gtoon('%s%d' % (prefix, k), b, shadow, light, mott=0.55, mott_dark=md, mott_light=ml, mott_scale=0.07,
                  speck=0.5, speck_col=speck_col) for k, b in enumerate(bases)]

def bg_mid():
    """닳은 판석 광장: 30 단위 격자가 돌 이음으로 남음 (60 px), 금 몇 줄 · 작은 부스러기."""
    setup()
    rnd = random.Random(7)
    B = Bucket()
    mats = flag_mats('flag', ('#1a1d25', '#1c1f27', '#191c23', '#1b1e27'), '#13151b', '#22262f',
                     '#171a21', '#1e2129', '#16181f')
    underlay(B, gtoon('mortar', '#101217', '#101217', '#101217', mott=0.6, mott_dark='#0d0f13', mott_scale=0.1),
             -4, WALL[0] + 1)
    taken = set()
    for gy in range(0, 19):
        for gx in range(0, 12):
            if (gx, gy) in taken:
                continue
            x0, y0 = gx * 30, gy * 30 - 18   # 줄을 방어선에 맞춤 (552 = 19*30-18)
            x1, y1 = x0 + 30, y0 + 30
            r = rnd.random()
            if r < 0.14 and gx < 11 and (gx + 1, gy) not in taken:
                x1 += 30; taken.add((gx + 1, gy))
            elif r < 0.24 and gy < 18:
                y1 += 30; taken.add((gx, gy + 1))
            y0 = max(y0, -4); y1 = min(y1, WALL[0] + 0.5)
            g = 0.55
            poly = rect(x0 + g, y0 + g, x1 - g, y1 - g)
            edge = min(x0, 360 - x1) < 40
            if rnd.random() < (0.22 if edge else 0.08):
                # 모서리 이 빠짐
                c = rnd.choice(poly)
                cc = centroid(poly)
                n = (c[0] - cc[0], c[1] - cc[1]); ln = math.hypot(*n); n = (n[0] / ln, n[1] / ln)
                poly = clip(poly, n, n[0] * c[0] + n[1] * c[1] - rnd.uniform(3, 7))
            stone(B, poly, mats[rnd.randrange(4)], tilt=(rnd.uniform(-0.006, 0.006), rnd.uniform(-0.006, 0.006)))
            if y0 > 72 and rnd.random() < (0.22 if edge else 0.08):
                cx, cy = centroid(poly)
                crack(B, rnd, cx + rnd.uniform(-6, 6), cy + rnd.uniform(-6, 6), rnd.uniform(12, 22),
                      gtoon('crack', '#0f1115', '#0f1115', '#0f1115'))
    peb = gtoon('pebble', '#1d2028', '#111318', '#272a33')
    for i in range(26):
        side = rnd.choice((-1, 1))
        x = 180 + side * rnd.uniform(110, 176)
        y = rnd.uniform(90, 540)
        pebble(B, rnd, x, y, rnd.uniform(1.2, 2.6), peb)
    wall(B, rnd)
    deck(B, rnd)
    B.link()

def bg_full():
    """전쟁터 진입로: 깨지고 어긋난 판석 · 가운데 길 · 가장자리 잔해 · 탄피. 그을음은 stage_post."""
    setup()
    rnd = random.Random(11)
    B = Bucket()
    mats = flag_mats('flagf', ('#1a1c24', '#1c1e26', '#181b22', '#1b1d25'), '#121419', '#21242d',
                     '#16181f', '#1d2028', '#15171d')
    road = flag_mats('road', ('#181b22', '#191c23', '#171a21'), '#111318', '#1f222b', '#15171d', '#1c1f27',
                     '#14161c')
    curb = gtoon('curb', '#1e2129', '#121419', '#262a33', mott=0.5, mott_dark='#1a1d24', mott_scale=0.1)
    earth = gtoon('earth', '#15161a', '#15161a', '#15161a', mott=0.7, mott_dark='#121316', mott_light='#18191d',
                  mott_scale=0.05, speck=0.5, speck_col='#1b1c20')
    crackm = gtoon('crack', '#0f1115', '#0f1115', '#0f1115')
    underlay(B, earth, -4, WALL[0] + 1)
    RX0, RX1 = 120, 240
    # 가운데 길: 엇갈려 깐 큰 돌 (28 x 20, 이음 가늘게) + 연석. 적이 몰리는 곳이라 차분하게
    yy = WALL[0] - 0.5
    row = 0
    while yy > -4:
        y0 = yy - 20
        x = RX0 + 4 + (14 if row % 2 else 0) - 28
        while x < RX1 - 4:
            a, b = max(x, RX0 + 4), min(x + 28, RX1 - 4)
            if b - a > 3:
                stone(B, rect(a + 0.3, y0 + 0.3, b - 0.3, yy - 0.3), road[rnd.randrange(3)], ch=1.0, rise=0.4,
                      tilt=(rnd.uniform(-0.006, 0.006), rnd.uniform(-0.006, 0.006)))
            x += 28
        yy = y0; row += 1
    for cx in (RX0, RX1 - 4):
        y = WALL[0] - 0.5
        while y > -4:
            stone(B, rect(cx + 0.4, y - 29.6, cx + 3.6, y - 0.4), curb, ch=0.8, rise=0.5, top=GROUND_TOP + 0.6)
            y -= 30
    # 길 밖 판석: 어긋나고 깨지고 몇 개는 빠짐 (가장자리일수록 심하게)
    for gy in range(0, 19):
        for gx in list(range(0, 4)) + list(range(8, 12)):
            x0, y0 = gx * 30, gy * 30 - 18
            x1, y1 = x0 + 30, y0 + 30
            y0 = max(y0, -4); y1 = min(y1, WALL[0] + 0.5)
            edge_d = min(x1, 360 - x0) if gx < 4 else min(360 - x0, x1)
            wild = 1.0 - min(1.0, (min(x0, 360 - x1)) / 120.0)   # 1 = 바깥 가장자리
            if y0 > 80 and rnd.random() < 0.04 + 0.12 * wild:
                continue   # 빠진 돌 -> 흙
            g = 0.6 + rnd.uniform(0, 1.2) * wild
            poly = rect(x0 + g, y0 + g, x1 - g, y1 - g)
            poly = rot2(poly, rnd.uniform(-3, 3) * wild)
            poly = [(px + rnd.uniform(-0.5, 0.5) * wild, py) for px, py in poly]
            tl = (rnd.uniform(-0.015, 0.015) * wild, rnd.uniform(-0.015, 0.015) * wild)
            m = mats[rnd.randrange(4)]
            if y0 > 72 and rnd.random() < 0.08 + 0.3 * wild:
                # 둘로 깨짐
                c = centroid(poly)
                a = rnd.uniform(0, math.pi)
                n = (math.cos(a), math.sin(a))
                d = n[0] * c[0] + n[1] * c[1] + rnd.uniform(-5, 5)
                for sgn in (1, -1):
                    piece = clip(poly, (n[0] * sgn, n[1] * sgn), d * sgn - 0.7)
                    if len(piece) >= 3:
                        piece = rot2(piece, rnd.uniform(-4, 4) * wild)
                        stone(B, piece, m, tilt=(rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03)))
            else:
                if rnd.random() < 0.15 + 0.2 * wild:
                    c = rnd.choice(poly)
                    cc = centroid(poly)
                    nn = (c[0] - cc[0], c[1] - cc[1]); ln = math.hypot(*nn); nn = (nn[0] / ln, nn[1] / ln)
                    poly = clip(poly, nn, nn[0] * c[0] + nn[1] * c[1] - rnd.uniform(3, 9))
                stone(B, poly, m, tilt=tl)
                if y0 > 72 and rnd.random() < 0.12 + 0.2 * wild:
                    cx, cy = centroid(poly)
                    crack(B, rnd, cx, cy, rnd.uniform(12, 24), crackm)
    # 잔해 덩이 (가장자리 위주, 길 밖)
    rub = gtoon('rubble', '#22252d', '#111318', '#2d3039', mott=0.4, mott_dark='#1e2028', mott_scale=0.2)
    rub2 = gtoon('rubble2', '#1e2028', '#0f1115', '#292c34')
    for i in range(10):
        side = rnd.choice((-1, 1))
        cx = 180 + side * rnd.uniform(130, 168)
        cy = rnd.uniform(110, 520)
        for k in range(rnd.randint(4, 7)):
            pebble(B, rnd, cx + rnd.uniform(-10, 10), cy + rnd.uniform(-8, 8), rnd.uniform(2.5, 6.5) if k < 2 else
                   rnd.uniform(1.5, 3.5), rub if k % 2 else rub2, ol=0.7)
    for i in range(30):
        side = rnd.choice((-1, 1))
        pebble(B, rnd, 180 + side * rnd.uniform(70, 176), rnd.uniform(90, 545), rnd.uniform(0.9, 2.0), rub2, ol=0.45)
    # 탄피 (빛바랜 놋쇠, 아주 어둡게)
    brass = gtoon('casing', '#2a2720', '#17161a', '#38332a')
    for i in range(22):
        side = rnd.choice((-1, 1))
        x = 180 + side * rnd.uniform(96, 172)
        y = rnd.uniform(130, 545)
        a = rnd.uniform(0, math.pi)
        L, r = rnd.uniform(4.0, 5.5), 1.05
        d = (math.cos(a), math.sin(a)); n = (-d[1], d[0])
        P = []
        for t in (-L / 2, L / 2):
            for k in range(6):
                ang = k * math.pi / 3
                off = math.cos(ang) * r
                P.append(W(x + d[0] * t + n[0] * off, y + d[1] * t + n[1] * off,
                           GROUND_TOP + r + math.sin(ang) * r))
        B.hull(P, brass, 0.4)
    wall(B, rnd)
    deck(B, rnd)
    B.link()

BGS = {'bg_mid': bg_mid, 'bg_full': bg_full}
