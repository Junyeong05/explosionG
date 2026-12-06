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
    spk = iron('spike', tone='#5a5651', chisel=0.6)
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



# ================================================================== 25종 배정 (12-05): 북방 짐승 · 무거운 쇠 여섯
def _rot(pts, deg, c=(0.0, 0.0)):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    out = []
    for p in pts:
        x, z = p[0] - c[0], p[1] - c[1]
        q = (c[0] + x * ca - z * sa, c[1] + x * sa + z * ca)
        out.append((*q, 1) if len(p) > 2 and p[2] else q)
    return out


def _fleece(cx, cz, rx, rz, n=14, amp=0.06, a0=20, a1=340):
    """양털 둘레: 타원 위를 따라 물결 (끌로 판 굵은 곱슬 가장자리)."""
    pts = []
    for i in range(n * 2 + 1):
        t = math.radians(a0 + (a1 - a0) * i / (n * 2))
        r = 1.0 + (amp if i % 2 else -amp * 0.3)
        pts.append((cx + math.cos(t) * rx * r, cz + math.sin(t) * rz * r))
    return pts


# ------------------------------------------------------------------ 숫양 (머리 숙여 들이받는 돌격, 흰 납 칠 + 굵게 말린 뿔)
def _ram(detail=True):
    wht = paint(WHITE, cover=0.86)
    blk = paint(BLACK, cover=0.9)
    far = paint(BLACK, cover=0.85, tone=WOOD_D)
    # 먼 다리 (뒤, 어둡게)
    relief([(0.22, -0.10), (0.40, -0.12), (0.62, -0.46), (0.72, -0.58, 1), (0.54, -0.60, 1), (0.44, -0.44)],
           far, top=-0.08, d=0.10, n=3, name='farleg')
    relief([(-0.52, -0.08), (-0.32, -0.12), (-0.50, -0.44), (-0.56, -0.60, 1), (-0.72, -0.58, 1), (-0.66, -0.40)],
           far, top=-0.08, d=0.10, n=3, name='farleg')
    # 몸: 곱슬 양털 둘레 (위는 물결, 배는 반듯)
    body = _fleece(-0.12, 0.12, 0.86, 0.46, n=9, amp=0.07, a0=-30, a1=200)
    body += [(-0.80, -0.16), (-0.40, -0.26), (0.10, -0.28), (0.52, -0.22)]
    bd = relief(body, wht, top=-0.13, d=0.15, n=4, name='ram')
    # 가까운 다리 (앞다리 버팀 · 뒷다리 차냄) + 검은 발굽
    relief([(0.30, -0.08), (0.56, -0.10), (0.78, -0.40), (0.92, -0.54, 1), (0.74, -0.60, 1), (0.60, -0.42),
            (0.34, -0.24)], wht, top=-0.16, d=0.10, n=4, name='leg')
    relief([(-0.66, -0.04), (-0.42, -0.16), (-0.70, -0.36), (-1.02, -0.48, 1), (-1.08, -0.38, 1), (-0.86, -0.28),
            (-0.88, -0.06)], wht, top=-0.16, d=0.10, n=4, name='leg')
    relief([(0.90, -0.52), (0.98, -0.56), (0.96, -0.64, 1), (0.72, -0.66, 1), (0.73, -0.58)], blk, top=-0.17,
           d=0.06, n=1, name='hoof')
    relief([(-1.02, -0.45), (-1.10, -0.38), (-1.18, -0.46, 1), (-1.08, -0.55, 1)], blk, top=-0.17, d=0.06, n=1,
           name='hoof')
    # 머리: 아래로 숙인 긴 쐐기 (코가 앞아래), 검은 칠
    relief([(0.50, 0.42), (0.74, 0.46), (0.92, 0.30), (1.10, 0.02), (1.18, -0.14, 1), (1.06, -0.20, 1),
            (0.92, -0.10), (0.70, 0.02), (0.52, 0.12)], paint(BLACK, cover=0.82), top=-0.17, d=0.10, n=5,
           name='rhead')
    eye((0.84, 0.18), 0.11, ang=-40, top=-0.20)
    # 뿔: 굵게 말린 소용돌이 (깎은 나무 그대로 + 검은 마디 줄) — 머리 옆을 감아 앞으로
    sp = spiral((0.60, 0.30), 0.05, 0.34, 1.25, a0=math.radians(70), cw=True, k=12)[::-1]   # 뿌리 -> 끝
    k = len(sp)
    hw = [0.22 * (1 - 0.75 * i / (k - 1)) + 0.02 for i in range(k)]
    band(sp, hw, paint(YEL, cover=0.35, tone=WOOD_L), base=-0.20, h=0.07, n=3, groove=False, name='horn')
    if detail:
        for i in range(2, k - 3, 2):
            x, z = sp[i]
            a, b = sp[i - 1], sp[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz) or 1
            w = hw[i] * 0.5
            band([(x - dz / L * w, z + dx / L * w), (x + dz / L * w, z - dx / L * w)], [0.025, 0.025],
                 paint(BLACK, cover=0.8), base=-0.28, h=0.02, n=1, groove=False)
    # 양털 소용돌이 (어깨 · 엉덩이, 검은 칠 띠) + 등 띠
    sw = paint(BLACK, cover=0.75)
    for c, a0, cw in (((0.18, 0.12), 150, True), ((-0.52, 0.12), 30, False)):
        sp2 = spiral(c, 0.03, 0.18, 1.6, a0=math.radians(a0), cw=cw)
        band(sp2, [0.03] + [0.055] * (len(sp2) - 2) + [0.065], sw, base=-0.13, h=0.045, n=3)
    if detail:
        band([(0.40, 0.42), (0.0, 0.52), (-0.40, 0.50), (-0.80, 0.30)], [0.0, 0.055, 0.055, 0.0],
             paint(RED, cover=0.8), base=-0.13, h=0.04, n=8)
        cut(bd, [[(-0.20, -0.10), (0.30, -0.12)], [(-0.86, 0.06), (-0.70, 0.30)]], wood('rg', tone=WOOD_D),
            w=0.03, depth=0.03)
    # 짧은 꼬리
    band([(-0.94, 0.30), (-1.06, 0.40), (-1.10, 0.30)], [0.08, 0.06, 0.0], wht, base=-0.10, h=0.05, n=4, groove=False)


def arm_sheep():
    if BOARD:
        _ram(detail=False)
        return
    plank(-1.34, 1.36, -0.66, 0.88, 'hrutr:', seed=13)
    scroll([(-0.30, 0.66), (-0.70, 0.74), (-1.02, 0.66)], (-1.12, 0.44), turns=1.3)
    scroll([(0.10, -0.40), (-0.15, -0.52), (-0.32, -0.48)], (-0.34, -0.34), turns=1.1, cw=True)
    scroll([(0.30, 0.78), (0.70, 0.80), (1.06, 0.70)], (1.16, 0.48), turns=1.2, cw=True)
    _ram(detail=True)


# ------------------------------------------------------------------ 늑대 (길게 뻗어 뛰는 늑대, 맨 나무 + 검은 갈기)
_WOLF_BODY = [(-0.82, 0.24), (-0.50, 0.32), (-0.10, 0.30), (0.30, 0.36), (0.56, 0.46), (0.72, 0.36), (0.66, 0.10),
              (0.40, -0.02), (0.0, 0.04), (-0.40, 0.00), (-0.74, 0.02), (-0.90, 0.12)]
_WOLF_HEAD = [(0.46, 0.46), (0.56, 0.66), (0.50, 0.92, 1), (0.70, 0.72), (0.88, 0.68), (1.08, 0.64), (1.32, 0.58, 1),
              (1.30, 0.52, 1), (1.04, 0.50, 1), (1.24, 0.40, 1), (1.20, 0.35, 1), (0.92, 0.34), (0.66, 0.28)]


