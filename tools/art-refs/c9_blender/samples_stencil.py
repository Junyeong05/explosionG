"""c12 stencil 샘플 모델: 기관단총 · 서브우퍼 · 화염병 · 고속 바이크.

형태 규칙 (거리 스텐실): 사진을 딴 듯 정옆에 가까운 시점, 덩어리가 큰 실루엣.
면은 세 판 (검정 · 회색 · 흰색) 으로 끊기고 형광 하나는 '눈길 가는 한 곳' 에만 (총구 불 · 테이프 · 불 · 속도 줄).
좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
판 컷 (C11_CUT=board) 은 잔 것 (탄피 · 가는 개머리 줄 · 바깥 음파 줄 하나 · 속도 줄 일부) 을 덜어 낸다.
"""
import math, os
import bpy, bmesh
from mathutils import Vector, Matrix
import rig
from rig import toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, _link, NAVY
from weapons_a import ball

BOARD = os.environ.get('C11_CUT') == 'board'


def _sty():
    return rig.STYLE


def _st():
    s = _sty()
    return s is not None and getattr(s, '__name__', '') == 'style_stencil'


def spot(key):
    if _st():
        _sty().set_spot(key)


def light(v):
    if _st():
        _sty().set_light(v)


def sp(name, base='#14d4ff', **kw):
    """형광 판 재질 (키트가 없으면 그냥 툰)."""
    if _st():
        return toon(name, base, spot=True, **kw)
    return toon(name, base)


def mt(name, base, **kw):
    if _st():
        return toon(name, base, **kw)
    return toon(name, base)


def paint(which, fallback='#202020'):
    if _st():
        return _sty().paint(which)
    return toon('p_' + which, fallback)


# ------------------------------------------------------------------ 도구
def tube3(pts, r, mat, n=8, name='tube3', side=(0, 1, 0), **kw):
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = Vector(side).normalized()
        if abs(u.dot(t)) > 0.95:
            u = Vector((0, 0, 1))
        w = t.cross(u).normalized(); u = w.cross(t).normalized()
        rr = max(r[i] if isinstance(r, (list, tuple)) else r, 0.003)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * (k + 0.5) / n)
                                        + w * math.sin(2 * math.pi * (k + 0.5) / n)) * rr) for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    return _link(bm, name, mat, **kw)


def spline(ctrl, k=5):
    P = [Vector(p) for p in ctrl]
    out = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for s in range(k):
            t = s / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return out


def _snap():
    return {o.name for o in bpy.context.scene.objects}


def _xf_new(before, loc=(0, 0, 0), ry=0.0, rz=0.0, rx=0.0, s=1.0, pivot=(0, 0, 0)):
    pv = Vector(pivot)
    M = (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
         @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rx), 4, 'X')
         @ Matrix.Diagonal(Vector((s, s, s, 1))) @ Matrix.Translation(-pv))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def tongue(base, ang, L, w, mat, y=0.0, depth=0.04, curl=0.25):
    """뾰족하게 휜 불꽃 혀 (XZ, ang 도)."""
    a = math.radians(ang)
    bx, bz = base
    dx, dz = math.cos(a), math.sin(a)
    nx, nz = -dz, dx
    c = curl * L
    pts = [(bx - nx * w / 2, bz - nz * w / 2),
           (bx + dx * L * 0.45 - nx * w * 0.25 + nx * c * 0.4, bz + dz * L * 0.45 - nz * w * 0.25 + nz * c * 0.4),
           (bx + dx * L + nx * c, bz + dz * L + nz * c),
           (bx + dx * L * 0.5 + nx * (w * 0.4 + c * 0.5), bz + dz * L * 0.5 + nz * (w * 0.4 + c * 0.5)),
           (bx + nx * w / 2, bz + nz * w / 2)]
    return slab(pts, depth, mat, y=y, inset=0.2)


