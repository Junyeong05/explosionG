"""c11 popart 샘플 모델: 급강하 폭격기 (Whaam! 제트) · 철권 고릴라 (POW 주먹) · 확성기 (소리 폭발).

형태: 1960년대 전쟁 · 모험 만화 — 날렵하고 각진 기계, 근육 덩어리 짐승, 큰 효과 도형.
좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
효과 도형(폭발 별 · 속도선 · 소리 선)은 카메라를 보는 평면으로 물건 뒤에 둔다 (style_popart.facing).
"""
import math, random, os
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
    if os.environ.get('C11_CUT') == 'board':     # 판 컷: 제트만 (속도선 · 폭발 별 뺌)
        return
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
    # 뒤: POW 폭발 별 (주먹 뒤, 판 컷은 뺌)
    cx, cy = scr(F, V_GOR)
    if os.environ.get('C11_CUT') != 'board':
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


# ===================================================================== 4차 (12-05): 딱 맞는 무기 넷 + 판 컷
# 카드 컷 = 무기마다 다른 만화 뒤 도형 (폭발 별 · 점 구름 · 만화 칸 · 점 원판)
# 판 컷 (C11_CUT=board) = 대상만 + 몸에 붙은 작은 효과 (불씨 · 배기 · 포구 불), 큰 뒤 도형 없음
import os
BOARD = os.environ.get('C11_CUT') == 'board'


def cloud(cx, cy, rx, ry, bumps, seed=0, depth=0.22, k=4):
    """뭉게 구름 (화면 좌표): 타원 둘레에 둥근 혹 bumps 개."""
    rnd = random.Random(seed)
    pts = []
    for i in range(bumps):
        a0 = 2 * math.pi * i / bumps
        a1 = 2 * math.pi * (i + 1) / bumps
        h = depth * (1 + rnd.uniform(-0.3, 0.3))
        for j in range(k + 1):
            t = j / k
            a = a0 + (a1 - a0) * t
            bulge = 1 + h * math.sin(math.pi * t)
            pts.append((cx + math.cos(a) * rx * bulge, cy + math.sin(a) * ry * bulge))
    return pts


def disc2(cx, cy, r, n=40):
    return [(cx + math.cos(2 * math.pi * i / n) * r, cy + math.sin(2 * math.pi * i / n) * r) for i in range(n)]


def turn_new(before, M):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


# ===================================================================== 로켓 런처
V_RKT = (12, 24)