def _wolf(detail=True):
    bw = wood('wolf', tone=WOOD_L, chisel=1.3)
    blk = paint(BLACK, cover=0.88)
    far = paint(BLACK, cover=0.8, tone=WOOD_D)
    # 먼 다리
    relief([(0.36, 0.14), (0.52, 0.14), (0.80, 0.08), (1.00, 0.06, 1), (0.98, -0.02, 1), (0.76, 0.0), (0.44, 0.0)],
           far, top=-0.08, d=0.10, n=3, name='farleg')
    relief([(-0.50, 0.12), (-0.34, 0.06), (-0.62, -0.06), (-0.94, -0.16, 1), (-0.98, -0.08, 1), (-0.72, 0.04)],
           far, top=-0.08, d=0.10, n=3, name='farleg')
    # 꼬리 (굵게 뻗음)
    bandshape([(-0.80, 0.18), (-1.06, 0.30), (-1.26, 0.40), (-1.40, 0.38)], [0.16, 0.20, 0.14, 0.02], bw,
              top=-0.11, d=0.12, n=6, name='tail')
    # 입 속 (붉은)
    relief([(0.94, 0.50, 1), (1.28, 0.54, 1), (1.22, 0.38, 1), (0.90, 0.40, 1)], paint(RED, cover=0.95), top=-0.10,
           d=0.10, n=1, name='mouth')
    bd = relief(_WOLF_BODY, bw, top=-0.13, d=0.15, n=6, name='wbody')
    hd = relief(_WOLF_HEAD, bw, top=-0.15, d=0.15, n=5, name='whead')
    # 갈기: 목 뒤 톱니 (검은 칠)
    mane = [(0.60, 0.70, 1)]
    for x, z in [(0.50, 0.62), (0.40, 0.54), (0.28, 0.46), (0.14, 0.40)]:
        mane += [(x, z + 0.16, 1), (x - 0.04, z + 0.04, 1)]
    mane += [(0.10, 0.30, 1), (0.46, 0.40, 1)]
    relief(mane, blk, top=-0.16, d=0.06, n=1, name='mane')
    # 가까운 다리 (앞으로 쭉 · 뒤로 쭉)
    relief([(0.40, 0.10), (0.58, 0.12), (0.90, 0.02), (1.10, -0.04, 1), (1.08, -0.12, 1), (0.84, -0.06), (0.46, -0.06)],
           bw, top=-0.16, d=0.10, n=4, name='leg')
    relief([(-0.56, 0.10), (-0.38, 0.02), (-0.72, -0.14), (-1.04, -0.26, 1), (-1.08, -0.18, 1), (-0.82, -0.04),
            (-0.70, 0.08)], bw, top=-0.16, d=0.10, n=4, name='leg')
    # 이빨 · 눈 · 몸 띠
    wt = paint(WHITE, cover=0.85)
    for i in range(3):
        x = 1.08 + i * 0.06
        relief([(x - 0.022, 0.515 - i * 0.004, 1), (x + 0.022, 0.51 - i * 0.004, 1), (x, 0.45, 1)], wt, top=-0.13,
               d=0.06, n=1, name='tooth')
    eye((0.80, 0.60), 0.11, ang=-10, top=-0.18)
    sw = paint(BLACK, cover=0.8)
    sp = spiral((0.36, 0.20), 0.03, 0.14, 1.5, a0=math.radians(150), cw=True)
    band(sp, [0.03] + [0.05] * (len(sp) - 2) + [0.055], sw, base=-0.13, h=0.04, n=3)
    band([(0.56, 0.40), (0.10, 0.30), (-0.40, 0.24), (-0.82, 0.16)], [0.0, 0.06, 0.055, 0.0], paint(RED, cover=0.78),
         base=-0.13, h=0.04, n=8)
    if detail:
        sp = spiral((-0.56, 0.14), 0.03, 0.12, 1.4, a0=math.radians(30))
        band(sp, [0.03] + [0.045] * (len(sp) - 2) + [0.05], sw, base=-0.13, h=0.04, n=3)
        cut(hd, [[(0.70, 0.44), (0.98, 0.46)], [(0.62, 0.74), (0.60, 0.58)]], wood('rg', tone=WOOD_D),
            w=0.03, depth=0.03)
        cut(bd, [[(0.0, 0.14), (-0.40, 0.10)], [(0.10, 0.08), (-0.20, 0.04)]], wood('rg', tone=WOOD_D),
            w=0.03, depth=0.03)


def arm_su_wolf():
    if BOARD:
        _wolf(detail=False)
        return
    plank(-1.52, 1.40, -0.66, 1.06, 'ulfR:', seed=17)
    scroll([(0.10, -0.36), (-0.30, -0.50), (-0.70, -0.46)], (-0.86, -0.30), turns=1.2, cw=True)
    sm = wood('wolf2', tone=WOOD)
    for dx, dz, s in ((-0.46, 0.72, 0.36), (0.50, 0.80, 0.30)):   # 무리 (뒤 둘)
        with xf(dx, dz, s):
            relief(_WOLF_BODY, sm, top=-0.07, d=0.09, n=4, name='sw')
            relief(_WOLF_HEAD, sm, top=-0.08, d=0.08, n=4, name='swh')
            relief([(0.40, 0.10), (1.10, -0.04, 1), (1.08, -0.12, 1), (0.46, -0.06)], sm, top=-0.08, d=0.06, n=2,
                   name='swl')
            relief([(-0.56, 0.10), (-1.04, -0.26, 1), (-1.08, -0.18, 1), (-0.70, 0.08)], sm, top=-0.08, d=0.06, n=2,
                   name='swl')
            bandshape([(-0.80, 0.18), (-1.10, 0.32), (-1.36, 0.38)], [0.14, 0.16, 0.02], sm, top=-0.07, d=0.08, n=4,
                      name='swt')
            eye((0.80, 0.62), 0.12, top=-0.10)
    _wolf(detail=True)


# ------------------------------------------------------------------ 바위 비 (쏟아지는 룬돌: 붉은 뱀 띠 두른 그림돌)
STONE = '#8a8376'
_STONE = [(-0.44, -0.72, 1), (-0.10, -0.76), (0.40, -0.72, 1), (0.50, -0.30), (0.54, 0.12), (0.46, 0.48),
          (0.24, 0.70), (-0.06, 0.76), (-0.32, 0.66), (-0.50, 0.40), (-0.54, -0.02), (-0.50, -0.40)]


def _runestone(detail=True, ang=-24.0):
    st = paint(STONE, cover=0.93, chisel=1.6)
    stone = relief(_rot(_STONE, ang), st, top=-0.15, d=0.17, n=4, bev=0.5, name='stone')
    # 뱀 띠: 돌 가장자리 안쪽을 따라 아치 (꼬리 왼쪽 아래 -> 위 -> 오른쪽 아래 머리)
    arch = [(-0.34, -0.62), (-0.40, -0.10), (-0.34, 0.36), (-0.12, 0.58), (0.14, 0.58), (0.34, 0.38), (0.40, -0.06),
            (0.32, -0.56)]
    band(_rot(arch, ang), [0.0, 0.13, 0.14, 0.14, 0.14, 0.14, 0.13, 0.12], paint(RED, cover=0.88), base=-0.15,
         h=0.05, n=6, groove=detail)
    relief(_rot([(0.22, -0.52), (0.42, -0.52), (0.40, -0.74, 1), (0.28, -0.80, 1), (0.20, -0.66)], ang),
           paint(RED, cover=0.9), top=-0.21, d=0.06, n=3, name='shead')
    hx, hz = _rot([(0.32, -0.64)], ang)[0]
    eye((hx, hz), 0.07, ang=ang - 90, top=-0.23)
    # 가운데: 세 고리 매듭 (검은 칠 띠)
    pts = []
    sc = 0.085 if detail else 0.10
    for i in range(48):
        t = 2 * math.pi * i / 48
        pts.append(((math.sin(t) + 2 * math.sin(2 * t)) * sc, (math.cos(t) - 2 * math.cos(2 * t)) * sc + 0.04))
    band([(x, z, float(i)) for i, (x, z) in enumerate(_rot(pts, ang))], 0.05 if detail else 0.07,
         paint(BLACK, cover=0.9), base=-0.15, h=0.03, closed=True, raw=True, groove=False, name='knot')
    if detail:   # 깨진 자국 (새김 홈)
        cut(stone, [_rot([(0.40, 0.30), (0.30, 0.22), (0.34, 0.10)], ang)], wood('rg', tone=WOOD_D), w=0.03,
            depth=0.03)
    return stone


def _rock(pts, tone='#5f5a50'):
    relief(pts, paint(tone, cover=0.95), top=-0.12, d=0.12, n=1, bev=0.6, name='rock')


