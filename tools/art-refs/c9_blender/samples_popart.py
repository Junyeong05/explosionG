"""c11 popart 샘플 모델: 급강하 폭격기 (Whaam! 제트) · 철권 고릴라 (POW 주먹) · 확성기 (소리 폭발).

형태: 1960년대 전쟁 · 모험 만화 — 날렵하고 각진 기계, 근육 덩어리 짐승, 큰 효과 도형.
좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
효과 도형(폭발 별 · 속도선 · 소리 선)은 카메라를 보는 평면으로 물건 뒤에 둔다 (style_popart.facing).
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from rig import toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rivets, _link, NAVY
from weapons_a import _snap, _xf_new, ball, tube
import style_popart as SP


# ------------------------------------------------------------------ 효과 도형
def fxpoly(pts2, origin, view, mat, push=0.0, name='fx'):
    """카메라를 보는 평면 위 다각형 (pts2 = 화면 (오른쪽, 위) 좌표). push>0 이면 카메라에서 멀리."""
    u, w, d = SP.facing(view)
    o = Vector(origin) - d * push
    bm = bmesh.new()
    vs = [bm.verts.new(o + u * p[0] + w * p[1]) for p in pts2]
    c = bm.verts.new(o + u * (sum(p[0] for p in pts2) / len(pts2)) + w * (sum(p[1] for p in pts2) / len(pts2)))
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((c, a, b))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.dot(d) < 0:
            f.normal_flip()
    ob = _link(bm, name, mat, smooth=False)
    return ob


def star(cx, cy, R, r, n, seed=0, jit=0.25, rot=0.0):
    """들쭉날쭉한 폭발 별 (화면 좌표)."""
    rnd = random.Random(seed)
    pts = []
    for i in range(n * 2):
        a = rot + math.pi * i / n
        rr = (R if i % 2 == 0 else r) * (1 + rnd.uniform(-jit, jit))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def burst(origin, view, R, r, n, seed=0, push=1.5, layers=('fx_y', 'fx_r'), k=0.62, cx=0.0, cy=0.0, rot=0.0):
    """겹친 폭발 별: 바깥 노랑 -> 안 빨강 (안쪽은 조금 앞)."""
    for i, p in enumerate(layers):
        s = k ** i
        fxpoly(star(cx, cy, R * s, r * s, n, seed + i * 7, rot=rot + i * 0.2), origin, view,
               toon('fx_' + p + str(i), '#000', pal=p), push=push - 0.05 * i, name='burst')


def speedlines(origin, view, lines, push=1.0, mat=None):
    """속도선: lines = [(x0, y, x1, 굵기)] 화면 좌표, 오른쪽 끝 굵고 왼쪽으로 가늘어짐."""
    mat = mat or toon('fx_k', '#000', pal='fx_k')
    for x0, y, x1, t in lines:
        fxpoly([(x0, y), (x1, y + t / 2), (x1, y - t / 2)], origin, view, mat, push=push, name='speed')


def arc(origin, view, cx, cy, R, t, a0, a1, mat, push=0.6, n=14):
    """굵은 호 (소리 선)."""
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        tt = t * math.sin(math.pi * i / n) ** 0.5 + 0.004
        pts.append((cx + math.cos(a) * (R + tt / 2), cy + math.sin(a) * (R + tt / 2)))
    for i in range(n, -1, -1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        tt = t * math.sin(math.pi * i / n) ** 0.5 + 0.004
        pts.append((cx + math.cos(a) * (R - tt / 2), cy + math.sin(a) * (R - tt / 2)))
    fxpoly(pts, origin, view, mat, push=push, name='arc')


# ===================================================================== 폭격기: Whaam! 제트
V_JET = (22, 18)


def arm_a_bomber():
    # 1950년대 후퇴익 제트 전폭기: 뾰족한 코 · 물방울 조종석 · 뒤로 젖힌 날개와 꼬리,
    # 날개 밑 폭탄 둘, 꼬리 불꽃. 뒤에 속도선, 오른쪽 아래로 떨어진 폭탄의 폭발 별
    hull_m = toon('hull', '#c8ccd0', pal='metal', spec=0.6)
    red = toon('red', '#d03a2a', pal='red', spec=0.4)
    yel = toon('yel', '#f0c83a', pal='yellow')
    blk = toon('blk', '#111', pal='black', spec=0.5)
    canopy = toon('canopy', '#3a70b0', pal='blue', spec=0.9)
    before = _snap()
    # 동체: 뾰족한 코 -> 굵은 가운데 -> 배기구
    loft([((1.75, 0, 0.0), 0.012, 0.012), ((1.45, 0, 0.0), 0.14, 0.13), ((1.0, 0, 0.02), 0.27, 0.25),
          ((0.3, 0, 0.04), 0.34, 0.32), ((-0.6, 0, 0.04), 0.32, 0.3), ((-1.35, 0, 0.06), 0.22, 0.22),
          ((-1.5, 0, 0.06), 0.2, 0.2)], hull_m, n=12, smooth=True)
    # 코 빨강 고깔 + 줄무늬 띠
    loft([((1.76, 0, 0.0), 0.012, 0.012), ((1.45, 0, 0.0), 0.145, 0.135), ((1.3, 0, 0.005), 0.19, 0.18)],
         red, n=12, smooth=True)
    for x, w in ((-0.95, 0.12), (-1.15, 0.06)):
        loft([((x - w / 2, 0, 0.05), 0.275, 0.27), ((x + w / 2, 0, 0.05), 0.275, 0.27)], red, n=12, smooth=True)
    # 공기 흡입구 (옆 검은 구멍)
    for s in (-1, 1):
        hull([(0.55, s * 0.2, -0.08), (0.95, s * 0.17, -0.04), (0.95, s * 0.24, 0.06), (0.55, s * 0.3, 0.1),
              (0.55, s * 0.24, -0.06)], blk)
    # 배기구
    cyl(0.18, 0.12, (-1.53, 0, 0.06), axis='X', mat=blk, n=12)
    # 물방울 조종석
    loft([((1.05, 0, 0.22), 0.02, 0.02), ((0.85, 0, 0.27), 0.14, 0.14), ((0.5, 0, 0.32), 0.16, 0.17),
          ((0.15, 0, 0.3), 0.12, 0.11), ((-0.1, 0, 0.26), 0.03, 0.03)], canopy, n=10, smooth=True)
    box((0.035, 0.32, 0.05), (0.64, 0, 0.45), mat=blk, bevel=0.0)
    # 후퇴익 (XY 평면, 젖힌 각)
    for s in (-1, 1):
        prism([(0.55, 0.0), (0.2, s * 0.25), (-0.45, s * 1.55), (-0.78, s * 1.58), (-0.55, s * 0.25),
               (-0.5, 0.0)], 0.06, hull_m, plane='XY', y=0.0, bevel=0.012)
        # 날개 끝 노랑
        prism([(-0.4, s * 1.42), (-0.45, s * 1.55), (-0.78, s * 1.58), (-0.73, s * 1.44)], 0.07, yel,
              plane='XY', y=0.0, bevel=0.006)
        # 수평 꼬리날개
        prism([(-1.05, 0), (-1.15, s * 0.2), (-1.42, s * 0.68), (-1.6, s * 0.68), (-1.5, s * 0.2),
               (-1.45, 0)], 0.04, hull_m, plane='XY', y=0.12, bevel=0.008)
        # 날개 밑 폭탄 (먹, 노랑 띠) + 걸이
        y = s * 0.78
        box((0.3, 0.04, 0.12), (-0.25, y, -0.08), mat=blk, bevel=0.0)
        loft([((0.28, y, -0.2), 0.012, 0.012), ((0.15, y, -0.2), 0.09, 0.09), ((-0.45, y, -0.2), 0.1, 0.1),
              ((-0.62, y, -0.2), 0.04, 0.04)], blk, n=10, smooth=True)
        loft([((0.06, y, -0.2), 0.096, 0.096), ((0.0, y, -0.2), 0.096, 0.096)], yel, n=10, smooth=True)
        for a in (0, 90):
            box((0.16, 0.012, 0.2), (-0.62, y, -0.2), rot=(a, 0, 0), mat=blk, bevel=0)
    # 수직 꼬리 (젖힌 상어 지느러미) + 빨강 끝
    prism([(-0.85, 0.15), (-1.15, 0.72), (-1.42, 0.74), (-1.5, 0.15)], 0.05, hull_m, bevel=0.01)
    prism([(-1.1, 0.62), (-1.15, 0.72), (-1.42, 0.74), (-1.4, 0.63)], 0.055, red, bevel=0.005)
    # 꼬리 불꽃 (뒤로 뻗는 혀)
    f1 = toon('flameY', '#000', pal='fx_y'); f2 = toon('flameR', '#000', pal='fx_r')
    for i, (m, L, W) in enumerate(((f2, 0.95, 0.34), (f1, 0.62, 0.22))):
        pts = [(-1.56, 0.06 + W * 0.5), (-1.56 - L * 0.4, 0.06 + W * 0.62), (-1.56 - L * 0.62, 0.06 + W * 0.2),
               (-1.56 - L, 0.06), (-1.56 - L * 0.55, 0.06 - W * 0.15), (-1.56 - L * 0.75, 0.06 - W * 0.55),
               (-1.56 - L * 0.3, 0.06 - W * 0.5), (-1.56, 0.06 - W * 0.5)]
        slab(pts, 0.1 - 0.03 * i, m, y=-0.02 * i, inset=0.2)
    # 기수를 조금 들고 화면 쪽으로 돌림
    Rr = Matrix.Rotation(math.radians(30), 4, 'X')        # 날개 윗면이 보이게 기울여 돎
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Rr)
    _xf_new(before, ry=-12, rz=-6)
    # 뒤: 속도선 (왼쪽으로) + 오른쪽 아래 폭발 별
    o = (0, 0, 0)
    speedlines(o, V_JET, [(-2.45, 0.42, -1.0, 0.07), (-2.6, 0.12, -1.3, 0.08), (-2.3, -0.2, -1.1, 0.07),
                          (-2.2, 0.7, -1.2, 0.05)], push=1.2)
    burst(o, V_JET, 1.15, 0.66, 11, seed=3, push=2.0, cx=0.35, cy=0.0)


# ===================================================================== 철권 고릴라
V_GOR = (8, 20)


def scr(p, view):
    u, w, d = SP.facing(view)
    return u.dot(Vector(p)), w.dot(Vector(p))


def blob(c, r, mat, n=12, rings=7, name='blob', **kw):
    """타원 덩어리 (근육 · 몸통): 낮은 면 수 + 매끈 음영 -> 후처리에서 둥근 색 띠."""
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r[2]), math.sin(t) * r[0], math.sin(t) * r[1]))
    return loft(secs, mat, n=n, axis='Z', smooth=True, name=name, **kw)


def arm_su_gorilla():
    # 몸을 튼 고릴라가 먼 팔로 쇠 장갑 주먹을 앞으로 내지름 (가까운 팔은 주먹으로 땅을 짚음).
    # 얼굴이 보이게 3/4: 정수리 볏 · 두꺼운 눈두덩 · 노랑 눈 · 포효하는 빨강 입과 송곳니.
    # 털 = 만화식 검정 (먹 + 청 윤기), 얼굴 · 가슴 · 손발 = 쇠 점, 장갑 = 빨강 칠 + 쇠 + 노랑 리벳. 주먹 뒤 POW 별
    fur = toon('fur', '#111', pal='black')
    skin = toon('skin', '#888', pal='metal', lift=0.1)
    mouth = toon('mouth', '#c03030', pal='red')
    teeth = toon('teeth', '#eee', pal='cream', lift=0.2)
    eye = glow('eye', '#ffd040')
    steel = toon('steel', '#c8ccd0', pal='metal', spec=0.7, lift=0.16)
    gred = toon('gred', '#d03a2a', pal='red', spec=0.5, lift=0.12)
    gyel = toon('gyel', '#f0c83a', pal='yellow', spec=0.4, lift=0.2)
    sm = dict(smooth=True)
    # 몸통 덩어리: 가슴 · 등 혹 · 엉덩이
    blob((0.0, 0, 1.0), (0.55, 0.5, 0.52), fur)
    blob((0.3, 0, 1.08), (0.36, 0.46, 0.42), fur)
    blob((-0.12, 0, 1.4), (0.44, 0.4, 0.3), fur)
    blob((-0.42, 0, 0.68), (0.36, 0.36, 0.3), fur)
    blob((0.52, 0, 1.0), (0.16, 0.38, 0.32), skin, n=10, rings=6)          # 가슴 판
    # 머리 (만화식으로 조금 크게, 높이 앞으로): 원점 기준으로 만들고 옮겨 키움
    hb = _snap()
    blob((0, 0, 0), (0.25, 0.26, 0.24), fur)
    hull([(-0.08, -0.05, 0.32), (-0.08, 0.05, 0.32), (-0.3, 0, 0.16), (0.14, 0, 0.14), (-0.14, 0, 0.04)], fur)
    blob((0.22, 0, -0.1), (0.15, 0.21, 0.15), skin, n=10, rings=6)          # 주둥이
    box((0.17, 0.5, 0.1), (0.19, 0, 0.08), rot=(0, -14, 0), mat=fur, bevel=0.03)   # 눈두덩
    for k in (-1, 1):
        box((0.05, 0.11, 0.06), (0.25, k * 0.12, 0.0), mat=eye, bevel=0.0)
        cyl(0.03, 0.02, (0.36, k * 0.05, -0.06), axis='X', mat=fur, n=6)
    # 포효: 벌린 입 (빨강) + 아래턱 + 송곳니
    box((0.16, 0.3, 0.17), (0.29, 0, -0.25), mat=mouth, bevel=0.015)
    chunk((0.24, 0, -0.38), (0.22, 0.3, 0.1), skin, top=(1.0, 1.0), bot=(0.8, 0.8))
    for k in (-1, 1):
        hull([(0.34, k * 0.1, -0.16), (0.38, k * 0.135, -0.16), (0.37, k * 0.115, -0.3)], teeth)
        hull([(0.33, k * 0.06, -0.33), (0.37, k * 0.095, -0.33), (0.36, k * 0.075, -0.22)], teeth)
    _xf_new(hb, loc=(0.76, 0, 1.76), s=1.35)
    # 가까운 팔: 주먹으로 땅 짚기
    blob((0.2, -0.48, 1.26), (0.28, 0.26, 0.28), fur)
    limb((0.2, -0.52, 1.22), (0.22, -0.74, 0.7), 0.25, 0.2, fur, n=10, **sm)
    limb((0.22, -0.74, 0.7), (0.42, -0.7, 0.14), 0.2, 0.16, fur, n=10, **sm)
    chunk((0.46, -0.7, 0.09), (0.28, 0.26, 0.18), skin, **sm)
    # 다리 (짧고 굵게)
    for s in (-1, 1):
        limb((-0.42, s * 0.28, 0.7), (-0.12, s * 0.42, 0.4), 0.24, 0.18, fur, n=10, **sm)
        limb((-0.12, s * 0.42, 0.4), (-0.3, s * 0.42, 0.08), 0.17, 0.13, fur, n=10, **sm)
        chunk((-0.2, s * 0.42, 0.06), (0.38, 0.22, 0.12), skin, top=(0.8, 0.9), **sm)
    # 털 술 (등 · 어깨 · 팔꿈치)
    for (x, y, z, ang, L) in ((0.12, -0.84, 0.74, -170, 0.18), (0.1, -0.8, 0.86, 170, 0.16),
                              (0.05, -0.32, 1.66, 110, 0.2), (-0.25, -0.3, 1.62, 140, 0.2),
                              (-0.52, -0.28, 1.32, 165, 0.18), (-0.72, -0.25, 0.8, 200, 0.16)):
        a = math.radians(ang)
        hull([(x, y - 0.06, z), (x, y + 0.06, z), (x + 0.06 * math.sin(a), y, z - 0.06 * math.cos(a)),
              (x + math.cos(a) * L, y, z + math.sin(a) * L)], fur)
    # 먼 팔: 어깨 -> 위팔 -> 장갑 -> 큰 세운 주먹 (앞으로)
    Y = 0.5
    blob((0.3, 0.48, 1.32), (0.28, 0.26, 0.28), fur)
    limb((0.32, Y, 1.3), (0.8, Y - 0.05, 0.9), 0.25, 0.2, fur, n=10, **sm)
    loft([((0.76, Y - 0.05, 0.9), 0.21, 0.21), ((1.3, Y - 0.15, 0.9), 0.25, 0.25)], gred, n=12, smooth=True)
    loft([((1.2, Y - 0.13, 0.9), 0.28, 0.28), ((1.3, Y - 0.15, 0.9), 0.28, 0.28)], steel, n=12, smooth=True)
    F = (1.62, Y - 0.17, 0.9)
    # 주먹 = 모따기한 덩어리 하나 (선이 엉키지 않게) + 손가락 홈 (선 없는 먹 줄) + 엄지 + 손등 빨강 판
    chunk(F, (0.52, 0.62, 0.6), steel, top=(0.9, 0.92), bot=(0.92, 0.9), bevel=0.07)
    for dz in (-0.14, 0.0, 0.14):
        o = box((0.03, 0.5, 0.022), (F[0] + 0.262, F[1], F[2] + dz), mat=toon('groove', '#111', pal='black'), bevel=0)
        o['noline'] = True
    chunk((F[0] + 0.06, F[1] - 0.3, F[2] + 0.13), (0.34, 0.1, 0.15), steel, bevel=0.03)    # 엄지
    yf = F[1] - 0.315
    hull([(F[0] - 0.2, yf, F[2] + 0.2), (F[0] + 0.12, yf, F[2] + 0.18), (F[0] + 0.12, yf, F[2] - 0.22),
          (F[0] - 0.2, yf, F[2] - 0.2), (F[0] - 0.2, yf + 0.05, F[2] + 0.2), (F[0] + 0.12, yf + 0.05, F[2] + 0.18),
          (F[0] + 0.12, yf + 0.05, F[2] - 0.22), (F[0] - 0.2, yf + 0.05, F[2] - 0.2)], gred)
    for (dx, dz) in ((-0.15, -0.15), (0.07, -0.17), (-0.15, 0.0), (0.07, 0.0)):
        o = cyl(0.03, 0.03, (F[0] + dx, yf - 0.02, F[2] + dz), axis='Y', mat=gyel, n=8)
        o['noline'] = True
    # 뒤: POW 폭발 별 (주먹 뒤)
    cx, cy = scr(F, V_GOR)
    burst((0, 0, 0), V_GOR, 0.8, 0.46, 11, seed=11, push=2.6, cx=cx + 0.12, cy=cy + 0.05)


# ===================================================================== 확성기
V_MEG = (10, 32)


def arm_s_megaphone():
    # 군용 확성기: 빨강 나팔 (안은 먹 + 크림 진동판) · 쇠 테 · 검은 몸통과 권총 손잡이 · 노랑 띠.
    # 앞에 들쭉날쭉한 소리 폭발 + 굵은 소리 호 셋
    red = toon('red', '#d03a2a', pal='red', spec=0.5)
    inner = toon('inner', '#3a70b0', pal='blue', lift=0.2)
    steel = toon('steel', '#c8ccd0', pal='metal', spec=0.7)
    blk = toon('blk', '#111', pal='black', spec=0.4)
    yel = toon('yel', '#f0c83a', pal='yellow')
    cream = toon('cream', '#eee', pal='cream')
    # 나팔: 바깥 빨강, 안 먹 (조금 작은 안쪽 원뿔)
    loft([((-0.1, 0, 0), 0.2, 0.2), ((0.5, 0, 0), 0.36, 0.36), ((1.05, 0, 0), 0.62, 0.62)], red, n=16,
         smooth=True, cap=False)
    loft([((1.04, 0, 0), 0.585, 0.585), ((0.45, 0, 0), 0.3, 0.3), ((0.2, 0, 0), 0.18, 0.18)], inner, n=16,
         smooth=True)
    torus(0.615, 0.04, (1.05, 0, 0), rot=(0, 90, 0), mat=steel, n=24, m=6)
    cyl(0.2, 0.02, (0.3, 0, 0), axis='X', mat=cream, n=12)
    # 띠
    loft([((0.18, 0, 0), 0.27, 0.27), ((0.3, 0, 0), 0.31, 0.31)], yel, n=16, smooth=True)
    # 뒤 몸통 (구동부) + 뚜껑
    loft([((-0.62, 0, 0), 0.21, 0.21), ((-0.55, 0, 0), 0.25, 0.25), ((-0.12, 0, 0), 0.25, 0.25),
          ((-0.05, 0, 0), 0.21, 0.21)], blk, n=14, smooth=True)
    cyl(0.14, 0.06, (-0.65, 0, 0), axis='X', mat=steel, n=12)
    for x in (-0.48, -0.36, -0.24):
        loft([((x - 0.015, 0, 0), 0.258, 0.258), ((x + 0.015, 0, 0), 0.258, 0.258)], steel, n=14, smooth=True)
    # 권총 손잡이 + 방아쇠 + 방아쇠울
    prism([(-0.42, -0.18), (-0.22, -0.18), (-0.3, -0.72), (-0.52, -0.72)], 0.16, blk, bevel=0.03)
    prism([(-0.2, -0.24), (-0.14, -0.24), (-0.16, -0.38), (-0.2, -0.38)], 0.05, steel, bevel=0.01)
    tube([(-0.05, -0.2), (-0.04, -0.36), (-0.12, -0.46), (-0.24, -0.45)], [0.022] * 4, steel, n=6)
    # 어깨끈 고리
    torus(0.06, 0.016, (-0.4, 0, 0.27), rot=(90, 0, 0), mat=steel, n=10, m=5)
    # 앞: 소리 폭발 별 + 소리 호
    o = (0, 0, 0)
    burst(o, V_MEG, 1.05, 0.62, 13, seed=21, push=1.8, cx=1.45, cy=0.05)
    k = toon('fx_k', '#000', pal='fx_k')
    for i, R in enumerate((0.95, 1.25, 1.55)):
        arc(o, V_MEG, 0.6, 0.0, R, 0.09 - 0.015 * i, -38, 38, k, push=0.6)


WEAPONS = {
    'arm_a_bomber': (arm_a_bomber, V_JET, NAVY),
    'arm_su_gorilla': (arm_su_gorilla, V_GOR, NAVY),
    'arm_s_megaphone': (arm_s_megaphone, V_MEG, NAVY),
}