def arm_rocket():
    """어깨 로켓 발사기 (쇠 점 · 빨강 테 · 노랑 띠 · 먹 손잡이) 가 쏨: 빨강 로켓 + 빨강/크림 줄무늬 꼬리.
    카드 컷은 앞에 WHAAM 폭발 별, 판 컷은 포구 불 · 뒤 불만."""
    metal = toon('metal', '#c8ccd0', pal='metal', spec=0.6)
    red = toon('red', '#d03a2a', pal='red', spec=0.5)
    yel = toon('yel', '#f0c83a', pal='yellow', spec=0.3)
    blk = toon('blk', '#111', pal='black', spec=0.4)
    blue = toon('blue', '#3a70b0', pal='blue', spec=0.6)
    before = _snap()
    # 발사관: 뒤 나팔 (먹) -> 관 (쇠) -> 앞 빨강 테
    loft([((-1.25, 0, 0), 0.26, 0.26), ((-1.05, 0, 0), 0.2, 0.2), ((-0.95, 0, 0), 0.17, 0.17)], blk, n=16,
         smooth=True, cap=False)
    loft([((-1.24, 0, 0), 0.23, 0.23), ((-0.98, 0, 0), 0.12, 0.12)], toon('hole', '#111', pal='fx_k'), n=16,
         smooth=True)
    loft([((-0.96, 0, 0), 0.165, 0.165), ((0.85, 0, 0), 0.165, 0.165)], metal, n=16, smooth=True)
    for x in (-0.7, 0.35):
        loft([((x, 0, 0), 0.175, 0.175), ((x + 0.12, 0, 0), 0.175, 0.175)], yel, n=16, smooth=True)
    loft([((0.82, 0, 0), 0.2, 0.2), ((1.0, 0, 0), 0.2, 0.2)], red, n=16, smooth=True)
    # 어깨 받침 · 손잡이 둘 · 방아쇠울 · 조준기
    chunk((-0.4, 0, -0.22), (0.4, 0.14, 0.14), blk, bevel=0.02)
    prism([(-0.12, -0.12), (0.04, -0.12), (0.0, -0.5), (-0.16, -0.5)], 0.12, blk, bevel=0.02)
    prism([(0.42, -0.12), (0.56, -0.12), (0.52, -0.42), (0.38, -0.42)], 0.11, blk, bevel=0.02)
    tube([(0.06, -0.16), (0.1, -0.3), (0.0, -0.36), (-0.06, -0.3)], [0.018] * 4, metal, n=6)
    box((0.3, 0.08, 0.16), (0.0, -0.12, 0.24), mat=yel, bevel=0.02)
    box((0.06, 0.06, 0.12), (0.62, 0, 0.24), mat=blk, bevel=0.01)
    box((0.06, 0.06, 0.1), (-0.32, 0, 0.23), mat=blk, bevel=0.01)
    # 로켓 (나가는 중): 빨강 몸 · 먹 코 · 노랑 날개
    rx = 1.12 if BOARD else 1.3
    TA = -28 if BOARD else -24          # 발사관을 오른쪽 위로 든 각
    loft([((rx, 0, 0), 0.1, 0.1), ((rx + 0.45, 0, 0), 0.13, 0.13), ((rx + 0.55, 0, 0), 0.12, 0.12)], red, n=12,
         smooth=True)
    loft([((rx + 0.55, 0, 0), 0.12, 0.12), ((rx + 0.75, 0, 0), 0.06, 0.06), ((rx + 0.82, 0, 0), 0.01, 0.01)], blue,
         n=12, smooth=True)
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        prism([(rx - 0.05, 0.0), (rx + 0.18, 0.0), (rx + 0.05, 0.2), (rx - 0.1, 0.22)], 0.025, yel,
              plane='XZ', bevel=0, loc=(0, 0, 0), rot=(a, 0, 0))
    # 발사관을 들어 올림 (오른쪽 위로)
    turn_new(before, Matrix.Diagonal(Vector((1.0, 1.4, 1.4, 1.0))))    # 굵게 (작게 봐도 통이 읽히게)
    turn_new(before, Matrix.Rotation(math.radians(TA), 4, 'Y'))
    u, w, dd = SP.facing(V_RKT)
    o = (0, 0, 0)
    fy, fr, fw = toon('fy', '#000', pal='fx_y'), toon('fr', '#000', pal='fx_r'), toon('fw', '#000', pal='fx_w')
    mz = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((1.02, 0, 0)), V_RKT)
    rt = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((rx - 0.05, 0, 0)), V_RKT)
    bk = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((-1.28, 0, 0)), V_RKT)
    # 줄무늬 꼬리: 포구 -> 로켓 꼬리, 빨강 / 크림 번갈아 (가운데로 갈수록 굵게)
    n = 4 if BOARD else 6
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0 = (mz[0] + (rt[0] - mz[0]) * t0, mz[1] + (rt[1] - mz[1]) * t0)
        p1 = (mz[0] + (rt[0] - mz[0]) * t1, mz[1] + (rt[1] - mz[1]) * t1)
        h0, h1 = 0.08 + 0.07 * t0, 0.08 + 0.07 * t1
        fxpoly([(p0[0], p0[1] + h0), (p1[0], p1[1] + h1), (p1[0], p1[1] - h1), (p0[0], p0[1] - h0)], o, V_RKT,
               fr if i % 2 == 0 else fw, push=-0.3, name='trail')
    # 뒤 불 (발사관 뒤로 뿜음)
    fxpoly(star(bk[0] - 0.12, bk[1], 0.34, 0.17, 7, seed=4, rot=0.3), o, V_RKT, fy, push=0.4, name='blast')
    fxpoly(star(bk[0] - 0.08, bk[1], 0.2, 0.1, 7, seed=5, rot=0.5), o, V_RKT, fr, push=0.35, name='blast')
    if BOARD:
        fxpoly(star(mz[0] + 0.08, mz[1], 0.3, 0.15, 8, seed=6), o, V_RKT, fy, push=0.5, name='flash')
    else:
        # WHAAM: 로켓 코 앞 큰 폭발 별 (노랑 -> 빨강 -> 크림 속)
        tip = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((rx + 1.25, 0, 0)), V_RKT)
        burst(o, V_RKT, 0.9, 0.5, 12, seed=31, push=1.6, cx=tip[0], cy=tip[1],
              layers=('fx_y', 'fx_r', 'fx_w'), k=0.6)