def arm_a_boulders():
    if BOARD:
        _runestone(detail=False)
        return
    plank(-1.30, 1.30, -0.98, 1.20, 'stinar:', seed=19, band_h=0.18)
    # 떨어지는 자국 (판에 판 비스듬한 줄 셋: 돌이 오른쪽 아래로)
    for x0, z0, L in ((-1.10, 1.06, 0.62), (-0.86, 1.10, 0.50), (-1.12, 0.78, 0.46)):
        band([(x0, z0), (x0 + L * 0.62, z0 - L * 0.78)], [0.0, 0.05], paint(WOOD_L, cover=0.1), base=0.0, h=0.03,
             n=2, groove=False)
    with xf(-0.78, -0.42, 0.42):
        _rock([(-0.5, -0.4, 1), (0.4, -0.5, 1), (0.6, 0.1, 1), (0.2, 0.55, 1), (-0.45, 0.35, 1)])
    with xf(0.86, 0.70, 0.30):
        _rock([(-0.5, -0.3, 1), (0.5, -0.45, 1), (0.55, 0.3, 1), (-0.1, 0.55, 1), (-0.55, 0.2, 1)], tone='#6d675c')
    with xf(0.86, -0.56, 0.24):
        _rock([(-0.5, -0.2, 1), (0.3, -0.5, 1), (0.6, 0.2, 1), (-0.2, 0.5, 1)])
    _runestone(detail=True)


# ------------------------------------------------------------------ 매머드 (높은 등 · 말린 코 · 치솟은 엄니, 짙은 녹갈 칠)
UMBER = '#5e3119'
_MAM = [(-1.00, -0.24), (-1.06, 0.22), (-0.92, 0.56), (-0.58, 0.74), (-0.12, 0.88), (0.24, 1.00), (0.48, 1.10),
        (0.70, 1.08), (0.88, 0.94), (0.96, 0.66), (0.94, 0.40), (0.82, 0.10), (0.56, -0.24, 1),
        (0.40, -0.16), (0.20, -0.34, 1), (0.02, -0.20), (-0.20, -0.36, 1), (-0.40, -0.22), (-0.62, -0.38, 1),
        (-0.80, -0.22)]


def _mammoth(detail=True):
    um = paint(UMBER, cover=0.9)
    far = paint(BLACK, cover=0.85, tone=WOOD_D)
    def _leg(x, m, top, name, wd=1.0):   # 굵은 기둥 다리: 위는 넓고 무릎에서 살짝 좁아졌다 발에서 퍼짐
        relief([(x - 0.18 * wd, 0.06, 1), (x + 0.18 * wd, 0.06, 1), (x + 0.13 * wd, -0.40), (x + 0.15 * wd, -0.78, 1),
                (x - 0.16 * wd, -0.78, 1), (x - 0.13 * wd, -0.40)], m, top=top, d=0.10, n=3, name=name)
    for x in (0.40, -0.66):   # 먼 다리 (기둥)
        _leg(x, far, -0.08, 'farleg', 0.85)
    # 먼 엄니
    band([(0.80, 0.30), (1.00, 0.02), (1.28, -0.10), (1.50, 0.06), (1.54, 0.30)], [0.11, 0.10, 0.08, 0.05, 0.0],
         paint(WHITE, cover=0.6, tone=WOOD_D), base=-0.08, h=0.05, n=6, groove=False)
    bd = relief(_MAM, um, top=-0.13, d=0.15, n=5, name='mbody')
    # 가까운 다리 (굵은 기둥 + 검은 발)
    for x in (0.56, -0.48):
        _leg(x, um, -0.16, 'leg')
        relief([(x - 0.20, -0.70, 1), (x + 0.19, -0.70, 1), (x + 0.18, -0.84, 1), (x - 0.21, -0.84, 1)],
               paint(BLACK, cover=0.9), top=-0.17, d=0.06, n=1, name='foot')
    # 코: 굵게 내려와 앞으로 말림
    bandshape([(0.88, 0.62), (1.04, 0.30), (1.10, -0.10), (1.04, -0.44), (0.90, -0.56), (0.80, -0.48)],
              [0.30, 0.24, 0.19, 0.15, 0.11, 0.06], um, top=-0.17, d=0.10, n=6, name='trunk')
    # 가까운 엄니 (흰 납, 치솟음)
    band([(0.86, 0.26), (1.06, -0.04), (1.36, -0.14), (1.62, 0.04), (1.68, 0.34)], [0.15, 0.13, 0.10, 0.06, 0.0],
         paint(WHITE, cover=0.85), base=-0.20, h=0.06, n=6, groove=False)
    # 귀 · 눈
    relief([(0.50, 0.66), (0.66, 0.76), (0.70, 0.50), (0.56, 0.38)], paint(BLACK, cover=0.8), top=-0.17, d=0.06, n=3,
           name='ear')
    eye((0.80, 0.70), 0.11, ang=-20, top=-0.18)
    # 털: 등에서 배로 흐르는 물결 띠 (검은 칠) + 어깨 소용돌이 (노란 오커)
    sw = paint(BLACK, cover=0.8)
    for k, (x0, z0) in enumerate([(-0.80, 0.50), (-0.40, 0.70), (0.0, 0.84), (0.34, 0.96)]):
        if not detail and k % 2:
            continue
        band([(x0, z0), (x0 - 0.04, z0 - 0.30), (x0 + 0.04, z0 - 0.62), (x0 - 0.02, z0 - 0.92)],
             [0.0, 0.055, 0.05, 0.0], sw, base=-0.13, h=0.04, n=6)
    sp = spiral((0.30, 0.30), 0.035, 0.20, 1.6, a0=math.radians(160), cw=True)
    band(sp, [0.03] + [0.06] * (len(sp) - 2) + [0.07], paint(YEL, cover=0.85), base=-0.13, h=0.045, n=3)
    if detail:
        cut(bd, [[(-0.95, -0.10), (-0.70, -0.04)], [(0.70, 0.96), (0.86, 0.80)]], wood('rg', tone=WOOD_D),
            w=0.03, depth=0.03)


def arm_c_mammoth():
    if BOARD:
        _mammoth(detail=False)
        return
    plank(-1.36, 1.86, -0.94, 1.32, 'mamut:', seed=23)
    scroll([(-0.40, 1.10), (-0.80, 1.16), (-1.10, 1.04)], (-1.16, 0.82), turns=1.3)
    scroll([(1.20, 0.70), (1.50, 0.86), (1.70, 0.76)], (1.68, 0.54), turns=1.2, cw=True)
    _mammoth(detail=True)


