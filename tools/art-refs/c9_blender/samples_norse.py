"""c12 norse 샘플: 까마귀 떼 · 멧돼지 · 와이번 (용머리 뱃머리) · 철퇴구 — 우르네스 · 링에리케 · 맘멘 목각.

좌표: X = 앞(오른쪽), Z = 위, -Y = 보는 사람 쪽 (돋을새김이 솟는 쪽). 카메라 정옆 (0°, 0°).
- 판 (카드 컷만): 앞면 y = 0, 아래에 룬 띠 (붉게 칠한 새김 룬) + 안쪽 테 홈
- 짐승 몸: XZ 윤곽을 밀어 낸 돋을새김 (모서리 끌 모따기), 그 위에 얽힘 띠 · 소용돌이 · 새김 홈
- 점 목록의 (x, z, 1) 은 꺾인 점
판 컷 (C11_CUT=board): 판 · 룬 띠 · 곁 짐승을 빼고 대상 하나, 잔 홈은 덜어 냄.
"""
import math, os, random
import bmesh, bpy
from mathutils import Vector
from rig import _link, NAVY
from style_norse import (wood, paint, iron, WOOD, WOOD_D, WOOD_L, RED, BLACK, WHITE, YEL, IRON, RUST,
                         SILVER, nmat)

BOARD = os.environ.get('C11_CUT') == 'board'

_tf = [(0.0, 0.0, 1.0, 1.0)]   # (dx, dz, s, sx)


def _T(x, z):
    dx, dz, s, sx = _tf[-1]
    return (dx + s * x * sx, dz + s * z)


def _S():
    return _tf[-1][2]


class xf:
    """with xf(dx, dz, s, mirror): 안의 그림을 옮기고 · 키우고 · 뒤집음 (깊이도 s 배)."""
    def __init__(self, dx=0.0, dz=0.0, s=1.0, mirror=False):
        self.v = (dx, dz, s, -1.0 if mirror else 1.0)

    def __enter__(self):
        pdx, pdz, ps, psx = _tf[-1]
        dx, dz, s, sx = self.v
        ox, oz = _T(dx, dz)
        _tf.append((ox, oz, ps * s, psx * sx))

    def __exit__(self, *e):
        _tf.pop()


# ------------------------------------------------------------------ 곡선
def curve(pts, n=8, closed=False):
    """Catmull-Rom (꺾인 점은 접선 0). 반환 [(x, z, u)]."""
    P = [(p[0], p[1]) for p in pts]
    cor = [len(p) > 2 and p[2] for p in pts]
    m = len(P)

    def tan(i):
        if cor[i]:
            return (0.0, 0.0)
        if closed:
            a, b = P[(i - 1) % m], P[(i + 1) % m]
        else:
            a, b = P[max(i - 1, 0)], P[min(i + 1, m - 1)]
        return ((b[0] - a[0]) * 0.5, (b[1] - a[1]) * 0.5)

    segs = m if closed else m - 1
    out = []
    for i in range(segs):
        j = (i + 1) % m
        p0, p1, m0, m1 = P[i], P[j], tan(i), tan(j)
        for k in range(n):
            t = k / n
            h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t
            h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
            out.append((h00 * p0[0] + h10 * m0[0] + h01 * p1[0] + h11 * m1[0],
                        h00 * p0[1] + h10 * m0[1] + h01 * p1[1] + h11 * m1[1], i + t))
    if not closed:
        out.append((P[-1][0], P[-1][1], float(m - 1)))
    return out


def _wid(w, u):
    if isinstance(w, (int, float)):
        return w
    i = min(int(u), len(w) - 2)
    t = u - i
    return w[i] * (1 - t) + w[i + 1] * t


def _outline(pts, n):
    out = []
    for x, z, _u in curve(pts, n, True):
        X, Z = _T(x, z)
        if out and abs(out[-1][0] - X) + abs(out[-1][1] - Z) < 1e-5:
            continue
        out.append((X, Z))
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 1e-5:
        out.pop()
    return out


def spiral(c, r0, r1, turns, a0=0.0, cw=False, k=10):
    """소용돌이 점 (안 r0 -> 바깥 r1)."""
    n = max(4, int(turns * k))
    sg = -1 if cw else 1
    out = []
    for i in range(n + 1):
        t = i / n
        a = a0 + sg * 2 * math.pi * turns * t
        r = r0 + (r1 - r0) * t
        out.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r))
    return out


