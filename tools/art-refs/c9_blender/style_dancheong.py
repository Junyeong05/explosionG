"""c11 그림체 키트 dancheong — 단청 · 민화 (절 천장 그림, 민화 까치호랑이).

알아보는 점
- 오방색: 뇌록/양록 초록 · 주홍 · 군청/삼청 파랑 · 석황 노랑 · 흰색, 그늘 대신 '휘' (평행한 밝음->어둠 띠 단계)
- 모양마다 안쪽을 따라가는 가는 흰 선 (먹선 + 백선). 통째로 두른 스티커 테두리는 없음
- 무늬로 채움: 물고기 비늘 (흰 테) · 구름 문양 소용돌이 · 꼬인 줄 띠 · 머리초 띠
- 칠한 나무 결 · 칠 벗겨짐 (후처리 style_dancheong_post)

이 파일에는 두 가지가 있다
1) 평면 그림 붓 (Canvas): 거리장(SDF) 으로 모양을 칠하고 테두리 띠를 모양 따라 안쪽으로 겹겹이. numpy 만 씀
   (Blender 밖에서도 돌아 미리보기 가능). to_plane() 이 그림을 장면 속 판으로 올린다
2) 3D 재질: 휘 띠 (보는 방향 기준 계단 띠) · 무늬 그림 (UV) · 기본 무기용 toon()
"""
import math
import numpy as np

try:
    import bpy
    import rig
    from rig import _nodes, _m, _mix, lin4, hex3, _MATS
except ImportError:          # Blender 밖 (미리보기)
    bpy = None

# ------------------------------------------------------------------ 오방색 (단청 안료)
PAL = dict(
    ink='#1d1714', white='#f4f0e2', cream='#eadcb6',
    red='#d9442b', red_d='#8c2a1e', red_l='#f08a5e', pink='#f0aaa0', orange='#ea7a2e',
    green='#3f9e5e', green_d='#1d5a3a', green_l='#8fd08c', green_p='#cfeec4',
    blue='#3a5cae', blue_d='#1e2f6c', blue_l='#87a7de', blue_p='#c9d7f2',
    sky='#7f93c8', sky_d='#4d5f98', sky_l='#b4c2e6',
    ochre='#e3a93e', ochre_d='#94601e', ochre_l='#f4d27c',
    bronze='#a8763a', bronze_d='#5a3a1c', bronze_l='#e0b064',
    wood='#5a3524',
)


def C(h):
    """hex -> float32 rgb (sRGB)."""
    if not isinstance(h, str):
        return np.asarray(h, np.float32)
    h = PAL.get(h, h).lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


# ------------------------------------------------------------------ 곡선 도구
def spline(pts, n=10, closed=False):
    """Catmull-Rom: 조절점 -> 고운 점들."""
    P = [np.array(p, float) for p in pts]
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-2])
    return [tuple(p) for p in out]


def spiral(c, r0, r1, a0, turns, n=60, sx=1.0):
    """소용돌이 (구름 · 털 말림): r0 -> r1 로 줄며 a0(도) 에서 turns 바퀴 (음수면 시계 방향)."""
    out = []
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0) + 2 * math.pi * turns * t
        r = r0 + (r1 - r0) * t
        out.append((c[0] + math.cos(a) * r * sx, c[1] + math.sin(a) * r))
    return out


# ------------------------------------------------------------------ 거리장 모양
class Shape:
    """f(X, Z) -> 부호 거리 (안쪽 음수). bb = (x0, z0, x1, z1)."""

    def __init__(self, f, bb):
        self.f, self.bb = f, bb

    def __or__(self, o):
        return Shape(lambda X, Z: np.minimum(self.f(X, Z), o.f(X, Z)), _bbu(self.bb, o.bb))

    def __sub__(self, o):
        return Shape(lambda X, Z: np.maximum(self.f(X, Z), -o.f(X, Z)), self.bb)

    def __and__(self, o):
        return Shape(lambda X, Z: np.maximum(self.f(X, Z), o.f(X, Z)), self.bb)

    def grow(self, d):
        x0, z0, x1, z1 = self.bb
        g = max(d, 0)
        return Shape(lambda X, Z: self.f(X, Z) - d, (x0 - g, z0 - g, x1 + g, z1 + g))


