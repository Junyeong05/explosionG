"""c12 tapestry 샘플: 바이외 태피스트리 식 공성 · 기병 넷 (서로 다른 실루엣).

- arm_t_catapult (포격) : 투석기 — A 자 나무 틀 · 비스듬히 치켜든 던지는 팔 · 추 상자 · 걸개 속 돌 (높고 기운 꼴)
- arm_t_ballista (총)   : 노포 — 받침 위 긴 몸통 · 앞쪽 큰 활 (세운 호) · 시위 세모 · 큰 화살 (가로로 긴 꼴)
- arm_cannon    (포격) : 대포 — 테 두른 굵은 포신 · 바퀴 하나 · 포구 불꽃 · 연기 뭉치 (낮고 앞이 터지는 꼴)
- arm_c_horses  (돌격) : 말 떼 — 목 긴 바이외 말 둘 (앞뒤 다리 색 다름 · 안장 천 · 갈기 술) (짐승 꼴)
카드 컷에는 노르만 병사 (원뿔 투구 · 코막이 · 천 얼굴) 와 라틴어 글귀 'HIC …' 를 더한다. 판 컷은 대상만.

좌표: X = 앞(오른쪽), Z = 위. 모든 것은 XZ 평면의 납작한 면/띠, 카메라 정옆.
그리는 순서 = 앞뒤 (나중에 부른 것이 앞). 색은 style_tapestry.WOOL 의 이름 (키 색으로 렌더).
나무 · 포신은 바이외 배 판자처럼 두 색 띠를 나란히 (stripes).
"""
import math, os
import bpy, bmesh
from rig import _link, NAVY
from style_tapestry import flat, K

BOARD = os.environ.get('C11_CUT') == 'board'   # 판 컷: 병사 · 글귀 · 잔 땀은 빼고 덩어리만

OLW = 0.045          # 줄기 땀 굵기 (양모라 굵게)
_ord = [0]
_tf = [(0.0, 0.0, 1.0, 0.0, 1.0)]   # (dx, dz, s, ang, sx)


def _y():
    _ord[0] += 1
    return -0.002 * _ord[0]


def reset():
    _ord[0] = 0
    _tf[:] = [(0.0, 0.0, 1.0, 0.0, 1.0)]


def _T(x, z):
    dx, dz, s, a, sx = _tf[-1]
    x *= sx
    ca, sa = math.cos(a), math.sin(a)
    return (dx + s * (x * ca - z * sa), dz + s * (x * sa + z * ca))


def _S():
    return _tf[-1][2]


class xf:
    """with xf(dx, dz, s, deg, mirror): 안의 그림을 옮기고 · 키우고 · 돌리고 · 뒤집음."""
    def __init__(self, dx=0.0, dz=0.0, s=1.0, deg=0.0, mirror=False):
        self.v = (dx, dz, s, math.radians(deg), -1.0 if mirror else 1.0)

    def __enter__(self):
        pdx, pdz, ps, pa, psx = _tf[-1]
        dx, dz, s, a, sx = self.v
        ox, oz = _T(dx, dz)
        _tf.append((ox, oz, ps * s, pa + a * psx, psx * sx))

    def __exit__(self, *e):
        _tf.pop()


# ------------------------------------------------------------------ 곡선 · 면 · 띠
def curve(pts, n=10, closed=False):
    """Catmull-Rom (Hermite). 점 (x, z[, 1=꺾임]). 반환 [(x, z, u)]."""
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


def _face(c, col, y):
    bm = bmesh.new()
    vs, last = [], None
    for x, z in c:
        if last and abs(last[0] - x) + abs(last[1] - z) < 1e-6:
            continue
        vs.append(bm.verts.new((x, y, z))); last = (x, z)
    if len(vs) > 2 and abs(vs[0].co.x - vs[-1].co.x) + abs(vs[0].co.z - vs[-1].co.z) < 1e-6:
        bm.verts.remove(vs.pop())
    try:
        bm.faces.new(vs)
    except ValueError:
        bm.free(); return None
    return _link(bm, 'fig', flat(K[col]), outline=False)


def _band(c, w, col, y, closed):
    """중심선 c [(x, z, u)] (이미 변환됨) + 굵기 -> 띠 (마이터 이음, 너무 뾰족하면 자름)."""
    if closed:
        c = c + [c[0]]
    k = len(c)
    if k < 2:
        return
    bm = bmesh.new()
    L, R = [], []
    for i in range(k):
        if closed:
            a, b = c[(i - 1) % (k - 1)], c[(i + 1) % (k - 1)]
            p = c[i]
        else:
            a, p, b = c[max(i - 1, 0)], c[i], c[min(i + 1, k - 1)]
        ns = []
        for q0, q1 in ((a, p), (p, b)):
            dx, dz = q1[0] - q0[0], q1[1] - q0[1]
            d = math.hypot(dx, dz)
            if d > 1e-9:
                ns.append((-dz / d, dx / d))
        if not ns:
            ns = [(0.0, 1.0)]
        nx = sum(n[0] for n in ns); nz = sum(n[1] for n in ns)
        d = math.hypot(nx, nz) or 1.0
        nx, nz = nx / d, nz / d
        cosh = max(0.5, nx * ns[0][0] + nz * ns[0][1])   # 마이터 길이 (최대 2배)
        hw = _wid(w, p[2]) / 2 / cosh
        L.append(bm.verts.new((p[0] + nx * hw, y, p[1] + nz * hw)))
        R.append(bm.verts.new((p[0] - nx * hw, y, p[1] - nz * hw)))
    for i in range(k - 1):
        try:
            bm.faces.new((L[i], L[i + 1], R[i + 1], R[i]))
        except ValueError:
            pass
    return _link(bm, 'band', flat(K[col]), outline=False)


def _tc(pts, n, closed):
    return [(*_T(x, z), u) for x, z, u in curve(pts, n, closed)]


def fill(pts, col, n=8, ol='S_NAVY', w=None):
    """닫힌 윤곽 -> 놓고 누른 채움 + 줄기 땀 윤곽."""
    w = OLW if w is None else w
    c = _tc(pts, n, True)
    _face([(x, z) for x, z, _ in c], col, _y())
    if ol:
        _band(c, w * _S(), ol, _y(), True)


def poly(pts, col, ol='S_NAVY', w=None):
    fill([(p[0], p[1], 1) for p in pts], col, n=1, ol=ol, w=w)


def line(pts, w, col, n=8, ol=None, ow=None, closed=False):
    """띠 (굵기 숫자 · 목록). ol 이면 테두리 띠를 먼저 깔아 양옆 줄기 땀."""
    ow = OLW if ow is None else ow
    c = _tc(pts, n, closed)
    s = _S()
    if ol:
        ww = [v * s + 2 * ow * s for v in w] if not isinstance(w, (int, float)) else w * s + 2 * ow * s
        _band(c, ww, ol, _y(), closed)
    ww = [v * s for v in w] if not isinstance(w, (int, float)) else w * s
    _band(c, ww, col, _y(), closed)


def stem(pts, col='S_NAVY', w=None, n=8, closed=False):
    """줄기 땀 한 줄 (속 선 · 끈 · 밧줄)."""
    line(pts, OLW if w is None else w, col, n=n, closed=closed)


def disc(c, r, col, ol='S_NAVY', w=None, n=28, sq=1.0):
    fill([(c[0] + math.cos(2 * math.pi * i / n) * r * sq, c[1] + math.sin(2 * math.pi * i / n) * r)
          for i in range(n)], col, n=2, ol=ol, w=w)


def ring(c, r, wd, col, n=28):
    line([(c[0] + math.cos(2 * math.pi * i / n) * r, c[1] + math.sin(2 * math.pi * i / n) * r) for i in range(n)],
         wd, col, n=2, closed=True)