# ------------------------------------------------------------------ 돋을새김 조각
def relief(pts, mat, top=-0.13, d=0.15, n=6, bev=0.30, name='rel'):
    """닫힌 윤곽 -> 앞면 y=top 의 판 조각 (뒤로 d), 앞 모서리는 끌 모따기."""
    c = _outline(pts, n)
    s = _S()
    d *= s
    bm = bmesh.new()
    back = [bm.verts.new((x, top + d, z)) for x, z in c]
    front = [bm.verts.new((x, top, z)) for x, z in c]
    bm.faces.new(back)
    bm.faces.new(front[::-1])
    k = len(c)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((back[i], back[j], front[j], front[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _link(bm, name, mat, outline=False)
    ob['top'] = top
    if bev:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = min(d, 0.16) * bev
        md.segments = 1
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(30)
        md.use_clamp_overlap = True
    return ob


_PROF_G = [(-1, 0), (-0.66, 1), (-0.20, 1), (0, 0.55), (0.20, 1), (0.66, 1), (1, 0)]   # 가운데 홈 띠
_PROF = [(-1, 0), (-0.55, 1), (0.55, 1), (1, 0)]
_PROF_R = [(-1, 0), (-0.80, 0.70), (-0.35, 1), (0.35, 1), (0.80, 0.70), (1, 0)]       # 둥근 띠 (상감)


def band(pts, w, mat, base=-0.13, h=0.045, n=8, closed=False, under=(), groove=True, prof=None,
         yfun=None, name='band', raw=False):
    """솟은 띠 (얽힘 리본 · 소용돌이). w: 굵기 (숫자 · 점마다 목록, 0 이면 뾰족).
    under: [(u0, u1)] 이 구간은 낮게 (다른 띠 밑으로 지나감). yfun(x, z): 바닥 y (구면 위 상감)."""
    c = [(*_T(x, z), u) for x, z, u in (pts if raw else curve(pts, n, closed))]
    if closed:
        c = c + [c[0]]
    s = _S()
    h *= s
    prof = prof or (_PROF_G if groove else _PROF)
    bm = bmesh.new()
    rings = []
    K = len(c)
    for i in range(K):
        if closed:
            a, b = c[(i - 1) % (K - 1)], c[(i + 1) % (K - 1)]
        else:
            a, b = c[max(i - 1, 0)], c[min(i + 1, K - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        u = c[i][2]
        hw = max(_wid(w, u) * s / 2, 0.002)
        hf = 1.0
        for u0, u1 in under:
            if u0 - 0.35 < u < u1 + 0.35:
                t = min(1.0, (u - (u0 - 0.35)) / 0.35, ((u1 + 0.35) - u) / 0.35)
                hf = min(hf, 1 - 0.75 * max(0.0, t))
        x, z = c[i][0], c[i][1]
        y0 = (yfun(x, z) if yfun else base) + 0.012
        rings.append([bm.verts.new((x + nx * p * hw, y0 - q * (h * hf + 0.012), z + nz * p * hw)) for p, q in prof])
    m = len(prof)
    for i in range(K - 1):
        A, B = rings[i], rings[i + 1]
        for j in range(m - 1):
            bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    if not closed:
        bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=True, sharp_angle=28, outline=False)


def bandshape(pts, w, mat, top=-0.13, d=0.15, n=8, name='bshape', bev=0.30):
    """굵은 띠 윤곽 (목 · 꼬리) 을 돋을새김 조각으로: 중심선 + 굵기 -> 닫힌 윤곽."""
    c = curve(pts, n, False)
    K = len(c)
    Lft, Rgt = [], []
    for i in range(K):
        a, b = c[max(i - 1, 0)], c[min(i + 1, K - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        hw = _wid(w, c[i][2]) / 2
        Lft.append((c[i][0] + nx * hw, c[i][1] + nz * hw, 1))
        Rgt.append((c[i][0] - nx * hw, c[i][1] - nz * hw, 1))
    return relief(Lft + Rgt[::-1], mat, top=top, d=d, n=1, name=name, bev=bev)


def cut(target, strokes, mat, w=0.028, depth=0.03, top=None, n=6, taper=True):
    """V 홈 새기기 (불리언 빼기): strokes = [점 목록 ...] (열린 곡선). 홈 안은 mat 색."""
    s = _S()
    top = target.get('top', -0.13) if top is None else top
    w *= s
    depth *= s
    bm = bmesh.new()
    jr = random.Random(len(strokes) * 7 + 1)
    for st in strokes:
        jx, jz = jr.uniform(-1, 1) * 4e-4, jr.uniform(-1, 1) * 4e-4   # 겹친 끝점이 딱 맞물리면 불리언이 실패함
        c = [(*_T(x + jx, z + jz), u) for x, z, u in curve(st, n, False)]
        K = len(c)
        if K < 2:
            continue
        rings = []
        for i in range(K):
            a, b = c[max(i - 1, 0)], c[min(i + 1, K - 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / L, dx / L
            t = i / (K - 1)
            f = (0.35 + 0.65 * math.sin(math.pi * t) ** 0.5) if taper else 1.0
            hw = w / 2 * f * (depth + 0.04) / depth
            x, z = c[i][0], c[i][1]
            rings.append([bm.verts.new((x + nx * hw, top - 0.04, z + nz * hw)),
                          bm.verts.new((x, top + depth * f, z)),
                          bm.verts.new((x - nx * hw, top - 0.04, z - nz * hw))])
        for i in range(K - 1):
            A, B = rings[i], rings[i + 1]
            for j in range(3):
                k = (j + 1) % 3
                bm.faces.new((A[j], A[k], B[k], B[j]))
        bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    co = _link(bm, 'cutter', mat, outline=False)
    co['cutter'] = True
    co.hide_render = True
    md = target.modifiers.new('carve', 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.solver = 'EXACT'
    md.object = co
    if hasattr(md, 'material_mode'):
        md.material_mode = 'TRANSFER'
    md.use_self = True
    # 깎기를 모따기보다 먼저 (모따기한 n각형 위에서는 정밀 불리언이 자주 실패)
    target.modifiers.move(len(target.modifiers) - 1, 0)
    for m2 in target.modifiers:
        if m2.type == 'BEVEL':
            m2.width = min(m2.width, w * 0.45)
    # 정밀 불리언은 윤곽이 스스로 겹치면 아무것도 안 깎는다 -> 그 홈은 빼고 알림 (빠른 불리언은 면을 깨뜨림)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg)
    me = ev.to_mesh()
    ok = any(p.material_index < len(me.materials) and me.materials[p.material_index]
             and me.materials[p.material_index].name == mat.name for p in me.polygons)
    ev.to_mesh_clear()
    if not ok:
        print('@@ carve failed on', target.name)
        target.modifiers.remove(md)
    return co


def eye(c, L, mat_white=None, ang=8.0, top=-0.17, pupil=BLACK):
    """아몬드 눈: 솟은 아몬드 + 검은 눈동자."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    def R(x, z):
        return (c[0] + x * ca - z * sa, c[1] + x * sa + z * ca)
    pts = [(*R(-L / 2, 0), 1), R(-L * 0.15, L * 0.27), R(L * 0.2, L * 0.22), (*R(L / 2, 0.0), 1),
           R(L * 0.2, -L * 0.17), R(-L * 0.15, -L * 0.2)]
    relief(pts, mat_white or paint(WHITE, cover=0.75), top=top, d=0.06, n=4, bev=0.4, name='eye')
    p = [R(L * 0.06 + math.cos(2 * math.pi * i / 8) * L * 0.15, math.sin(2 * math.pi * i / 8) * L * 0.15)
         for i in range(8)]
    relief(p, paint(pupil, cover=0.95), top=top - 0.02, d=0.04, n=2, bev=0.5, name='pupil')


def scroll(path, C, turns=1.3, cw=False, w=0.085, mat=None, base=0.0, h=0.05, under=()):
    """링에리케 덩굴: path 를 따라 오다가 끝에서 C 를 중심으로 안으로 말림 (판 위 낮은 띠)."""
    if BOARD:
        return
    E = path[-1]
    r1 = math.hypot(E[0] - C[0], E[1] - C[1])
    a1 = math.atan2(E[1] - C[1], E[0] - C[0])
    sg = -1 if cw else 1
    k = max(4, int(turns * 9))
    sp = [(C[0] + math.cos(a1 + sg * 2 * math.pi * turns * t) * r1 * (1 - 0.78 * t),
           C[1] + math.sin(a1 + sg * 2 * math.pi * turns * t) * r1 * (1 - 0.78 * t)) for t in (i / k for i in range(1, k + 1))]
    pts = list(path) + sp
    n = len(pts)
    ww = [w * (0.35 + 0.65 * min(1.0, i / 2.0)) * (1 - 0.85 * max(0, i - len(path)) / max(1, k)) for i in range(n)]
    ww[-1] = 0.0
    band(pts, ww, mat or paint(WOOD_L, cover=0.12, tone=WOOD), base=base, h=h, n=4, under=under, name='scroll')


# ------------------------------------------------------------------ 판 · 룬 띠 (카드 컷)
RUNES = {   # 새김 획 (단위 칸 0..0.5 x 0..1), 신 푸사르크
    'f': [[(0, 0), (0, 1)], [(0, 0.5), (0.45, 0.8)], [(0, 0.78), (0.4, 1.0)]],
    'u': [[(0, 0), (0, 1)], [(0, 1), (0.45, 0.6)], [(0.45, 0.6), (0.45, 0)]],
    'th': [[(0, 0), (0, 1)], [(0, 0.75), (0.4, 0.5)], [(0.4, 0.5), (0, 0.25)]],
    'o': [[(0.25, 0), (0.25, 1)], [(0, 0.75), (0.5, 0.45)], [(0.25, 0.6), (0.0, 0.45)]],
    'r': [[(0, 0), (0, 1)], [(0, 1), (0.42, 0.76)], [(0.42, 0.76), (0, 0.52)], [(0, 0.52), (0.42, 0)]],
    'k': [[(0.1, 0), (0.1, 1)], [(0.1, 0.7), (0.45, 1.0)]],
    'h': [[(0.25, 0), (0.25, 1)], [(0, 0.72), (0.5, 0.32)], [(0.5, 0.72), (0, 0.32)]],
    'n': [[(0.25, 0), (0.25, 1)], [(0, 0.66), (0.5, 0.36)]],
    'i': [[(0.2, 0), (0.2, 1)]],
    'a': [[(0.25, 0), (0.25, 1)], [(0, 0.36), (0.5, 0.68)]],
    's': [[(0.45, 1), (0.05, 0.66)], [(0.05, 0.66), (0.45, 0.34)], [(0.45, 0.34), (0.05, 0)]],
    't': [[(0.25, 0), (0.25, 1)], [(0, 0.72), (0.25, 1)], [(0.25, 1), (0.5, 0.72)]],
    'b': [[(0, 0), (0, 1)], [(0, 1), (0.4, 0.76)], [(0.4, 0.76), (0, 0.5)], [(0, 0.5), (0.4, 0.24)],
          [(0.4, 0.24), (0, 0)]],
    'm': [[(0.25, 0), (0.25, 1)], [(0.25, 0.62), (0, 0.95)], [(0.25, 0.62), (0.5, 0.95)]],
    'l': [[(0.1, 0), (0.1, 1)], [(0.1, 1), (0.48, 0.7)]],
    'R': [[(0.25, 0), (0.25, 1)], [(0.25, 0.38), (0, 0.05)], [(0.25, 0.38), (0.5, 0.05)]],
    ':': [[(0.2, 0.30), (0.26, 0.36)], [(0.2, 0.66), (0.26, 0.72)]],
}


def _jag(p, q, rnd, amp, k):
    out = []
    for i in range(k):
        t = i / k
        x = p[0] + (q[0] - p[0]) * t
        z = p[1] + (q[1] - p[1]) * t
        if i:
            dx, dz = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dz) or 1
            o = rnd.uniform(-amp, amp)
            x += -dz / L * o; z += dx / L * o
        out.append((x, z, 1))
    return out


def plank(x0, x1, z0, z1, word, seed=1, band_h=0.20):
    """판자 (짙은 나무) + 아래 룬 띠 (뱀 몸 띠, 붉은 새김 룬) + 안쪽 테 홈."""
    if BOARD:
        return
    rnd = random.Random(seed)
    zb = z0 - band_h - 0.08
    # 위 오른쪽 모서리는 비스듬히 깨져 나감
    cs = [(x0, zb), (x1, zb), (x1, z1 - 0.20), (x1 - 0.24, z1), (x0, z1)]
    amp = [0.010, 0.010, 0.025, 0.008, 0.010]
    pts = []
    for i in range(5):
        pts += _jag(cs[i], cs[(i + 1) % 5], rnd, amp[i], 7 if i != 2 else 4)
    pk = relief(pts, wood('plank', tone=WOOD_D, chisel=1.2), top=0.0, d=0.10, n=1, bev=0.9, name='plank')
    # 안쪽 테 홈 (판 가장자리 따라)
    g = 0.07
    cut(pk, [[(x0 + g, zb + g, 1), (x1 - g, zb + g, 1)], [(x0 + g, z1 - g, 1), (x1 - 0.30, z1 - g, 1)],
             [(x0 + g, zb + g, 1), (x0 + g, z1 - g, 1)], [(x1 - g, zb + g, 1), (x1 - g, z1 - 0.26, 1)]],
        wood('groove', tone=WOOD_D), w=0.03, depth=0.025, top=0.0, n=1, taper=False)
    # 룬 띠: 판 아래쪽을 가로지르는 뱀 몸 (왼쪽은 꼬리로 가늘게, 오른쪽 끝은 머리)
    bz = z0 - band_h / 2 - 0.02
    bh = band_h / 2
    bx0, bx1 = x0 + 0.12, x1 - 0.36
    # 몸 띠: 왼쪽 꼬리는 뾰족하게, 위아래 가장자리 살짝 물결
    body = [(bx0, bz, 1), (bx0 + 0.16, bz + bh * 0.9), (bx0 + 0.5, bz + bh), (bx1 - 0.2, bz + bh * 0.96, 1),
            (bx1 + 0.02, bz + bh, 1), (bx1 + 0.02, bz - bh, 1), (bx1 - 0.2, bz - bh * 0.96, 1), (bx0 + 0.5, bz - bh),
            (bx0 + 0.16, bz - bh * 0.9)]
    rb = relief(body, paint(WOOD_L, cover=0.15, tone=WOOD), top=-0.06, d=0.10, n=5, bev=0.45, name='runeband')
    # 머리 (우르네스 짐승 옆얼굴: 길쭉한 주둥이 · 아몬드 눈 · 뒤로 말린 볏)
    hx = bx1
    head = [(hx - 0.02, bz + bh * 1.05), (hx + 0.10, bz + bh * 1.25), (hx + 0.20, bz + bh * 0.95),
            (hx + 0.33, bz + bh * 0.25, 1), (hx + 0.30, bz - bh * 0.10), (hx + 0.20, bz - bh * 0.20, 1),
            (hx + 0.26, bz - bh * 0.55), (hx + 0.16, bz - bh * 0.95), (hx - 0.02, bz - bh * 1.05)]
    relief(head, paint(RED, cover=0.55), top=-0.075, d=0.12, n=5, bev=0.4, name='bandhead')
    band([(hx + 0.04, bz + bh * 1.10), (hx - 0.08, bz + bh * 1.55), (hx - 0.20, bz + bh * 1.45),
          (hx - 0.16, bz + bh * 1.15)], [0.05, 0.04, 0.025, 0.0], paint(RED, cover=0.5), base=-0.06, h=0.04,
         n=5, groove=False)
    eye((hx + 0.13, bz + bh * 0.35), 0.08, ang=-12, top=-0.09)
    # 룬: 띠를 채울 만큼 되풀이
    st = []
    cw = band_h * 0.58
    x = bx0 + 0.30
    k = 0
    while True:
        ch = word[k % len(word)]
        adv = cw * (0.82 if ch != ':' else 0.55)
        if x + adv > bx1 - 0.08:
            break
        for seg in RUNES[ch]:
            st.append([(x + seg[0][0] * cw, bz - cw / 2 + seg[0][1] * cw, 1),
                       (x + seg[1][0] * cw, bz - cw / 2 + seg[1][1] * cw, 1)])
        x += adv
        k += 1
    cut(rb, st, paint(RED, cover=0.95, edge_wear=0.0), w=0.028, depth=0.024, top=-0.06, n=1, taper=False)


# ------------------------------------------------------------------ 까마귀
_RAVEN_BODY = [(-1.06, 0.13, 1), (-0.86, 0.05), (-1.12, 0.00, 1), (-0.88, -0.06), (-1.04, -0.17, 1),
               (-0.66, -0.12), (-0.30, -0.19), (0.12, -0.17), (0.42, -0.08), (0.60, -0.02), (0.80, -0.01),
               (1.02, -0.07, 1), (0.97, 0.06), (0.84, 0.14), (0.68, 0.22), (0.53, 0.22), (0.40, 0.15),
               (0.10, 0.10), (-0.40, 0.07), (-0.72, 0.08)]
_RAVEN_WING = [(0.30, 0.08), (0.31, 0.40), (0.19, 0.66), (0.02, 0.86), (-0.16, 1.12, 1), (-0.22, 0.84),
               (-0.43, 1.09, 1), (-0.46, 0.78), (-0.70, 0.99, 1), (-0.66, 0.68), (-0.94, 0.83, 1), (-0.80, 0.54),
               (-1.10, 0.60, 1), (-0.84, 0.40), (-0.64, 0.27), (-0.36, 0.13), (-0.06, 0.04, 1)]
_WING_TIPS = [(-0.16, 1.12), (-0.43, 1.09), (-0.70, 0.99), (-0.94, 0.83), (-1.10, 0.60)]


def _raven(detail=True, body_paint=BLACK):
    blk = paint(body_paint, cover=0.92)
    body = relief(_RAVEN_BODY, blk, top=-0.13, d=0.15, n=6, name='rbody')
    wing = relief(_RAVEN_WING, blk, top=-0.19, d=0.12, n=6, name='rwing')
    # 깃 홈 (첫째 깃마다 하나) · 꼬리 홈
    wst = []
    for tx, tz in _WING_TIPS:
        wst.append([(tx * 0.42 + 0.02, tz * 0.48 + 0.30), (tx * 0.86, tz * 0.90 + 0.02)])
    cut(wing, wst, wood('rg', tone=WOOD_D), w=0.045, depth=0.035)
    if detail:
        cut(body, [[(-0.70, 0.03), (-1.00, 0.08)], [(-0.70, -0.02), (-1.02, -0.01)], [(-0.68, -0.07), (-0.96, -0.12)],
                   [(0.78, 0.12), (0.74, 0.04), (0.80, -0.0)], [(0.84, 0.035), (0.99, -0.03)]],
            wood('rg', tone=WOOD_D), w=0.034, depth=0.03)
    # 덮깃 띠 (붉은, 깃 위를 가로지름) + 어깨 소용돌이 (맘멘 결)
    red = paint(RED, cover=0.70)
    band([(0.27, 0.42), (0.10, 0.70), (-0.20, 0.70), (-0.50, 0.58), (-0.78, 0.44), (-0.92, 0.42)],
         [0.075, 0.08, 0.075, 0.065, 0.05, 0.0], red, base=-0.19, h=0.04, n=8)
    sp = spiral((0.10, 0.30), 0.035, 0.17, 1.55, a0=math.radians(200), cw=True)
    band(sp, [0.03] + [0.055] * (len(sp) - 2) + [0.06], red, base=-0.19, h=0.04, n=3)
    # 배 테 띠 (우르네스 겹 윤곽)
    if detail:
        band([(0.50, -0.04), (0.20, -0.11), (-0.20, -0.13), (-0.55, -0.09), (-0.80, -0.04)],
             [0.0, 0.05, 0.05, 0.045, 0.0], paint(BLACK, cover=0.4), base=-0.13, h=0.035, n=8)
    eye((0.66, 0.135), 0.13, ang=-6, top=-0.16)
    # 발 (움켜쥔 발톱)
    if detail:
        relief([(0.02, -0.15), (0.12, -0.15), (0.14, -0.30), (0.22, -0.36, 1), (0.10, -0.36), (0.04, -0.40, 1),
                (0.02, -0.32), (-0.06, -0.36, 1), (-0.02, -0.26)], wood('foot', tone=WOOD), top=-0.10, d=0.12,
               n=3, name='foot')


def arm_sw_sparrows():
    if BOARD:     # 판 컷: 까마귀 하나 (떼의 한 마리), 잔 홈 덜어 냄
        _raven(detail=False)
        return
    plank(-1.28, 1.34, -0.50, 1.22, 'hrafn:', seed=3)
    scroll([(0.10, -0.24), (0.55, -0.36), (0.95, -0.26)], (1.06, -0.04), turns=1.4)
    scroll([(0.05, -0.20), (-0.40, -0.36), (-0.85, -0.38)], (-1.08, -0.26), turns=1.3, cw=True, under=[(0.6, 1.2)])
    scroll([(-0.55, 1.12), (-0.85, 1.12)], (-1.06, 0.98), turns=1.2)
    for dx, dz, s in ((0.86, 0.92, 0.30), (0.62, 0.48, 0.24)):
        with xf(dx, dz, s):
            relief(_RAVEN_BODY, paint(BLACK, cover=0.9), top=-0.07, d=0.09, n=4, name='sbody')
            relief(_RAVEN_WING, paint(BLACK, cover=0.9), top=-0.09, d=0.06, n=4, name='swing')
            eye((0.66, 0.135), 0.13, top=-0.09)
    _raven(detail=True)


# ------------------------------------------------------------------ 멧돼지
_BOAR_BODY = [(1.08, -0.07, 1), (1.09, 0.06, 1), (0.92, 0.10), (0.74, 0.22), (0.55, 0.40), (0.32, 0.52),
              (0.05, 0.50), (-0.30, 0.42), (-0.62, 0.32), (-0.86, 0.20), (-0.97, 0.04), (-0.94, -0.12),
              (-0.80, -0.20), (-0.45, -0.21), (-0.05, -0.27), (0.35, -0.32), (0.62, -0.26), (0.82, -0.16),
              (0.96, -0.12, 1), (1.02, -0.10)]
_BACK = [(0.62, 0.34), (0.32, 0.52), (0.05, 0.50), (-0.30, 0.42), (-0.62, 0.32), (-0.86, 0.20)]


def _back_z(x):
    for (xa, za), (xb, zb) in zip(_BACK, _BACK[1:]):
        if xb <= x <= xa:
            t = (x - xa) / (xb - xa)
            return za + (zb - za) * t
    return _BACK[0][1] if x > _BACK[0][0] else _BACK[-1][1]


def _boar(detail=True):
    red = paint(RED, cover=0.86)
    blk = paint(BLACK, cover=0.9)
    # 먼 다리 (뒤, 어둡게)
    far = paint(BLACK, cover=0.85, tone=WOOD_D)
    relief([(0.18, -0.10), (0.34, -0.12), (0.40, -0.50), (0.46, -0.60, 1), (0.30, -0.60, 1), (0.26, -0.48)],
           far, top=-0.08, d=0.10, n=3, name='farleg')
    relief([(-0.48, -0.05), (-0.30, -0.10), (-0.44, -0.46), (-0.44, -0.60, 1), (-0.60, -0.58, 1), (-0.60, -0.42)],
           far, top=-0.08, d=0.10, n=3, name='farleg')
    # 갈기: 뒤로 말린 쉼표 꼴 털 다발 (우르네스 덩굴 결), 어깨에서 높고 엉덩이로 낮아짐
    cr = [(0.70, _back_z(0.70) - 0.06, 1)]
    for i, (x, ht) in enumerate([(0.60, 0.20), (0.40, 0.27), (0.18, 0.25), (-0.04, 0.21), (-0.26, 0.17),
                                 (-0.47, 0.13), (-0.66, 0.10)]):
        z = _back_z(x)
        cr += [(x, z + 0.02, 1), (x - 0.01, z + ht * 0.65), (x - 0.09, z + ht, 1), (x - 0.13, z + ht * 0.55),
               (x - 0.11, z + ht * 0.25)]
    cr += [(-0.84, _back_z(-0.84) - 0.03, 1)] + [(x, _back_z(x) - 0.08, 1) for x in (-0.6, -0.2, 0.2, 0.55)]
    relief(cr, blk, top=-0.10, d=0.12, n=4, name='crest')
    body = relief(_BOAR_BODY, red, top=-0.13, d=0.15, n=6, name='bbody')
    # 가까운 다리 (내딛는 앞 · 차는 뒤)
    relief([(0.34, -0.06), (0.66, -0.10), (0.80, -0.40), (0.92, -0.55, 1), (0.72, -0.60, 1), (0.60, -0.44),
            (0.36, -0.28)], red, top=-0.16, d=0.10, n=4, name='leg')
    relief([(-0.62, -0.02), (-0.40, -0.16), (-0.62, -0.36), (-0.94, -0.50, 1), (-1.02, -0.40, 1), (-0.80, -0.30),
            (-0.86, -0.08)], red, top=-0.16, d=0.10, n=4, name='leg')
    relief([(0.86, -0.53), (0.94, -0.56), (0.92, -0.64, 1), (0.70, -0.66, 1), (0.71, -0.58)], blk, top=-0.17,
           d=0.06, n=1, name='hoof')
    relief([(-0.93, -0.47), (-1.00, -0.40), (-1.08, -0.47, 1), (-1.00, -0.56, 1)], blk, top=-0.17, d=0.06, n=1,
           name='hoof')
    # 머리 (몸 앞에 한 겹 더 솟은 쐐기: 긴 주둥이 · 턱살)
    head = relief([(0.50, 0.38), (0.70, 0.25), (0.92, 0.10), (1.13, 0.03, 1), (1.14, -0.11, 1), (0.99, -0.14),
                   (0.90, -0.21, 1), (0.70, -0.26), (0.52, -0.18), (0.42, 0.10)], paint(BLACK, cover=0.8), top=-0.17, d=0.10, n=5,
                  name='bhead')
    # 귀 · 엄니 · 눈
    relief([(0.50, 0.30), (0.38, 0.60, 1), (0.54, 0.46), (0.66, 0.34)], blk, top=-0.20, d=0.07, n=4, name='ear')
    band([(0.96, -0.09), (1.00, 0.05), (0.93, 0.17), (0.84, 0.22)], [0.085, 0.065, 0.04, 0.0],
         paint(WHITE, cover=0.85), base=-0.17, h=0.05, groove=False, n=6)
    eye((0.76, 0.15), 0.12, ang=-18, top=-0.20)
    # 소용돌이 (어깨 · 엉덩이, 맘멘 결) + 등 · 배 띠
    sw = paint(BLACK, cover=0.72)
    for c, a0, cw in (((0.20, 0.06), 160, True), ((-0.58, 0.06), 20, False)):
        sp = spiral(c, 0.035, 0.19, 1.6, a0=math.radians(a0), cw=cw)
        band(sp, [0.03] + [0.06] * (len(sp) - 2) + [0.07], sw, base=-0.13, h=0.045, n=3)
    band([(0.70, 0.24), (0.30, 0.33), (-0.10, 0.32), (-0.50, 0.26), (-0.82, 0.14)], [0.0, 0.06, 0.065, 0.06, 0.0],
         sw, base=-0.13, h=0.04, n=8)
    if detail:
        band([(0.64, -0.13), (0.20, -0.21), (-0.30, -0.20), (-0.78, -0.13)], [0.0, 0.05, 0.05, 0.0], sw,
             base=-0.13, h=0.035, n=8)
        # 주둥이 · 콧구멍 · 입 홈
        cut(head, [[(1.05, 0.07), (1.03, -0.07)], [(1.09, -0.01), (1.10, -0.05)], [(0.93, -0.12), (0.76, -0.12)],
                   [(0.60, 0.26), (0.50, -0.10)]],
            paint(RED, cover=0.95, edge_wear=0), w=0.03, depth=0.03, top=-0.17)
    # 꼬리 (말린 덩굴)
    band([(-0.93, 0.15), (-1.08, 0.22), (-1.13, 0.37), (-1.04, 0.45), (-0.97, 0.36), (-1.03, 0.30)],
         [0.06, 0.05, 0.045, 0.04, 0.03, 0.0], blk, base=-0.10, h=0.05, n=6, groove=False)


def arm_c_boars():
    if BOARD:
        _boar(detail=False)
        return
    plank(-1.30, 1.28, -0.62, 0.86, 'suin:', seed=5)
    scroll([(0.55, 0.50), (0.85, 0.70), (1.10, 0.66)], (1.02, 0.46), turns=1.3, cw=True)
    scroll([(-0.20, 0.62), (-0.60, 0.72), (-0.95, 0.68)], (-1.06, 0.46), turns=1.3)
    scroll([(0.25, -0.40), (0.05, -0.52), (-0.10, -0.50)], (-0.14, -0.38), turns=1.1, cw=True)
    _boar(detail=True)


# ------------------------------------------------------------------ 와이번 (용머리 뱃머리)
_NECK = [(0.22, -1.02), (-0.18, -0.72), (-0.28, -0.25), (0.02, 0.18), (0.26, 0.52), (0.30, 0.78)]
_HEAD = [(0.14, 0.70), (0.18, 0.98), (0.38, 1.08), (0.62, 1.06), (0.86, 1.00), (1.02, 0.99), (1.12, 1.08, 1),
         (1.11, 0.93), (0.99, 0.87, 1), (0.74, 0.85), (0.60, 0.80, 1), (0.78, 0.74), (0.98, 0.68, 1), (0.91, 0.61),
         (0.62, 0.60), (0.40, 0.60)]
_DWING = [(-0.14, 0.10), (-0.22, 0.48), (-0.34, 0.76), (-0.42, 1.00, 1), (-0.54, 0.74), (-0.82, 0.86, 1),
          (-0.80, 0.56), (-1.08, 0.48, 1), (-0.90, 0.26), (-1.02, 0.02, 1), (-0.70, 0.02), (-0.46, -0.10, 1),
          (-0.30, 0.02)]


def _dragon(detail=True):
    wd = wood('dw', tone=WOOD)
    # 날개 (뒤): 막은 붉은 칠, 뼈는 나무 띠
    wing = relief(_DWING, paint(RED, cover=0.82), top=-0.08, d=0.10, n=5, name='dwing')
    for tip in ((-0.42, 1.00), (-0.82, 0.86), (-1.08, 0.48), (-1.02, 0.02)):
        band([(-0.24, 0.50), ((tip[0] - 0.24) / 2 - 0.02, (tip[1] + 0.50) / 2 + 0.03), tip],
             [0.07, 0.05, 0.0], wd, base=-0.08, h=0.04, n=6, groove=False)
    # 꼬리 감김 (아래 소용돌이)
    tail = [(0.08, -0.96), (0.40, -1.10), (0.70, -1.00), (0.80, -0.78), (0.66, -0.62), (0.50, -0.70), (0.54, -0.82),
            (0.62, -0.80)]
    band(tail, [0.20, 0.17, 0.14, 0.11, 0.08, 0.05, 0.03, 0.0], paint(BLACK, cover=0.5), base=-0.06, h=0.08, n=6)
    # 목 (S 굵은 띠) + 비늘 홈
    neck = bandshape(_NECK, [0.42, 0.38, 0.32, 0.28, 0.25, 0.24], paint(YEL, cover=0.8), top=-0.13, d=0.15,
                     n=8, name='neck')
    sc = []
    cpts = curve(_NECK, 8)
    for i in range(3, len(cpts) - 3, 3):
        a, b = cpts[i - 1], cpts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1
        nx, nz = -dz / L, dx / L
        hw = _wid([0.42, 0.38, 0.32, 0.28, 0.25, 0.24], cpts[i][2]) / 2 * 0.72
        x, z = cpts[i][0], cpts[i][1]
        sc.append([(x + nx * hw, z + nz * hw, 1), (x + dx / L * 0.06, z + dz / L * 0.06, 1), (x - nx * hw, z - nz * hw, 1)])
    cut(neck, sc if detail else sc[::2], paint(RED, cover=0.9, edge_wear=0), w=0.045, depth=0.04, n=1, taper=False)
    # 얽힘 뱀 (목을 넘나드는 가는 띠, 우르네스)
    if detail:
        band([(-0.52, -0.92), (0.36, -0.66), (0.30, -0.42), (-0.52, -0.28), (-0.48, -0.06), (0.28, 0.14),
              (0.40, 0.30)], [0.0, 0.06, 0.065, 0.065, 0.06, 0.05, 0.0], paint(RED, cover=0.75), base=-0.13,
             h=0.05, n=8, under=[(1.6, 2.4), (4.6, 5.3)])
    # 입 속 (붉은) · 머리 · 이빨
    relief([(0.58, 0.80, 1), (1.02, 0.90, 1), (1.00, 0.66, 1)], paint(RED, cover=0.95), top=-0.10, d=0.10, n=1,
           name='mouth')
    head = relief(_HEAD, paint(YEL, cover=0.8), top=-0.15, d=0.17, n=6, name='head')
    wt = paint(WHITE, cover=0.85)
    for i in range(4):
        x = 0.72 + i * 0.075
        relief([(x - 0.03, 0.848 + i * 0.004, 1), (x + 0.03, 0.852 + i * 0.004, 1), (x + 0.004, 0.79, 1)], wt,
               top=-0.13, d=0.06, n=1, name='tooth')
        relief([(x - 0.02, 0.73 - i * 0.012, 1), (x + 0.04, 0.715 - i * 0.012, 1), (x + 0.012, 0.79 - i * 0.008, 1)],
               wt, top=-0.13, d=0.06, n=1, name='tooth')
    # 갈기 덩굴 (머리 뒤로 흘러 말림, 붉은) · 눈 · 코 말림
    red = paint(RED, cover=0.7)
    band([(0.26, 1.02), (0.06, 1.10), (-0.14, 1.06), (-0.20, 0.94), (-0.10, 0.88), (-0.04, 0.95)],
         [0.11, 0.09, 0.07, 0.05, 0.035, 0.0], red, base=-0.12, h=0.06, n=6)
    band([(0.98, 1.00), (1.08, 1.05), (1.07, 0.96), (1.02, 0.97)], [0.05, 0.04, 0.025, 0.0], paint(BLACK, cover=0.8),
         base=-0.15, h=0.04, n=4, groove=False)
    eye((0.50, 0.93), 0.17, ang=-10, top=-0.18)
    band([(0.36, 1.01), (0.50, 1.04), (0.66, 0.99)], [0.0, 0.045, 0.0], paint(BLACK, cover=0.8), base=-0.15, h=0.035,
         n=6, groove=False)
    if detail:
        cut(head, [[(0.60, 0.98), (0.84, 0.95), (1.00, 0.96)], [(0.20, 0.80), (0.30, 0.68)]],
            paint(BLACK, cover=0.9, edge_wear=0), w=0.03, depth=0.03)
    # 불 (덩굴 불꽃: 말린 혀 셋)
    fl = paint(YEL, cover=0.8, tone=WOOD_L)
    fr = paint(RED, cover=0.8)
    if detail:
        band([(0.98, 0.79), (1.20, 0.84), (1.38, 0.96), (1.46, 1.10), (1.38, 1.14), (1.36, 1.05)],
             [0.10, 0.10, 0.08, 0.05, 0.03, 0.0], fr, base=-0.10, h=0.06, n=6, groove=False)
        band([(0.98, 0.76), (1.24, 0.74), (1.50, 0.78), (1.60, 0.70), (1.54, 0.64)],
             [0.10, 0.10, 0.07, 0.04, 0.0], fl, base=-0.10, h=0.06, n=6, groove=False)
        band([(0.98, 0.73), (1.18, 0.62), (1.36, 0.50), (1.34, 0.40), (1.26, 0.44)],
             [0.09, 0.09, 0.06, 0.03, 0.0], fr, base=-0.10, h=0.06, n=6, groove=False)
    else:
        band([(0.98, 0.77), (1.22, 0.80), (1.42, 0.90), (1.48, 0.80), (1.40, 0.76)],
             [0.13, 0.13, 0.09, 0.05, 0.0], fr, base=-0.10, h=0.06, n=6, groove=False)


def arm_dragonling():
    if BOARD:
        _dragon(detail=False)
        return
    plank(-1.24, 1.72, -1.16, 1.24, 'urmR:', seed=7)
    scroll([(0.80, -0.92), (1.25, -0.70), (1.45, -0.25)], (1.24, -0.05), turns=1.4)
    scroll([(-0.30, -0.98), (-0.75, -0.92), (-1.02, -0.62)], (-0.80, -0.48), turns=1.3, cw=True)
    _dragon(detail=True)


# ------------------------------------------------------------------ 철퇴구
R_BALL = 0.62


def _ball_y(x, z, r=R_BALL, cy=-0.66):
    q = r * r - x * x - z * z
    return cy - math.sqrt(max(q, 0.0))


def _mace(detail=True):
    cy = -0.66 if not BOARD else 0.0
    ir = iron('iron', chisel=0.8)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=R_BALL)
    for v in bm.verts:   # 망치로 두드린 고르지 않은 면
        v.co *= 1.0 + 0.018 * math.sin(v.co.x * 23 + v.co.z * 17) * math.cos(v.co.y * 19)
    bmesh.ops.translate(bm, vec=Vector((0, cy, 0)), verts=bm.verts)
    ob = _link(bm, 'ball', ir, smooth=True, sharp_angle=70, outline=False)
    # 가시: 네모 뿔 (두드려 뽑은), 정이십면체 꼭짓점 쪽 (앞 무늬 자리는 비움)
    ph = (1 + 5 ** 0.5) / 2
    dirs = []
    for a, b in ((1, ph), (-1, ph), (1, -ph), (-1, -ph)):
        dirs += [(0, a, b), (a, b, 0), (b, 0, a)]
    rot = (math.radians(17), math.radians(31))
    spk = iron('spike', tone='#55585a', chisel=0.5)
    for d in dirs:
        v = Vector(d).normalized()
        v.rotate(__import__('mathutils').Euler((rot[0], 0.0, rot[1]), 'XYZ'))
        if v.y < -0.80:
            continue
        up = Vector((0, 0, 1)) if abs(v.z) < 0.9 else Vector((1, 0, 0))
        a = v.cross(up).normalized(); b = v.cross(a).normalized()
        base = Vector((0, cy, 0)) + v * (R_BALL * 0.92)
        tip = Vector((0, cy, 0)) + v * (R_BALL + 0.40)
        s = 0.10
        pts = [base + a * s + b * s, base - a * s + b * s, base - a * s - b * s, base + a * s - b * s, tip]
        bm2 = bmesh.new()
        for p in pts:
            bm2.verts.new(p)
        bmesh.ops.convex_hull(bm2, input=bm2.verts)
        bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
        _link(bm2, 'spike', spk, outline=False)
    # 은 상감: 앞면에 세 고리 매듭 (트리케트라) + 둘레 고리
    ag = nmat('silver', tone=SILVER, metal=True, chisel=0.2)
    pts = []
    N = 72
    sc = 0.115 if detail else 0.125
    for i in range(N):
        t = 2 * math.pi * i / N
        x = (math.sin(t) + 2 * math.sin(2 * t)) * sc
        z = (math.cos(t) - 2 * math.cos(2 * t)) * sc + 0.02
        pts.append((x, z, t))
    def yf(x, z):
        return _ball_y(x, z, cy=cy)
    under = []
    # 매듭 넘나듦: 높이 -sin 3t 가 음수면 밑
    raw = [(x, z, i * 1.0) for i, (x, z, t) in enumerate(pts)]
    for i, (x, z, t) in enumerate(pts):
        if -math.sin(3 * t) < -0.45:
            under.append((i - 0.5, i + 0.5))
    band(raw, 0.065 if detail else 0.085, ag, h=0.014, closed=True, under=under, prof=_PROF_R, yfun=yf, raw=True,
         name='knot')
    if detail:
        circ = [(math.cos(2 * math.pi * i / 60) * 0.47, math.sin(2 * math.pi * i / 60) * 0.47 + 0.02, i * 1.0)
                for i in range(60)]
        band(circ, 0.035, ag, h=0.016, closed=True, prof=_PROF_R, yfun=yf, raw=True, name='ring')


def arm_sp_soccer():
    if BOARD:
        _mace(detail=False)
        return
    plank(-1.22, 1.22, -0.98, 1.18, 'thur:hamar', seed=11, band_h=0.18)
    for sx in (1, -1):
        scroll([(sx * 0.55, 1.06), (sx * 0.90, 1.02)], (sx * 1.02, 0.86), turns=1.3, cw=sx < 0)
        scroll([(sx * 0.62, -0.86), (sx * 0.95, -0.80)], (sx * 1.02, -0.60), turns=1.3, cw=sx > 0)
    _mace(detail=True)


WEAPONS = {
    'arm_sw_sparrows': (arm_sw_sparrows, (0, 0), NAVY),
    'arm_c_boars': (arm_c_boars, (0, 0), NAVY),
    'arm_dragonling': (arm_dragonling, (0, 0), NAVY),
    'arm_sp_soccer': (arm_sp_soccer, (0, 0), NAVY),
}