# ===================================================================== TNT 상자
V_TNT = (20, 32)


def _letter(ch, x0, z0, h, t, y, mat):
    """판 글자 (모난 막대). 왼쪽 아래 (x0, z0), 높이 h, 획 t, 면 y."""
    w = h * 0.72
    if ch == 'T':
        box((w, 0.03, t), (x0 + w / 2, y, z0 + h - t / 2), mat=mat, bevel=0)
        box((t, 0.03, h - t), (x0 + w / 2, y, z0 + (h - t) / 2), mat=mat, bevel=0)
    elif ch == 'N':
        box((t, 0.03, h), (x0 + t / 2, y, z0 + h / 2), mat=mat, bevel=0)
        box((t, 0.03, h), (x0 + w - t / 2, y, z0 + h / 2), mat=mat, bevel=0)
        L = math.hypot(w - t, h)
        ang = math.degrees(math.atan2(h, w - t))
        box((t * 1.1, 0.03, L), (x0 + w / 2, y, z0 + h / 2), rot=(0, -(90 - ang), 0), mat=mat, bevel=0)
    return w


def arm_tr_tnt():
    """나무 TNT 상자 (노랑 판 · 먹 모서리대 · 빨강 판 글자) + 위 다이너마이트 셋 + 불붙은 심지.
    카드 컷은 뒤에 벤데이 점 연기 구름 (폭발 별 아님), 판 컷은 심지 불씨만."""
    wood = toon('wood', '#f0c83a', pal='yellow')
    batt = toon('batt', '#111', pal='black', spec=0.3)
    red = toon('red', '#d03a2a', pal='red', spec=0.4)
    cream = toon('cream', '#eee', pal='cream', lift=0.1)
    seam = toon('seam', '#111', pal='fx_k')
    W, D, H = 1.3, 0.85, 0.85
    box((W, D, H), (0, 0, H / 2), mat=wood, bevel=0.015)
    # 판자 틈 (앞 · 옆 · 위)
    for z in (H / 3, 2 * H / 3):
        o = box((W - 0.06, 0.012, 0.018), (0, -D / 2 - 0.004, z), mat=seam, bevel=0); o['noline'] = True
        o = box((0.012, D - 0.06, 0.018), (W / 2 + 0.004, 0, z), mat=seam, bevel=0); o['noline'] = True
    for y in (-D / 6, D / 6):
        o = box((W - 0.06, 0.018, 0.012), (0, y, H + 0.004), mat=seam, bevel=0); o['noline'] = True
    # 모서리대 (먹, 세로 넷 + 위 테)
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2):
            box((0.1, 0.1, H + 0.02), (x, y, H / 2), mat=batt, bevel=0.01)
    for y in (-D / 2, D / 2):
        box((W, 0.1, 0.08), (0, y, H - 0.03), mat=batt, bevel=0.01)
    for x in (-W / 2, W / 2):
        box((0.1, D, 0.08), (x, 0, H - 0.03), mat=batt, bevel=0.01)
    # 앞 판 글자 TNT (빨강)
    h, t = 0.4, 0.1
    x = -0.46
    for ch in 'TNT':
        x += _letter(ch, x, 0.17, h, t, -D / 2 - 0.02, red) + 0.06
    # 위: 다이너마이트 셋 (빨강 막대, 크림 끝) 을 묶은 끈
    for i, (yy, zz) in enumerate(((-0.15, 0.0), (0.0, 0.0), (0.15, 0.0), (-0.075, 0.13), (0.075, 0.13))):
        loft([((-0.42, yy, H + 0.09 + zz), 0.07, 0.07), ((0.42, yy, H + 0.09 + zz), 0.07, 0.07)], red, n=10,
             smooth=True)
        cyl(0.07, 0.02, (0.43, yy, H + 0.09 + zz), axis='X', mat=cream, n=10)
    for xx in (-0.22, 0.22):
        loft([((xx - 0.03, 0, H + 0.15), 0.23, 0.17), ((xx + 0.03, 0, H + 0.15), 0.23, 0.17)], batt, n=10,
             smooth=True)
    # 심지: 가운데 막대 끝에서 굽어 올라감
    pts = [(0.44, 0.0, H + 0.22), (0.62, 0.0, H + 0.36), (0.6, 0.0, H + 0.6), (0.78, 0.0, H + 0.78)]
    for p, q in zip(pts, pts[1:]):
        limb(p, q, 0.02, 0.02, batt, n=6)
    tip = pts[-1]
    o = (0, 0, 0)
    fy, fr, fw = toon('fy', '#000', pal='fx_y'), toon('fr', '#000', pal='fx_r'), toon('fw', '#000', pal='fx_w')
    cx, cy = scr(tip, V_TNT)
    fxpoly(star(cx, cy, 0.34, 0.12, 9, seed=8, jit=0.35), o, V_TNT, fy, push=-0.4, name='spark')
    fxpoly(star(cx, cy, 0.17, 0.07, 7, seed=9, jit=0.3), o, V_TNT, fw, push=-0.45, name='spark')['noline'] = True
    if not BOARD:
        # 뒤: 벤데이 점 연기 구름 둘 (청 점) + 작은 빨강 불꽃 혀 몇
        fxpoly(cloud(0.1, 0.35, 1.0, 0.72, 9, seed=3, depth=0.25), o, V_TNT, toon('smoke', '#000', pal='fx_bd'),
               push=1.6, name='cloud')
        fxpoly(cloud(0.55, 0.95, 0.5, 0.36, 7, seed=5, depth=0.3), o, V_TNT, toon('smoke2', '#000', pal='fx_bd'),
               push=1.7, name='cloud')