def star(c, r_out, r_in, n, mat, y=-0.05, depth=0.03, rot=0.0, stretch=(1.0, 1.0), jit=None):
    """뾰족 별 (총구 불): stretch=(앞, 옆)."""
    pts = []
    for i in range(2 * n):
        a = math.radians(rot) + math.pi * i / n
        r = r_out if i % 2 == 0 else r_in
        if jit and i % 2 == 0:
            r *= jit[(i // 2) % len(jit)]
        x = math.cos(a) * r
        pts.append((c[0] + x * (stretch[0] if x > 0 else stretch[1]), c[1] + math.sin(a) * r))
    return prism(pts, depth, mat, y=y, bevel=0)


# ===================================================================== 총: 기관단총 (MP5 결, 테이프 감은 탄창)
def arm_smg():
    spot('lime')
    light((-0.6, 0.75, 0.3))
    steel = mt('gsteel', '#707070')
    steel2 = mt('gsteel2', '#4a4a4a')
    poly = mt('gpoly', '#262626')
    tape = sp('gtape')
    hole = paint('black')
    flash = glow('gflash', None)
    core = glow('gcore', None, core=True)
    zc = 0.12
    # 몸통 관 (둥근 리시버) + 아래 방아쇠 뭉치
    cyl(0.105, 0.92, (0.0, 0, zc), axis='X', mat=steel, n=16)
    prism([(-0.36, zc - 0.02), (0.2, zc - 0.02), (0.22, zc - 0.13), (-0.3, zc - 0.15)], 0.19, poly, bevel=0.02)
    # 뒤 가늠자 드럼 · 앞 가늠쇠 고리
    cyl(0.055, 0.12, (-0.36, 0, zc + 0.15), axis='Y', mat=steel2, n=12)
    box((0.08, 0.06, 0.08), (-0.36, 0, zc + 0.1), mat=steel2, bevel=0.01)
    box((0.06, 0.05, 0.16), (0.98, 0, zc + 0.1), mat=steel2, bevel=0.01)
    torus(0.06, 0.016, (0.98, 0, zc + 0.2), rot=(90, 0, 0), mat=steel2, n=12, m=5)
    # 장전 손잡이 관 + 손잡이
    cyl(0.034, 0.56, (0.72, 0, zc + 0.07), axis='X', mat=steel2, n=10)
    limb((0.58, -0.02, zc + 0.08), (0.62, -0.12, zc + 0.16), 0.02, 0.018, steel2, n=6)
    # 총열 덮개 (굵고 앞이 좁음) + 홈 셋
    prism([(0.44, zc + 0.04), (0.98, zc + 0.02), (0.98, zc - 0.13), (0.92, zc - 0.17), (0.44, zc - 0.15)],
          0.22, poly, bevel=0.04)
    for k in range(3):
        box((0.36, 0.01, 0.018), (0.7, -0.112, zc - 0.03 - 0.04 * k), mat=hole, bevel=0, outline=False)
    # 총열 · 소염기
    cyl(0.032, 0.22, (1.08, 0, zc - 0.01), axis='X', mat=steel, n=10)
    cyl(0.048, 0.06, (1.17, 0, zc - 0.01), axis='X', mat=steel2, n=8, smooth=False)
    # 탄창 받이 + 바나나 탄창 (아래로 휘며 앞으로)
    box((0.22, 0.17, 0.08), (0.28, 0, zc - 0.15), mat=steel2, bevel=0.01)
    # 탄창: 위는 받이 속, 아래 끝은 앞으로 (점은 활 바깥 → 안 순서가 시계 반대가 되도록)
    def mag_pts(t0, t1, grow=0.0):
        pts = []
        n = 10
        for i in range(n + 1):
            pts.append(_magp(t0 + (t1 - t0) * i / n, 0.08 + grow))
        for i in range(n, -1, -1):
            pts.append(_magp(t0 + (t1 - t0) * i / n, -0.08 - grow))
        return pts
    prism(mag_pts(0.0, 1.0), 0.15, steel2, bevel=0.015)
    # 테이프 (탄창 둘을 묶은 형광 테이프 두 줄)
    prism(mag_pts(0.42, 0.52, 0.012), 0.17, tape, bevel=0.0)
    if not BOARD:
        prism(mag_pts(0.62, 0.68, 0.012), 0.17, tape, bevel=0.0)
    # 권총 손잡이 (뒤로 기욺) + 방아쇠울
    prism([(-0.2, zc - 0.12), (0.0, zc - 0.12), (-0.06, zc - 0.58), (-0.28, zc - 0.6), (-0.3, zc - 0.5)],
          0.2, poly, bevel=0.03)
    torus(0.075, 0.018, (0.08, 0, zc - 0.21), rot=(90, 0, 0), mat=poly, n=12, m=5, sq=1.35)
    prism([(0.05, zc - 0.14), (0.09, zc - 0.14), (0.06, zc - 0.25), (0.03, zc - 0.26)], 0.04, steel, bevel=0)
    # 접이 개머리: 쇠 줄 둘 + 개머리판
    for dz, w in ((0.08, 0.026), (-0.06, 0.022)):
        if BOARD and dz < 0:
            continue
        cyl(w, 0.56, (-0.72, 0, zc + dz), axis='X', mat=steel, n=8)
    prism([(-1.0, zc + 0.16), (-0.94, zc + 0.16), (-0.94, zc - 0.13), (-0.98, zc - 0.22), (-1.06, zc - 0.22),
           (-1.06, zc + 0.1)], 0.2, steel2, bevel=0.015)
    # 총구 불 (형광 별 + 흰 속)
    star((1.42, zc - 0.01), 0.3, 0.07, 8, flash, rot=0, stretch=(1.3, 0.6), jit=(1.0, 0.6, 0.8, 0.55, 0.9, 0.6, 0.8, 0.55))
    star((1.33, zc - 0.01), 0.12, 0.05, 6, core, y=-0.08, rot=10, stretch=(1.2, 0.7))
    if not BOARD:
        # 튀는 탄피 둘 (위 뒤로)
        for (x, z, r) in ((0.05, zc + 0.42, 35), (-0.2, zc + 0.6, -20)):
            cyl(0.028, 0.1, (x, -0.1, z), rot=(0, r, 0), axis='X', mat=mt('gbrass', '#d8d0b0'), n=8)


def _magp(t, off):
    """탄창 활: t=0 위 (받이 속) → 1 아래 끝, off = 활에서 옆으로 (앞 +)."""
    R = 1.4
    zc = 0.12
    # 활 중심은 탄창 뒤 아래쪽: 위에서 아래로 갈수록 앞으로 휨
    th0 = math.radians(170)
    th = th0 + math.radians(26) * t
    cx = 0.28 - R * math.cos(th0)
    cz = zc - 0.12 - R * math.sin(th0)
    return (cx + (R - off) * math.cos(th), cz + (R - off) * math.sin(th))


# ===================================================================== 음파: 서브우퍼 (차 트렁크 우퍼 통)
def arm_s_woofer():
    spot('cyan')
    light((-0.75, 0.55, 0.38))
    cab = mt('wcab', '#3c3c3c')
    cab2 = mt('wcab2', '#5a5a5a')
    frame = mt('wframe', '#8a8a8a')
    surr = mt('wsurr', '#2a2a2a', wobble=0.05)
    cone = mt('wcone', '#4a4a4a', wobble=0.05)
    cap = mt('wcap', '#cfcfcf', wobble=0.04)
    hole = paint('black')
    wave = glow('wwave', None)
    W, D, Hh = 1.0, 0.8, 1.0
    # 통 (모서리 쇠 덧댐)
    box((W, D, Hh), (0, 0, Hh / 2), mat=cab, bevel=0.05)
    for sx in (-1, 1):
        for sz in (0, 1):
            box((0.12, D + 0.02, 0.12), (sx * (W / 2 - 0.04), 0, sz * Hh + (0.04 if sz == 0 else -0.04)),
                mat=cab2, bevel=0.015)
    # 앞판: 테두리 고리 + 볼트 + 서라운드 + 콘 + 더스트 캡
    cz = Hh * 0.56
    fy = -D / 2
    cyl(0.42, 0.04, (0, fy - 0.02, cz), axis='Y', mat=frame, n=28)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        cyl(0.022, 0.03, (0.385 * math.cos(a), fy - 0.05, cz + 0.385 * math.sin(a)), axis='Y', mat=hole, n=6,
            smooth=False)
    torus(0.31, 0.055, (0, fy - 0.05, cz), rot=(90, 0, 0), mat=surr, n=28, m=8)
    cyl(0.29, 0.14, (0, fy + 0.04, cz), axis='Y', mat=cone, n=28, r2=0.1)
    ball((0, fy - 0.02, cz), 0.115, cap, n=16, rings=8)
    # 포트 (아래 긴 구멍)
    box((0.62, 0.04, 0.09), (0, fy - 0.005, 0.13), mat=hole, bevel=0.0)
    # 위 손잡이 홈
    box((0.34, 0.2, 0.03), (0, -0.05, Hh + 0.005), mat=hole, bevel=0.0)
    # 음파 (형광 활 셋, 콘에서 오른쪽으로 퍼짐): 카메라 쪽을 보게 Z 로 돌림
    b0 = _snap()
    arcs = ((0.66, 0.08), (0.9, 0.075), (1.14, 0.07)) if not BOARD else ((0.7, 0.1), (0.98, 0.1))
    for r, w in arcs:
        n = 14
        a0, a1 = -48, 48
        outer = [((r + w / 2) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                  (r + w / 2) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        inner = [((r - w / 2) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                  (r - w / 2) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        # 끝은 뾰족하게
        pts = outer + inner[::-1]
        pts[0] = ((r) * math.cos(math.radians(a0 - 3)), r * math.sin(math.radians(a0 - 3)))
        pts[n] = ((r) * math.cos(math.radians(a1 + 3)), r * math.sin(math.radians(a1 + 3)))
        prism(pts, 0.03, wave, bevel=0)
    _xf_new(b0, loc=(0.36, -0.55, cz))
    # 통째로 돌려 앞판이 카메라 쪽 왼편을 보게
    _xf_new(set(), rz=-24)


# ===================================================================== 투척: 화염병 (던져 도는 병)
def arm_th_molotov():
    spot('cyan')
    light((-0.7, 0.6, 0.4))
    glass = mt('mglass', '#2a2a2a', wobble=0.06)
    label = mt('mlabel', '#d8d8d8', wobble=0.05)
    rag = mt('mrag', '#b0b0b0', wobble=0.12, wscale=6.0)
    fire = glow('mfire', None)
    hl = paint('white')
    b0 = _snap()
    # 병: 몸 · 어깨 · 긴 목 · 입술
    secs = [((0, 0, 0.0), 0.2, 0.2), ((0, 0, 0.02), 0.215, 0.215), ((0, 0, 0.62), 0.215, 0.215),
            ((0, 0, 0.74), 0.19, 0.19), ((0, 0, 0.84), 0.12, 0.12), ((0, 0, 0.92), 0.075, 0.075),
            ((0, 0, 1.2), 0.07, 0.07), ((0, 0, 1.22), 0.085, 0.085), ((0, 0, 1.27), 0.085, 0.085),
            ((0, 0, 1.28), 0.07, 0.07)]
    loft(secs, glass, n=20, axis='Z', smooth=True)
    # 찢긴 상표 (아래 가장자리 들쭉날쭉)
    bm_secs = [((0, 0, 0.2), 0.222, 0.222), ((0, 0, 0.5), 0.222, 0.222)]
    loft(bm_secs, label, n=20, axis='Z', smooth=True, cap=False)
    # 유리 반사 (흰 세로 줄 하나, 왼쪽)
    box((0.03, 0.01, 0.44), (-0.1, -0.2, 0.36), mat=hl, bevel=0, outline=False)
    box((0.02, 0.01, 0.2), (-0.045, -0.06, 1.06), mat=hl, bevel=0, outline=False, rot=(0, 0, 0))
    # 넝마: 목에 쑤셔 넣고 위로 나와 뒤로 휘날림
    rp = spline([(0, 0, 1.12), (0, 0, 1.32), (-0.04, 0, 1.45), (-0.14, 0.0, 1.53), (-0.26, 0, 1.55)], 4)
    tube3(rp, [0.065 - 0.035 * i / (len(rp) - 1) for i in range(len(rp))], rag, n=8)
    slab([(-0.02, 1.36), (0.08, 1.4), (0.1, 1.3), (0.05, 1.2)], 0.03, rag, y=-0.06, inset=0.2)
    # 불: 넝마 끝에서 뒤(왼쪽)로 길게 휘날림 (던져 나가는 반대쪽), 끝은 위로 말림
    fx, fz = -0.24, 1.55
    for ang, L, w, c in ((200, 1.05, 0.34, -0.3), (182, 0.8, 0.28, -0.25), (222, 0.7, 0.24, -0.2),
                         (160, 0.5, 0.2, -0.3), (240, 0.42, 0.16, 0.2)):
        if BOARD and L < 0.45:
            continue
        tongue((fx, fz), ang, L, w, fire, y=-0.02, curl=c)
    # 통째로 기울임 (병 목이 앞 위로: 던져 나가는 중)
    _xf_new(b0, ry=34)


# ===================================================================== 돌격: 고속 바이크 (몸을 숙인 라이더)
def arm_c_skate():
    spot('magenta')
    light((-0.65, 0.7, 0.3))
    tire = mt('btire', '#222222', wobble=0.04)
    rim = mt('brim', '#9a9a9a')
    body = mt('bbody', '#d4d4d4')
    body2 = mt('bbody2', '#3a3a3a')
    eng = mt('beng', '#555555')
    chrome = mt('bchrome', '#b8b8b8')
    jacket = mt('bjacket', '#3c3c3c', wobble=0.1)
    pants = mt('bpants', '#2e2e2e', wobble=0.1)
    helm = mt('bhelm', '#e2e2e2')
    hole = paint('black')
    orng = sp('bspot')
    streak = glow('bstreak', None)
    zc = 0.3
    # 바퀴 둘 (타이어 고리 + 휠 + 허브 + 앞 디스크)
    for x in (-0.66, 0.7):
        torus(0.255, 0.07, (x, 0, zc), rot=(90, 0, 0), mat=tire, n=28, m=8)
        cyl(0.2, 0.05, (x, 0, zc), axis='Y', mat=rim, n=24)
        for i in range(3):
            a = math.radians(90 + 120 * i)
            box((0.17, 0.06, 0.04), (x + 0.085 * math.cos(a), -0.01, zc + 0.085 * math.sin(a)),
                rot=(0, -math.degrees(a), 0), mat=hole, bevel=0, outline=False)
        cyl(0.05, 0.12, (x, 0, zc), axis='Y', mat=chrome, n=10)
    cyl(0.14, 0.02, (0.7, -0.07, zc), axis='Y', mat=chrome, n=20)
    # 앞 포크 · 뒤 스윙암
    for y in (-0.08, 0.08):
        limb((0.7, y, zc), (0.5, y, zc + 0.6), 0.035, 0.04, chrome, n=8)
    hull([(-0.66, -0.06, zc + 0.03), (-0.66, 0.06, zc + 0.03), (-0.66, -0.06, zc - 0.04),
          (-0.05, -0.08, zc + 0.16), (-0.05, 0.08, zc + 0.16), (-0.05, -0.08, zc + 0.04)], eng)
    # 엔진 덩어리 · 배기관
    chunk((0.04, 0, zc + 0.16), (0.42, 0.26, 0.3), eng, top=(1.0, 0.9), bot=(0.8, 0.8))
    ep = spline([(0.16, -0.1, zc + 0.05), (0.0, -0.13, zc - 0.08), (-0.3, -0.14, zc + 0.02), (-0.55, -0.15, zc + 0.3)], 4)
    tube3(ep, 0.04, chrome, n=8)
    cyl(0.07, 0.36, (-0.62, -0.15, zc + 0.35), rot=(0, -18, 0), axis='X', mat=chrome, n=12, r2=0.055)
    # 앞 카울 (뾰족한 코) + 앞 유리 + 헤드라이트 구멍
    prism([(0.18, zc + 0.5), (0.48, zc + 0.72), (0.74, zc + 0.6), (0.86, zc + 0.44), (0.68, zc + 0.22),
           (0.4, zc + 0.08), (0.1, zc + 0.06), (0.04, zc + 0.24)], 0.34, body, bevel=0.06)
    prism([(0.46, zc + 0.72), (0.58, zc + 0.86), (0.74, zc + 0.62)], 0.24, mt('bscreen', '#6a6a6a'), bevel=0.02)
    prism([(0.72, zc + 0.5), (0.85, zc + 0.44), (0.78, zc + 0.38)], 0.36, hole, bevel=0.0)
    # 연료통 · 꼬리 (뒤로 치솟음) + 형광 꼬리 줄
    chunk((0.02, 0, zc + 0.6), (0.4, 0.3, 0.2), body2, top=(0.8, 0.7), shift=(-0.04, 0))
    prism([(-0.16, zc + 0.56), (-0.72, zc + 0.78), (-0.8, zc + 0.74), (-0.62, zc + 0.56), (-0.16, zc + 0.42)],
          0.24, body, bevel=0.04)
    prism([(-0.4, zc + 0.6), (-0.76, zc + 0.75), (-0.78, zc + 0.72), (-0.44, zc + 0.56)], 0.26, orng, bevel=0.0)
    # 라이더: 몸을 납작 숙임 (헬멧이 앞 유리 뒤)
    hip = Vector((-0.24, 0, zc + 0.74))
    sh = Vector((0.26, 0, zc + 0.92))
    tube3([hip, hip.lerp(sh, 0.5) + Vector((0, 0, 0.06)), sh], [0.16, 0.17, 0.15], jacket, n=12)
    ball((0.4, 0, zc + 0.98), 0.15, helm, n=16, rings=8)
    hull([(0.45, -0.13, zc + 0.98), (0.55, -0.1, zc + 0.98), (0.45, -0.13, zc + 0.92), (0.55, -0.1, zc + 0.93),
          (0.48, -0.02, zc + 1.0), (0.56, -0.02, zc + 0.95)], hole)          # 바이저
    for y, s in ((-0.17, 1), (0.17, -1)):
        el = Vector((0.24, y, zc + 0.74))
        tube3([sh + Vector((0, y * 0.8, -0.02)), el, Vector((0.48, y * 0.9, zc + 0.7))], [0.06, 0.055, 0.045], jacket)
        kn = Vector((0.14, y * 1.1, zc + 0.6))
        tube3([hip + Vector((0, y * 0.7, 0)), kn, Vector((-0.16, y * 1.1, zc + 0.3))], [0.09, 0.075, 0.06], pants)
        box((0.16, 0.07, 0.07), (-0.12, y * 1.1, zc + 0.28), mat=hole, bevel=0.01)
    # 속도 줄 (형광 스프레이 띠, 뒤로)
    streaks = ((zc + 0.95, 0.9, 0.05), (zc + 0.55, 1.1, 0.06), (zc + 0.18, 0.75, 0.045))
    if BOARD:
        streaks = ()          # 판 컷: 줄을 빼서 바이크를 크게 (형광은 꼬리 줄 · 분사 안개로)
    for z, L, w in streaks:
        x0 = -0.92
        prism([(x0, z + w / 2), (x0 - L, z + w * 0.15), (x0 - L, z - w * 0.15), (x0, z - w / 2)], 0.02, streak,
              y=0.0, bevel=0)



# ===================================================================== 12-05 굽기 (옮겨 온 무기 아홉)
def _streaks(x0, rows, mat, back=True):
    """스프레이 속도 줄 (x0 에서 뒤/앞으로 가늘어지는 띠). rows = [(z, L, w)]."""
    sg = -1 if back else 1
    for z, L, w in rows:
        prism([(x0, z + w / 2), (x0 + sg * L, z + w * 0.15), (x0 + sg * L, z - w * 0.15), (x0, z - w / 2)], 0.02,
              mat, bevel=0)


# ---- 미니건 (여섯 총열 · 탄띠 내려오는 관 · 자홍 총구 불)
def arm_minigun():
    spot('magenta')
    light((-0.6, 0.75, 0.3))
    steel = mt('mgsteel', '#7a7a7a')
    steel2 = mt('mgsteel2', '#484848')
    poly = mt('mgpoly', '#262626')
    brass = mt('mgbrass', '#d0d0c8')
    flash = glow('mgflash', None)
    core = glow('mgcore', None, core=True)
    zc = 0.0
    for k in range(6):
        a = 2 * math.pi * k / 6 + math.pi / 6
        cyl(0.032, 1.3, (0.66, 0.09 * math.cos(a), zc + 0.09 * math.sin(a)), axis='X', mat=steel, n=8)
    for x in (0.32, 0.86, 1.24):
        cyl(0.15, 0.06, (x, 0, zc), axis='X', mat=steel2, n=6, smooth=False)
    cyl(0.19, 0.2, (0.0, 0, zc), axis='X', mat=steel2, n=12)
    # 몸통 (모터 집) + 옆 모터
    prism([(-0.66, zc + 0.2), (-0.1, zc + 0.22), (-0.08, zc - 0.22), (-0.62, zc - 0.24)], 0.32, poly, bevel=0.03)
    cyl(0.1, 0.34, (-0.36, -0.18, zc - 0.06), axis='X', mat=steel, n=10)
    # 위 손잡이 (네모 고리)
    prism([(-0.48, zc + 0.2), (-0.42, zc + 0.46), (0.06, zc + 0.46), (0.12, zc + 0.2), (0.03, zc + 0.2),
           (-0.01, zc + 0.37), (-0.35, zc + 0.37), (-0.39, zc + 0.2)], 0.07, steel2, bevel=0.01)
    # 뒤 손잡이 · 앞 손잡이
    limb((-0.66, 0, zc + 0.08), (-0.86, 0, zc - 0.34), 0.05, 0.045, poly, n=6)
    limb((0.26, 0, zc - 0.16), (0.2, 0, zc - 0.5), 0.045, 0.04, poly, n=6)
    # 탄띠 관: 몸 아래에서 뒤 아래로 휘어 내려감
    cp = spline([(-0.3, 0, zc - 0.2), (-0.3, 0, zc - 0.46), (-0.5, 0, zc - 0.66), (-0.86, 0, zc - 0.74)], 5)
    tube3(cp, 0.065, steel2, n=8)
    if not BOARD:
        for i in range(6):
            x = -0.92 - 0.07 * i
            z = zc - 0.74 - 0.03 * i * i
            cyl(0.026, 0.16, (x, -0.02, z), rot=(0, 20 + 8 * i, 0), axis='Z', mat=brass, n=6)
    # 총구 불 (자홍 별 + 흰 속) — 길게 갈기는 느낌으로 앞으로 늘임
    star((1.62, zc), 0.36, 0.08, 8, flash, stretch=(1.5, 0.55), jit=(1.0, 0.55, 0.8, 0.5, 0.9, 0.55, 0.8, 0.5))
    star((1.48, zc), 0.13, 0.05, 6, core, y=-0.08, rot=10, stretch=(1.3, 0.7))
    if not BOARD:
        _streaks(2.0, ((zc + 0.12, 0.3, 0.035), (zc - 0.12, 0.26, 0.03)), flash, back=False)


# ---- 유탄발사기 (회전 탄창 M32 결 · 날아가는 연두 유탄)
def arm_glauncher():
    spot('lime')
    light((-0.65, 0.7, 0.32))
    steel = mt('glsteel', '#7c7c7c')
    steel2 = mt('glsteel2', '#4a4a4a')
    poly = mt('glpoly', '#262626')
    hole = paint('black')
    nade = sp('glnade')
    shell = mt('glshell', '#9a9a9a')
    zc = 0.14
    # 회전 탄창 (깎은 여섯 모 원통 + 홈)
    cyl(0.26, 0.44, (0.0, 0, zc - 0.06), axis='X', mat=steel2, n=6, smooth=False, rot=(30, 0, 0))
    for x in (-0.24, 0.24):
        cyl(0.21, 0.05, (x, 0, zc - 0.06), axis='X', mat=steel, n=12)
    for dz in (-0.14, 0.02):
        box((0.38, 0.01, 0.05), (0.0, -0.235, zc - 0.06 + dz), mat=hole, bevel=0, outline=False)
    # 위 틀 · 총열 (굵은 관 + 골진 덮개)
    prism([(-0.46, zc + 0.2), (0.62, zc + 0.2), (0.62, zc + 0.3), (-0.4, zc + 0.32)], 0.12, poly, bevel=0.015)
    cyl(0.085, 0.72, (0.62, 0, zc + 0.12), axis='X', mat=steel, n=12)
    for k in range(4):
        cyl(0.11, 0.05, (0.38 + 0.12 * k, 0, zc + 0.12), axis='X', mat=poly, n=10)
    cyl(0.1, 0.06, (0.99, 0, zc + 0.12), axis='X', mat=steel2, n=10)
    # 앞 손잡이 · 권총 손잡이
    prism([(0.5, zc + 0.04), (0.62, zc + 0.04), (0.6, zc - 0.38), (0.48, zc - 0.38)], 0.12, poly, bevel=0.02)
    prism([(-0.3, zc - 0.02), (-0.14, zc - 0.02), (-0.2, zc - 0.48), (-0.38, zc - 0.48)], 0.16, poly, bevel=0.02)
    # 접이 개머리 (관 둘 + 판)
    cyl(0.03, 0.5, (-0.7, 0, zc + 0.24), axis='X', mat=steel, n=8)
    cyl(0.026, 0.5, (-0.7, 0, zc + 0.02), axis='X', mat=steel, n=8)
    prism([(-1.0, zc + 0.34), (-0.92, zc + 0.34), (-0.92, zc - 0.12), (-1.0, zc - 0.16)], 0.16, steel2, bevel=0.01)
    # 날아가는 유탄 (40mm: 짧은 관 + 둥근 코) + 연두 띠 · 뒤 줄
    gx = 1.5
    cyl(0.085, 0.16, (gx, 0, zc + 0.16), axis='X', mat=shell, n=12)
    cyl(0.085, 0.12, (gx + 0.14, 0, zc + 0.16), axis='X', mat=nade, n=12, r2=0.03)
    cyl(0.09, 0.04, (gx - 0.05, 0, zc + 0.16), axis='X', mat=nade, n=12)
    rows = ((zc + 0.22, 0.42, 0.04), (zc + 0.1, 0.34, 0.035)) if not BOARD else ((zc + 0.16, 0.3, 0.05),)
    _streaks(gx - 0.1, rows, nade)


# ---- 네일건 (공기 타정기: 머리 · 코 · 탄창 · 감긴 청록 호스)
def arm_nailgun():
    spot('cyan')
    light((-0.65, 0.7, 0.35))
    steel = mt('ngsteel', '#8a8a8a')
    steel2 = mt('ngsteel2', '#4c4c4c')
    poly = mt('ngpoly', '#2a2a2a')
    body = mt('ngbody', '#cfcfcf')
    hose = sp('nghose')
    nail = paint('white')
    b0 = _snap()
    zc = 0.2
    # 머리 (세운 원통 + 위 마개)
    cyl(0.17, 0.46, (0.44, 0, zc + 0.02), axis='Z', mat=body, n=14)
    cyl(0.19, 0.08, (0.44, 0, zc + 0.27), axis='Z', mat=steel2, n=14)
    # 코 (아래로 좁아짐)
    prism([(0.34, zc - 0.2), (0.56, zc - 0.2), (0.5, zc - 0.66), (0.4, zc - 0.66)], 0.12, steel, bevel=0.01)
    box((0.14, 0.14, 0.06), (0.45, 0, zc - 0.68), mat=steel2, bevel=0.01)
    # 손잡이 (뒤로) + 뒤 마개
    tube3([(0.3, 0, zc + 0.16), (-0.05, 0, zc + 0.14), (-0.46, 0, zc + 0.1)], 0.1, poly, n=10)
    # 머리와 손잡이를 잇는 몸 판 (덩어리 하나로 읽히게)
    prism([(0.3, zc + 0.12), (0.3, zc - 0.22), (0.1, zc - 0.3), (0.0, zc + 0.1)], 0.14, body, bevel=0.02)
    cyl(0.1, 0.12, (-0.52, 0, zc + 0.1), axis='X', mat=steel2, n=12)
    # 방아쇠
    prism([(0.2, zc + 0.08), (0.27, zc + 0.08), (0.24, zc - 0.06), (0.18, zc - 0.05)], 0.05, steel, bevel=0)
    # 탄창 (코 아래에서 뒤 위로) + 못 줄
    prism([(0.36, zc - 0.4), (0.46, zc - 0.62), (-0.5, zc - 0.2), (-0.56, zc + 0.02)], 0.12, steel2, bevel=0.015)
    if not BOARD:
        prism([(0.28, zc - 0.44), (0.33, zc - 0.5), (-0.42, zc - 0.17), (-0.44, zc - 0.1)], 0.14, nail, bevel=0)
    # 호스 (뒤 마개에서 감겨 내려감)
    hp = spline([(-0.58, 0, zc + 0.1), (-0.82, -0.04, zc + 0.02), (-0.86, 0, zc - 0.26), (-0.62, 0.04, zc - 0.38),
                 (-0.6, 0, zc - 0.58), (-0.84, -0.04, zc - 0.68), (-1.02, 0, zc - 0.56)]
                if not BOARD else [(-0.58, 0, zc + 0.1), (-0.78, -0.04, zc + 0.02), (-0.8, 0, zc - 0.2)], 5)
    tube3(hp, 0.05, hose, n=8)
    # 박혀 나가는 못 (코 끝에서 아래로) + 청록 튐
    if not BOARD:
        for k, (dx, dz) in enumerate(((0.0, -0.9), (0.16, -1.1), (0.32, -1.3))):
            box((0.025, 0.025, 0.2), (0.45 + dx, 0, zc + dz), rot=(0, -20, 0), mat=nail, bevel=0)
    star((0.47, zc - 0.82), 0.2, 0.06, 6, glow('ngflash', None), rot=-90, stretch=(1.0, 1.0),
         jit=(1.0, 0.6, 0.8, 0.6, 0.9, 0.6))
    _xf_new(b0, ry=-18)


# ---- 3점사 권총 (권총 + 끊어 나가는 세 발)
def arm_g_burst():
    spot('magenta')
    light((-0.6, 0.75, 0.3))
    slide = mt('gbslide', '#5a5a5a')
    frame = mt('gbframe', '#262626')
    steel = mt('gbsteel', '#9a9a9a')
    hole = paint('black')
    flash = glow('gbflash', None)
    core = glow('gbcore', None, core=True)
    zc = 0.3
    # 슬라이드 (앞이 비스듬히 깎임) + 홈 줄
    prism([(-0.5, zc + 0.02), (0.46, zc + 0.02), (0.5, zc + 0.16), (0.42, zc + 0.24), (-0.46, zc + 0.24),
           (-0.52, zc + 0.16)], 0.18, slide, bevel=0.02)
    for k in range(5 if not BOARD else 0):
        box((0.018, 0.01, 0.16), (-0.42 + 0.05 * k, -0.092, zc + 0.13), mat=hole, bevel=0, outline=False)
    box((0.12, 0.01, 0.05), (0.08, -0.092, zc + 0.15), mat=hole, bevel=0, outline=False)   # 탄피 구멍
    box((0.06, 0.08, 0.05), (-0.46, 0, zc + 0.27), mat=slide, bevel=0.005)
    box((0.04, 0.08, 0.05), (0.42, 0, zc + 0.27), mat=slide, bevel=0.005)
    # 몸 (레일) + 손잡이 (뒤로 기욺) + 늘인 탄창 + 방아쇠울
    prism([(-0.48, zc + 0.03), (0.4, zc + 0.03), (0.4, zc - 0.07), (-0.1, zc - 0.08), (-0.48, zc - 0.04)],
          0.16, frame, bevel=0.015)
    prism([(-0.46, zc - 0.02), (-0.18, zc - 0.04), (-0.28, zc - 0.56), (-0.56, zc - 0.52)], 0.17, frame, bevel=0.03)
    prism([(-0.5, zc - 0.52), (-0.28, zc - 0.56), (-0.31, zc - 0.74), (-0.53, zc - 0.7)], 0.14, steel, bevel=0.01)
    torus(0.08, 0.02, (-0.04, 0, zc - 0.12), rot=(90, 0, 0), mat=frame, n=12, m=5, sq=1.3)
    prism([(-0.06, zc - 0.06), (-0.02, zc - 0.06), (-0.04, zc - 0.17), (-0.08, zc - 0.17)], 0.04, steel, bevel=0)
    # 총구 불 + 세 발 (끊어진 자홍 띠 셋, 앞으로 갈수록 짧게)
    star((0.62, zc + 0.12), 0.2, 0.06, 7, flash, stretch=(1.3, 0.6))
    star((0.56, zc + 0.12), 0.08, 0.04, 6, core, y=-0.08, stretch=(1.2, 0.7))
    for k, (x, L) in enumerate(((0.9, 0.3), (1.32, 0.26), (1.7, 0.22))):
        prism([(x, zc + 0.12 + 0.045), (x + L, zc + 0.12 + 0.02), (x + L + 0.06, zc + 0.12), (x + L, zc + 0.12 - 0.02),
               (x, zc + 0.12 - 0.045)], 0.03, flash, bevel=0)
        cyl(0.03, 0.08, (x + L, -0.03, zc + 0.12), axis='X', mat=core, n=8)


# ---- 자동 산탄총 (AA-12 결: 일자 몸 · 큰 드럼 탄창 · 연두 산탄)
def arm_g_autoshot():
    spot('lime')
    light((-0.6, 0.75, 0.3))
    body = mt('asbody', '#3a3a3a')
    body2 = mt('asbody2', '#6a6a6a')
    steel = mt('assteel', '#9a9a9a')
    drum = mt('asdrum', '#2c2c2c')
    hole = paint('black')
    flash = glow('asflash', None)
    core = glow('ascore', None, core=True)
    zc = 0.28
    # 일자 몸 (개머리까지 한 덩어리)
    prism([(-1.0, zc + 0.14), (0.4, zc + 0.16), (0.42, zc - 0.12), (-0.2, zc - 0.14), (-0.62, zc - 0.1),
           (-0.98, zc - 0.22), (-1.04, zc - 0.18)], 0.22, body, bevel=0.03)
    # 위 레일 손잡이
    prism([(-0.5, zc + 0.14), (-0.46, zc + 0.3), (0.2, zc + 0.3), (0.24, zc + 0.14), (0.14, zc + 0.14),
           (0.12, zc + 0.22), (-0.36, zc + 0.22), (-0.38, zc + 0.14)], 0.08, body2, bevel=0.01)
    # 총열 덮개 (구멍 줄) + 총열
    prism([(0.4, zc + 0.12), (0.98, zc + 0.1), (0.98, zc - 0.06), (0.4, zc - 0.08)], 0.18, body2, bevel=0.02)
    for k in range(4 if not BOARD else 2):
        box((0.07, 0.01, 0.05), (0.52 + 0.12 * k, -0.092, zc + 0.02), mat=hole, bevel=0, outline=False)
    cyl(0.05, 0.12, (1.04, 0, zc + 0.02), axis='X', mat=steel, n=10)
    # 드럼 탄창 (옆에서 보면 둥근 판) + 가운데 축
    cyl(0.3, 0.2, (0.02, 0, zc - 0.42), axis='Y', mat=drum, n=24)
    cyl(0.1, 0.24, (0.02, 0, zc - 0.42), axis='Y', mat=body2, n=12)
    box((0.24, 0.16, 0.12), (0.02, 0, zc - 0.14), mat=body, bevel=0.01)
    # 권총 손잡이 · 방아쇠
    prism([(-0.5, zc - 0.1), (-0.34, zc - 0.1), (-0.42, zc - 0.56), (-0.6, zc - 0.54)], 0.16, body, bevel=0.03)
    prism([(-0.28, zc - 0.1), (-0.24, zc - 0.1), (-0.26, zc - 0.22), (-0.3, zc - 0.22)], 0.04, steel, bevel=0)
    # 총구 불 + 산탄 (연두 점 퍼짐)
    star((1.24, zc + 0.02), 0.26, 0.07, 8, flash, stretch=(1.1, 0.6), jit=(1.0, 0.6, 0.8, 0.6, 0.9, 0.6, 0.8, 0.6))
    star((1.18, zc + 0.02), 0.1, 0.04, 6, core, y=-0.08, stretch=(1.2, 0.7))
    pel = ((1.6, 0.2), (1.72, 0.0), (1.62, -0.18), (1.9, 0.12), (1.92, -0.1), (2.12, 0.02)) if not BOARD else \
        ((1.58, 0.14), (1.6, -0.12), (1.8, 0.0))
    for x, dz in pel:
        cyl(0.045, 0.04, (x, -0.02, zc + 0.02 + dz), axis='Y', mat=flash, n=8)


# ---- 확산총 (오리발 권총: 부채꼴로 벌어진 총열 넷 + 청록 부채 줄)
def arm_g_spread():
    spot('cyan')
    light((-0.65, 0.7, 0.32))
    steel = mt('spsteel', '#8a8a8a')
    steel2 = mt('spsteel2', '#4a4a4a')
    wood = mt('spwood', '#2e2e2e', wobble=0.12)
    flash = glow('spflash', None)
    core = glow('spcore', None, core=True)
    zc = 0.3
    angs = (-21, -7, 7, 21)
    for a in angs:
        r = math.radians(a)
        L = 0.78
        cx, cz = 0.06 + math.cos(r) * L / 2, zc + math.sin(r) * L / 2
        cyl(0.05, L, (cx, 0, cz), rot=(0, -a, 0), axis='X', mat=steel, n=10)
        cyl(0.065, 0.06, (0.06 + math.cos(r) * L, 0, zc + math.sin(r) * L), rot=(0, -a, 0), axis='X',
            mat=steel2, n=10)
    box((0.24, 0.16, 0.26), (0.02, 0, zc), mat=steel2, bevel=0.02)
    prism([(-0.42, zc + 0.1), (-0.06, zc + 0.12), (-0.06, zc - 0.1), (-0.4, zc - 0.08)], 0.16, steel2, bevel=0.02)
    prism([(-0.36, zc + 0.12), (-0.3, zc + 0.24), (-0.22, zc + 0.24), (-0.2, zc + 0.12)], 0.06, steel, bevel=0.0)
    gp = [(-0.18, zc - 0.06), (-0.44, zc - 0.06), (-0.66, zc - 0.36), (-0.7, zc - 0.56), (-0.52, zc - 0.6),
          (-0.4, zc - 0.36), (-0.22, zc - 0.18)]
    prism(gp, 0.16, wood, bevel=0.03)
    torus(0.075, 0.018, (-0.22, 0, zc - 0.16), rot=(90, 0, 0), mat=steel2, n=12, m=5, sq=1.2)
    for a in (angs if not BOARD else (-21, 0, 21)):
        r = math.radians(a)
        x0, z0 = 0.06 + math.cos(r) * 0.92, zc + math.sin(r) * 0.92
        L = 0.75 if not BOARD else 0.55
        nx, nz = -math.sin(r), math.cos(r)
        w0, w1 = 0.04, 0.1
        pts = [(x0 + nx * w0, z0 + nz * w0), (x0 + math.cos(r) * L + nx * w1, z0 + math.sin(r) * L + nz * w1),
               (x0 + math.cos(r) * (L + 0.1), z0 + math.sin(r) * (L + 0.1)),
               (x0 + math.cos(r) * L - nx * w1, z0 + math.sin(r) * L - nz * w1), (x0 - nx * w0, z0 - nz * w0)]
        prism(pts, 0.03, flash, bevel=0)
    star((0.96, zc), 0.16, 0.05, 6, core, y=-0.08, stretch=(1.0, 0.8))


def _arcs(arcs, mat, a0=-46, a1=46):
    for r, w in arcs:
        n = 14
        outer = [((r + w / 2) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                  (r + w / 2) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        inner = [((r - w / 2) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                  (r - w / 2) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        prism(outer + inner[::-1], 0.03, mat, bevel=0)


# ---- 음파 스피커 (삼각대 위 PA 통 + 나팔 + 연두 음파)
def arm_s_speaker():
    spot('lime')
    light((-0.7, 0.6, 0.38))
    cab = mt('spkcab', '#3a3a3a')
    cab2 = mt('spkcab2', '#5e5e5e')
    steel = mt('spkst', '#8e8e8e')
    cone = mt('spkcone', '#4a4a4a', wobble=0.05)
    cap = mt('spkcap', '#d0d0d0')
    hole = paint('black')
    wave = glow('spkwave', None)
    b0 = _snap()
    W, D, H, zb = 0.72, 0.5, 1.0, 1.15
    box((W, D, H), (0, 0, zb + H / 2), mat=cab, bevel=0.04, taper=(0.86, 0.9))
    fy = -D / 2 - 0.01
    cyl(0.27, 0.03, (0, fy - 0.01, zb + 0.34), axis='Y', mat=steel, n=24)
    torus(0.2, 0.04, (0, fy - 0.03, zb + 0.34), rot=(90, 0, 0), mat=cab, n=24, m=6)
    cyl(0.18, 0.1, (0, fy + 0.04, zb + 0.34), axis='Y', mat=cone, n=24, r2=0.07)
    cyl(0.07, 0.04, (0, fy - 0.02, zb + 0.34), axis='Y', mat=cap, n=14)
    hull([(-0.26, fy - 0.02, zb + 0.66), (0.26, fy - 0.02, zb + 0.66), (-0.26, fy - 0.02, zb + 0.9),
          (0.26, fy - 0.02, zb + 0.9), (-0.06, fy + 0.2, zb + 0.74), (0.06, fy + 0.2, zb + 0.74),
          (-0.06, fy + 0.2, zb + 0.82), (0.06, fy + 0.2, zb + 0.82)], hole)
    box((0.58, 0.04, 0.03), (0, fy - 0.02, zb + 0.92), mat=steel, bevel=0)
    box((0.58, 0.04, 0.03), (0, fy - 0.02, zb + 0.64), mat=steel, bevel=0)
    # 받침대: 기둥 + 삼각대 다리 셋
    cyl(0.04, 0.9, (0, 0, zb - 0.4), axis='Z', mat=steel, n=8)
    cyl(0.06, 0.12, (0, 0, zb - 0.02), axis='Z', mat=cab2, n=8)
    for a in (210, 330, 90):
        r = math.radians(a)
        limb((0, 0, zb - 0.55), (0.62 * math.cos(r), 0.62 * math.sin(r), 0.0), 0.028, 0.024, steel, n=6)
    limb((0, 0, zb - 0.55), (0, 0, zb - 0.85), 0.03, 0.03, steel, n=6)
    b1 = _snap()
    _arcs(((0.62, 0.11), (0.9, 0.1), (1.16, 0.09)) if not BOARD else ((0.66, 0.14), (0.98, 0.13)), wave)
    _xf_new(b1, loc=(0.3, -0.45, zb + 0.55))
    _xf_new(b0, rz=-28)


# ---- 확성기 (권총 손잡이 달린 나팔 + 자홍 외침 쐐기)
def arm_s_megaphone():
    spot('magenta')
    light((-0.65, 0.7, 0.35))
    horn = mt('mphorn', '#d6d6d6')
    horn2 = mt('mphorn2', '#5a5a5a')
    body = mt('mpbody', '#303030')
    hole = paint('black')
    shout = glow('mpshout', None)
    zc = 0.4
    cyl(0.14, 0.82, (0.5, 0, zc), axis='X', mat=horn, n=24, r2=0.46)
    cyl(0.47, 0.05, (0.92, 0, zc), axis='X', mat=horn2, n=24)
    cyl(0.4, 0.03, (0.925, 0, zc), axis='X', mat=hole, n=24)
    cyl(0.16, 0.4, (-0.06, 0, zc), axis='X', mat=body, n=16)
    cyl(0.17, 0.05, (-0.27, 0, zc), axis='X', mat=horn2, n=16)
    prism([(-0.06, zc - 0.1), (0.1, zc - 0.1), (0.04, zc - 0.56), (-0.12, zc - 0.54)], 0.15, body, bevel=0.03)
    prism([(0.12, zc - 0.14), (0.17, zc - 0.14), (0.15, zc - 0.28), (0.1, zc - 0.27)], 0.05, horn2, bevel=0)
    if not BOARD:
        torus(0.14, 0.025, (-0.02, 0, zc + 0.2), rot=(90, 0, 0), mat=horn2, n=14, m=5, sq=1.3)
        box((0.1, 0.04, 0.06), (-0.12, -0.165, zc + 0.04), mat=hole, bevel=0, outline=False)
    wedges = ((0, 1.0, 0.16), (26, 0.8, 0.13), (-26, 0.8, 0.13)) if not BOARD else \
        ((0, 0.8, 0.2), (30, 0.6, 0.16), (-30, 0.6, 0.16))
    for a, L, w in wedges:
        r = math.radians(a)
        x0, z0 = 1.08 + math.cos(r) * 0.12, zc + math.sin(r) * 0.42
        nx, nz = -math.sin(r), math.cos(r)
        pts = [(x0 + nx * w / 2, z0 + nz * w / 2),
               (x0 + math.cos(r) * L + nx * w * 0.1, z0 + math.sin(r) * L + nz * w * 0.1),
               (x0 + math.cos(r) * L - nx * w * 0.1, z0 + math.sin(r) * L - nz * w * 0.1),
               (x0 - nx * w / 2, z0 - nz * w / 2)]
        prism(pts, 0.03, shout, bevel=0)


# ---- 지뢰 띠 (대전차 지뢰 셋, 청록 테이프 띠)
def _mine(c, s, mats, handle=True):
    body, plate, steel, hole, tape = mats
    x, y, z = c
    cyl(0.5 * s, 0.2 * s, (x, y, z + 0.1 * s), axis='Z', mat=body, n=24)
    cyl(0.46 * s, 0.04 * s, (x, y, z + 0.22 * s), axis='Z', mat=steel, n=24)
    cyl(0.2 * s, 0.07 * s, (x, y, z + 0.26 * s), axis='Z', mat=plate, n=18)
    cyl(0.08 * s, 0.04 * s, (x, y, z + 0.31 * s), axis='Z', mat=hole, n=10)
    cyl(0.505 * s, 0.06 * s, (x, y, z + 0.08 * s), axis='Z', mat=tape, n=24)
    if handle:
        torus(0.1 * s, 0.022 * s, (x + 0.5 * s, y, z + 0.12 * s), mat=steel, n=10, m=5, sq=0.6)


def arm_wa_mines():
    spot('cyan')
    light((-0.6, 0.55, 0.6))
    mats = (mt('mnbody', '#4a4a4a'), mt('mnplate', '#bdbdbd'), mt('mnsteel', '#7e7e7e'), paint('black'), sp('mntape'))
    if BOARD:
        _mine((0, 0, 0), 1.0, mats)
        return
    _mine((-0.95, 0.75, 0.0), 0.8, mats, handle=False)
    _mine((0.05, 0.4, 0.0), 0.8, mats, handle=False)
    _mine((0.55, -0.55, 0.0), 1.0, mats)



# ===================================================================== 12-05 다시 배정 (옮겨 온 무기 여섯)
def _arc_band(c, r, w, a0, a1, mat, n=14, y=0.0):
    """호 띠 (XZ, 도): 튀는 자국 · 물줄기."""
    outer = [(c[0] + (r + w / 2) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
              c[1] + (r + w / 2) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    inner = [(c[0] + (r - w / 2) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
              c[1] + (r - w / 2) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    prism(outer + inner[::-1], 0.03, mat, y=y, bevel=0)


# ---- 콘크리트 낙하 (철근 삐져나온 깨진 콘크리트 덩이 + 자홍 튐 자국)
def arm_donkey():
    spot('magenta')
    light((-0.6, 0.7, 0.4))
    conc = mt('dkconc', '#9a9a96', wobble=0.14, wscale=5.0)
    conc2 = mt('dkconc2', '#5a5a58', wobble=0.14, wscale=5.0)
    bar = mt('dkbar', '#3a3a3a')
    hole = paint('black')
    hop = glow('dkhop', None)
    b0 = _snap()
    # 덩이: 각진 상자, 한 모서리가 깨져 떨어져 나감
    hull([(-0.62, -0.42, -0.4), (0.62, -0.42, -0.4), (-0.62, 0.42, -0.4), (0.62, 0.42, -0.4),
          (-0.62, -0.42, 0.36), (0.3, -0.42, 0.4), (0.62, -0.42, 0.1), (0.48, -0.42, 0.28),
          (-0.62, 0.42, 0.4), (0.62, 0.42, 0.4), (0.62, 0.1, 0.4), (0.3, 0.42, 0.4)], conc, bevel=0.02)
    # 깨진 면 (안쪽 어두운 판) + 금 둘
    hull([(0.3, -0.43, 0.4), (0.62, -0.43, 0.1), (0.48, -0.43, 0.28), (0.36, -0.2, 0.36), (0.6, -0.2, 0.16)],
         conc2)
    for pts in ([(-0.2, 0.4), (-0.12, 0.18), (-0.22, 0.02), (-0.1, -0.16)],
                [(-0.62, -0.1), (-0.44, -0.06), (-0.36, -0.2)]):
        if BOARD and len(pts) < 4:
            continue
        for a, b in zip(pts, pts[1:]):
            limb((a[0], -0.44, a[1]), (b[0], -0.44, b[1]), 0.016, 0.012, hole, n=4)
    # 앞면에 뿌린 형광 X 표 (철거 표시)
    for a in (35, -35):
        box((0.62, 0.01, 0.1), (-0.36, -0.43, -0.06), rot=(0, a, 0), mat=hop, bevel=0, outline=False)
    # 철근: 깨진 모서리에서 삐져나와 휨
    rods = (((0.44, -0.2, 0.3), (0.7, -0.22, 0.62), (0.96, -0.2, 0.7)),
            ((0.52, 0.1, 0.32), (0.86, 0.12, 0.5), (1.0, 0.1, 0.36)),
            ((0.3, -0.3, 0.38), (0.36, -0.32, 0.72), (0.5, -0.3, 0.92)))
    for r in (rods[:2] if BOARD else rods):
        tube3(spline(r, 4), 0.032, bar, n=6)
    _xf_new(b0, ry=-14, s=1.0 if BOARD else 1.35, loc=(0, 0, 0) if BOARD else (0.1, 0, 0.2))
    if BOARD:
        return
    # 튄 자국: 작아지며 앞으로 가는 혹 셋 (형광) + 덩이 아래 부딪힌 금
    z0 = -1.0
    for cx, r, w in ((-2.2, 0.42, 0.06), (-1.42, 0.32, 0.055), (-0.86, 0.22, 0.05)):
        _arc_band((cx, z0), r, w, 0, 180, hop)
    star((0.0, z0 + 0.02), 0.36, 0.08, 7, hop, y=-0.3, rot=90, stretch=(1.6, 1.6),
         jit=(0.5, 0.9, 0.4, 0.8, 0.45, 0.85, 0.5))


# ---- 조명탄총 (굵은 총구 신호탄 권총 + 솟는 연두 조명탄)
def arm_g_flare():
    spot('lime')
    light((-0.6, 0.75, 0.3))
    body = mt('flbody', '#c8c8c8')
    body2 = mt('flbody2', '#3a3a3a')
    steel = mt('flsteel', '#7a7a7a')
    hole = paint('black')
    flare = glow('flflare', None)
    core = glow('flcore', None, core=True)
    b0 = _snap()
    zc = 0.3
    # 굵은 총열 (앞으로 살짝 넓어짐) + 총구 테
    cyl(0.14, 0.78, (0.22, 0, zc + 0.08), axis='X', mat=body, n=18, r2=0.15)
    cyl(0.165, 0.08, (0.62, 0, zc + 0.08), axis='X', mat=body2, n=18)
    cyl(0.12, 0.03, (0.665, 0, zc + 0.08), axis='X', mat=hole, n=18)
    for x in (-0.06, 0.16):
        cyl(0.147, 0.03, (x, 0, zc + 0.08), axis='X', mat=body2, n=18)
    # 몸틀 · 꺾는 경첩 · 공이치기
    prism([(-0.32, zc + 0.2), (-0.16, zc + 0.2), (-0.16, zc - 0.08), (-0.36, zc - 0.06)], 0.2, body2, bevel=0.02)
    cyl(0.05, 0.22, (-0.16, 0, zc - 0.04), axis='Y', mat=steel, n=10)
    prism([(-0.34, zc + 0.16), (-0.5, zc + 0.3), (-0.46, zc + 0.34), (-0.3, zc + 0.22)], 0.06, steel, bevel=0)
    # 손잡이 (굵고 뒤로 기욺) + 큰 방아쇠울 + 방아쇠
    prism([(-0.36, zc - 0.04), (-0.18, zc - 0.06), (-0.26, zc - 0.62), (-0.5, zc - 0.6), (-0.48, zc - 0.3)],
          0.2, body, bevel=0.04)
    torus(0.11, 0.024, (-0.06, 0, zc - 0.14), rot=(90, 0, 0), mat=body2, n=14, m=5, sq=1.25)
    prism([(-0.08, zc - 0.06), (-0.03, zc - 0.06), (-0.06, zc - 0.2), (-0.1, zc - 0.2)], 0.05, steel, bevel=0)
    _xf_new(b0, ry=-30, pivot=(0.0, 0, zc))
    # 조명탄: 총구 불 + 휘며 솟는 꼬리 + 타는 별
    mx, mz = 0.7 * math.cos(math.radians(30)), zc + 0.7 * math.sin(math.radians(30)) + 0.08
    star((mx + 0.12, mz + 0.07), 0.2, 0.06, 7, flare, rot=30, stretch=(1.3, 0.7))
    if BOARD:
        bx, bz = mx + 0.5, mz + 0.34
        cyl(0.11, 0.04, (bx, -0.04, bz), axis='Y', mat=core, n=14)
        star((bx, bz), 0.32, 0.12, 8, flare, rot=10, jit=(1.0, 0.7, 0.9, 0.65))
        return
    trail = [(mx + 0.18, mz + 0.1), (mx + 0.7, mz + 0.5), (mx + 1.1, mz + 1.0), (mx + 1.3, mz + 1.55)]
    tp = spline([(x, 0.02, z) for x, z in trail], 5)
    tube3(tp, [0.03 + 0.05 * i / (len(tp) - 1) for i in range(len(tp))], flare, n=6)
    bx, bz = trail[-1]
    star((bx, bz + 0.08), 0.42, 0.14, 10, flare, rot=8, jit=(1.0, 0.7, 0.9, 0.6, 0.95))
    cyl(0.12, 0.04, (bx, -0.08, bz + 0.08), axis='Y', mat=core, n=14)
    # 떨어지는 불똥 셋
    for x, z in ((bx - 0.3, bz - 0.4), (bx + 0.26, bz - 0.52), (bx - 0.06, bz - 0.7)):
        star((x, z), 0.07, 0.025, 4, flare, rot=45)


# ---- 핵지뢰 (방사능 표지 원통 지뢰 + 벽에 뿌린 큰 경고 표지)
def _trefoil(c, r0, r1, mat, y, plane_top=False, z=0.0):
    """방사능 표지 날개 셋 + 가운데 점. plane_top=True 면 XY (윗면, 높이 z)."""
    for k in range(3):
        a0 = math.radians(30 + 120 * k - 30)
        a1 = math.radians(30 + 120 * k + 30)
        n = 8
        pts = [(r1 * math.cos(a0 + (a1 - a0) * i / n), r1 * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        pts += [(r0 * math.cos(a1 - (a1 - a0) * i / n), r0 * math.sin(a1 - (a1 - a0) * i / n)) for i in range(n + 1)]
        if plane_top:
            prism([(c[0] + x, c[1] + yy) for x, yy in pts], 0.02, mat, plane='XY', y=z, bevel=0)
        else:
            prism([(c[0] + x, c[1] + yy) for x, yy in pts], 0.02, mat, y=y, bevel=0)
    if plane_top:
        cyl(r0 * 0.62, 0.02, (c[0], c[1], z), axis='Z', mat=mat, n=14)
    else:
        cyl(r0 * 0.62, 0.02, (c[0], y, c[1]), axis='Y', mat=mat, n=14)


def arm_tr_nuke():
    spot('lime')
    light((-0.55, 0.5, 0.65))
    drum = mt('nkdrum', '#5c5c5c')
    drum2 = mt('nkdrum2', '#2c2c2c')
    lid = mt('nklid', '#d0d0d0')
    steel = mt('nksteel', '#8a8a8a')
    hole = paint('black')
    sign = glow('nksign', None)
    if not BOARD:
        # 벽에 뿌린 큰 경고 표지 (형광 원 + 검정 날개), 지뢰 뒤
        cyl(1.05, 0.02, (0.25, 1.4, 1.25), axis='Y', mat=sign, n=36)
        _trefoil((0.25, 1.25), 0.2, 0.92, hole, 1.38)
    R, H = 0.62, 0.42
    cyl(R, H, (0, 0, H / 2), axis='Z', mat=drum, n=32, bevel=0.02)
    cyl(R + 0.02, 0.07, (0, 0, 0.05), axis='Z', mat=drum2, n=32)
    cyl(R + 0.015, 0.05, (0, 0, H - 0.04), axis='Z', mat=drum2, n=32)
    # 윗면: 형광 원판 + 검정 표지 + 가운데 기폭 단추
    cyl(R - 0.06, 0.03, (0, 0, H + 0.01), axis='Z', mat=sign, n=32)
    _trefoil((0, 0), 0.1, 0.48, hole, 0, plane_top=True, z=H + 0.035)
    cyl(0.06, 0.1, (0, 0, H + 0.06), axis='Z', mat=lid, n=12)
    # 손잡이 (옆 고리)
    for a in ((0, 180) if not BOARD else (0,)):
        r = math.radians(a)
        torus(0.1, 0.022, (math.cos(r) * (R + 0.04), math.sin(r) * (R + 0.04), H * 0.55),
              rot=(90, 0, a + 90), mat=steel, n=10, m=5, sq=0.7)
    if not BOARD:
        # 옆 경고 빗금 (형광 칸 몇, 카메라 쪽)
        for k in range(5):
            a = math.radians(-120 + 14 * k)
            x, y = math.cos(a) * (R + 0.005), math.sin(a) * (R + 0.005)
            box((0.06, 0.02, 0.18), (x, y, H * 0.5), rot=(0, 30, math.degrees(a) + 90), mat=sign, bevel=0,
                outline=False)


# ---- 부유 기뢰 (뱅크시 풍선 + 매달린 뿔 기뢰)
def arm_a_balloons():
    spot('magenta')
    light((-0.65, 0.6, 0.45))
    bal = sp('blball', t1=0.12)
    hl = paint('white')
    mine = mt('blmine', '#2e2e2e')
    mine2 = mt('blmine2', '#6a6a6a')
    horn = mt('blhorn', '#9a9a9a')
    cord = paint('black')
    b0 = _snap()
    # 풍선: 살짝 갸름한 공 + 꼭지 매듭 + 흰 반사
    bc = (0.0, 0.0, 1.55) if not BOARD else (0.0, 0.0, 1.32)
    bb = ball(bc, 0.5, bal, n=24, rings=12)
    bb.data.transform(Matrix.Translation(Vector(bc)) @ Matrix.Diagonal(Vector((1.0, 1.0, 1.14, 1.0)))
                      @ Matrix.Translation(-Vector(bc)))
    cyl(0.07, 0.1, (bc[0], 0, bc[2] - 0.6), axis='Z', mat=bal, n=10, r2=0.02)
    slab([(bc[0] - 0.32, bc[2] + 0.18), (bc[0] - 0.22, bc[2] + 0.38), (bc[0] - 0.08, bc[2] + 0.46),
          (bc[0] - 0.2, bc[2] + 0.3)], 0.02, hl, y=-0.52, inset=0.2)
    # 줄: 매듭에서 휘어 내려 기뢰 고리로
    s_ = spline([(bc[0], 0, bc[2] - 0.64), (bc[0] + 0.12, 0, bc[2] - 0.86),
                 (bc[0] - 0.06, 0, 0.9 if not BOARD else 0.76), (0.08, 0, 0.7)], 5)
    tube3(s_, 0.016, cord, n=5)
    # 기뢰: 검정 공 + 가운데 띠 + 뿔 (짧은 관 끝 둥근 머리)
    mc = (0.08, 0, 0.18)
    ball(mc, 0.4, mine, n=22, rings=11)
    cyl(0.41, 0.06, mc, axis='Z', mat=mine2, n=22)
    cyl(0.06, 0.08, (mc[0], 0, mc[2] + 0.42), axis='Z', mat=mine2, n=10)
    torus(0.06, 0.016, (mc[0], 0, mc[2] + 0.5), rot=(90, 0, 0), mat=mine2, n=10, m=5)
    for a in (30, 150, 210, 270, -30):
        if BOARD and a == 270:
            continue
        r = math.radians(a)
        p0 = (mc[0] + math.cos(r) * 0.36, -0.02, mc[2] + math.sin(r) * 0.36)
        p1 = (mc[0] + math.cos(r) * 0.56, -0.02, mc[2] + math.sin(r) * 0.56)
        limb(p0, p1, 0.05, 0.035, horn, n=6)
        ball(p1, 0.055, horn, n=8, rings=5)
    _xf_new(b0, ry=-8)


# ---- 방수 장갑차 (시위 진압 물대포차 + 청록 물줄기)
def arm_c_firetruck():
    spot('cyan')
    light((-0.6, 0.7, 0.4))
    body = mt('ftbody', '#c4c4c4')
    body2 = mt('ftbody2', '#4a4a4a')
    tire = mt('fttire', '#222222', wobble=0.04)
    rim = mt('ftrim', '#8a8a8a')
    hole = paint('black')
    water = glow('ftwater', None)
    core = glow('ftcore', None, core=True)
    zc = 0.32
    # 바퀴 셋 (굵은 타이어 + 휠)
    for x in (-0.95, -0.35, 0.78):
        cyl(0.3, 0.2, (x, -0.42, zc), axis='Y', mat=tire, n=24)
        cyl(0.16, 0.22, (x, -0.42, zc), axis='Y', mat=rim, n=12)
        cyl(0.06, 0.24, (x, -0.42, zc), axis='Y', mat=body2, n=8)
    # 물통 (뒤 긴 상자) + 운전칸 (앞, 비스듬한 장갑 유리)
    prism([(-1.36, zc + 0.1), (0.36, zc + 0.1), (0.36, zc + 1.0), (-1.3, zc + 1.0), (-1.38, zc + 0.9)], 0.84, body,
          bevel=0.04)
    prism([(0.36, zc + 0.1), (1.18, zc + 0.1), (1.2, zc + 0.5), (1.02, zc + 0.92), (0.36, zc + 0.96)], 0.8, body2,
          bevel=0.04)
    # 앞 유리 (철망 덧댄 검정 칸)
    prism([(0.66, zc + 0.6), (0.98, zc + 0.6), (0.9, zc + 0.86), (0.66, zc + 0.86)], 0.82, hole, bevel=0)
    if not BOARD:
        for k in range(3):
            box((0.3, 0.84, 0.012), (0.8, 0, zc + 0.66 + 0.07 * k), mat=rim, bevel=0, outline=False)
    # 앞 범퍼 (밀어붙이는 쟁기판)
    prism([(1.12, zc - 0.12), (1.42, zc - 0.04), (1.42, zc + 0.36), (1.18, zc + 0.44)], 0.9, body, bevel=0.02)
    for z in ((zc + 0.04, zc + 0.2) if not BOARD else ()):
        box((0.02, 0.92, 0.04), (1.43, 0, z), mat=hole, bevel=0, outline=False)
    # 옆 줄 · 문
    if not BOARD:
        box((1.5, 0.02, 0.06), (-0.5, -0.43, zc + 0.5), mat=hole, bevel=0, outline=False)
        box((0.02, 0.02, 0.5), (-0.1, -0.43, zc + 0.5), mat=hole, bevel=0, outline=False)
    # 지붕 물대포 포탑 (둥근 받침 + 앞으로 뻗은 대포)
    cyl(0.24, 0.12, (0.1, 0, zc + 1.08), axis='Z', mat=body2, n=16)
    cyl(0.14, 0.18, (0.1, 0, zc + 1.22), axis='Z', mat=body, n=14)
    b1 = _snap()
    cyl(0.06, 0.6, (0.36, 0, 0.0), axis='X', mat=body2, n=10, r2=0.045)
    cyl(0.07, 0.06, (0.66, 0, 0.0), axis='X', mat=rim, n=10)
    _xf_new(b1, ry=-22, loc=(0.1, 0, zc + 1.24))
    # 물줄기: 대포 끝에서 앞 위로 굵어지며 뻗음 + 흩어지는 물방울
    nx = 0.1 + 0.68 * math.cos(math.radians(22))
    nz = zc + 1.24 + 0.68 * math.sin(math.radians(22))
    L = 1.0 if BOARD else 1.7
    jet = [(nx, nz + 0.05), (nx + L * 0.5, nz + L * 0.3), (nx + L, nz + L * 0.32),
           (nx + L, nz + L * 0.12), (nx + L * 0.5, nz + L * 0.12), (nx, nz - 0.05)]
    prism(jet, 0.05, water, y=0.0, bevel=0)
    prism([(nx, nz + 0.01), (nx + L * 0.5, nz + L * 0.22), (nx + L * 0.8, nz + L * 0.24),
           (nx + L * 0.5, nz + L * 0.18), (nx, nz - 0.01)], 0.02, core, y=-0.04, bevel=0)
    if not BOARD:
        for x, z, r in ((nx + L + 0.15, nz + L * 0.3, 0.07), (nx + L + 0.3, nz + L * 0.18, 0.06),
                        (nx + L + 0.12, nz + L * 0.04, 0.05), (nx + L + 0.4, nz + L * 0.36, 0.045)):
            cyl(r, 0.03, (x, 0, z), axis='Y', mat=water, n=10)


# ---- 최루탄 (시위 최루탄 통 + 연두 매운 연기)
def arm_th_garlic():
    spot('lime')
    light((-0.65, 0.65, 0.4))
    can = mt('tgcan', '#bcbcbc')
    can2 = mt('tgcan2', '#3a3a3a')
    steel = mt('tgsteel', '#7a7a7a')
    hole = paint('black')
    gas = glow('tggas', None)
    b0 = _snap()
    # 통 (몸 + 위아래 테 + 위 뚜껑)
    cyl(0.2, 0.72, (0, 0, 0.36), axis='Z', mat=can, n=20)
    for z in (0.04, 0.68):
        cyl(0.215, 0.07, (0, 0, z), axis='Z', mat=can2, n=20)
    cyl(0.16, 0.06, (0, 0, 0.76), axis='Z', mat=can2, n=16)
    # 글자 띠 (검정 칸) — 스텐실 표기
    if not BOARD:
        for z, w in ((0.44, 0.24), (0.32, 0.16)):
            box((w, 0.02, 0.06), (-0.02, -0.205, z), mat=hole, bevel=0, outline=False)
    box((0.3, 0.02, 0.05), (0.0, -0.205, 0.2), mat=hole, bevel=0, outline=False)
    # 숟가락 손잡이 (옆으로 길게) + 안전 고리
    prism([(0.14, 0.78), (0.22, 0.8), (0.26, 0.2), (0.21, 0.18)], 0.1, steel, bevel=0.005)
    torus(0.08, 0.016, (-0.14, -0.02, 0.86), rot=(90, 0, 20), mat=steel, n=12, m=5)
    for a in (0, 90, 180):
        r = math.radians(a + 30)
        cyl(0.03, 0.04, (math.cos(r) * 0.1, math.sin(r) * 0.1 - 0.01, 0.8), axis='Z', mat=hole, n=8)
    _xf_new(b0, ry=58, pivot=(0, 0, 0.4), s=1.4, loc=(0, 0, 0.4))
    # 매운 연기: 통 머리 쪽에서 뿜어 퍼지는 덩이 (형광), 각진 스프레이 구름
    puffs = ((0.74, 0.74, 0.2), (1.04, 0.96, 0.26), (1.06, 0.6, 0.22), (1.38, 0.82, 0.3), (1.36, 1.16, 0.22),
             (1.7, 1.0, 0.26)) if not BOARD else \
        ((0.7, 0.72, 0.2), (0.96, 0.84, 0.25))
    for i, (x, z, r) in enumerate(puffs):
        pts = []
        k = 9
        for j in range(k):
            a = 2 * math.pi * j / k + i
            rr = r * (1.0 if j % 2 == 0 else 0.8)
            pts.append((x + math.cos(a) * rr, z + math.sin(a) * rr * 0.85))
        prism(pts, 0.03, gas, y=0.1 + 0.01 * i, bevel=0)


WEAPONS = {
    'arm_smg': (arm_smg, (4, 10), NAVY, 16 if BOARD else 0),
    'arm_s_woofer': (arm_s_woofer, (12, 0), NAVY),
    'arm_th_molotov': (arm_th_molotov, (4, 8), NAVY),
    'arm_c_skate': (arm_c_skate, (4, 8), NAVY),
    'arm_minigun': (arm_minigun, (4, 10), NAVY, 14 if BOARD else 0),
    'arm_glauncher': (arm_glauncher, (4, 10), NAVY, 12 if BOARD else 0),
    'arm_nailgun': (arm_nailgun, (4, 8), NAVY),
    'arm_g_burst': (arm_g_burst, (4, 10), NAVY, 8 if BOARD else 0),
    'arm_g_autoshot': (arm_g_autoshot, (4, 10), NAVY, 12 if BOARD else 0),
    'arm_g_spread': (arm_g_spread, (4, 10), NAVY),
    'arm_s_speaker': (arm_s_speaker, (8, 0), NAVY),
    'arm_s_megaphone': (arm_s_megaphone, (8, 26), NAVY),
    'arm_wa_mines': (arm_wa_mines, (28, 8), NAVY),
    'arm_donkey': (arm_donkey, (6, 18), NAVY),
    'arm_g_flare': (arm_g_flare, (4, 10), NAVY),
    'arm_tr_nuke': (arm_tr_nuke, (34, 10) if BOARD else (24, 8), NAVY),
    'arm_a_balloons': (arm_a_balloons, (4, 8), NAVY),
    'arm_c_firetruck': (arm_c_firetruck, (4, 14), NAVY),
    'arm_th_garlic': (arm_th_garlic, (4, 8), NAVY),
}


# ===================================================================== 12-07 2차 공통 연출 (판 컷: 대상만, 투명 배경)
# 이 그림체 무기가 낸 탄 · 광선 · 폭발 · 연기 · 충격 고리. 스텐실 결: 검정 · 회색 · 흰 판 + 형광 하나, 판끼리 다리.
def _fx_arc(R0, R1, a0, a1, mat, y=0.0, depth=0.03, n=40):
    """XZ 평면 고리 조각 (a0..a1 도)."""
    k = max(3, int(n * (a1 - a0) / 360) + 2)
    out = [(math.cos(math.radians(a0 + (a1 - a0) * i / (k - 1))) * R1,
            math.sin(math.radians(a0 + (a1 - a0) * i / (k - 1))) * R1) for i in range(k)]
    inn = [(math.cos(math.radians(a1 - (a1 - a0) * i / (k - 1))) * R0,
            math.sin(math.radians(a1 - (a1 - a0) * i / (k - 1))) * R0) for i in range(k)]
    return prism(out + inn, depth, mat, y=y, bevel=0)


def _fx_jag(n, ro, ri, seed, jit=0.22, rot=0.0):
    import random as _r
    rnd = _r.Random(seed)
    pts = []
    for i in range(2 * n):
        a = math.radians(rot) + math.pi * i / n
        r = (ro if i % 2 == 0 else ri) * (1 + rnd.uniform(-jit, jit))
        pts.append((math.cos(a) * r, math.sin(a) * r))
    return pts


# ------------------------------------------------------------------ 탄: 검정 탄알 옆모습 (머리 오른쪽) + 흰 반사 + 뒤로 형광 분사 줄
def fx_shot_stencil():
    spot('lime')
    blk, wht, gry = paint('black'), paint('white'), paint('grey')
    fire = glow('fxs', None)
    nose = [(0.15 + 0.45 * math.sin(math.radians(a)), 0.2 * math.cos(math.radians(a))) for a in range(0, 181, 15)]
    prism([(-0.42, -0.2), (-0.42, 0.2)] + nose[:1] + nose[1:], 0.04, blk, bevel=0)
    # 탄피 이음 회색 띠 · 흰 반사 한 줄 (위)
    prism([(-0.3, -0.2), (-0.22, -0.2), (-0.22, 0.2), (-0.3, 0.2)], 0.02, gry, y=-0.03, bevel=0)
    prism([(-0.14, 0.07), (0.34, 0.07), (0.44, 0.04), (0.34, 0.12), (-0.14, 0.12)], 0.02, wht, y=-0.03, bevel=0)
    # 뒤 형광 분사 줄 셋 (끝이 뾰족)
    for z, L, w in ((0.1, 0.36, 0.07), (-0.02, 0.5, 0.09), (-0.13, 0.3, 0.06)):
        prism([(-0.44, z + w / 2), (-0.44 - L, z), (-0.44, z - w / 2)], 0.02, fire, y=0.02, bevel=0)


# ------------------------------------------------------------------ 광선: 검정 띠 -> 형광 띠 -> 흰 심, 좌우는 잘린 끝
def fx_beam_stencil():
    spot('cyan')
    blk, wht = paint('black'), paint('white')
    fire = glow('fxb', None)
    L = 2.4
    box((L, 0.03, 0.6), (0, 0.04, 0), mat=blk, bevel=0)
    box((L, 0.03, 0.34), (0, 0.0, 0.01), mat=fire, bevel=0)
    box((L, 0.03, 0.1), (0, -0.04, 0.03), mat=wht, bevel=0)


# ------------------------------------------------------------------ 폭발: 들쭉날쭉 검정 별 -> 형광 별 -> 흰 심, 둘레 검정 파편
def fx_boom_stencil():
    spot('lime')
    blk, wht = paint('black'), paint('white')
    fire = glow('fxo', None)
    prism(_fx_jag(11, 1.0, 0.64, 7, rot=6), 0.03, blk, y=0.06, bevel=0)
    prism(_fx_jag(9, 0.74, 0.46, 9, rot=-10), 0.03, fire, y=0.02, bevel=0)
    prism(_fx_jag(7, 0.38, 0.27, 13, jit=0.15, rot=20), 0.03, wht, y=-0.02, bevel=0)
    for k, a in enumerate((40, 140, 215, 300)):
        r = math.radians(a)
        cx, cz = math.cos(r) * 1.14, math.sin(r) * 1.14
        prism([(cx + math.cos(r + 1.9) * 0.1, cz + math.sin(r + 1.9) * 0.1), (cx + math.cos(r) * 0.14, cz + math.sin(r) * 0.14),
               (cx + math.cos(r - 1.9) * 0.1, cz + math.sin(r - 1.9) * 0.1)], 0.03, blk, y=0.06, bevel=0)


# ------------------------------------------------------------------ 연기: 덩이 넷 (세 판 검정 · 회색 · 흰 으로 끊긴 둥근 덩이)
def fx_smoke_stencil():
    spot('cyan')
    light((-0.55, 0.6, 0.6))
    sm = mt('fxsm', '#c4c4c0', wobble=0.12, wscale=4.0)
    for k, (x, z, r) in enumerate(((-0.42, -0.1, 0.42), (0.4, -0.14, 0.38), (0.0, 0.24, 0.5), (0.52, 0.3, 0.28))):
        ball((x, 0.04 * k, z), r, sm, n=24, rings=12)


# ------------------------------------------------------------------ 충격 고리: 다리 넷으로 끊긴 검정 고리 (스텐실 판의 섬을 잡는 다리) + 흰 안쪽 줄
def fx_ring_stencil():
    spot('cyan')
    blk, wht = paint('black'), paint('white')
    for a0 in (8, 98, 188, 278):
        _fx_arc(0.86, 1.0, a0 + 5, a0 + 85, blk, y=0.02)
        _fx_arc(0.885, 0.915, a0 + 14, a0 + 60, wht, y=-0.02)


WEAPONS.update({
    'fx_shot_stencil': (fx_shot_stencil, (0, 0), NAVY),
    'fx_beam_stencil': (fx_beam_stencil, (0, 0), NAVY),
    'fx_boom_stencil': (fx_boom_stencil, (0, 0), NAVY),
    'fx_smoke_stencil': (fx_smoke_stencil, (0, 0), NAVY),
    'fx_ring_stencil': (fx_ring_stencil, (0, 0), NAVY),
})