def _bbu(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def smooth(a, b, k=0.06):
    """부드러운 합집합 (몸통 + 다리 이음)."""
    def f(X, Z):
        da, db = a.f(X, Z), b.f(X, Z)
        h = np.clip(0.5 + 0.5 * (db - da) / k, 0, 1)
        return db * (1 - h) + da * h - k * h * (1 - h)
    return Shape(f, _bbu(a.bb, b.bb))


def union(*ss, k=0.0):
    s = ss[0]
    for o in ss[1:]:
        s = smooth(s, o, k) if k else (s | o)
    return s


def circle(c, r):
    cx, cz = c
    return Shape(lambda X, Z: np.hypot(X - cx, Z - cz) - r, (cx - r, cz - r, cx + r, cz + r))


def ellipse(c, rx, rz, rot=0.0):
    cx, cz = c
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m = max(rx, rz)

    def f(X, Z):
        x, z = X - cx, Z - cz
        u, v = x * ca + z * sa, -x * sa + z * ca
        k = np.hypot(u / rx, v / rz)
        return (k - 1) * min(rx, rz)          # 근사 거리 (띠 굵기는 가로 · 세로가 조금 다름)
    return Shape(f, (cx - m, cz - m, cx + m, cz + m))


def poly(pts):
    P = np.array(pts, float)

    def f(X, Z):
        d = np.full(X.shape, 1e9)
        s = np.ones(X.shape)
        n = len(P)
        for i in range(n):
            ax, az = P[i]
            bx, bz = P[i - 1]
            ex, ez = bx - ax, bz - az
            wx, wz = X - ax, Z - az
            ee = ex * ex + ez * ez
            t = np.clip((wx * ex + wz * ez) / ee, 0, 1) if ee > 0 else 0
            dx, dz = wx - ex * t, wz - ez * t
            d = np.minimum(d, dx * dx + dz * dz)
            c1 = Z >= az
            c2 = Z < bz
            c3 = ex * wz > ez * wx
            flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
            s = np.where(flip, -s, s)
        return s * np.sqrt(d)
    return Shape(f, (P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max()))


def stroke(pts, w0, w1=None, wmid=None):
    """굵기 바뀌는 붓 획 (반지름 w0 -> w1, wmid 가 있으면 가운데가 그 굵기)."""
    P = np.array(pts, float)
    w1 = w0 if w1 is None else w1
    seg = np.hypot(*(P[1:] - P[:-1]).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = max(cum[-1], 1e-9)

    def wf(t):
        if wmid is None:
            return w0 + (w1 - w0) * t
        return np.where(t < 0.5, w0 + (wmid - w0) * t * 2, wmid + (w1 - wmid) * (t - 0.5) * 2)

    def f(X, Z):
        d = np.full(X.shape, 1e9)
        for i in range(len(P) - 1):
            ax, az = P[i]
            ex, ez = P[i + 1] - P[i]
            ee = ex * ex + ez * ez
            wx, wz = X - ax, Z - az
            t = np.clip((wx * ex + wz * ez) / ee, 0, 1) if ee > 0 else np.zeros(X.shape)
            dist = np.hypot(wx - ex * t, wz - ez * t)
            tt = (cum[i] + t * seg[i]) / L
            d = np.minimum(d, dist - wf(tt))
        return d
    m = max(w0, w1, wmid or 0)
    return Shape(f, (P[:, 0].min() - m, P[:, 1].min() - m, P[:, 0].max() + m, P[:, 1].max() + m))


# ------------------------------------------------------------------ 평면 그림판
class Canvas:
    """세상 좌표 (x 오른쪽, z 위) 의 그림판. paint() 는 덧칠 (나중 것이 위)."""

    def __init__(self, x0, z0, x1, z1, ppu=440):
        self.x0, self.z0, self.x1, self.z1 = x0, z0, x1, z1
        self.ppu = ppu
        self.px = 1.0 / ppu
        self.W = int(math.ceil((x1 - x0) * ppu))
        self.H = int(math.ceil((z1 - z0) * ppu))
        self.xs = x0 + (np.arange(self.W) + 0.5) / ppu
        self.zs = z1 - (np.arange(self.H) + 0.5) / ppu
        self.P = np.zeros((self.H, self.W, 3), np.float32)    # 미리 곱한 색
        self.A = np.zeros((self.H, self.W), np.float32)
        self.wobble = 0.0035
        rng = np.random.default_rng(7)
        self._wp = [[(rng.uniform(5, 14), rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi),
                      rng.uniform(-1, 1)) for _ in range(4)] for _ in range(2)]

    def _wob(self, X, Z, k):
        out = np.zeros(X.shape)
        for f, p1, p2, mix in self._wp[k]:
            out += np.sin(X * f + p1 + Z * f * mix) * np.cos(Z * f * 0.8 + p2)
        return out * (self.wobble / 2.0)

    def _win(self, bb, m=0.0):
        x0, z0, x1, z1 = bb
        m += 3 * self.px
        i0 = max(0, int((x0 - m - self.x0) * self.ppu))
        i1 = min(self.W, int(math.ceil((x1 + m - self.x0) * self.ppu)))
        j0 = max(0, int((self.z1 - z1 - m) * self.ppu))
        j1 = min(self.H, int(math.ceil((self.z1 - z0 + m) * self.ppu)))
        if i1 <= i0 or j1 <= j0:
            return None
        X, Z = np.meshgrid(self.xs[i0:i1], self.zs[j0:j1])
        return (slice(j0, j1), slice(i0, i1)), X, Z

    def paint(self, sh, fill, bands=(), clip=None, alpha=1.0, under=False):
        """sh 모양을 fill 로 칠함. bands = [(굵기, 색), ...] 바깥 -> 안쪽 (모양 따라 겹 띠 = 휘).
        fill: 색 또는 함수 (X, Z, d) -> (h, w, 3). clip: 이 모양 안만. under: 이미 칠한 곳 아래로."""
        w = self._win(sh.bb)
        if w is None:
            return
        sl, X, Z = w
        if self.wobble:
            # 붓 떨림: 좌표를 낮은 주파수 사인 합으로 살짝 비틀어 선이 손으로 그은 듯
            X, Z = X + self._wob(X, Z, 0), Z + self._wob(X, Z, 1)
        d = sh.f(X, Z)
        if clip is not None:
            d = np.maximum(d, clip.f(X, Z))
        px = self.px
        cov = np.clip(0.5 - d / px, 0, 1) * alpha
        if callable(fill):
            col = fill(X, Z, d).astype(np.float32)
        else:
            col = np.broadcast_to(C(fill), X.shape + (3,)).astype(np.float32).copy()
        cum = 0.0
        lay = []
        for bw, bc in bands:
            cum += bw
            lay.append((cum, bc))
        for W, bc in reversed(lay):
            t = np.clip(0.5 + (d + W) / px, 0, 1)[..., None]
            bcol = bc(X, Z, d) if callable(bc) else C(bc)
            col = col * (1 - t) + bcol * t
        c = cov[..., None]
        if under:
            a0 = self.A[sl][..., None]
            self.P[sl] = self.P[sl] + col * c * (1 - a0)
            self.A[sl] = self.A[sl] + cov * (1 - self.A[sl])
        else:
            self.P[sl] = col * c + self.P[sl] * (1 - c)
            self.A[sl] = cov + self.A[sl] * (1 - cov)

    def line(self, pts, w0, col, w1=None, wmid=None, clip=None, alpha=1.0):
        self.paint(stroke(pts, w0, w1, wmid), col, clip=clip, alpha=alpha)

    def rgba(self):
        a = self.A[..., None]
        rgb = np.where(a > 1e-4, self.P / np.maximum(a, 1e-4), 0)
        return np.concatenate([np.clip(rgb, 0, 1), self.A[..., None]], -1)

    def crop(self):
        """칠한 곳만 남긴 (rgba, x0, z0, x1, z1)."""
        im = self.rgba()
        ys, xs = np.nonzero(im[..., 3] > 0.003)
        if len(xs) == 0:
            return None
        j0, j1 = max(0, ys.min() - 2), min(self.H, ys.max() + 3)
        i0, i1 = max(0, xs.min() - 2), min(self.W, xs.max() + 3)
        x0 = self.x0 + i0 / self.ppu
        x1 = self.x0 + i1 / self.ppu
        z1 = self.z1 - j0 / self.ppu
        z0 = self.z1 - j1 / self.ppu
        return im[j0:j1, i0:i1], x0, z0, x1, z1

    def save(self, path, bg='#1a1d25'):
        from PIL import Image
        im = self.rgba()
        b = C(bg)
        rgb = im[..., :3] * im[..., 3:] + b * (1 - im[..., 3:])
        Image.fromarray((rgb * 255 + 0.5).astype(np.uint8)).save(path)


# ------------------------------------------------------------------ 무늬 채우기 (fill 함수)
def fill_vgrad(cols, z0, z1):
    """위 -> 아래 계단 띠 (휘): cols 를 z1 (위) 에서 z0 (아래) 로 끊어서."""
    cs = [C(c) for c in cols]

    def f(X, Z, d):
        t = np.clip((z1 - Z) / (z1 - z0), 0, 0.9999)
        k = (t * len(cs)).astype(int)
        return np.stack(cs)[k]
    return f


# ------------------------------------------------------------------ Blender 로 올리기
def to_plane(cv, y=0.0, name='paint'):
    """그림판을 장면 속 판 (XZ 평면, 깊이 y; 작을수록 앞) 으로. 외곽선 없음."""
    import bmesh
    cr = cv.crop()
    if cr is None:
        return None
    im, x0, z0, x1, z1 = cr
    H, W = im.shape[:2]
    img = bpy.data.images.new(name, W, H, alpha=True)
    img.colorspace_settings.name = 'sRGB'
    img.alpha_mode = 'STRAIGHT'
    img.pixels.foreach_set(np.ascontiguousarray(im[::-1]).astype(np.float32).ravel())
    img.pack()
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    tx = N.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Linear'; tx.extension = 'CLIP'
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(tx.outputs['Color'], em.inputs[0])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    L.new(tx.outputs['Alpha'], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    try:
        m.surface_render_method = 'DITHERED'
    except Exception:
        pass
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new('UVMap')
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = c
    return rig._link(bm, name, m, outline=False)


# ------------------------------------------------------------------ 3D 재질
def _shade_mul(N, L, col, k=0.80, step=0.32):
    """빛 반대쪽만 한 단 어둡게 (그림자 없는 평면 칠에 아주 조금의 덩어리감)."""
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lit = _m(N, L, 'GREATER_THAN', bw.outputs[0], step)
    mul = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', lit, 1 - k), k)
    vm = N.new('ShaderNodeMix'); vm.data_type = 'RGBA'; vm.blend_type = 'MULTIPLY'
    vm.inputs['Factor'].default_value = 1.0
    L.new(col, vm.inputs[6])
    cc = N.new('ShaderNodeCombineColor')
    for i in range(3):
        L.new(mul, cc.inputs[i])
    L.new(cc.outputs[0], vm.inputs[7])
    return vm.outputs[2]


def hwi(name, cols, edges=None, shade=0.86):
    """휘 띠 재질: 보는 쪽 정면(0) -> 실루엣(1) 로 cols 를 계단으로. edges = 문턱들 (len(cols)-1).
    둥근 것 (총열 · 다리) 이 칠한 띠처럼 보이게. 마지막 색을 흰색으로 두면 실루엣 안쪽 흰 선."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    n = len(cols)
    edges = edges or [(i + 1) / n for i in range(n - 1)]
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(PAL.get(cols[0], cols[0]))
    els[1].position = edges[0]; els[1].color = lin4(PAL.get(cols[1], cols[1]))
    for e, c in zip(edges[1:], cols[2:]):
        el = els.new(e); el.color = lin4(PAL.get(c, c))
    L.new(lw.outputs['Facing'], ramp.inputs[0])
    col = ramp.outputs[0]
    if shade < 1:
        col = _shade_mul(N, L, col, shade)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def flat(name, c, shade=0.82):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = lin4(PAL.get(c, c))
    col = rgb.outputs[0]
    if shade < 1:
        col = _shade_mul(N, L, col, shade)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def texmat(name, rgba, shade=0.86, rim=None, rim_at=0.80, repeat=True):
    """무늬 그림 (numpy rgba, 행 0 = v 큰 쪽) 을 UV 로 붙인 재질. rim: 실루엣 안쪽 띠 색 (휘 끝)."""
    if name in _MATS:
        return _MATS[name]
    H, W = rgba.shape[:2]
    img = bpy.data.images.new(name, W, H, alpha=True)
    img.colorspace_settings.name = 'sRGB'
    img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1]).astype(np.float32).ravel())
    img.pack()
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    tx = N.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Linear'
    tx.extension = 'REPEAT' if repeat else 'EXTEND'
    L.new(uvn.outputs[0], tx.inputs[0])
    col = tx.outputs['Color']
    if rim:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
        k = _m(N, L, 'GREATER_THAN', lw.outputs['Facing'], rim_at)
        col = _mix(N, L, k, col, PAL.get(rim, rim))
    if shade < 1:
        col = _shade_mul(N, L, col, shade)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


# ------------------------------------------------------------------ 기본 무기 (rig.toon 대체)
def _family(base):
    """아무 색 -> 가장 가까운 단청 색 가족 (밝음, 바탕, 어둠)."""
    import colorsys
    r, g, b = hex3(base)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.18:
        if v > 0.75:
            return ('white', 'cream', 'ochre_d')
        if v > 0.4:
            return ('sky_l', 'sky', 'sky_d')
        return ('blue_l', 'blue_d', 'ink')
    hd = h * 360
    if hd < 20 or hd >= 330:
        return ('red_l', 'red', 'red_d')
    if hd < 70:
        return ('ochre_l', 'ochre', 'ochre_d')
    if hd < 170:
        return ('green_l', 'green', 'green_d')
    return ('blue_l', 'blue', 'blue_d')


def toon(name, base, *a, **kw):
    if name in _MATS:
        return _MATS[name]
    li, b, dk = _family(base)
    return hwi(name, [li, b, dk, 'white'], edges=[0.35, 0.62, 0.86])


def glow(name, color, core=None):
    # 빛나는 것도 칠한 색: 주홍 · 석황 계단
    return hwi(name, ['ochre_l', 'orange', 'red'], edges=[0.4, 0.7], shade=1.0)


finish_kw = {'no_outline': True}