# ===================================================================== 오토바이 (초퍼)
V_BK = (8, 14)


def arm_c_bikers():
    """초퍼 오토바이가 몸을 눕혀 돎: 길게 뻗은 앞 포크 · 빨강 물방울 탱크 (노랑 줄) · 쇠 엔진 · 먹 실루엣 탄 사람.
    카드 컷은 기운 노랑 만화 칸 + 속도선 + 배기 별, 판 컷은 배기 불만."""
    metal = toon('metal', '#c8ccd0', pal='metal', spec=0.7)
    red = toon('red', '#d03a2a', pal='red', spec=0.6)
    yel = toon('yel', '#f0c83a', pal='yellow', spec=0.3)
    tyre = toon('tyre', '#111', pal='black', spec=0.2)
    rider = toon('rider', '#111', pal='black', spec=0.35)
    jacket = toon('jacket', '#3a70b0', pal='blue', spec=0.5)
    helm = toon('helm', '#f0c83a', pal='yellow', spec=0.6)
    blue = rider
    lamp = glow('lamp', '#ffd040')
    before = _snap()
    # 바퀴: 뒤 굵게, 앞 가늘게 크게
    torus(0.3, 0.11, (-0.95, 0, 0.41), rot=(90, 0, 0), mat=tyre, n=24, m=8)
    annulus_f = [(-0.95 + math.cos(math.radians(a)) * 0.47, 0.41 + math.sin(math.radians(a)) * 0.47)
                 for a in range(20, 181, 16)]
    prism(annulus_f + [(x0 * 0.8 + (-0.95) * 0.2, z0 * 0.8 + 0.41 * 0.2) for x0, z0 in annulus_f[::-1]], 0.26,
          red, bevel=0.01)                                                                        # 뒤 흙받이 (빨강)
    cyl(0.2, 0.12, (-0.95, 0, 0.41), axis='Y', mat=metal, n=18)
    torus(0.33, 0.06, (1.3, 0, 0.39), rot=(90, 0, 0), mat=tyre, n=24, m=6)
    cyl(0.08, 0.08, (1.3, 0, 0.39), axis='Y', mat=metal, n=10)
    for k in range(8):
        a = math.radians(k * 22.5)
        o = limb((1.3, 0, 0.39), (1.3 + math.cos(a) * 0.28, 0, 0.39 + math.sin(a) * 0.28), 0.008, 0.008, metal, n=4)
        o['noline'] = True
    # 앞 포크 (길게 누운) · 핸들 (높이 솟은 손잡이) · 전조등
    for y in (-0.08, 0.08):
        limb((0.52, y, 1.02), (1.3, y, 0.39), 0.035, 0.03, metal, n=6, smooth=True)
    cyl(0.08, 0.16, (0.5, 0, 1.04), rot=(0, 40, 0), mat=metal, n=10)
    for s in (-1, 1):
        limb((0.48, 0.05 * s, 1.1), (0.42, 0.18 * s, 1.5), 0.022, 0.022, metal, n=6)
        limb((0.42, 0.18 * s, 1.5), (0.28, 0.36 * s, 1.52), 0.022, 0.022, metal, n=6)
        limb((0.28, 0.36 * s, 1.52), (0.16, 0.38 * s, 1.5), 0.034, 0.034, tyre, n=6)
    cyl(0.1, 0.1, (0.68, 0, 0.98), axis='X', mat=metal, n=14)
    cyl(0.085, 0.02, (0.74, 0, 0.98), axis='X', mat=lamp, n=14, smooth=False)
    # 뼈대 · 엔진 (쇠, V 자 실린더) · 탱크 · 안장 · 등받이 막대
    limb((0.5, 0, 1.0), (0.1, 0, 0.36), 0.04, 0.04, metal, n=6)
    limb((0.1, 0, 0.36), (-0.95, 0, 0.41), 0.035, 0.035, metal, n=6)
    limb((0.45, 0, 1.0), (-0.45, 0, 0.82), 0.035, 0.035, metal, n=6)
    chunk((-0.05, 0, 0.42), (0.42, 0.24, 0.26), metal, bevel=0.02)
    for a in (-28, 28):
        o0 = Vector((-0.05, 0, 0.5))
        dvec = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        p1 = o0 + dvec * 0.36
        cyl(0.11, 0.34, tuple((o0 + p1) / 2), rot=(0, a, 0), mat=metal, n=12)
        for k in range(3):
            q = o0 + dvec * (0.12 + 0.09 * k)
            cyl(0.14, 0.025, tuple(q), rot=(0, a, 0), mat=tyre, n=12, smooth=False)
    loft([((-0.2, 0, 0.88), 0.05, 0.05), ((0.0, 0, 0.95), 0.2, 0.16), ((0.3, 0, 1.0), 0.19, 0.16),
          ((0.5, 0, 1.02), 0.06, 0.06)], red, n=14, smooth=True)                                   # 물방울 탱크
    for s in (-1, 1):
        prism([(-0.05, 0.94), (0.38, 1.02), (0.44, 0.97), (0.0, 0.88)], 0.02, yel, y=0.17 * s, bevel=0)
    loft([((-0.75, 0, 0.82), 0.12, 0.04), ((-0.45, 0, 0.78), 0.17, 0.06), ((-0.15, 0, 0.84), 0.12, 0.05)], tyre,
         n=12, smooth=True)                                                                         # 안장
    limb((-0.8, 0, 0.82), (-0.88, 0, 1.38), 0.025, 0.025, metal, n=6)                              # 등받이 막대
    # 배기관 둘 (앞 -> 뒤로 길게, 카메라 쪽)
    for k, z in enumerate((0.3, 0.44)):
        limb((-0.05, -0.18, z + 0.12), (-0.3, -0.24, z), 0.04, 0.04, metal, n=8)
        limb((-0.3, -0.24, z), (-1.25, -0.26, z + 0.05 + 0.04 * k), 0.04, 0.05, metal, n=8)
    # 탄 사람: 먹 실루엣 (헬멧 · 몸 · 팔 뻗어 핸들), 청 바지 다리 앞으로
    limb((-0.42, 0, 0.92), (-0.36, 0, 1.38), 0.19, 0.17, jacket, n=10, smooth=True, sq=(1.0, 1.25))
    ball((-0.32, 0, 1.6), 0.16, helm)
    box((0.08, 0.22, 0.06), (-0.2, 0, 1.6), mat=yel, bevel=0.02)                                   # 고글
    for s in (-1, 1):
        limb((-0.33, 0.16 * s, 1.36), (-0.02, 0.3 * s, 1.36), 0.07, 0.06, jacket, n=8, smooth=True)
        limb((-0.02, 0.3 * s, 1.36), (0.16, 0.37 * s, 1.49), 0.06, 0.05, jacket, n=8, smooth=True)
        limb((-0.45, 0.12 * s, 0.9), (0.05, 0.18 * s, 0.86), 0.09, 0.08, blue, n=8, smooth=True)
        limb((0.05, 0.18 * s, 0.86), (0.35, 0.2 * s, 0.5), 0.075, 0.065, blue, n=8, smooth=True)
        chunk((0.4, 0.2 * s, 0.45), (0.18, 0.1, 0.1), tyre)
    # 몸을 눕힘 (돌기) + 조금 앞으로
    turn_new(before, Matrix.Rotation(math.radians(16), 4, 'X'))
    o = (0, 0, 0)
    fy, fr, fk = toon('fy', '#000', pal='fx_y'), toon('fr', '#000', pal='fx_r'), toon('fk', '#000', pal='fx_k')
    R16 = Matrix.Rotation(math.radians(16), 3, 'X')
    ex = scr(R16 @ Vector((-1.3, -0.26, 0.38)), V_BK)
    fxpoly(star(ex[0] - 0.12, ex[1], 0.3 if BOARD else 0.42, 0.14 if BOARD else 0.2, 8, seed=12, rot=0.2), o, V_BK,
           fy, push=-0.2 if BOARD else 0.6, name='exhaust')
    fxpoly(star(ex[0] - 0.08, ex[1], 0.17 if BOARD else 0.24, 0.08 if BOARD else 0.11, 7, seed=13), o, V_BK, fr,
           push=-0.25 if BOARD else 0.55, name='exhaust')
    if not BOARD:
        # 기운 노랑 만화 칸 (먹 테는 붓 선이 그림) + 왼쪽 속도선
        c, s_ = math.cos(math.radians(-7)), math.sin(math.radians(-7))
        pw, ph = 1.45, 1.05
        rect = [(-pw, -ph * 0.78), (pw, -ph * 0.78), (pw, ph), (-pw, ph)]
        fxpoly([(x * c - y * s_ + 0.05, x * s_ + y * c + 0.15) for x, y in rect], o, V_BK, fy, push=2.0, name='panel')
        speedlines(o, V_BK, [(-2.05, 0.95, -0.95, 0.06), (-2.2, 0.62, -1.15, 0.07), (-2.1, 0.25, -1.2, 0.07),
                             (-1.95, -0.08, -1.05, 0.05), (-2.25, 1.25, -1.0, 0.045)], push=1.2)