# ------------------------------------------------------------------ 하울링 증폭기 (늑대 머리 걀라르호른 + 불붙은 소리)
def _horn(detail=True):
    hc = [(-1.10, -0.50), (-0.80, -0.20), (-0.40, 0.08), (0.04, 0.24), (0.46, 0.26)]
    hw = [0.10, 0.16, 0.24, 0.34, 0.44]
    bandshape(hc, hw, paint(YEL, cover=0.82), top=-0.13, d=0.15, n=8, name='horn')
    # 쇠 띠 (마디)
    ir = iron('hband', tone='#4d4844', chisel=0.6)
    cp = curve(hc, 8)
    for t in ((0.2, 0.55, 0.85) if detail else (0.45, 0.85)):
        i = int(t * (len(cp) - 1))
        a, b = cp[max(i - 1, 0)], cp[min(i + 1, len(cp) - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1
        ux, uz = dx / L, dz / L
        w = _wid(hw, cp[i][2]) / 2 + 0.03
        x, z = cp[i][0], cp[i][1]
        q = [(x - uz * w - ux * 0.04, z + ux * w - uz * 0.04, 1), (x - uz * w + ux * 0.04, z + ux * w + uz * 0.04, 1),
             (x + uz * w + ux * 0.04, z - ux * w + uz * 0.04, 1), (x + uz * w - ux * 0.04, z - ux * w - uz * 0.04, 1)]
        relief(q, ir, top=-0.17, d=0.10, n=1, bev=0.5, name='hb')
    # 입대 (쇠)
    relief([(-1.22, -0.60, 1), (-1.06, -0.40, 1), (-0.98, -0.48, 1), (-1.14, -0.68, 1)], ir, top=-0.15, d=0.10, n=1,
           name='mouthpiece')
    # 늑대 머리 나팔 끝: 벌린 위턱 · 아래턱 (오른쪽), 붉은 목구멍
    relief([(0.40, 0.40, 1), (0.90, 0.46, 1), (0.88, 0.08, 1), (0.40, 0.10, 1)], paint(RED, cover=0.95), top=-0.10,
           d=0.10, n=1, name='throat')
    blk = paint(BLACK, cover=0.88)
    relief([(0.36, 0.40), (0.44, 0.62), (0.40, 0.84, 1), (0.58, 0.66), (0.76, 0.62), (1.06, 0.52, 1),
            (1.04, 0.44, 1), (0.80, 0.42), (0.52, 0.34)], blk, top=-0.17, d=0.10, n=5, name='upjaw')
    relief([(0.40, 0.12), (0.70, 0.12), (0.98, 0.06, 1), (0.96, -0.02, 1), (0.66, -0.06), (0.42, -0.04)], blk,
           top=-0.17, d=0.10, n=4, name='lojaw')
    wt = paint(WHITE, cover=0.85)
    for i in range(3):
        x = 0.72 + i * 0.09
        relief([(x - 0.03, 0.44, 1), (x + 0.03, 0.44, 1), (x, 0.36, 1)], wt, top=-0.15, d=0.05, n=1, name='tooth')
        relief([(x - 0.03, 0.10, 1), (x + 0.03, 0.10, 1), (x, 0.18, 1)], wt, top=-0.15, d=0.05, n=1, name='tooth')
    eye((0.62, 0.54), 0.10, ang=-8, top=-0.20)
    # 몸 덩굴 띠 (붉은) + 소용돌이
    band([(-0.94, -0.28), (-0.50, -0.06), (-0.10, 0.10), (0.30, 0.20)], [0.0, 0.05, 0.06, 0.0],
         paint(RED, cover=0.75), base=-0.13, h=0.04, n=8)
    if detail:
        sp = spiral((-0.24, 0.12), 0.03, 0.10, 1.4, a0=math.radians(200), cw=True)
        band(sp, [0.03] + [0.04] * (len(sp) - 2) + [0.045], paint(BLACK, cover=0.8), base=-0.13, h=0.035, n=3)
    # 불붙은 소리: 벌린 입에서 퍼지는 불꽃 호 (붉은 · 노란 칠 띠, 가운데 날름 혀)
    fr, fy = paint(RED, cover=0.85), paint(YEL, cover=0.85, tone=WOOD_L)
    arcs = ((0.36, 0.17, fr), (0.62, 0.15, fy), (0.88, 0.13, fr)) if detail else ((0.34, 0.22, fr), (0.64, 0.20, fy))
    c = (0.80, 0.27)
    for r, w, m in arcs:
        pts = [(c[0] + math.cos(math.radians(a)) * r, c[1] + math.sin(math.radians(a)) * r * 1.1)
               for a in range(-55, 60, 10)]
        bandshape(pts, [w * 0.3] + [w] * (len(pts) - 2) + [w * 0.3], m, top=-0.13, d=0.12, n=3, name='flame')
        relief([(c[0] + r + w * 0.30, c[1] + 0.08), (c[0] + r + w * 1.6, c[1] + 0.02, 1),
                (c[0] + r + w * 0.30, c[1] - 0.06)], m, top=-0.13, d=0.12, n=2, name='tongue')


def arm_s_howl():
    if BOARD:
        _horn(detail=False)
        return
    plank(-1.40, 1.96, -1.00, 1.24, 'hurn:hialar:', seed=29)
    scroll([(-0.50, 0.90), (-0.90, 0.96), (-1.18, 0.84)], (-1.20, 0.60), turns=1.3)
    scroll([(-0.40, -0.70), (0.0, -0.80), (0.30, -0.70)], (0.40, -0.50), turns=1.2, cw=True)
    _horn(detail=True)


# ------------------------------------------------------------------ 철판 투척 (도는 둥근 방패: 붉은 · 흰 바람개비 칠, 쇠 테 · 쇠 배꼽)
def _shield(detail=True):
    R = 0.86
    relief([(math.cos(2 * math.pi * i / 48) * R, math.sin(2 * math.pi * i / 48) * R) for i in range(48)],
           wood('shield', tone=WOOD, chisel=1.1), top=-0.12, d=0.12, n=2, bev=0.3, name='board')
    # 바람개비 칠: 여섯 굽은 칸 (돌아가는 결)
    ns = 6
    for k in range(ns):
        a0 = 2 * math.pi * k / ns
        a1 = a0 + 2 * math.pi / ns * 0.94
        pts = []
        for j in range(7):
            r = 0.20 + (R - 0.13 - 0.20) * j / 6
            pts.append((math.cos(a0 + 0.55 * j / 6) * r, math.sin(a0 + 0.55 * j / 6) * r, 1 if j in (0, 6) else 0))
        for j in range(6, -1, -1):
            r = 0.20 + (R - 0.13 - 0.20) * j / 6
            pts.append((math.cos(a1 + 0.55 * j / 6) * r, math.sin(a1 + 0.55 * j / 6) * r, 1 if j in (0, 6) else 0))
        relief(pts, paint(RED if k % 2 == 0 else WHITE, cover=0.86), top=-0.14, d=0.03, n=3, bev=0.0, name='seg')
    # 쇠 테 (둘레 띠) + 못
    ir = iron('rim', tone='#4a4541', chisel=0.7)
    ring = [(math.cos(2 * math.pi * i / 64) * (R - 0.04), math.sin(2 * math.pi * i / 64) * (R - 0.04), float(i))
            for i in range(64)]
    band(ring, 0.11, ir, base=-0.12, h=0.035, closed=True, prof=_PROF_R, raw=True, name='rim')
    if detail:
        for i in range(12):
            a = 2 * math.pi * i / 12 + 0.1
            c = (math.cos(a) * (R - 0.04), math.sin(a) * (R - 0.04))
            relief([(c[0] + math.cos(2 * math.pi * j / 6) * 0.028, c[1] + math.sin(2 * math.pi * j / 6) * 0.028)
                    for j in range(6)], ir, top=-0.19, d=0.04, n=1, bev=0.5, name='nail')
    # 쇠 배꼽 (돔)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.22)
    for v in bm.verts:
        v.co.y = min(v.co.y, 0.0) * 0.8
    bmesh.ops.translate(bm, vec=Vector((_T(0, 0)[0], -0.14, _T(0, 0)[1])), verts=bm.verts)
    _link(bm, 'boss', iron('boss', tone='#55504a', chisel=0.6), smooth=True, sharp_angle=80, outline=False)
    ag = nmat('silver', tone=SILVER, metal=True, chisel=0.2)
    rg = [(math.cos(2 * math.pi * i / 40) * 0.25, math.sin(2 * math.pi * i / 40) * 0.25, float(i)) for i in range(40)]
    band(rg, 0.045, ag, base=-0.14, h=0.02, closed=True, prof=_PROF_R, raw=True, name='bossring')


def arm_th_pan():
    if BOARD:
        _shield(detail=False)
        return
    plank(-1.36, 1.24, -1.00, 1.16, 'skiltR:', seed=31, band_h=0.18)
    # 날아가는 자국: 방패 왼쪽 뒤로 휘는 판 홈 셋
    for r in (0.98, 1.08, 1.18):
        pts = [(math.cos(math.radians(a)) * r + 0.06, math.sin(math.radians(a)) * r + 0.06) for a in range(110, 215, 15)]
        band(pts, [0.0] + [0.05] * (len(pts) - 2) + [0.0], paint(WOOD_L, cover=0.1), base=0.0, h=0.03, n=3,
             groove=False)
    with xf(0.06, 0.06, 1.0):
        _shield(detail=True)


# ================================================================== 12-05 다시 배정: 망치 · 뿔나팔 · 도끼 · 뱀 떼
def _knot3(c, sc, w, mat, base, h=0.03, ang=0.0, under=False):
    """세 고리 매듭 (트리케트라) 띠."""
    pts = []
    for i in range(54):
        t = 2 * math.pi * i / 54
        pts.append((c[0] + (math.sin(t) + 2 * math.sin(2 * t)) * sc, c[1] + (math.cos(t) - 2 * math.cos(2 * t)) * sc))
    pts = _rot(pts, ang, c)
    und = []
    if under:
        for i in range(54):
            if -math.sin(3 * 2 * math.pi * i / 54) < -0.45:
                und.append((i - 0.5, i + 0.5))
    band([(x, z, float(i)) for i, (x, z) in enumerate(pts)], w, mat, base=base, h=h, closed=True, raw=True,
         groove=False, under=und, name='knot3')


def _streaks(lines, w=0.05):
    """판에 판 얕은 결 줄 (움직임 · 충격 자국), 카드 컷만."""
    if BOARD:
        return
    for pts in lines:
        band(pts, [0.0] + [w] * (len(pts) - 2) + [0.0], paint(WOOD_L, cover=0.1), base=0.0, h=0.03, n=3,
             groove=False)


# ------------------------------------------------------------------ 거대 망치 (묠니르 목각: 머리 아래로 내리찍음)
_MJ_ANG = -32.0          # 기울기: 오른쪽 치는 면이 아래로 내리찍음
_MJ_C = (0.0, -0.41)     # 머리 가운데 (돌리는 축)
# 머리: 짧고 두꺼운 네모 덩이, 양끝 치는 면이 살짝 벌어짐
_MJ_HEAD = [(-0.46, -0.20, 1), (0.46, -0.20, 1), (0.60, -0.12, 1), (0.60, -0.70, 1), (0.46, -0.62, 1),
            (-0.46, -0.62, 1), (-0.60, -0.70, 1), (-0.60, -0.12, 1)]


def _mjR(pts):
    return _rot(pts, _MJ_ANG, _MJ_C)


def _hammer(detail=True):
    R = _mjR
    hw = wood('mjol', tone=WOOD_L, chisel=1.5, grain=1.2)
    blk = paint(BLACK, cover=0.88)
    # 자루: 머리보다 훨씬 긴, 붉게 칠한 가죽 감개 + 쇠고리 끝
    hd = bandshape(R([(0.0, -0.22), (0.0, 0.40), (0.0, 0.96)]), [0.22, 0.20, 0.19], paint(RED, cover=0.86),
                   top=-0.11, d=0.13, n=4, name='haft')
    if detail:
        cut(hd, [R([(-0.11, -0.08 + k * 0.14, 1), (0.11, 0.02 + k * 0.14, 1)]) for k in range(7)],
            paint(BLACK, cover=0.95, edge_wear=0), w=0.03, depth=0.03, n=1, taper=False)
    ring = []
    for i, (x, z) in enumerate(R([(math.cos(2 * math.pi * i / 36) * 0.13, math.sin(2 * math.pi * i / 36) * 0.13 + 1.10)
                                  for i in range(36)])):
        ring.append((x, z, float(i)))
    band(ring, 0.08, iron('mring', tone='#4d4844', chisel=0.6), base=-0.11, h=0.05, closed=True, prof=_PROF_R,
         raw=True, name='ring')
    relief(R([(-0.14, 0.92, 1), (0.14, 0.92, 1), (0.13, 1.00, 1), (-0.13, 1.00, 1)]), iron('mcap', tone='#4d4844'),
           top=-0.15, d=0.08, n=1, bev=0.5, name='cap')
    # 머리
    head = relief(R(_MJ_HEAD), hw, top=-0.15, d=0.19, n=1, bev=0.35, name='mhead')
    # 양끝 치는 면: 검은 칠 띠 (평평한 면이 보이게)
    for sx in (1, -1):
        relief(R([(sx * 0.60, -0.12, 1), (sx * 0.60, -0.70, 1), (sx * 0.50, -0.645, 1), (sx * 0.50, -0.175, 1)]),
               blk, top=-0.16, d=0.04, n=1, bev=0.3, name='face')
    # 안쪽 테 · 가운데 매듭 · 양 볼 소용돌이 (붉은)
    band(R([(-0.42, -0.26, 1), (0.42, -0.26, 1), (0.42, -0.56, 1), (-0.42, -0.56, 1)]), 0.04 if detail else 0.06,
         blk, base=-0.15, h=0.035, n=1, closed=True, groove=False)
    _knot3(_MJ_C, 0.050 if detail else 0.062, 0.04 if detail else 0.055, blk, -0.15, h=0.03, ang=_MJ_ANG,
           under=detail)
    red = paint(RED, cover=0.8)
    for sx in (1, -1):
        sp = spiral((sx * 0.28, -0.41), 0.02, 0.085, 1.4, a0=math.radians(90 + 60 * sx), cw=sx > 0)
        band(R(sp), [0.025] + [0.04] * (len(sp) - 2) + [0.045], red, base=-0.15, h=0.035, n=3)
    if detail:   # 목 홈
        cut(head, [R([(-0.14, -0.24), (0.14, -0.24)])], wood('rg', tone=WOOD_D), w=0.03, depth=0.03)


def arm_hammer():
    if BOARD:
        _hammer(detail=False)
        return
    plank(-1.22, 1.34, -1.20, 1.24, 'miulnir:', seed=37)
    # 휘두른 결: 머리 뒤로 따라오는 호 (자루 끝을 축으로)
    pv = _mjR([(0.0, 1.10)])[0]
    for r in (1.30, 1.48, 1.66):
        pts = [(pv[0] + math.cos(math.radians(a)) * r, pv[1] + math.sin(math.radians(a)) * r) for a in range(170, 206, 6)]
        _streaks([pts], w=0.055)
    # 쿵: 내리찍은 면 아래로 퍼지는 충격 줄 + 땅 금
    px, pz = 0.50, -1.02
    _streaks([[(px + math.cos(math.radians(a)) * 0.16, pz + math.sin(math.radians(a)) * 0.10),
               (px + math.cos(math.radians(a)) * 0.42, pz + math.sin(math.radians(a)) * 0.30),
               (px + math.cos(math.radians(a)) * 0.66, pz + math.sin(math.radians(a)) * 0.48)]
              for a in (-8, 20, 160, 188)], w=0.06)
    _streaks([[(-0.30, -1.06), (0.10, -1.09), (0.50, -1.10), (0.90, -1.09), (1.20, -1.06)]], w=0.05)
    scroll([(-0.60, -0.70), (-0.90, -0.80)], (-1.04, -0.60), turns=1.2, cw=True)
    _hammer(detail=True)


# ------------------------------------------------------------------ 전투 나팔 (걀라르호른: 붉은 칠 뿔, 용머리 나팔 끝, 바람 결)
_GJ = [(-1.05, 0.70), (-0.98, 0.20), (-0.70, -0.20), (-0.20, -0.40), (0.35, -0.34), (0.80, -0.16)]
_GJ_W = [0.11, 0.16, 0.24, 0.33, 0.42, 0.52]
_GJ_S = 1.35   # 용머리 크기


def _gjallar(detail=True):
    red = paint(RED, cover=0.88)
    horn = bandshape(_GJ, _GJ_W, red, top=-0.13, d=0.15, n=8, name='ghorn')
    cp = curve(_GJ, 8)
    ir = iron('gband', tone='#4d4844', chisel=0.6)
    blk = paint(BLACK, cover=0.9)

    def frame(t):
        i = int(t * (len(cp) - 1))
        a, b = cp[max(i - 1, 0)], cp[min(i + 1, len(cp) - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz) or 1
        return cp[i][0], cp[i][1], dx / ln, dz / ln, _wid(_GJ_W, cp[i][2]) / 2
    # 비틀린 홈 (뿔을 감아 도는 새김, 검은 칠)
    if detail:
        st = []
        for k in range(7):
            t0 = 0.10 + k * 0.11
            x0, z0, ux, uz, w0 = frame(t0)
            x1, z1, _, _, w1 = frame(min(t0 + 0.08, 0.86))
            st.append([(x0 - uz * w0 * 0.8, z0 + ux * w0 * 0.8, 1), (x1 + uz * w1 * 0.5, z1 - ux * w1 * 0.5, 1)])
        cut(horn, st, blk, w=0.035, depth=0.03, n=1)
    # 검은 칠 마디 띠 둘
    for t in (0.30, 0.68):
        x, z, ux, uz, w = frame(t)
        w += 0.02
        band([(x - uz * w, z + ux * w), (x + uz * w, z - ux * w)], [0.07, 0.07], blk, base=-0.13, h=0.035, n=1,
             groove=False)
    # 입대 (쇠)
    relief([(-1.08, 0.60, 1), (-0.94, 0.58, 1), (-0.92, 0.76, 1), (-1.06, 0.78, 1)], ir, top=-0.15, d=0.10, n=1,
           bev=0.5, name='gmouth')
    # 나팔 끝 = 벌린 용머리 (맨 나무, 위아래 턱이 소리 쪽으로)
    ex, ez, ux, uz, _ = frame(1.0)
    th = math.degrees(math.atan2(uz, ux))

    def W(pts):
        out = []
        for p in _rot([(q[0] * _GJ_S, q[1] * _GJ_S, *q[2:]) for q in pts], th):
            q = (p[0] + ex, p[1] + ez)
            out.append((*q, 1) if len(p) > 2 else q)
        return out
    hw = paint(BLACK, cover=0.86)
    relief(W([(-0.04, 0.20, 1), (0.34, 0.24, 1), (0.34, -0.20, 1), (-0.04, -0.20, 1)]), paint(RED, cover=0.95, edge_wear=0), top=-0.10, d=0.10,
           n=1, name='gthroat')
    up = relief(W([(-0.10, 0.20), (0.06, 0.30), (0.26, 0.31), (0.46, 0.40), (0.58, 0.36, 1), (0.50, 0.22, 1),
                   (0.30, 0.17), (0.08, 0.10), (-0.10, 0.06)]), hw, top=-0.16, d=0.12, n=5, name='gup')
    relief(W([(-0.10, -0.06), (0.10, -0.10), (0.32, -0.16), (0.48, -0.30, 1), (0.40, -0.36, 1), (0.20, -0.30),
              (0.04, -0.27), (-0.10, -0.22)]), hw, top=-0.16, d=0.12, n=5, name='glo')
    # 쇠 테 (뿔과 머리 사이)
    band(W([(-0.10, 0.27), (-0.10, -0.27)]), [0.08, 0.08], ir, base=-0.13, h=0.05, n=1, groove=False, prof=_PROF_R)
    wt = paint(WHITE, cover=0.85)
    for i in range(3):
        x = 0.16 + i * 0.10
        relief(W([(x - 0.03, 0.16 - i * 0.01, 1), (x + 0.03, 0.15 - i * 0.012, 1), (x + 0.01, 0.07, 1)]), wt,
               top=-0.13, d=0.05, n=1, name='tooth')
    eye(W([(0.14, 0.22)])[0], 0.13, ang=th - 6, top=-0.19)
    # 볏: 머리 뒤로 말린 검은 덩굴
    band(W([(0.02, 0.28), (-0.12, 0.44), (-0.30, 0.46), (-0.34, 0.34), (-0.24, 0.32)]),
         [0.08, 0.07, 0.05, 0.03, 0.0], paint(RED, cover=0.8), base=-0.12, h=0.05, n=5, groove=False)
    if detail:
        cut(up, [W([(0.24, 0.27), (0.46, 0.34)])], wood('rg', tone=WOOD_D), w=0.025, depth=0.025)
    return ex, ez, th


def arm_s_trumpet():
    if BOARD:
        _gjallar(detail=False)
        return
    plank(-1.36, 2.24, -0.86, 1.06, 'luthr:', seed=41)
    scroll([(-0.40, 0.88), (-0.10, 0.94), (0.20, 0.88)], (0.30, 0.68), turns=1.2, cw=True)
    ex, ez, th = _gjallar(detail=True)
    # 세게 부는 소리: 용 입 앞으로 퍼지는 바람 결 (판에 판 굵은 호 셋)
    cx, cz = ex + math.cos(math.radians(th)) * 0.48, ez + math.sin(math.radians(th)) * 0.48
    for r, sp in ((0.30, 46), (0.55, 42), (0.80, 38)):
        pts = [(cx + math.cos(math.radians(th + a)) * r, cz + math.sin(math.radians(th + a)) * r)
               for a in range(-sp, sp + 1, 7)]
        band(pts, [0.0] + [0.095] * (len(pts) - 2) + [0.0], paint(WOOD_L, cover=0.12), base=0.0, h=0.05, n=3,
             groove=False)


# ------------------------------------------------------------------ 도끼 (맘멘 양식: 은 상감 덩굴 넓은 날, 던져 도는 기울기)
_AXE_ANG = -38.0
_AXE_HEAD = [(-0.22, 0.80, 1), (0.10, 0.82), (0.36, 0.84), (0.62, 0.98, 1), (0.72, 0.78), (0.76, 0.48), (0.70, 0.18),
             (0.56, -0.08, 1), (0.42, 0.08), (0.30, 0.30), (0.12, 0.42), (-0.22, 0.44, 1), (-0.28, 0.62)]


def _axe(detail=True):
    def R(pts):
        return _rot(pts, _AXE_ANG)
    # 자루 (나무) + 붉은 칠 띠 + 검은 끝 혹
    haft = bandshape(R([(0.0, -1.08), (0.0, -0.20), (0.0, 0.70), (0.0, 0.92)]), [0.15, 0.14, 0.13, 0.13],
                     wood('axhaft', tone=WOOD, chisel=1.0), top=-0.11, d=0.12, n=3, name='axhaft')
    relief(R([(-0.10, -1.20, 1), (0.10, -1.20, 1), (0.11, -1.02, 1), (-0.11, -1.02, 1)]), paint(BLACK, cover=0.9),
           top=-0.13, d=0.10, n=1, bev=0.5, name='knob')
    red = paint(RED, cover=0.85)
    for z in ((-0.62, -0.30) if detail else (-0.50,)):
        relief(R([(-0.085, z, 1), (0.085, z, 1), (0.085, z + 0.09, 1), (-0.085, z + 0.09, 1)]), red, top=-0.13,
               d=0.06, n=1, bev=0.3, name='hband')
    if detail:
        cut(haft, [R([(-0.03, -0.90), (0.03, -0.72)]), R([(0.03, 0.05), (-0.03, 0.30)])], wood('rg', tone=WOOD_D),
            w=0.025, depth=0.025)
    # 쇠 날 (넓은 수염 날) + 밝게 간 날 끝
    ax = iron('axe', tone='#4f4b46', chisel=0.7)
    head = relief(R(_AXE_HEAD), ax, top=-0.16, d=0.16, n=6, bev=0.35, name='axhead')
    band(R([(0.60, 0.94), (0.69, 0.76), (0.72, 0.48), (0.66, 0.20), (0.54, -0.02)]), [0.0, 0.08, 0.09, 0.08, 0.0],
         iron('axedge', tone='#8f8a80', chisel=0.3), base=-0.16, h=0.02, n=6, groove=False, prof=_PROF_R)
    # 은 상감 (맘멘: 굵은 덩굴 소용돌이 + 줄기)
    ag = nmat('silver', tone=SILVER, metal=True, chisel=0.2)
    sp = spiral((0.40, 0.52), 0.03, 0.15 if detail else 0.16, 1.5, a0=math.radians(250), cw=False)
    band(R(sp), [0.025] + [(0.04 if detail else 0.06)] * (len(sp) - 2) + [0.045], ag, base=-0.16, h=0.016, n=3,
         prof=_PROF_R)
    if detail:
        band(R([(-0.12, 0.74), (0.12, 0.72), (0.30, 0.70), (0.44, 0.74), (0.50, 0.84)]), [0.0, 0.04, 0.04, 0.035, 0.0],
             ag, base=-0.16, h=0.016, n=6, prof=_PROF_R)
        band(R([(0.10, 0.50), (0.22, 0.40), (0.36, 0.28), (0.50, 0.08)]), [0.0, 0.035, 0.035, 0.0], ag, base=-0.16,
             h=0.016, n=6, prof=_PROF_R)
        band(R([(-0.10, 0.52), (-0.10, 0.72)]), [0.035, 0.035], ag, base=-0.16, h=0.016, n=1, prof=_PROF_R)
    # 자루 끝 (쐐기, 머리 위로)
    relief(R([(-0.07, 0.80, 1), (0.07, 0.80, 1), (0.06, 0.90, 1), (-0.06, 0.90, 1)]), wood('axhaft', tone=WOOD),
           top=-0.17, d=0.04, n=1, bev=0.3, name='wedge')
    return head


def arm_th_axe():
    if BOARD:
        _axe(detail=False)
        return
    plank(-1.30, 1.30, -1.08, 1.10, 'uks:', seed=43)
    # 도는 결: 날 뒤로 따라오는 호 셋 (돌며 날아감)
    for r in (0.92, 1.02, 1.12):
        pts = [(math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r) for a in range(62, 150, 11)]
        band(pts, [0.0] + [0.05] * (len(pts) - 2) + [0.0], paint(WOOD_L, cover=0.1), base=0.0, h=0.03, n=3,
             groove=False)
    scroll([(0.30, -0.60), (0.70, -0.70), (1.00, -0.60)], (1.06, -0.36), turns=1.3)
    scroll([(-0.60, 0.70), (-0.90, 0.76)], (-1.06, 0.58), turns=1.2, cw=True)
    _axe(detail=True)


# ------------------------------------------------------------------ 뱀 떼 (우르네스: 넷이 얽힌 뱀 매듭, 검은 · 흰 칠)
_SNAKE = [(-0.05, -0.12), (0.30, -0.32), (0.62, -0.12), (0.64, 0.28), (0.36, 0.52), (0.02, 0.58), (-0.30, 0.80)]


def _xseg(p1, p2, q1, q2):
    d = (p2[0] - p1[0]) * (q2[1] - q1[1]) - (p2[1] - p1[1]) * (q2[0] - q1[0])
    if abs(d) < 1e-9:
        return None
    t = ((q1[0] - p1[0]) * (q2[1] - q1[1]) - (q1[1] - p1[1]) * (q2[0] - q1[0])) / d
    s = ((q1[0] - p1[0]) * (p2[1] - p1[1]) - (q1[1] - p1[1]) * (p2[0] - p1[0])) / d
    return (t, s) if 0 <= t <= 1 and 0 <= s <= 1 else None


def _snakes(detail=True):
    lines = []
    for k in range(4):
        jit = [(0.03 * math.sin(k * 2.1 + i), 0.03 * math.cos(k * 1.7 + i * 1.3)) for i in range(len(_SNAKE))]
        pts = [(x + j[0], z + j[1]) for (x, z), j in zip(_SNAKE, jit)]
        lines.append(_rot(pts, 90 * k + 8))
    cvs = [curve(p, 8) for p in lines]
    # 건넘: 뱀마다 건너는 차례대로 위 · 아래를 번갈아
    xs = [[] for _ in cvs]
    for i in range(4):
        for j in range(i + 1, 4):
            A, B = cvs[i], cvs[j]
            for a in range(len(A) - 1):
                for b in range(len(B) - 1):
                    r = _xseg(A[a], A[a + 1], B[b], B[b + 1])
                    if r:
                        xs[i].append(A[a][2] + (A[a + 1][2] - A[a][2]) * r[0])
                        xs[j].append(B[b][2] + (B[b + 1][2] - B[b][2]) * r[1])
    under = []
    for i in range(4):
        us = sorted(xs[i])
        under.append([(u - 0.22, u + 0.22) for n_, u in enumerate(us) if (n_ + i) % 2 == 1])
    cols = [paint(BLACK, cover=0.9), paint(WHITE, cover=0.85), paint(BLACK, cover=0.9), paint(WHITE, cover=0.85)]
    wmax = 0.15 if detail else 0.25
    for k, pts in enumerate(lines):
        n = len(pts)
        ww = [0.0] + [wmax * (0.45 + 0.55 * min(1.0, i / 3)) for i in range(1, n)]
        band(pts, ww, cols[k], base=-0.13, h=0.06, n=8, under=under[k], groove=detail, name='snake')
        # 머리: 끝점에서 나아가는 쪽으로 (벌린 턱 · 아몬드 눈 · 갈라진 혀)
        (ax_, az_), (bx_, bz_) = pts[-2], pts[-1]
        th = math.degrees(math.atan2(bz_ - az_, bx_ - ax_))

        def W(q, th=th, bx_=bx_, bz_=bz_):
            out = []
            for p in _rot(q, th):
                r_ = (p[0] + bx_, p[1] + bz_)
                out.append((*r_, 1) if len(p) > 2 else r_)
            return out
        hl = 1.0 if detail else 1.4
        hp = [(-0.06, 0.08 * hl), (0.08, 0.10 * hl), (0.22, 0.08 * hl), (0.32, 0.04 * hl, 1), (0.20, 0.012, 1),
              (0.30, -0.04 * hl, 1), (0.18, -0.07 * hl), (0.04, -0.09 * hl), (-0.06, -0.08 * hl)]
        relief(W(hp), cols[k], top=-0.19, d=0.08, n=4, bev=0.4, name='shead')
        eye(W([(0.08, 0.035)])[0], 0.085, ang=th - 4, top=-0.21,
            pupil=RED if detail else BLACK, mat_white=paint(WHITE if k % 2 == 0 else YEL, cover=0.8))
        if detail:
            band(W([(0.26, 0.0), (0.40, 0.01), (0.46, 0.05)]), [0.03, 0.025, 0.0], paint(RED, cover=0.95), base=-0.16,
                 h=0.02, n=3, groove=False)
            band(W([(0.38, 0.0), (0.46, -0.04)]), [0.02, 0.0], paint(RED, cover=0.95), base=-0.16, h=0.02, n=2,
                 groove=False)


def arm_sw_snakes():
    if BOARD:
        _snakes(detail=False)
        return
    plank(-1.20, 1.20, -1.00, 1.14, 'ormR:', seed=47)
    for sx, sz in ((1, 1), (-1, -1)):
        scroll([(sx * 0.62, sz * 0.92), (sx * 0.92, sz * 0.86)], (sx * 1.02, sz * 0.66), turns=1.2, cw=sx > 0)
    with xf(0.0, 0.05, 1.08):
        _snakes(detail=True)


WEAPONS = {
    'arm_sw_sparrows': (arm_sw_sparrows, (0, 0), NAVY),
    'arm_c_boars': (arm_c_boars, (0, 0), NAVY),
    'arm_dragonling': (arm_dragonling, (0, 0), NAVY),
    'arm_sp_soccer': (arm_sp_soccer, (0, 0), NAVY),
    'arm_sheep': (arm_sheep, (0, 0), NAVY),
    'arm_su_wolf': (arm_su_wolf, (0, 0), NAVY),
    'arm_a_boulders': (arm_a_boulders, (0, 0), NAVY),
    'arm_c_mammoth': (arm_c_mammoth, (0, 0), NAVY),
    'arm_s_howl': (arm_s_howl, (0, 0), NAVY),
    'arm_th_pan': (arm_th_pan, (0, 0), NAVY),
    'arm_hammer': (arm_hammer, (0, 0), NAVY),
    'arm_s_trumpet': (arm_s_trumpet, (0, 0), NAVY),
    'arm_th_axe': (arm_th_axe, (0, 0), NAVY),
    'arm_sw_snakes': (arm_sw_snakes, (0, 0), NAVY),
}


# ------------------------------------------------------------------ 공격 그림 (12-07): 떼로 나는 우르네스 뱀 한 마리
def atk_snakes():
    """뱀 한 마리 옆모습: 가로로 길고 머리가 오른쪽, 몸은 S 물결 (우르네스 리본 짐승).
    흰 납 칠 몸 띠 · 꼬리는 가늘게 말려 끝남 · 아몬드 눈 머리 · 뒤로 말린 입술 술 (검정) · 붉은 혀."""
    pts = [(-1.30, 0.16), (-1.10, 0.32), (-0.80, 0.34), (-0.50, 0.12), (-0.22, -0.18), (0.10, -0.30), (0.42, -0.16),
           (0.64, 0.08), (0.86, 0.20), (1.02, 0.23)]
    m = len(pts)
    ww = [0.0, 0.10] + [0.14 + 0.13 * min(1.0, (i - 2) / (m - 4)) for i in range(2, m)]
    body = paint(WHITE, cover=0.85)
    band(pts, ww, body, base=-0.13, h=0.08, n=8, groove=False, name='snake')
    # 머리: 끝점에서 나아가는 쪽으로
    (ax_, az_), (bx_, bz_) = pts[-2], pts[-1]
    th = math.degrees(math.atan2(bz_ - az_, bx_ - ax_))

    def Wp(q):
        out = []
        for p in _rot(q, th):
            r_ = (p[0] + bx_, p[1] + bz_)
            out.append((*r_, 1) if len(p) > 2 else r_)
        return out
    hl = 1.0
    S = 1.55
    hp = [(-0.08 * S, 0.10 * S), (0.08 * S, 0.12 * S), (0.24 * S, 0.09 * S), (0.36 * S, 0.04 * S, 1), (0.22 * S, 0.015 * S, 1),
          (0.33 * S, -0.045 * S, 1), (0.18 * S, -0.08 * S), (0.02 * S, -0.10 * S), (-0.08 * S, -0.10 * S)]
    relief(Wp(hp), body, top=-0.19, d=0.08, n=4, bev=0.4, name='shead')
    # 입술 술: 윗입술에서 뒤로 휘어 말림 (검정 칠 띠)
    band(Wp([(0.40, 0.07), (0.18, 0.24), (-0.14, 0.28), (-0.30, 0.12)]),
         [0.10, 0.09, 0.07, 0.0], paint(BLACK, cover=0.92), base=-0.20, h=0.03, n=5, groove=False, name='lappet')
    eye(Wp([(0.14, 0.05)])[0], 0.17, ang=th - 4, top=-0.22, pupil=BLACK, mat_white=paint(YEL, cover=0.85))
    band(Wp([(0.46, 0.0), (0.64, 0.015), (0.74, 0.07)]), [0.05, 0.04, 0.0], paint(RED, cover=0.95), base=-0.16,
         h=0.02, n=3, groove=False)
    band(Wp([(0.62, 0.005), (0.74, -0.05)]), [0.04, 0.0], paint(RED, cover=0.95), base=-0.16, h=0.02, n=2,
         groove=False)


WEAPONS.update({
    'atk_snakes': (atk_snakes, (0, 0), NAVY),
})


# ------------------------------------------------------------------ 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 둘레가 칼로 오린 판자 조각 (style_norse_post) 이고 둘러싸인 틈은 메워지므로, 고리는 네 토막 (틈으로 가운데가 트임).
def _disc_pts(c, r, n=24, a0=0.0):
    return [(c[0] + math.cos(a0 + 2 * math.pi * i / n) * r, c[1] + math.sin(a0 + 2 * math.pi * i / n) * r)
            for i in range(n)]


def fx_shot_norse():
    """탄: 붉은 칠 물방울 몸 (머리 오른쪽) + 검은 칠 코 + 뒤로 흩날리는 리본 꼬리 셋 (우르네스 띠)."""
    for pts, w, col in (([(-0.30, 0.10), (-0.70, 0.24), (-1.05, 0.26), (-1.30, 0.16)], [0.20, 0.15, 0.08, 0.0], RED),
                        ([(-0.30, -0.10), (-0.70, -0.24), (-1.05, -0.26), (-1.30, -0.16)], [0.20, 0.15, 0.08, 0.0], RED),
                        ([(-0.30, 0.0), (-0.80, 0.03), (-1.25, -0.02), (-1.62, 0.02)], [0.26, 0.18, 0.10, 0.0], YEL)):
        bandshape(pts, w, paint(col, cover=0.9), top=-0.10, d=0.12, n=8, name='tail', bev=0.35)
    body = [(1.00, 0.0, 1), (0.78, 0.19), (0.40, 0.29), (0.0, 0.27), (-0.30, 0.17), (-0.42, 0.0), (-0.30, -0.17),
            (0.0, -0.27), (0.40, -0.29), (0.78, -0.19)]
    relief(body, paint(RED, cover=0.92), top=-0.13, d=0.15, n=6, bev=0.35, name='shot')
    relief([(1.00, 0.0, 1), (0.80, 0.17), (0.60, 0.24, 1), (0.60, -0.24, 1), (0.80, -0.17)],
           paint(BLACK, cover=0.92), top=-0.17, d=0.05, n=4, bev=0.4, name='nose')
    band([(-0.22, 0.09), (0.12, 0.16), (0.50, 0.12)], [0.0, 0.10, 0.0], paint(WHITE, cover=0.85), base=-0.13, h=0.04,
         n=6, groove=False, name='hi')


def fx_beam_norse():
    """광선 한 토막: 붉은 칠 띠 + 가운데 솟은 흰 납 심 + 노란 오커 가는 줄 + 위아래 검은 늑대 이빨 (좌우 끝은 곧게 잘림)."""
    X = 2.0
    relief([(-X, -0.42, 1), (X, -0.42, 1), (X, 0.42, 1), (-X, 0.42, 1)], paint(RED, cover=0.9), top=-0.13, d=0.15,
           n=1, bev=0.25, name='beam')
    relief([(-X, -0.14, 1), (X, -0.14, 1), (X, 0.14, 1), (-X, 0.14, 1)], paint(WHITE, cover=0.9), top=-0.19, d=0.08,
           n=1, bev=0.4, name='core')
    for s in (1, -1):
        band([(-X, s * 0.21), (X, s * 0.21)], 0.06, paint(YEL, cover=0.9), base=-0.13, h=0.03, n=1, groove=False)
        for i in range(16):
            x0 = -X + 0.25 * i
            relief([(x0 + 0.02, s * 0.42, 1), (x0 + 0.23, s * 0.42, 1), (x0 + 0.125, s * 0.29, 1)],
                   paint(BLACK, cover=0.92), top=-0.15, d=0.04, n=1, bev=0.3, name='tooth')


def fx_boom_norse():
    """폭발 한 송이: 흰 납 둥근 심 위 붉은 소용돌이 (링에리케) + 휘어 끝이 말리는 붉은 불 혀 아홉 + 사이 노란 짧은 혀."""
    K = 9
    for i in range(K):
        a = 2 * math.pi * (i + 0.5) / K
        pts = [(math.cos(a + 0.22 * t) * r, math.sin(a + 0.22 * t) * r) for t, r in ((0, 0.28), (0.5, 0.52), (1, 0.74))]
        bandshape(pts, [0.24, 0.16, 0.0], paint(YEL, cover=0.9), top=-0.11, d=0.12, n=6, name='tongue2', bev=0.35)
    for i in range(K):
        a = 2 * math.pi * i / K
        pts = [(math.cos(a + sw) * r, math.sin(a + sw) * r)
               for sw, r in ((0.0, 0.30), (0.14, 0.60), (0.30, 0.90), (0.52, 1.08), (0.78, 1.04))]
        bandshape(pts, [0.36, 0.30, 0.20, 0.10, 0.0], paint(RED, cover=0.92), top=-0.13, d=0.15, n=6, name='tongue',
                  bev=0.35)
    relief(_disc_pts((0, 0), 0.46, 28), paint(WHITE, cover=0.9), top=-0.17, d=0.10, n=2, bev=0.35, name='core')
    sp = spiral((0.0, 0.0), 0.04, 0.36, 1.7, a0=0.5)
    band(sp, [0.05 + 0.07 * i / (len(sp) - 1) for i in range(len(sp))], paint(RED, cover=0.95), base=-0.17, h=0.04,
         n=2, groove=False, name='curl')


def fx_smoke_norse():
    """연기 덩이: 바랜 흰 납 칠 둥근 혹 넷 (돋을새김) 에 혹마다 새긴 소용돌이 (검정 칠, 닳음)."""
    lobes = (((-0.40, -0.16), 0.40, -0.13), ((0.38, -0.20), 0.38, -0.14), ((0.02, 0.20), 0.48, -0.16),
             ((0.42, 0.34), 0.24, -0.12))
    for c, r, top in lobes:
        relief(_disc_pts(c, r, 24), paint(WHITE, cover=0.86), top=top, d=0.12, n=2, bev=0.4, name='lobe')
    for k, (c, r, top) in enumerate(lobes):
        sp = spiral(c, r * 0.10, r * 0.62, 1.3, a0=1.0 + k * 1.7, cw=k % 2 == 0)
        band(sp, [0.03 + 0.04 * i / (len(sp) - 1) for i in range(len(sp))], paint(BLACK, cover=0.85), base=top,
             h=0.03, n=2, groove=False, name='scroll')


def fx_ring_norse():
    """충격파 고리: 붉은 칠 굵은 띠 네 토막 (모따기 · 가운데 흰 납 줄), 토막 사이 틈으로 가운데가 비어 있음."""
    R, W = 0.93, 0.14
    gap = math.radians(22.0)
    for k in range(4):
        a0 = math.radians(45 + 90 * k) + gap / 2
        a1 = math.radians(45 + 90 * (k + 1)) - gap / 2
        pts = [(math.cos(a0 + (a1 - a0) * i / 10) * R, math.sin(a0 + (a1 - a0) * i / 10) * R) for i in range(11)]
        bandshape(pts, W, paint(RED, cover=0.9), top=-0.13, d=0.14, n=3, name='ring', bev=0.35)
        band(pts[1:-1], 0.035, paint(WHITE, cover=0.85), base=-0.13, h=0.025, n=3, groove=False, name='ringline')


WEAPONS.update({
    'fx_shot_norse': (fx_shot_norse, (0, 0), NAVY),
    'fx_beam_norse': (fx_beam_norse, (0, 0), NAVY),
    'fx_boom_norse': (fx_boom_norse, (0, 0), NAVY),
    'fx_smoke_norse': (fx_smoke_norse, (0, 0), NAVY),
    'fx_ring_norse': (fx_ring_norse, (0, 0), NAVY),
})