def stripes(a, b, w, cols, ol='S_NAVY'):
    """a -> b 곧은 나무 · 쇠 막대: 길이 방향으로 두 (세) 색 띠를 나란히 + 둘레 줄기 땀 (바이외 배 판자 식)."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dz) or 1
    nx, nz = -dz / d, dx / d
    k = len(cols)
    for i, cc in enumerate(cols):
        o0 = -w / 2 + w * i / k
        o1 = -w / 2 + w * (i + 1) / k
        poly([(a[0] + nx * o0, a[1] + nz * o0), (b[0] + nx * o0, b[1] + nz * o0),
              (b[0] + nx * o1, b[1] + nz * o1), (a[0] + nx * o1, a[1] + nz * o1)], cc, ol=None)
    if ol:
        _band(_tc([(a[0] - nx * w / 2, a[1] - nz * w / 2, 1), (b[0] - nx * w / 2, b[1] - nz * w / 2, 1),
                   (b[0] + nx * w / 2, b[1] + nz * w / 2, 1), (a[0] + nx * w / 2, a[1] + nz * w / 2, 1)], 1, True),
              OLW * _S(), ol, _y(), True)


def text(s, x, z, size, col='S_NAVY'):
    """라틴어 글귀 (줄기 땀 글자): Blender 글자 곡선 -> 납작한 메시 (XZ 평면, 카메라 쪽을 봄)."""
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = s
    cu.size = size * _S()
    cu.align_x = 'CENTER'
    cu.space_character = 1.12
    for fp in (r'C:\Windows\Fonts\georgiab.ttf', r'C:\Windows\Fonts\timesbd.ttf'):
        if os.path.exists(fp):
            try:
                cu.font = bpy.data.fonts.load(fp, check_existing=True)
                break
            except Exception:
                pass
    ob = bpy.data.objects.new('txt', cu)
    bpy.context.scene.collection.objects.link(ob)
    X, Z = _T(x, z)
    ob.location = (X, _y(), Z)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.materials.clear()
    me.materials.append(flat(K[col]))
    o2 = bpy.data.objects.new('txt_m', me)
    o2.matrix_world = ob.matrix_world.copy()
    bpy.context.scene.collection.objects.link(o2)
    o2['outline'] = False
    bpy.data.objects.remove(ob)
    return o2


# ===================================================================== 노르만 병사 (카드 컷 곁들이)
def soldier(arms, tunic='TERRA', legs=('BLUE', 'OCHRE'), helm='BLUE', shield=None):
    """발 (0, 0), 키 약 1.75, 오른쪽을 봄. arms = [(어깨에서 팔꿈치, 손)] 두 팔 (먼 팔 먼저).
    원뿔 투구 + 코막이, 얼굴 · 손은 천 그대로 (윤곽만), 다리는 앞뒤 색 다름 + 대님 끈."""
    far, near = arms
    # 먼 팔
    e, h = far
    line([(0.02, 1.24), e, h], [0.11, 0.10, 0.085], tunic, n=4, ol='S_NAVY', ow=0.03)
    disc(h, 0.055, 'LINEN', w=0.03, n=12)
    # 다리 (먼 다리 = 앞으로 내딛음, 가까운 다리 = 뒤로 버팀)
    for P, col in (([(0.04, 0.70), (0.16, 0.40), (0.24, 0.07)], legs[1]),
                   ([(-0.04, 0.70), (-0.16, 0.40), (-0.30, 0.08)], legs[0])):
        line(P, [0.13, 0.11, 0.09], col, n=4, ol='S_NAVY', ow=0.03)
        x0, z0 = P[1]
        for k in range(3):          # 대님 끈 (엇갈린 줄)
            t = 0.25 + k * 0.22
            ax = P[1][0] + (P[2][0] - P[1][0]) * t
            az = P[1][1] + (P[2][1] - P[1][1]) * t
            stem([(ax - 0.055, az - 0.03, 1), (ax + 0.055, az + 0.03, 1)], 'S_NAVY', w=0.022, n=1)
        fx, fz = P[2]
        fill([(fx - 0.06, fz + 0.03), (fx + 0.16, fz - 0.03, 1), (fx - 0.05, fz - 0.07, 1)], 'NAVY', n=3, w=0.028)
    # 웃옷 (무릎까지, 자락이 벌어짐)
    fill([(-0.14, 1.30), (0.16, 1.30), (0.17, 1.02), (0.30, 0.58, 1), (0.06, 0.62), (-0.28, 0.56, 1),
          (-0.17, 1.02)], tunic, n=6)
    stem([(-0.15, 0.93, 1), (0.17, 0.93, 1)], 'S_OCHRE', w=0.05, n=1)   # 띠
    stem([(0.03, 0.88), (0.04, 0.62)], 'S_NAVY', w=0.026, n=2)            # 자락 가름
    # 목 · 머리 (천 얼굴, 옆모습) — 투구 아래
    fill([(-0.05, 1.30), (-0.07, 1.40), (-0.09, 1.52), (0.02, 1.56), (0.12, 1.53), (0.15, 1.47, 1), (0.19, 1.43, 1),
          (0.14, 1.41), (0.15, 1.37), (0.12, 1.33), (0.05, 1.31), (0.05, 1.28)], 'LINEN', n=4, w=0.032)
    disc((0.10, 1.47), 0.018, 'NAVY', ol=None, n=8)                      # 눈
    stem([(0.11, 1.37), (0.04, 1.33)], 'S_TERRA', w=0.02, n=2)             # 수염 자국
    # 원뿔 투구 + 코막이
    poly([(-0.12, 1.50), (0.17, 1.50), (0.02, 1.80)], helm, w=0.032)
    stem([(-0.12, 1.51, 1), (0.17, 1.51, 1)], 'S_OCHRE', w=0.04, n=1)
    poly([(0.13, 1.52), (0.17, 1.52), (0.17, 1.40), (0.14, 1.40)], helm, w=0.022)
    if shield:
        fill([(-0.32, 1.22), (-0.08, 1.26), (-0.06, 1.04), (-0.18, 0.62, 1), (-0.32, 1.02)], shield, n=5)
    # 가까운 팔
    e, h = near
    line([(0.0, 1.22), e, h], [0.12, 0.11, 0.09], tunic, n=4, ol='S_NAVY', ow=0.03)
    disc(h, 0.06, 'LINEN', w=0.03, n=12)


# ===================================================================== 투석기
def arm_t_catapult():
    reset()
    with xf(0.0, 0.0, 1.0):
        P = (-0.05, 1.42)                       # 굴대
        tip = (1.08, 2.62)                      # 긴 팔 끝 (던지는 쪽, 치켜듦)
        tail = (-0.62, 0.92)                    # 짧은 팔 끝 (추)
        if not BOARD:
            # 병사: 짧은 팔에 맨 밧줄을 당김 (먼저 그려 틀 뒤)
            with xf(-1.55, 0.0, 0.95):
                soldier([((0.30, 1.10), (0.52, 1.24)), ((0.26, 1.02), (0.50, 1.16))], tunic='OLIVE',
                        legs=('TERRA', 'BLUE'), helm='NAVY', shield=None)
            stem([(-1.04, 1.13), (-0.80, 1.00), tail], 'S_OCHRE', w=0.035, n=4)
        # 받침 들보 (발 달린 썰매 틀)
        stripes((-1.05, 0.16), (0.95, 0.16), 0.20 if BOARD else 0.16, ['OCHRE', 'TERRA'])
        for x in (-0.95, 0.85):
            poly([(x - 0.10, 0.06), (x + 0.10, 0.06), (x + 0.06, 0.0), (x - 0.06, 0.0)], 'NAVY', w=0.03)
        # A 틀 두 다리 + 가로대 + 버팀
        bw = 0.17 if BOARD else 0.14
        stripes((-0.72, 0.22), (P[0] - 0.04, P[1] - 0.06), bw, ['OLIVE', 'OCHRE'])
        stripes((0.62, 0.22), (P[0] + 0.04, P[1] - 0.06), bw, ['TERRA', 'OCHRE'])
        stripes((-0.48, 0.66), (0.40, 0.66), bw * 0.8, ['SAGE', 'OLIVE'])
        if not BOARD:
            stem([(-0.48, 0.66), (0.35, 1.18)], 'S_NAVY', w=0.035, n=1)
            stem([(0.40, 0.66), (-0.30, 1.18)], 'S_NAVY', w=0.035, n=1)
        # 추 상자 (짧은 팔 끝에 매달림): 쇠 띠 두른 나무 궤
        line([tail, (tail[0] - 0.02, tail[1] - 0.14)], 0.05, 'NAVY', n=1, ol='S_NAVY', ow=0.02)
        bx, bz = tail[0] - 0.02, tail[1] - 0.32
        poly([(bx - 0.24, bz + 0.18), (bx + 0.24, bz + 0.18), (bx + 0.20, bz - 0.20), (bx - 0.20, bz - 0.20)], 'TERRA')
        for zz in (bz + 0.06, bz - 0.08):
            stem([(bx - 0.25, zz, 1), (bx + 0.24, zz, 1)], 'S_NAVY', w=0.045, n=1)
        # 던지는 팔 (굴대에서 양쪽으로, 끝으로 갈수록 가늘게)
        dx, dz = tip[0] - tail[0], tip[1] - tail[1]
        d = math.hypot(dx, dz); nx, nz = -dz / d, dx / d
        W0, W1 = (0.24, 0.10) if BOARD else (0.20, 0.08)
        poly([(tail[0] + nx * W0 / 2, tail[1] + nz * W0 / 2), (tip[0] + nx * W1 / 2, tip[1] + nz * W1 / 2),
              (tip[0] - nx * W1 / 2, tip[1] - nz * W1 / 2), (tail[0] - nx * W0 / 2, tail[1] - nz * W0 / 2)], 'OCHRE')
        poly([(tail[0] + nx * W0 * 0.05, tail[1] + nz * W0 * 0.05), (tip[0] + nx * W1 * 0.05, tip[1] + nz * W1 * 0.05),
              (tip[0] - nx * W1 / 2 + nx * 0.012, tip[1] - nz * W1 / 2 + nz * 0.012),
              (tail[0] - nx * W0 / 2 + nx * 0.012, tail[1] - nz * W0 / 2 + nz * 0.012)], 'TERRA', ol=None)
        for t in (0.15, 0.62, 0.82):             # 쇠 고리
            cx, cz = tail[0] + dx * t, tail[1] + dz * t
            ww = (W0 + (W1 - W0) * t) * 0.62
            stem([(cx + nx * ww, cz + nz * ww, 1), (cx - nx * ww, cz - nz * ww, 1)], 'S_NAVY', w=0.05, n=1)
        disc(P, 0.085, 'NAVY', w=0.03, n=14)       # 굴대 못
        disc(P, 0.03, 'OCHRE', ol=None, n=8)
        # 걸개 (두 줄) + 날아가는 돌
        st = (1.30, 2.30)
        stem([tip, (1.22, 2.50), (st[0] + 0.04, st[1] + 0.13)], 'S_OCHRE', w=0.035, n=4)
        stem([tip, (1.12, 2.42), (st[0] - 0.13, st[1] + 0.02)], 'S_OCHRE', w=0.035, n=4)
        disc(st, 0.20 if BOARD else 0.17, 'BLUE', n=18)
        if not BOARD:
            stem([(st[0] - 0.08, st[1] - 0.02), (st[0] + 0.02, st[1] + 0.07), (st[0] + 0.09, st[1] - 0.04)],
                 'S_NAVY', w=0.025, n=4)
            text('HIC : LAPIDES : IACIVNT', -0.20, 2.95, 0.20)


# ===================================================================== 노포
def arm_t_ballista():
    reset()
    a, b = (-1.15, 1.00), (0.95, 1.20)           # 몸통 (조금 치켜듦)
    dx, dz = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dz); ux, uz = dx / d, dz / d
    nx, nz = -uz, ux

    def at(t, o=0.0):
        return (a[0] + dx * t + nx * o, a[1] + dz * t + nz * o)

    if not BOARD:
        # 병사: 뒤에서 감개 손잡이를 돌림
        with xf(-1.60, 0.0, 0.92):
            soldier([((0.28, 1.04), (0.46, 1.10)), ((0.22, 0.98), (0.44, 1.02))], tunic='BLUE',
                    legs=('OCHRE', 'TERRA'), helm='NAVY', shield=None)
    # 받침: 기둥 + 벌린 두 다리 + 발 들보
    stripes((-0.12, 0.02), (-0.06, 1.02), 0.14, ['OLIVE', 'OCHRE'])
    stripes((-0.10, 0.62), (-0.70, 0.04), 0.11, ['TERRA', 'OCHRE'])
    stripes((-0.08, 0.62), (0.52, 0.04), 0.11, ['TERRA', 'OCHRE'])
    stripes((-0.85, 0.02), (0.68, 0.02), 0.09, ['NAVY'])
    # 시위 (활 끝 둘에서 뒤 걸쇠로: 큰 세모) — 활보다 먼저 (뒤)
    bow_c = at(0.80)
    top = (bow_c[0] - 0.30, bow_c[1] + 0.82)
    bot = (bow_c[0] - 0.30, bow_c[1] - 0.82)
    nut = at(0.30)
    for q in (() if BOARD else (top, bot)):      # 판 컷: 시위 세모가 천으로 메워져 덩어리가 흐려지므로 뺌
        stem([q, nut], 'S_OCHRE', w=0.032, n=1)
    # 몸통 (두 색 판자) + 홈
    stripes(a, b, 0.25 if BOARD else 0.17, ['OCHRE', 'TERRA'])
    # 감개 (뒤 끝 바퀴)
    wc = at(0.06, -0.02)
    disc(wc, 0.17, 'TEAL', n=18)
    for k in range(4):
        r = math.radians(45 * k + 20)
        stem([(wc[0] + math.cos(r) * 0.15, wc[1] + math.sin(r) * 0.15, 1),
              (wc[0] - math.cos(r) * 0.15, wc[1] - math.sin(r) * 0.15, 1)], 'S_OCHRE', w=0.03, n=1)
    disc(wc, 0.04, 'NAVY', ol=None, n=8)
    # 큰 활 (세운 호, 두 색 겹 + 가운데 쇠 띠)
    arc = [(top[0], top[1]), (bow_c[0] - 0.06, bow_c[1] + 0.52), (bow_c[0] + 0.04, bow_c[1]),
           (bow_c[0] - 0.06, bow_c[1] - 0.52), (bot[0], bot[1])]
    BW = [0.11, 0.20, 0.25, 0.20, 0.11] if BOARD else [0.07, 0.13, 0.17, 0.13, 0.07]
    line(arc, BW, 'TERRA', n=8, ol='S_NAVY', ow=0.04)
    line(arc, [v * 0.40 for v in BW], 'OCHRE', n=8)
    poly([(bow_c[0] - 0.10, bow_c[1] - 0.12), (bow_c[0] + 0.12, bow_c[1] - 0.12), (bow_c[0] + 0.12, bow_c[1] + 0.12),
          (bow_c[0] - 0.10, bow_c[1] + 0.12)], 'NAVY', w=0.03)
    # 큰 화살 (몸통 위, 앞으로 쭉)
    s0, s1 = at(0.28, 0.13), at(1.20, 0.13)
    line([s0, s1], 0.09 if BOARD else 0.06, 'OCHRE', n=1, ol='S_NAVY', ow=0.025)
    hx, hz = s1
    poly([(hx - ux * 0.02 + nx * 0.11, hz - uz * 0.02 + nz * 0.11), (hx + ux * 0.30, hz + uz * 0.30),
          (hx - ux * 0.02 - nx * 0.11, hz - uz * 0.02 - nz * 0.11)], 'BLUE', w=0.03)
    for k, col in enumerate(('TERRA', 'SAGE')):     # 깃
        o = 0.05 + 0.10 * k
        poly([at(0.30 + 0.0, 0.13 + 0.0), at(0.30 + 0.10, 0.13 + 0.0), at(0.30 + 0.02, 0.13 + (0.15 if k == 0 else -0.15))],
             col, w=0.025)
    if not BOARD:
        text('HIC : BALISTA', -0.05, 2.30, 0.22)


# ===================================================================== 대포
def _flame(base, ang, L, w, outer='TERRA', inner='OCHRE'):
    """바이외 불꽃 (집 태우는 장면 식): 갈라진 혀 셋."""
    ca, sa = math.cos(ang), math.sin(ang)
    R = lambda x, z: (base[0] + x * ca - z * sa, base[1] + x * sa + z * ca)
    for k, (dz, ln, wd) in enumerate(((0.0, 1.0, 1.0), (0.55, 0.70, 0.7), (-0.55, 0.72, 0.7))):
        zz = dz * w
        pts = [R(0, zz - w * 0.32 * wd), R(L * ln * 0.45, zz - w * 0.40 * wd + dz * 0.10),
               (*R(L * ln, zz + dz * 0.18 + 0.06), 1),
               R(L * ln * 0.45, zz + w * 0.30 * wd + dz * 0.10), R(0, zz + w * 0.32 * wd)]
        fill(pts, outer, n=5, ol='S_TERRA', w=0.035)
        pin = [R(0.02, zz - w * 0.14 * wd), (*R(L * ln * 0.62, zz + dz * 0.12 + 0.03), 1), R(0.02, zz + w * 0.14 * wd)]
        fill(pin, inner, n=4, ol=None)


def _puff(c, r, col='SAGE', ol='S_TEAL'):
    """연기 뭉치: 둥근 혹이 이어진 구름 (부채꼴 가장자리) + 안쪽 말린 땀."""
    N, b = 72, 6
    pts = []
    for i in range(N):
        a = 2 * math.pi * i / N
        rr = r * (0.80 + 0.24 * abs(math.sin(b * a / 2 + 0.4)))
        pts.append((c[0] + math.cos(a) * rr * 1.15, c[1] + math.sin(a) * rr * 0.92))
    fill(pts, col, n=1, ol=ol, w=0.035)
    if not BOARD:
        stem([(c[0] - r * 0.45, c[1] - r * 0.10), (c[0] - r * 0.10, c[1] + r * 0.30), (c[0] + r * 0.28, c[1] + r * 0.08),
              (c[0] + r * 0.05, c[1] - r * 0.18), (c[0] - r * 0.12, c[1] - r * 0.02)], ol, w=0.028, n=5)


def arm_cannon():
    reset()
    if not BOARD:
        # 포수: 뒤에서 불붙인 막대 (화승간) 를 댐
        with xf(-1.72, 0.0, 0.92):
            soldier([((0.26, 1.08), (0.44, 1.20)), ((0.24, 1.02), (0.46, 1.12))], tunic='SAGE',
                    legs=('TERRA', 'NAVY'), helm='BLUE', shield=None)
        stem([(-1.34, 1.06), (-0.95, 1.06)], 'S_OCHRE', w=0.035, n=1)
        _flame((-0.95, 1.06), math.radians(70), 0.20, 0.10)
    # 포가 꼬리 (땅에 닿는 들보)
    stripes((-1.05, 0.06), (0.30, 0.62), 0.20 if BOARD else 0.17, ['OLIVE', 'OCHRE'])
    # 포신 (테 두른 굵은 통, 조금 치켜듦)
    a, b = (-0.92, 0.82), (0.98, 1.16)
    dx, dz = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dz); ux, uz = dx / d, dz / d
    nx, nz = -uz, ux
    R0, R1 = (0.25, 0.21) if BOARD else (0.22, 0.18)
    body = [(a[0] + nx * R0, a[1] + nz * R0), (b[0] + nx * R1, b[1] + nz * R1),
            (b[0] - nx * R1, b[1] - nz * R1), (a[0] - nx * R0, a[1] - nz * R0)]
    # 뭉툭한 꽁무니
    fill([(a[0] + nx * R0 * 0.8 - ux * 0.02, a[1] + nz * R0 * 0.8 - uz * 0.02),
          (a[0] - ux * 0.16, a[1] - uz * 0.16),
          (a[0] - nx * R0 * 0.8 - ux * 0.02, a[1] - nz * R0 * 0.8 - uz * 0.02)], 'NAVY', n=4)
    poly(body, 'NAVY')
    # 테 (쇠 고리, 두 색 엇갈림)
    nb = 5
    for k in range(nb):
        t = 0.08 + k * 0.205
        cx, cz = a[0] + dx * t, a[1] + dz * t
        r = (R0 + (R1 - R0) * t) * 1.10
        hw = 0.055
        poly([(cx - ux * hw + nx * r, cz - uz * hw + nz * r), (cx + ux * hw + nx * r, cz + uz * hw + nz * r),
              (cx + ux * hw - nx * r, cz + uz * hw - nz * r), (cx - ux * hw - nx * r, cz - uz * hw - nz * r)],
             'OCHRE' if k % 2 == 0 else 'TERRA', w=0.03)
    # 포구 (벌어진 입)
    mx, mz = b
    poly([(mx - ux * 0.04 + nx * R1 * 1.25, mz - uz * 0.04 + nz * R1 * 1.25),
          (mx + ux * 0.10 + nx * R1 * 1.25, mz + uz * 0.10 + nz * R1 * 1.25),
          (mx + ux * 0.10 - nx * R1 * 1.25, mz + uz * 0.10 - nz * R1 * 1.25),
          (mx - ux * 0.04 - nx * R1 * 1.25, mz - uz * 0.04 - nz * R1 * 1.25)], 'BLUE', w=0.035)
    # 바퀴 (큰 살바퀴 하나)
    wc, wr = (0.02, 0.50), 0.48 if BOARD else 0.46
    ring(wc, wr, 0.17 if BOARD else 0.14, 'S_NAVY')
    ring(wc, wr, 0.09 if BOARD else 0.075, 'TERRA')
    for k in range(4 if BOARD else 6):
        r = math.radians((180 / (4 if BOARD else 6)) * k + 10)
        stripes((wc[0] + math.cos(r) * (wr - 0.04), wc[1] + math.sin(r) * (wr - 0.04)),
                (wc[0] - math.cos(r) * (wr - 0.04), wc[1] - math.sin(r) * (wr - 0.04)), 0.07 if BOARD else 0.055,
                ['OCHRE'], ol='S_NAVY')
    disc(wc, 0.11, 'TEAL', w=0.035, n=14)
    disc(wc, 0.035, 'OCHRE', ol=None, n=8)
    # 포구 불꽃 · 연기 · 포탄
    ang = math.atan2(uz, ux)
    fb = (mx + ux * 0.10, mz + uz * 0.10)
    _flame(fb, ang, 0.62 if BOARD else 0.55, 0.30 if BOARD else 0.26)
    if not BOARD:
        _puff((fb[0] + 0.55, fb[1] + 0.52), 0.22)
        _puff((fb[0] + 0.18, fb[1] + 0.58), 0.14, col='BLUE', ol='S_NAVY')
        disc((fb[0] + 0.95, fb[1] + 0.12), 0.11, 'NAVY', n=14)
        text('HIC : BOMBARDA', -0.10, 2.05, 0.22)


# ===================================================================== 말 떼
def _horse(body, legs_near, legs_far, mane, cloth=None, bridle='S_TERRA', gallop=1.0):
    """바이외 말 (오른쪽, 날 듯 달림): 굵은 활 목 · 길쭉한 머리 · 깊은 가슴 · 가는 막대 다리 (마디 꺾임)
    · 앞뒤 다리 색 다름 · 목 위 톱니 갈기 띠. 발굽 바닥이 z=0.3 근처, 길이 약 2.6."""
    g = gallop
    LW = [0.20, 0.10, 0.075, 0.065]

    def leg(P, w, col):
        line(P, w, col, n=3, ol='S_NAVY', ow=0.03)
        (ax, az), (bx, bz) = P[-2][:2], P[-1][:2]
        d = math.hypot(bx - ax, bz - az) or 1
        ux, uz = (bx - ax) / d, (bz - az) / d
        nx, nz = -uz, ux
        poly([(bx - ux * 0.02 + nx * 0.06, bz - uz * 0.02 + nz * 0.06), (bx + ux * 0.11 + nx * 0.05, bz + uz * 0.11 + nz * 0.05),
              (bx + ux * 0.12 - nx * 0.06, bz + uz * 0.12 - nz * 0.06), (bx - ux * 0.01 - nx * 0.06, bz - uz * 0.01 - nz * 0.06)],
             'NAVY', w=0.025)

    # 먼 다리 (뒤 색): 앞다리는 접어 올림 · 뒷다리는 뒤로 차냄
    leg([(0.50, 0.96), (0.70, 0.70, 1), (0.96, 0.70 + 0.04 * g, 1), (1.06, 0.88 + 0.04 * g)], LW, legs_far)
    leg([(-0.58, 0.98), (-0.74, 0.70, 1), (-1.02, 0.52, 1), (-1.22, 0.50)], [0.24, 0.11, 0.075, 0.065], legs_far)
    # 꼬리 (길게 흘러 끝이 갈라짐)
    tcol = mane[2:]
    line([(-0.84, 1.30), (-1.06, 1.26), (-1.22, 1.08), (-1.30, 0.84)], [0.09, 0.13, 0.11, 0.04], tcol, n=6,
         ol='S_NAVY', ow=0.03)
    line([(-1.18, 1.02), (-1.36, 0.92), (-1.42, 0.74)], [0.07, 0.05, 0.02], tcol, n=4, ol='S_NAVY', ow=0.025)
    # 몸통 (깊은 가슴 · 둥근 엉덩이)
    fill([(0.74, 1.14), (0.62, 1.34), (0.36, 1.40), (0.0, 1.34), (-0.40, 1.38), (-0.72, 1.36), (-0.90, 1.18),
          (-0.82, 0.96), (-0.56, 0.88), (-0.10, 0.84), (0.30, 0.78), (0.58, 0.84)], body, n=8)
    # 목 · 머리 (굵은 활 목, 머리는 앞아래로 길쭉)
    neck = [(0.40, 1.32), (0.56, 1.62), (0.74, 1.90), (0.92, 2.06), (1.04, 2.08), (1.16, 1.98), (1.48, 1.66, 1),
            (1.50, 1.56, 1), (1.40, 1.52), (1.20, 1.60), (1.04, 1.62), (0.90, 1.44), (0.80, 1.14), (0.70, 0.96)]
    fill(neck, body, n=6)
    poly([(0.98, 2.04), (1.00, 2.24), (1.08, 2.06)], body, w=0.03)               # 귀
    disc((1.14, 1.88), 0.028, 'NAVY', ol=None, n=8)                             # 눈
    stem([(1.48, 1.58), (1.36, 1.60)], 'S_NAVY', w=0.022, n=1)                  # 입
    # 갈기: 목 위를 따라 톱니 띠 (다른 색 실)
    top = curve([(0.44, 1.40), (0.60, 1.68), (0.78, 1.94), (0.96, 2.10)], 6)
    pts = []
    for i, (x, z, _u) in enumerate(top):
        pts.append((x - 0.02, z + 0.01, 1))
    for i, (x, z, _u) in enumerate(reversed(top)):
        k = len(top) - 1 - i
        off = 0.10 if k % 2 == 0 else 0.045
        pts.append((x - off * 0.75, z + off * 0.55, 1))
    fill(pts, mane[2:], n=1, w=0.028)
    # 굴레 · 고삐
    if not BOARD:
        stem([(1.26, 1.86), (1.36, 1.70), (1.44, 1.62)], bridle, w=0.03, n=3)
        stem([(1.06, 1.98), (1.24, 1.86), (1.36, 1.70)], bridle, w=0.03, n=3)
        stem([(1.36, 1.70), (1.04, 1.52), (0.70, 1.42)], bridle, w=0.03, n=4)
    # 안장 천 (가두리 술 땀) + 안장
    if cloth:
        fill([(-0.32, 1.40), (0.30, 1.42), (0.36, 1.08), (-0.36, 1.06)], cloth, n=3)
        if not BOARD:
            for k in range(6):
                x = -0.30 + k * 0.12
                stem([(x, 1.06, 1), (x + 0.02, 0.98, 1)], 'S_OCHRE', w=0.028, n=1)
        line([(-0.24, 1.44), (0.0, 1.53), (0.24, 1.46)], 0.08, 'NAVY', n=4, ol='S_NAVY', ow=0.02)
    # 가까운 다리 (앞 색): 앞다리 앞으로 쭉 · 뒷다리 뒤로 쭉
    leg([(0.56, 0.94), (0.74, 0.74, 1), (1.04, 0.64, 1), (1.26, 0.70)], LW, legs_near)
    leg([(-0.50, 1.00), (-0.62, 0.68, 1), (-0.90, 0.44, 1), (-1.10, 0.34)], [0.26, 0.12, 0.08, 0.07], legs_near)
    # 배 띠
    if not BOARD:
        stem([(0.22, 1.40), (0.26, 0.82)], 'S_OCHRE', w=0.04, n=1)


def arm_c_horses():
    reset()
    if BOARD:
        _horse('BLUE', 'OCHRE', 'TERRA', 'S_TERRA', cloth='TERRA')
        return
    # 뒤 말 (위 · 오른쪽, 머리가 앞 말 머리 위로): 황토 몸 · 초록 다리
    with xf(0.42, 0.62, 0.90):
        _horse('OCHRE', 'SAGE', 'TEAL', 'S_TERRA', cloth='BLUE', bridle='S_NAVY', gallop=0.6)
    # 앞 말: 회청 몸 · 황토/테라코타 다리 (바이외 식 엉뚱한 다리 색)
    _horse('BLUE', 'OCHRE', 'TERRA', 'S_NAVY', cloth='TERRA')
    text('HIC : EQVI : CVRRVNT', 0.10, 2.95, 0.20)



# ===================================================================== 25종 배정 (12-05): 공성 · 사수 다섯
# 실루엣 · 주색: 석궁 = 청록 개머리 비스듬한 막대 + 짧은 활, 머스킷 = 남 총열 긴 막대 + 큰 세이지 연기,
# 소이포 = 청록 단지 + 테라코타 불길 (낮고 위로 타오름), 요새포 = 띠 무늬 흙둔덕 위 탑 (높은 계단 꼴),
# 가시 바닥 = 남 · 테라코타 마름쇠 (뾰족한 별)

# --------------------------------------------------------------------- 석궁
def _xbow(board=False):
    """개머리 (-1.0, 0) -> 앞 (0.95, 0), 오른쪽을 겨눔. 활은 바이외 식으로 납작하게 펴서 앞 끝에 세운 호."""
    k = 1.25 if board else 1.0
    # 시위 (활 끝 -> 걸쇠)
    top, bot, nut = (0.62, 0.42 * k), (0.62, -0.42 * k), (0.05, 0.0)
    for q in (top, bot):
        stem([q, nut], 'S_OCHRE', w=0.03, n=1)
    # 개머리 (두 색 띠 + 끝이 넓은 꼬리)
    stripes((-0.78, 0.0), (0.92, 0.0), 0.15 * k, ['TEAL', 'SAGE'])
    poly([(-0.78, 0.075 * k), (-1.06, 0.12 * k), (-1.10, -0.16 * k), (-0.78, -0.075 * k)], 'TEAL')
    # 방아쇠 막대 (아래로 긴 지렛대)
    line([(-0.20, -0.06), (-0.44, -0.30 * k)], 0.05 * k, 'NAVY', n=1, ol='S_NAVY', ow=0.02)
    # 활 (테라코타 + 황토 속, 가운데 쇠 묶음)
    arc = [top, (0.74, 0.26 * k), (0.80, 0.0), (0.74, -0.26 * k), bot]
    BW = [0.06, 0.11, 0.14, 0.11, 0.06]
    BW = [v * k for v in BW]
    line(arc, BW, 'TERRA', n=8, ol='S_NAVY', ow=0.035)
    line(arc, [v * 0.4 for v in BW], 'OCHRE', n=8)
    poly([(0.72, -0.08 * k), (0.88, -0.08 * k), (0.88, 0.08 * k), (0.72, 0.08 * k)], 'NAVY', w=0.025)
    # 발걸이 쇠고리 (앞 끝)
    ring((1.02, 0.0), 0.09 * k, 0.05 * k, 'S_NAVY')
    # 살 (얹힌 짧은 화살, 파란 쇠 촉)
    line([(-0.02, 0.10 * k), (0.96, 0.10 * k)], 0.05 * k, 'OCHRE', n=1, ol='S_NAVY', ow=0.02)
    poly([(0.96, 0.17 * k), (1.18, 0.10 * k), (0.96, 0.03 * k)], 'BLUE', w=0.025)
    poly([(-0.02, 0.10 * k), (0.12, 0.10 * k), (0.0, 0.22 * k)], 'TERRA', w=0.02)


def arm_crossbow():
    reset()
    if BOARD:
        with xf(0.0, 0.0, 1.0, 24.0):
            _xbow(board=True)
        return
    # 사수: 어깨에 대고 겨눔 (석궁은 병사 앞)
    with xf(-1.10, 0.0, 1.0):
        soldier([((0.20, 1.18), (0.42, 1.30)), ((0.14, 1.08), (0.30, 1.30))], tunic='TERRA', legs=('OLIVE', 'BLUE'),
                helm='NAVY', shield=None)
    with xf(-0.42, 1.36, 0.62, 6.0):
        _xbow()
    # 날아가는 살
    line([(0.70, 1.62), (1.30, 1.70)], 0.04, 'OCHRE', n=1, ol='S_NAVY', ow=0.02)
    poly([(1.30, 1.75), (1.44, 1.71), (1.31, 1.65)], 'BLUE', w=0.02)
    stem([(0.30, 1.58), (0.58, 1.61)], 'S_TEAL', w=0.025, n=1)
    stem([(0.38, 1.70), (0.60, 1.72)], 'S_TEAL', w=0.025, n=1)
    text('HIC : BALISTARIVS', -0.10, 2.20, 0.20)


# --------------------------------------------------------------------- 머스킷
def _musket(board=False):
    """개머리 (-1.15, 0) -> 총구 (1.05, 0)."""
    k = 1.35 if board else 1.0
    # 개머리 (황토 + 테라코타 띠, 아래로 꺾인 끝)
    stripes((-0.60, -0.02), (0.30, 0.0), 0.13 * k, ['OCHRE', 'TERRA'])
    poly([(-0.60, 0.045 * k), (-1.15, 0.0), (-1.18, -0.24 * k), (-0.60, -0.085 * k)], 'OCHRE')
    stem([(-0.62, 0.04 * k), (-1.14, -0.01)], 'S_TERRA', w=0.03, n=1)
    # 총열 (남 + 회청 두 띠, 길게)
    stripes((-0.30, 0.05 * k), (1.05, 0.05 * k), 0.08 * k, ['NAVY', 'BLUE'])
    # 화승 · 방아쇠
    line([(-0.18, 0.08 * k), (-0.10, 0.22 * k), (0.0, 0.20 * k)], 0.04, 'TEAL', n=3, ol='S_NAVY', ow=0.015)
    line([(-0.24, -0.08 * k), (-0.30, -0.18 * k)], 0.04, 'NAVY', n=1)
    # 고리 띠 둘
    for x in (0.20, 0.62):
        poly([(x - 0.03, 0.10 * k), (x + 0.03, 0.10 * k), (x + 0.03, -0.0), (x - 0.03, -0.0)], 'OCHRE', w=0.02)


def arm_musket():
    reset()
    if BOARD:
        with xf(-0.30, -0.10, 1.0, 18.0):
            _musket(board=True)
            _flame((1.10, 0.07 * 1.35), 0.0, 0.40, 0.22)
            _puff((1.70, 0.16), 0.36, col='SAGE', ol='S_TEAL')
        return
    with xf(-1.20, 0.0, 1.0):
        soldier([((0.22, 1.16), (0.44, 1.28)), ((0.12, 1.04), (0.24, 1.26))], tunic='OLIVE', legs=('TERRA', 'OCHRE'),
                helm='BLUE', shield=None)
    with xf(-0.82, 1.30, 0.70, 4.0):
        _musket()
        _flame((1.10, 0.07), 0.0, 0.40, 0.22)
    _puff((0.92, 1.56), 0.30, col='SAGE', ol='S_TEAL')
    _puff((1.30, 1.80), 0.22, col='BLUE', ol='S_NAVY')
    _puff((1.24, 1.40), 0.16, col='SAGE', ol='S_TEAL')
    text('HIC : SCLOPETVM', -0.10, 2.30, 0.20)


# --------------------------------------------------------------------- 소이포 (불 단지 박격포: 받침 위 넓은 청록 단지 + 솟는 불길 + 날아가는 불덩이)
def _firepot(board=False):
    # 받침 (가로 들보 + 다리 둘)
    stripes((-0.70, 0.10), (0.70, 0.10), 0.18 if board else 0.15, ['OLIVE', 'OCHRE'])
    for x in (-0.55, 0.55):
        stripes((x, 0.02), (x * 0.7, 0.42), 0.12, ['TERRA', 'OCHRE'])
    # 단지 (배불뚝이 + 넓은 아가리), 비스듬히 하늘로
    with xf(0.0, 0.46, 1.0, -18.0):
        pot = [(-0.40, 0.0), (-0.50, 0.24), (-0.46, 0.50), (-0.30, 0.66), (-0.36, 0.78, 1), (0.36, 0.78, 1),
               (0.30, 0.66), (0.46, 0.50), (0.50, 0.24), (0.40, 0.0)]
        fill(pot, 'TEAL', n=5)
        for z, col in ((0.18, 'OCHRE'), (0.46, 'TERRA')):
            hw = 0.50 if z < 0.3 else 0.47
            line([(-hw, z, 1), (hw, z, 1)], 0.07, col, n=1, ol='S_NAVY', ow=0.02)
        if not board:
            stem([(-0.24, 0.30), (-0.10, 0.40), (0.06, 0.30), (0.20, 0.40)], 'S_OCHRE', w=0.025, n=3)
        # 불길 (위로 갈라진 혀 셋, 크게)
        _flame((0.0, 0.80), math.radians(90), 0.80 if board else 0.70, 0.44 if board else 0.38)


def arm_t_incendiary():
    reset()
    if BOARD:
        _firepot(board=True)
        return
    # 불씨를 대는 병사 (왼쪽)
    with xf(-1.40, 0.0, 0.92):
        soldier([((0.26, 1.10), (0.46, 1.24)), ((0.24, 1.02), (0.50, 1.10))], tunic='BLUE', legs=('OCHRE', 'TERRA'),
                helm='NAVY', shield=None)
    stem([(-0.94, 1.03), (-0.66, 1.12)], 'S_OCHRE', w=0.035, n=1)
    _flame((-0.66, 1.12), math.radians(60), 0.18, 0.10)
    _firepot()
    # 날아가는 불덩이 (오른쪽 위)
    disc((1.20, 1.80), 0.12, 'NAVY', n=14)
    _flame((1.10, 1.74), math.radians(200), 0.36, 0.16)
    text('HIC : IGNIS : IACITVR', -0.10, 2.40, 0.20)


# --------------------------------------------------------------------- 요새포 (바이외 성: 띠 무늬 흙둔덕 + 탑 + 탑에서 내민 포)
def _fort(board=False):
    # 흙둔덕 (모트): 곡선 띠 여러 색 (바이외 디낭 성 식)
    W, H = 1.20, 0.78
    cols = ['OLIVE', 'SAGE', 'OCHRE', 'TERRA', 'BLUE'] if not board else ['OLIVE', 'OCHRE', 'TERRA']
    n = len(cols)
    for i, col in enumerate(cols):
        t0, t1 = i / n, (i + 1) / n
        z0, z1 = H * t0, H * t1
        hw0 = W * (1 - 0.62 * t0 ** 1.2)
        hw1 = W * (1 - 0.62 * t1 ** 1.2)
        poly([(-hw0, z0), (hw0, z0), (hw1, z1), (-hw1, z1)], col, w=0.035)
        if not board and i < n - 1:
            for x in (-0.3, 0.0, 0.3):   # 둔덕 위 엇갈린 땀 (흙 결)
                stem([(x * hw1 - 0.06, z1 - 0.06, 1), (x * hw1 + 0.06, z1 - 0.02, 1)], 'S_NAVY', w=0.02, n=1)
    # 탑 (몸 회청 + 남 띠, 위 여장 톱니)
    tw = 0.40
    zb, zt = H, H + 0.92
    poly([(-tw, zb), (tw, zb), (tw * 0.92, zt), (-tw * 0.92, zt)], 'BLUE')
    for z in (zb + 0.28, zb + 0.58):
        line([(-tw * 0.98, z, 1), (tw * 0.96, z, 1)], 0.07, 'NAVY', n=1, ol='S_NAVY', ow=0.015)
    nm = 4
    mw = 2 * tw * 0.92 / (2 * nm - 1)
    for j in range(nm):
        x0 = -tw * 0.92 + j * 2 * mw
        poly([(x0, zt - 0.02), (x0 + mw, zt - 0.02), (x0 + mw, zt + 0.18), (x0, zt + 0.18)], 'TERRA', w=0.03)
    # 문 (아치, 천 그대로)
    fill([(-0.13, zb), (0.13, zb), (0.13, zb + 0.20), (0.0, zb + 0.32), (-0.13, zb + 0.20)], 'NAVY', n=3, w=0.03)
    # 포 (탑 창에서 오른쪽 위로 내민 굵은 포신 + 테)
    a, b = (0.10, zb + 0.70), (1.10, zb + 0.98)
    stripes(a, b, 0.24 if board else 0.20, ['NAVY', 'TEAL'])
    dx, dz = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dz); ux, uz = dx / d, dz / d; nx, nz = -uz, ux
    for t in (0.45, 0.75):
        cx, cz = a[0] + dx * t, a[1] + dz * t
        r = 0.13 if board else 0.11
        poly([(cx - ux * 0.04 + nx * r, cz - uz * 0.04 + nz * r), (cx + ux * 0.04 + nx * r, cz + uz * 0.04 + nz * r),
              (cx + ux * 0.04 - nx * r, cz + uz * 0.04 - nz * r), (cx - ux * 0.04 - nx * r, cz - uz * 0.04 - nz * r)],
             'OCHRE', w=0.025)
    _flame((b[0] + ux * 0.02, b[1] + uz * 0.02), math.atan2(uz, ux), 0.42 if board else 0.36, 0.24 if board else 0.20)


def arm_t_fortress():
    reset()
    if BOARD:
        _fort(board=True)
        return
    _fort()
    # 성문 아래 병사 (창을 든 파수꾼, 오른쪽 아래)
    with xf(-1.35, 0.0, 0.80):
        soldier([((0.24, 1.06), (0.40, 1.20)), ((0.18, 0.98), (0.34, 1.10))], tunic='OCHRE', legs=('BLUE', 'TERRA'),
                helm='NAVY', shield='TERRA')
    stem([(-1.08, 0.40), (-1.06, 1.90)], 'S_NAVY', w=0.035, n=1)
    poly([(-1.10, 1.88), (-1.02, 1.88), (-1.06, 2.04)], 'BLUE', w=0.02)
    _puff((1.62, 2.10), 0.20)
    text('HIC : CASTELLVM', 0.0, 2.55, 0.20)


# --------------------------------------------------------------------- 가시 바닥 (마름쇠: 어느 쪽으로 놓여도 한 가시가 위로)
def _caltrop(c, s, cols=('NAVY', 'BLUE', 'TERRA', 'NAVY'), ol='S_NAVY'):
    """네 가시: 위 하나 · 양옆 아래 둘 · 앞으로 짧은 하나 (납작한 옆모습)."""
    x, z = c
    spikes = [((0.0, 1.0), 0.95, cols[0]), ((-0.86, -0.50), 0.80, cols[1]), ((0.86, -0.50), 0.80, cols[2]),
              ((0.18, -0.30), 0.42, cols[3])]
    for (ux, uz), L, col in spikes:
        nx, nz = -uz, ux
        w = 0.15
        poly([(x + nx * w * s, z + nz * w * s), (x + ux * L * s, z + uz * L * s), (x - nx * w * s, z - nz * w * s)], col,
             ol=ol, w=0.035)
    disc((x, z), 0.13 * s, 'OCHRE', n=12, w=0.03)


def arm_tr_spikes():
    reset()
    if BOARD:
        _caltrop((0.0, 0.0), 1.0)
        return
    # 땅 띠 (황토 채움 + 줄기 땀 윗선)
    poly([(-1.50, -0.20), (1.50, -0.20), (1.50, 0.06), (-1.50, 0.06)], 'OCHRE', ol=None)
    stem([(-1.50, 0.06, 1), (1.50, 0.06, 1)], 'S_NAVY', w=0.04, n=1)
    # 깎은 말뚝 (비스듬히 박힌 셋)
    for x, ang, col in ((-1.12, 62, 'TERRA'), (1.10, 118, 'OLIVE')):
        a = math.radians(ang)
        b = (x + math.cos(a) * 1.0, 0.04 + math.sin(a) * 1.0)
        stripes((x, 0.02), b, 0.13, [col, 'OCHRE'])
        poly([(b[0] - math.sin(a) * 0.065, b[1] + math.cos(a) * 0.065), (b[0] + math.cos(a) * 0.22, b[1] + math.sin(a) * 0.22),
              (b[0] + math.sin(a) * 0.065, b[1] - math.cos(a) * 0.065)], 'LINEN', w=0.03)
    # 마름쇠 셋 (가운데 크게)
    _caltrop((-0.52, 0.48), 0.48, cols=('BLUE', 'NAVY', 'TEAL', 'NAVY'))
    _caltrop((0.52, 0.44), 0.44, cols=('NAVY', 'TERRA', 'BLUE', 'NAVY'))
    _caltrop((0.0, 0.70), 0.70)
    # 가시에 찔려 넘어지는 적 대신: 위로 튄 핏방울 셋 (테라코타)
    for x, z in ((-0.12, 1.62), (0.10, 1.74), (0.24, 1.58)):
        disc((x, z), 0.045, 'TERRA', n=10, w=0.02)
    text('HIC : TRIBVLI', 0.0, 2.10, 0.22)


WEAPONS = {
    'arm_t_catapult': (arm_t_catapult, (0, 0), NAVY),
    'arm_t_ballista': (arm_t_ballista, (0, 0), NAVY),
    'arm_cannon': (arm_cannon, (0, 0), NAVY),
    'arm_c_horses': (arm_c_horses, (0, 0), NAVY),
    'arm_crossbow': (arm_crossbow, (0, 0), NAVY),
    'arm_musket': (arm_musket, (0, 0), NAVY),
    'arm_t_incendiary': (arm_t_incendiary, (0, 0), NAVY),
    'arm_t_fortress': (arm_t_fortress, (0, 0), NAVY),
    'arm_tr_spikes': (arm_tr_spikes, (0, 0), NAVY),
}


# ===================================================================== 12-05 다시 배정: 그리스의 불 · 기사 · 궁수 · 화살비 · 혜성
# 실루엣 · 주색: 화염방사기 = 올리브 통 + 가로로 긴 테라코타 불 부채, 기사단 = 테라코타 말 + 탄 기사 + 치켜든 긴 창,
# 궁수 = 선 사람 + 큰 D 활, 독침 비 = 비스듬히 나란히 떨어지는 화살 다발 (올리브 독 촉),
# 혜성 = 황토 별 머리 + 회청 · 청록 실 꼬리 (바이외 핼리 혜성)

# --------------------------------------------------------------------- 화염방사기 (그리스의 불 사이펀: 데운 통 · 펌프 · 사자 머리 관)
def _siphon(board=False):
    k = 1.3 if board else 1.0
    # 통 다리 + (카드) 통 밑 불씨
    for x in (-0.74, -0.36):
        stripes((x, 0.0), (x, 0.36), 0.09 * k, ['NAVY'])
    if not board:
        _flame((-0.55, 0.02), math.radians(90), 0.26, 0.14)
    # 통 (올리브 배불뚝이 + 황토 테 둘)
    fill([(-0.82, 0.34), (-0.90, 0.62), (-0.84, 0.96), (-0.26, 0.96), (-0.20, 0.62), (-0.28, 0.34)], 'OLIVE', n=5)
    for z in (0.48, 0.82):
        line([(-0.89, z, 1), (-0.21, z, 1)], 0.07 * k, 'OCHRE', n=1, ol='S_NAVY', ow=0.02)
    # 펌프 지렛대 (통 위 기둥에 걸쳐 뒤로 길게)
    stripes((-0.55, 0.96), (-0.55, 1.24), 0.07 * k, ['NAVY'])
    line([(-1.08, 1.30), (-0.55, 1.24), (-0.22, 1.18)], 0.06 * k, 'NAVY', n=1, ol='S_NAVY', ow=0.02)
    disc((-0.55, 1.24), 0.05 * k, 'OCHRE', w=0.025, n=10)
    # 관 (통 옆에서 앞으로, 두 색 띠)
    stripes((-0.26, 0.78), (0.44, 1.00), 0.15 * k, ['OCHRE', 'TERRA'])
    # 사자 머리 부리 (벌린 입: 위턱 · 아래턱 · 갈기 술)
    with xf(0.40, 1.00, k):
        for a in (130, 160, 200, 230):
            r = math.radians(a)
            poly([(math.cos(r + 0.25) * 0.10, math.sin(r + 0.25) * 0.12), (math.cos(r) * 0.26, math.sin(r) * 0.26),
                  (math.cos(r - 0.25) * 0.10, math.sin(r - 0.25) * 0.12)], 'TERRA', w=0.025)
        fill([(-0.06, 0.04), (0.04, 0.16), (0.24, 0.15), (0.38, 0.07, 1), (0.20, 0.03), (0.02, -0.02)], 'OCHRE', n=4,
             w=0.03)
        fill([(-0.06, -0.04), (0.06, -0.06), (0.22, -0.08), (0.34, -0.15, 1), (0.16, -0.16), (0.0, -0.13)], 'OCHRE',
             n=4, w=0.03)
        disc((0.12, 0.10), 0.025, 'NAVY', ol=None, n=8)
    # 불 부채 (가로로 길게, 끝이 벌어짐)
    _flame((0.40 + 0.36 * k, 1.00), math.radians(3), 1.25 if board else 1.15, 0.52 if board else 0.46)


def arm_flamer():
    reset()
    if BOARD:
        with xf(0.0, 0.0, 1.0, 8.0):
            _siphon(board=True)
        return
    # 뒤에서 펌프를 누르는 병사
    with xf(-1.62, 0.0, 0.95):
        soldier([((0.30, 1.30), (0.56, 1.37)), ((0.26, 1.18), (0.52, 1.32))], tunic='BLUE', legs=('OCHRE', 'TERRA'),
                helm='NAVY', shield=None)
    _siphon()
    # 불 끝에서 옆으로 번지는 불씨
    for x, z, a in ((1.55, 0.62, 70), (1.80, 1.52, 110)):
        _flame((x, z), math.radians(a), 0.20, 0.10)
    text('HIC : IGNIS : GRAECVS', 0.10, 2.25, 0.20)


# --------------------------------------------------------------------- 기사단 (노르만 기사: 원뿔 투구 · 쇠사슬 갑옷 · 연 꼴 방패 · 치켜든 창)
def _rider(mail='BLUE', shield='OCHRE', boss='TERRA', pennon='TERRA', board=False):
    """_horse 안장 위 (x 0, z 1.45) 에 앉은 기사. 창은 먼 팔로 치켜듦 (앞 위로)."""
    k = 1.25 if board else 1.0
    # 창 (먼 팔, 뒤에서 앞 위로 길게) + 창끝 + 깃발
    line([(-0.85, 1.72), (2.05, 2.52)], 0.055 * k, 'OCHRE', n=1, ol='S_NAVY', ow=0.022)
    ux, uz = 2.90, 0.80
    d = math.hypot(ux, uz); ux, uz = ux / d, uz / d
    nx, nz = -uz, ux
    tx, tz = 2.05, 2.52
    poly([(tx + nx * 0.07 * k, tz + nz * 0.07 * k), (tx + ux * 0.30, tz + uz * 0.30), (tx - nx * 0.07 * k, tz - nz * 0.07 * k)],
         'NAVY', w=0.025)
    if not board:
        px, pz = tx - ux * 0.30, tz - uz * 0.30
        poly([(px, pz), (px - ux * 0.32, pz - uz * 0.32), (px - ux * 0.20 + nx * 0.22, pz - uz * 0.20 + nz * 0.22)],
             pennon, w=0.025)
    line([(0.06, 1.98), (0.24, 1.86), (0.40, 1.96)], [0.10, 0.09, 0.08], mail, n=3, ol='S_NAVY', ow=0.028)
    # 가까운 다리 (말 옆구리로 내림, 등자)
    line([(0.0, 1.56), (0.20, 1.32), (0.12, 1.00)], [0.15, 0.12, 0.10], mail, n=3, ol='S_NAVY', ow=0.03)
    fill([(0.06, 1.02), (0.30, 0.96, 1), (0.06, 0.90, 1)], 'NAVY', n=2, w=0.025)
    # 몸 (쇠사슬 갑옷, 안장 위로 갈라진 자락)
    fill([(-0.34, 1.48), (0.30, 1.50), (0.26, 1.64), (0.20, 1.84), (0.16, 2.10), (-0.14, 2.10), (-0.22, 1.84),
          (-0.26, 1.64)], mail, n=5)
    if not board:   # 쇠사슬 (작은 고리 땀)
        for r_ in range(4):
            for c_ in range(3):
                ring((-0.12 + c_ * 0.11 + (r_ % 2) * 0.05, 1.62 + r_ * 0.11), 0.03, 0.016, 'S_NAVY', n=8)
    # 머리 (천 얼굴) + 원뿔 투구 + 코막이
    with xf(0.0, 0.82, 1.0):
        fill([(-0.05, 1.30), (-0.07, 1.40), (-0.09, 1.52), (0.02, 1.56), (0.12, 1.53), (0.15, 1.47, 1), (0.19, 1.43, 1),
              (0.14, 1.41), (0.15, 1.37), (0.12, 1.33), (0.05, 1.31), (0.05, 1.28)], 'LINEN', n=4, w=0.032)
        disc((0.10, 1.47), 0.018, 'NAVY', ol=None, n=8)
        poly([(-0.13, 1.49), (0.18, 1.49), (0.02, 1.84 if board else 1.80)], 'NAVY', w=0.032)
        stem([(-0.13, 1.50, 1), (0.18, 1.50, 1)], 'S_OCHRE', w=0.04, n=1)
        poly([(0.13, 1.51), (0.17, 1.51), (0.17, 1.39), (0.14, 1.39)], 'NAVY', w=0.022)
    # 연 꼴 방패 (가까운 쪽, 몸을 가림)
    fill([(-0.16, 2.02), (0.06, 2.08), (0.28, 2.00), (0.26, 1.76), (0.06, 1.26, 1), (-0.14, 1.74)], shield, n=5)
    if not board:
        stem([(0.06, 2.04), (0.06, 1.34)], 'S_TERRA', w=0.04, n=1)
        stem([(-0.12, 1.82, 1), (0.26, 1.82, 1)], 'S_TERRA', w=0.04, n=1)
    disc((0.06, 1.82), 0.06 * k, boss, w=0.025, n=12)


def arm_knight():
    reset()
    if BOARD:
        _horse('TERRA', 'OCHRE', 'NAVY', 'S_NAVY', cloth=None)
        _rider(mail='BLUE', shield='OCHRE', boss='NAVY', board=True)
        return
    # 뒤 기사 (뒤 · 조금 위): 황토 말 · 청록 다리
    with xf(-1.35, 0.55, 0.86):
        _horse('OCHRE', 'SAGE', 'TEAL', 'S_TERRA', cloth=None, bridle='S_NAVY', gallop=0.6)
        _rider(mail='NAVY', shield='TERRA', boss='OCHRE', pennon='OCHRE')
    # 앞 기사: 테라코타 말
    _horse('TERRA', 'OCHRE', 'NAVY', 'S_NAVY', cloth=None)
    _rider(mail='BLUE', shield='OCHRE', boss='TERRA', pennon='TEAL')
    text('HIC : FRANCI : PVGNANT', -0.30, 3.20, 0.20)


# --------------------------------------------------------------------- 궁수 (바이외 아래 띠의 궁수: 큰 활을 끝까지 당김)
def _longbow(h, k=1.0, draw=(0.08, 1.44)):
    """활 잡은 손 h, 당긴 손 draw. 활은 세운 D 꼴 (위아래 끝이 활 손보다 조금 뒤)."""
    top, bot = (h[0] - 0.16, h[1] + 0.66), (h[0] - 0.16, h[1] - 0.66)
    for q in (top, bot):
        stem([q, draw], 'S_OCHRE', w=0.028, n=1)
    arc = [top, (h[0] + 0.02, h[1] + 0.40), (h[0] + 0.08, h[1]), (h[0] + 0.02, h[1] - 0.40), bot]
    BW = [v * k for v in (0.05, 0.09, 0.11, 0.09, 0.05)]
    line(arc, BW, 'TERRA', n=8, ol='S_NAVY', ow=0.032)
    line(arc, [v * 0.4 for v in BW], 'OCHRE', n=8)
    # 메긴 화살 (당긴 손 -> 활 앞으로)
    line([draw, (h[0] + 0.36, h[1] + 0.01)], 0.04 * k, 'OCHRE', n=1, ol='S_NAVY', ow=0.02)
    poly([(h[0] + 0.36, h[1] + 0.07 * k), (h[0] + 0.52, h[1] + 0.01), (h[0] + 0.36, h[1] - 0.05 * k)], 'BLUE', w=0.022)
    poly([draw, (draw[0] + 0.12, draw[1] + 0.005), (draw[0] + 0.02, draw[1] + 0.10)], 'TERRA', w=0.02)


def _archer(k=1.0, tunic='OLIVE', legs=('TERRA', 'OCHRE')):
    # 화살통 (등 뒤 허리, 깃 셋)
    poly([(-0.30, 0.80), (-0.14, 0.84), (-0.20, 1.26), (-0.36, 1.22)], 'TEAL', w=0.03)
    for dx, col in ((-0.30, 'TERRA'), (-0.24, 'OCHRE'), (-0.18, 'SAGE')):
        stem([(dx, 1.22), (dx - 0.02, 1.40)], 'S_NAVY', w=0.022, n=1)
        poly([(dx - 0.05, 1.34), (dx + 0.03, 1.36), (dx - 0.02, 1.46)], col, w=0.02)
    hand = (0.66, 1.40)
    soldier([((0.34, 1.36), hand), ((-0.16, 1.28), (0.08, 1.44))], tunic=tunic, legs=legs, helm='NAVY', shield=None)
    _longbow(hand, k)


def arm_archer():
    reset()
    if BOARD:
        _archer(k=1.35)
        return
    # 뒤 궁수 (작게, 왼쪽 위)
    with xf(-0.95, 0.30, 0.78):
        _archer(tunic='SAGE', legs=('BLUE', 'TERRA'))
    _archer()
    # 날아가는 화살 둘
    for (x, z) in ((1.40, 1.70), (1.72, 1.36)):
        line([(x - 0.42, z - 0.04), (x, z)], 0.035, 'OCHRE', n=1, ol='S_NAVY', ow=0.018)
        poly([(x, z + 0.05), (x + 0.13, z + 0.01), (x + 0.01, z - 0.05)], 'BLUE', w=0.02)
        stem([(x - 0.70, z - 0.06), (x - 0.50, z - 0.05)], 'S_TEAL', w=0.022, n=1)
    text('HIC : SAGITTARII', 0.20, 2.35, 0.21)


# --------------------------------------------------------------------- 독침 비 (헤이스팅스 화살비: 위에서 비스듬히 쏟아지는 독 촉 화살)
def _parrow(tail, head, w=0.05, head_col='OLIVE', fl='TERRA', drop=True):
    dx, dz = head[0] - tail[0], head[1] - tail[1]
    d = math.hypot(dx, dz); ux, uz = dx / d, dz / d; nx, nz = -uz, ux
    line([tail, head], w, 'OCHRE', n=1, ol='S_NAVY', ow=0.022)
    hw = w * 2.0
    hx, hz = head
    poly([(hx + nx * hw, hz + nz * hw), (hx + ux * hw * 3.0, hz + uz * hw * 3.0), (hx - nx * hw, hz - nz * hw),
          (hx - ux * hw * 0.6, hz - uz * hw * 0.6)], head_col, ol='S_OLIVE', w=0.03)
    tx, tz = tail
    for s in (1, -1):
        poly([(tx + ux * 0.02, tz + uz * 0.02), (tx + ux * 0.22, tz + uz * 0.22),
              (tx - ux * 0.04 + nx * s * w * 2.4, tz - uz * 0.04 + nz * s * w * 2.4)], fl, w=0.022)
    if drop:   # 촉 끝 독 방울
        px, pz = hx + ux * hw * 3.4, hz + uz * hw * 3.4
        fill([(px, pz + 0.05), (px + 0.045, pz - 0.02), (px, pz - 0.07), (px - 0.045, pz - 0.02)], 'SAGE', n=3,
             ol='S_OLIVE', w=0.022)


def arm_m_frogs():
    reset()
    ang = math.radians(-62)
    ux, uz = math.cos(ang), math.sin(ang)
    if BOARD:
        for (x, z), L in (((-0.55, 0.95), 1.25), ((-0.05, 1.15), 1.40), ((0.45, 0.90), 1.20),
                          ((-0.30, 0.10), 1.00), ((0.20, 0.25), 1.05)):
            _parrow((x - ux * L / 2, z - uz * L / 2), (x + ux * L / 2, z + uz * L / 2), w=0.085)
        return
    # 땅 띠
    poly([(-1.60, -0.25), (1.60, -0.25), (1.60, 0.02), (-1.60, 0.02)], 'OCHRE', ol=None)
    stem([(-1.60, 0.02, 1), (1.60, 0.02, 1)], 'S_NAVY', w=0.04, n=1)
    # 방패를 머리 위로 든 색슨 병사 (방패에 화살이 꽂힘)
    with xf(-0.55, 0.02, 0.95):
        soldier([((0.30, 1.50), (0.40, 1.86)), ((0.24, 1.46), (0.30, 1.84))], tunic='SAGE', legs=('NAVY', 'TERRA'),
                helm='BLUE', shield=None)
        fill([(-0.20, 1.92), (0.30, 2.14), (0.78, 2.02), (0.74, 1.88), (0.20, 1.86), (-0.14, 1.80)], 'TERRA', n=4)
        stem([(-0.12, 1.86), (0.30, 2.04), (0.70, 1.96)], 'S_OCHRE', w=0.04, n=4)
    for (x, z) in ((-0.42, 2.06), (0.02, 2.20)):
        _parrow((x - ux * 0.55, z - uz * 0.55), (x, z), w=0.04, drop=False)
    # 땅에 꽂힌 화살
    for x in (0.70, 1.05, 1.32, -1.30):
        _parrow((x - ux * 0.50, 0.10 - uz * 0.50), (x, 0.10), w=0.04, drop=False)
    # 쏟아지는 화살 (위에서 비스듬히)
    for x, z in ((-1.20, 2.60), (-0.85, 2.85), (0.50, 2.70), (0.85, 2.30), (1.20, 2.75), (0.70, 1.40), (1.25, 1.55),
                 (-1.25, 1.30)):
        _parrow((x - ux * 0.55, z - uz * 0.55), (x, z), w=0.04)
    text('HIC : SAGITTAE : CADVNT', 0.0, 3.35, 0.20)


# --------------------------------------------------------------------- 혜성 (바이외 핼리 혜성: 별 머리 + 갈라진 실 꼬리)
def _comet(board=False):
    """머리 (0, 0), 꼬리는 왼쪽 위로 (떨어지는 쪽 = 오른쪽 아래)."""
    k = 1.3 if board else 1.0
    tails = (('BLUE', 0.0, 1.0), ('TEAL', 0.20, 0.86), ('OCHRE', -0.20, 0.86), ('SAGE', 0.38, 0.70),
             ('TERRA', -0.38, 0.70))
    if board:
        tails = tails[:3]
    ang = math.radians(152)
    ux, uz = math.cos(ang), math.sin(ang)
    nx, nz = -uz, ux
    for col, off, ln in reversed(tails):
        L = 2.0 * ln
        pts = []
        for i in range(6):
            t = i / 5
            wav = math.sin(t * math.pi * 1.6 + off * 4) * 0.10 * t
            o = off * (0.35 + 0.9 * t) + wav
            pts.append((ux * L * t + nx * o, uz * L * t + nz * o))
        W = [0.26 * k, 0.22 * k, 0.17 * k, 0.12 * k, 0.07 * k, 0.03]
        line(pts, W, col, n=6, ol='S_NAVY', ow=0.03)
        if not board:
            stem(pts[1:5], 'S_NAVY', w=0.018, n=4)
    # 머리: 빛살 (뾰족 혀 여덟) + 둥근 몸 + 가운데 십자 땀
    for i in range(8):
        a = math.radians(i * 45 - 20)
        L = (0.42 if i % 2 == 0 else 0.32) * k
        poly([(math.cos(a - 0.30) * 0.18 * k, math.sin(a - 0.30) * 0.18 * k), (math.cos(a) * L, math.sin(a) * L),
              (math.cos(a + 0.30) * 0.18 * k, math.sin(a + 0.30) * 0.18 * k)], 'TERRA' if i % 2 == 0 else 'OCHRE',
             w=0.03)
    disc((0, 0), 0.22 * k, 'OCHRE', n=18)
    disc((0, 0), 0.10 * k, 'TERRA', w=0.03, n=12)
    if not board:
        stem([(-0.16, 0.0, 1), (0.16, 0.0, 1)], 'S_NAVY', w=0.025, n=1)
        stem([(0.0, -0.16, 1), (0.0, 0.16, 1)], 'S_NAVY', w=0.025, n=1)


def arm_m_comet():
    reset()
    if BOARD:
        _comet(board=True)
        return
    with xf(0.95, 2.10, 0.95):
        _comet()
    # 혜성을 가리키며 올려다보는 사람들 (ISTI MIRANT STELLA)
    with xf(-1.10, 0.0, 0.90):
        soldier([((0.20, 1.40), (0.36, 1.62)), ((0.28, 1.44), (0.52, 1.82))], tunic='TERRA', legs=('BLUE', 'OCHRE'),
                helm='NAVY', shield=None)
    with xf(-0.55, 0.0, 0.90):
        soldier([((0.22, 1.10), (0.42, 1.20)), ((0.30, 1.46), (0.56, 1.86))], tunic='OLIVE', legs=('TERRA', 'SAGE'),
                helm='BLUE', shield=None)
    with xf(-1.62, 0.0, 0.86):
        soldier([((0.26, 1.10), (0.40, 1.24)), ((0.22, 1.16), (0.36, 1.34))], tunic='BLUE', legs=('OCHRE', 'TERRA'),
                helm='TEAL', shield=None)
    text('ISTI : MIRANT : STELLA', -0.20, 3.30, 0.20)


WEAPONS.update({
    'arm_flamer': (arm_flamer, (0, 0), NAVY),
    'arm_knight': (arm_knight, (0, 0), NAVY),
    'arm_archer': (arm_archer, (0, 0), NAVY),
    'arm_m_frogs': (arm_m_frogs, (0, 0), NAVY),
    'arm_m_comet': (arm_m_comet, (0, 0), NAVY),
})


# --------------------------------------------------------------------- 공격 그림 (12-07): 독침 비의 화살 한 대
def atk_frogs():
    """하늘에서 쏟아지는 헤이스팅스 화살 하나: 세로로 길고 촉이 정확히 아래, 깃이 위.
    황토 · 테라코타 두 색 대 (배 판자 식) · 테라코타 깃 둘 · 올리브 촉 + 촉 뒤 세이지 실 감기 (독)."""
    reset()
    top, bot = 1.40, -0.62          # 대 끝 (깃 위) · 촉 밑동
    W = 0.11
    stripes((0.0, top), (0.0, bot), W, ['OCHRE', 'TERRA'])
    # 깃: 대 양옆으로 비스듬히 뒤로 젖힌 두 장 (테라코타 · 회청), 깃 끝 홈 없이 덩어리로
    for s, col in ((1, 'TERRA'), (-1, 'BLUE')):
        poly([(s * 0.05, top - 0.04), (s * 0.23, top + 0.12), (s * 0.25, top - 0.24), (s * 0.05, top - 0.46)], col,
             w=0.035)
    stem([(0.0, top + 0.03), (0.0, top - 0.46)], 'S_NAVY', w=0.035, n=1)          # 깃 사이 대 (줄기 땀)
    # 독: 촉 뒤 세이지 실 감기 (비스듬한 땀 셋)
    for k in range(3):
        z = bot + 0.10 + k * 0.085
        line([(-0.085, z - 0.03), (0.085, z + 0.03)], 0.05, 'SAGE', n=1, ol='S_OLIVE', ow=0.018)
    # 촉: 아래를 향한 넓은 잎꼴 (올리브), 가운데 줄기 땀
    poly([(0.0, bot + 0.02), (0.20, bot - 0.10), (0.0, bot - 0.52), (-0.20, bot - 0.10)], 'OLIVE', ol='S_NAVY',
         w=0.04)
    stem([(0.0, bot - 0.02), (0.0, bot - 0.40)], 'S_OLIVE', w=0.03, n=1)


WEAPONS.update({
    'atk_frogs': (atk_frogs, (0, 0), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 둘레가 오린 천 조각 (style_tapestry_post) 이고 둘러싸인 틈은 메워지므로, 고리는 여섯 토막 (틈으로 가운데가 트임).
def fx_shot_tapestry():
    """탄: 황토 불덩이 (테라코타 속 · 남 줄기 땀 윤곽, 머리 오른쪽) + 뒤로 갈라진 바이외 불 혀 셋."""
    reset()
    _flame((0.45, 0.0), math.pi, 1.70, 0.44)
    disc((0.55, 0.0), 0.32, 'OCHRE', n=22)
    disc((0.60, 0.03), 0.14, 'TERRA', w=0.03, n=14)


def fx_beam_tapestry():
    """광선 한 토막: 회청 바깥 띠 (바이외 테두리 띠처럼 비스듬한 황토 막대) + 테라코타 띠 + 황토 심, 줄기 땀 가름 줄. 좌우 끝은 곧게."""
    reset()
    X = 2.0
    for h, col in ((0.46, 'BLUE'), (0.28, 'TERRA'), (0.13, 'OCHRE')):
        fill([(-X, -h, 1), (X, -h, 1), (X, h, 1), (-X, h, 1)], col, n=1, ol=None)
    for s in (1, -1):
        stem([(-X, s * 0.46), (X, s * 0.46)], 'S_NAVY', w=0.05, n=1)
        stem([(-X, s * 0.28), (X, s * 0.28)], 'S_NAVY', w=0.035, n=1)
        stem([(-X, s * 0.13), (X, s * 0.13)], 'S_TERRA', w=0.03, n=1)
        for i in range(8):
            x = -X + 0.25 + 0.5 * i
            stem([(x - 0.07, s * 0.31), (x + 0.07, s * 0.43)], 'S_OCHRE', w=0.05, n=1)


def fx_boom_tapestry():
    """폭발: 집 태우는 장면의 갈라진 불 혀 (테라코타 · 황토 속) 일곱 무리를 둘레로 + 황토 둥근 심 (테라코타 속 · 남 윤곽)."""
    reset()
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.2
        L = 0.82 if i % 2 == 0 else 0.66
        _flame((math.cos(a) * 0.32, math.sin(a) * 0.32), a, L, 0.36)
    disc((0, 0), 0.44, 'OCHRE', n=26)
    disc((0, 0), 0.22, 'TERRA', w=0.035, n=18)
    stem([(-0.10, 0.0, 1), (0.10, 0.0, 1)], 'S_OCHRE', w=0.04, n=1)


def fx_smoke_tapestry():
    """연기 덩이: 세이지 구름 뭉치 (부채꼴 혹 가장자리 · 짙은 청록 땀) + 뒤 회청 작은 뭉치, 안쪽 말린 줄기 땀."""
    reset()
    _puff((-0.40, -0.30), 0.32, col='BLUE', ol='S_NAVY')
    _puff((0.08, 0.10), 0.55)
    c, r = (0.08, 0.10), 0.55
    stem([(c[0] - r * 0.45, c[1] - r * 0.10), (c[0] - r * 0.10, c[1] + r * 0.30), (c[0] + r * 0.28, c[1] + r * 0.08),
          (c[0] + r * 0.05, c[1] - r * 0.18), (c[0] - r * 0.12, c[1] - r * 0.02)], 'S_TEAL', w=0.04, n=5)


def fx_ring_tapestry():
    """충격파 고리: 테라코타 띠 여섯 토막 (양옆 남 줄기 땀), 토막 사이 틈으로 가운데가 비어 있음 (홈질 땀 고리 결)."""
    reset()
    R = 0.935
    gap = 20.0
    for k in range(6):
        a0, a1 = k * 60 + gap / 2, (k + 1) * 60 - gap / 2
        pts = [(math.cos(math.radians(a0 + (a1 - a0) * i / 10)) * R, math.sin(math.radians(a0 + (a1 - a0) * i / 10)) * R)
               for i in range(11)]
        line(pts, 0.07, 'TERRA', n=2, ol='S_NAVY', ow=0.03)


WEAPONS.update({
    'fx_shot_tapestry': (fx_shot_tapestry, (0, 0), NAVY),
    'fx_beam_tapestry': (fx_beam_tapestry, (0, 0), NAVY),
    'fx_boom_tapestry': (fx_boom_tapestry, (0, 0), NAVY),
    'fx_smoke_tapestry': (fx_smoke_tapestry, (0, 0), NAVY),
    'fx_ring_tapestry': (fx_ring_tapestry, (0, 0), NAVY),
})