# ===================================================================== 거대 로봇
V_RB = (6, 30)


def arm_robot():
    """1950년대 양철 거대 로봇이 주먹을 내지름: 청 몸 (리벳 · 빨강 가슴판 · 노랑 계기), 아코디언 팔, 빨강 주먹.
    카드 컷은 뒤에 빨강 벤데이 점 원판 + 주먹 앞 작은 충격 별 + 움직임 선, 판 컷은 로봇만."""
    body = toon('body', '#3a70b0', pal='blue', spec=0.6)
    metal = toon('metal', '#c8ccd0', pal='metal', spec=0.7)
    red = toon('red', '#d03a2a', pal='red', spec=0.6)
    yel = toon('yel', '#f0c83a', pal='yellow', spec=0.4)
    blk = toon('blk', '#111', pal='black', spec=0.3)
    eye = glow('eye', '#ffd040')
    # 몸통: 통 (위 넓게) + 허리 + 골반
    loft([((0, 0, 1.0), 0.34, 0.3), ((0, 0, 1.15), 0.4, 0.34), ((0, 0, 1.55), 0.46, 0.38),
          ((0, 0, 1.72), 0.42, 0.34), ((0, 0, 1.78), 0.3, 0.24)], body, n=16, axis='Z', smooth=True)
    loft([((0, 0, 0.82), 0.3, 0.26), ((0, 0, 1.02), 0.32, 0.28)], metal, n=16, axis='Z', smooth=True)
    for z in (0.88, 0.95):
        loft([((0, 0, z), 0.325, 0.285), ((0, 0, z + 0.025), 0.325, 0.285)], blk, n=16, axis='Z', smooth=True)
    chunk((0, 0, 0.7), (0.62, 0.5, 0.22), body, top=(1.0, 1.0), bot=(0.85, 0.85), bevel=0.03)
    # 가슴판 (빨강, 앞 = +X) + 노랑 계기 둘 + 리벳
    hull([(0.4, -0.2, 1.22), (0.4, 0.2, 1.22), (0.43, -0.22, 1.55), (0.43, 0.22, 1.55),
          (0.34, -0.2, 1.22), (0.34, 0.2, 1.22), (0.37, -0.22, 1.55), (0.37, 0.22, 1.55)], red)
    for y in (-0.1, 0.1):
        cyl(0.065, 0.04, (0.44, y, 1.45), axis='X', mat=yel, n=12)
    for k in range(3):
        o = box((0.03, 0.07, 0.03), (0.43, -0.1 + 0.1 * k, 1.3), mat=blk, bevel=0); o['noline'] = True
    rivets((0.3, -0.36, 1.68), (0.3, 0.36, 1.68), 7, yel, r=0.025, axis='X')
    rivets((0.25, -0.3, 1.08), (0.25, 0.3, 1.08), 6, yel, r=0.022, axis='X')
    # 목 + 머리 (모난 통, 노랑 눈 · 먹 입살 · 귀 원통 · 안테나 빨강 공)
    cyl(0.12, 0.12, (0, 0, 1.84), mat=metal, n=12)
    chunk((0.02, 0, 2.08), (0.44, 0.46, 0.36), body, top=(0.86, 0.88), bevel=0.04)
    for y in (-0.11, 0.11):
        cyl(0.075, 0.05, (0.25, y, 2.12), axis='X', mat=eye, n=14)
        torus(0.08, 0.018, (0.26, y, 2.12), rot=(0, 90, 0), mat=metal, n=14, m=4)
    for k in range(4):
        o = box((0.02, 0.22, 0.022), (0.25, 0, 1.97 + 0.03 * k), mat=blk, bevel=0); o['noline'] = True
    for y in (-0.25, 0.25):
        cyl(0.08, 0.06, (0.02, y, 2.1), axis='Y', mat=red, n=12)
    limb((0.0, 0.0, 2.26), (-0.05, 0.0, 2.52), 0.015, 0.015, metal, n=5)
    ball((-0.05, 0, 2.55), 0.055, red)
    # 다리: 굵은 통 다리 (아코디언 무릎) + 큰 발, 앞다리 앞으로
    for s, fx in ((-1, 0.28), (1, -0.22)):
        y = 0.2 * s
        limb((0.0, y, 0.66), (fx * 0.6, y, 0.36), 0.13, 0.12, metal, n=12, smooth=True)
        for k in range(3):
            p = Vector((fx * 0.6, y, 0.36)) + (Vector((fx, y, 0.06)) - Vector((fx * 0.6, y, 0.36))) * (k / 3)
            loft([((p.x, p.y, p.z - 0.03), 0.14, 0.14), ((p.x, p.y, p.z + 0.03), 0.14, 0.14)], blk if k % 2 else metal,
                 n=12, axis='Z', smooth=True)
        chunk((fx + 0.1, y, 0.06), (0.42, 0.24, 0.12), body, top=(0.8, 0.9), bevel=0.02)
    # 어깨 공 · 아코디언 팔: 가까운 팔 (-Y) 은 앞으로 쭉 (주먹), 먼 팔은 뒤로 굽힘
    for s in (-1, 1):
        ball((0.0, 0.48 * s, 1.58), 0.14, metal)
    def accordion(p0, p1, r, n):
        p0, p1 = Vector(p0), Vector(p1)
        for k in range(n):
            a = p0 + (p1 - p0) * (k / n)
            b = p0 + (p1 - p0) * ((k + 1) / n)
            limb(tuple(a), tuple(b), r * (1.0 if k % 2 else 0.8), r * (0.8 if k % 2 else 1.0),
                 metal if k % 2 else body, n=12, smooth=True)
    accordion((0.05, -0.5, 1.56), (0.95, -0.55, 1.62), 0.11, 7)
    F = Vector((1.18, -0.56, 1.63))
    chunk(tuple(F), (0.34, 0.3, 0.32), red, bevel=0.06)                                     # 주먹
    for dz in (-0.08, 0.0, 0.08):
        o = box((0.03, 0.22, 0.02), (F.x + 0.172, F.y, F.z + dz), mat=blk, bevel=0); o['noline'] = True
    loft([((0.93, -0.56, 1.62), 0.15, 0.15), ((1.02, -0.56, 1.62), 0.15, 0.15)], yel, n=12, smooth=True)   # 손목 테
    accordion((-0.05, 0.5, 1.56), (-0.4, 0.55, 1.2), 0.1, 4)
    accordion((-0.4, 0.55, 1.2), (-0.15, 0.55, 0.92), 0.1, 3)
    chunk((-0.1, 0.55, 0.86), (0.22, 0.2, 0.22), red, bevel=0.05)
    o = (0, 0, 0)
    if not BOARD:
        fy, fk, fw = toon('fy', '#000', pal='fx_y'), toon('fk', '#000', pal='fx_k'), toon('fw', '#000', pal='fx_w')
        cx, cy = scr((0.05, 0, 1.45), V_RB)
        fxpoly(disc2(cx + 0.05, cy - 0.05, 1.12), o, V_RB, toon('dots', '#000', pal='fx_rd'), push=2.2, name='disc')
        fx_, fy_ = scr(tuple(F), V_RB)
        fxpoly(star(fx_ + 0.22, fy_, 0.42, 0.17, 9, seed=17, jit=0.3), o, V_RB, fy, push=0.4, name='pow')
        fxpoly(star(fx_ + 0.22, fy_, 0.22, 0.09, 7, seed=18, jit=0.3), o, V_RB, fw, push=0.35, name='pow')
        # 움직임 선: 주먹 뒤로 (팔 위아래)
        speedlines(o, V_RB, [(fx_ - 1.1, fy_ + 0.27, fx_ - 0.45, 0.04), (fx_ - 1.25, fy_ - 0.24, fx_ - 0.5, 0.045),
                             (fx_ - 0.95, fy_ + 0.42, fx_ - 0.5, 0.03)], push=-0.2)


WEAPONS = {
    'arm_a_bomber': (arm_a_bomber, V_JET, NAVY),
    'arm_su_gorilla': (arm_su_gorilla, V_GOR, NAVY),
    'arm_s_megaphone': (arm_s_megaphone, V_MEG, NAVY),
    'arm_rocket': (arm_rocket, V_RKT, NAVY),
    'arm_tr_tnt': (arm_tr_tnt, V_TNT, NAVY),
    'arm_c_bikers': (arm_c_bikers, V_BK, NAVY),
    'arm_robot': (arm_robot, V_RB, NAVY),
}
