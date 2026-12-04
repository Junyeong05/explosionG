"""c11 `gameicon` 후처리 (4차): 손그림 게임 아이템 아이콘 마감.

4차 (유저: "너무 입체입체") 에서 바꾼 것:
- 붓칠을 더 넓게 (쿠와하라 반지름 키움) -> 값 덩어리가 납작한 칠 면으로
- 칠한 어두운 가장자리: 실루엣 안쪽, 빛 반대쪽 (오른쪽 아래) 만 짙은 색으로 한 붓 (고른 외곽선 아님, 빛 쪽은 없음)
- 찍은 반짝: 가장 밝은 쇠 · 보석 점 한두 곳에 네 갈래 반짝 (손으로 찍은 하이라이트)
- 빛나는 심의 번짐 (bloom) 은 그대로 (게임 아이템의 빛)

두 컷 (환경변수 C11_CUT):
- 카드 (기본): 뒤에 둥근 어두운 원판 + 아이템 빛 색의 안개 (아이콘 칸 바탕), 원판 가장자리는 부드럽게 사라짐
- 판 (board): 원판 없이 대상 + 빛 기운 + 바짝 붙은 옅은 그늘 (어두운 판 위에서 뜨는 것은 아이템 자신의 빛)
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

HALO = np.array([0.012, 0.014, 0.022])
PAINT_R = 9       # 붓칠 (쿠와하라) 반지름, 1024 기준 화소
LUM = np.array([0.3, 0.55, 0.15])


def _box(a, r, ax):
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[ax] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax, dtype=np.float64)
    n = a.shape[ax]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
    lo = np.take(c, np.arange(0, n), axis=ax)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a, s):
    """가우스 근사 (상자 흐림 세 번)."""
    r = max(0, int(round((np.sqrt(4 * s * s + 1) - 1) / 2)))
    for _ in range(3):
        a = _box(_box(a, r, 0), r, 1)
    return a


def dilate(a, r):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    n = int(r) * 2 + 1
    return np.asarray(im.filter(ImageFilter.MaxFilter(n)), dtype=np.float32) / 255


def shift(a, dx, dy):
    return np.roll(np.roll(a, dy, 0), dx, 1)


def kuwahara(rgb, r):
    """붓칠 납작하게: 네 귀퉁이 상자 중 고른(분산 작은) 쪽 평균. 경계는 또렷하게 남음."""
    h = max(1, r // 2)
    lum = rgb @ np.array([0.3, 0.55, 0.15], dtype=np.float32)
    m = np.dstack([_box(_box(rgb[..., i], h, 0), h, 1) for i in range(3)])
    ml = _box(_box(lum, h, 0), h, 1)
    m2 = _box(_box(lum * lum, h, 0), h, 1)
    var = m2 - ml * ml
    best_v = None
    out = rgb.copy()
    for dx in (-h, h):
        for dy in (-h, h):
            v = shift(var, dx, dy)
            mm = shift(m, dx, dy)
            if best_v is None:
                best_v = v; out = mm
            else:
                take = v < best_v
                best_v = np.where(take, v, best_v)
                out = np.where(take[..., None], mm, out)
    return out


def sparkle(rgb, A, k, n=2):
    """가장 밝은 점 한두 곳에 네 갈래 반짝 (화소 좌표, 크기) 목록."""
    lum = (rgb @ LUM) * (A > 0.9)
    sat = rgb.max(-1) - rgb.min(-1)
    warm = np.clip((rgb[..., 0] - rgb[..., 2]) * 8 + 0.6, 0.15, 1.0)     # 쇠 · 금 반짝 쪽을 먼저 (빛 기운보다)
    score = blur(lum * (lum > 0.86) * (1.0 - 0.5 * sat) * warm, 3 * k)
    H, W = score.shape
    yy, xx = np.mgrid[0:H, 0:W]
    out = []
    for _ in range(n):
        i = int(np.argmax(score))
        y, x = divmod(i, W)
        if score[y, x] < 0.12:
            break
        out.append((x, y, float(score[y, x])))
        score = score * (((yy - y) ** 2 + (xx - x) ** 2) > (90 * k) ** 2)
    return out


def draw_star(H, W, pts, k):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for x, y, s in pts:
        L = (34 + 30 * min(s, 1.0)) * k
        w = 4.5 * k
        for dx, dy, f in ((1, 0, 1.0), (0, 1, 1.0), (0.7, 0.7, 0.45), (0.7, -0.7, 0.45)):
            l = L * f
            d.polygon([(x - dx * l, y - dy * l), (x - dy * w, y + dx * w), (x + dx * l, y + dy * l),
                       (x + dy * w, y - dx * w)], fill=255)
        d.ellipse((x - 5 * k, y - 5 * k, x + 5 * k, y + 5 * k), fill=255)
    a = np.asarray(im, np.float32) / 255
    return np.clip(blur(a, 1.2 * k) * 1.2, 0, 1)


def post(im):
    board = os.environ.get('C11_CUT') == 'board'
    a = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255
    H0, W0 = a.shape[:2]
    k = max(H0, W0) / 1024.0
    P = int(max(H0, W0) * (0.06 if board else 0.25))
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    H, W = a.shape[:2]
    A = a[..., 3]
    rgb = a[..., :3]
    # --- 붓칠: 투명한 곳은 가까운 색으로 채운 뒤 쿠와하라 두 번 (넓은 칠 면)
    fill = blur(rgb * A[..., None], 6 * k) / np.maximum(blur(A, 6 * k), 1e-3)[..., None]
    base = rgb * A[..., None] + fill * (1 - A[..., None])
    rgb = kuwahara(base, max(2, int(round(PAINT_R * k))))
    rgb = kuwahara(rgb, max(2, int(round(PAINT_R * 0.5 * k))))
    # --- 칠한 어두운 가장자리 (빛 반대쪽 안쪽만)
    Ab = blur(A, 3 * k)
    inner = np.clip((A - Ab) * 3.2, 0, 1) * A
    gy, gx = np.gradient(blur(A, 6 * k))
    nrm = np.sqrt(gx * gx + gy * gy) + 1e-6
    away = np.clip(((-gx / nrm) * 0.7 + (-gy / nrm) * 0.7) * 1.3, 0, 1)   # 바깥 방향이 오른쪽 아래
    dk = inner * (0.25 + 0.75 * away)
    lum = rgb @ LUM
    deep = rgb * np.array([0.32, 0.26, 0.42]) + np.array([0.02, 0.0, 0.05])
    rgb = rgb * (1 - dk[..., None] * 0.85) + deep * (dk[..., None] * 0.85)
    # --- 언샤프 (안쪽만) + 대비
    sm = blur(rgb * A[..., None], 2.2 * k) / np.maximum(blur(A, 2.2 * k), 1e-3)[..., None]
    rgb = np.clip(rgb + (rgb - sm) * 0.5 * A[..., None], 0, 1)
    rgb = np.clip(0.5 + (rgb - 0.5) * 1.08, 0, 1)
    # --- 번짐 원천: 밝고 (색이 짙거나 아주 하얀) 화소
    mx = rgb.max(-1); mn = rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    lum = rgb @ LUM
    src_k = np.clip((mx - 0.72) / 0.25, 0, 1) * np.clip(sat * 1.6 + (lum > 0.9) * 0.4, 0, 1)
    src = rgb * (src_k * A)[..., None]
    b1 = blur(src, 7 * k)
    b2 = blur(src, (18 if board else 30) * k)
    bloom = b1 * 0.7 + b2 * (0.75 if board else 0.95)
    rgb = 1 - (1 - rgb) * (1 - np.clip(bloom * 0.4, 0, 1))
    # --- 찍은 반짝
    st = draw_star(H, W, sparkle(rgb, A, k), k)
    # --- 뒤: 그늘 (판) / 원판 (카드)
    ga = np.clip(bloom.max(-1) * (1.2 if board else 1.4), 0, 0.85)
    gc = np.clip(bloom / np.maximum(bloom.max(-1, keepdims=True), 1e-3), 0, 1)
    if board:
        out_a = blur(dilate(A, 3 * k), 6 * k) * 0.55
        out_rgb = np.ones_like(rgb) * HALO[None, None, :]
    else:
        # 아이콘 칸 바탕: 대상 둘레 둥근 원판 (가운데 아이템 빛 색 안개 -> 가장자리 짙은 남색, 가장자리 또렷)
        ys, xs = np.nonzero(A > 0.5)
        cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        R = max(ys.max() - ys.min(), xs.max() - xs.min()) * 0.58
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2) / R
        # 원판 빛 색: 빛나는 심 색 (금 · 놋 반짝 색은 덜 셈 -> 램프는 푸른 연기 색, 원판은 주황 심 색)
        hue = np.arctan2(np.sqrt(3) * (rgb[..., 1] - rgb[..., 2]), 2 * rgb[..., 0] - rgb[..., 1] - rgb[..., 2])
        hue = np.degrees(hue) % 360
        goldish = ((hue > 28) & (hue < 60)).astype(np.float32)
        w8 = (src_k * A) ** 2 * (1 - 0.85 * goldish)
        tint = (rgb * w8[..., None]).sum((0, 1)) / max(w8.sum(), 1e-3)
        tint = tint / max(tint.max(), 1e-3)
        g = tint.mean()
        tint = np.clip(g + (tint - g) * 1.6, 0, 1)
        haze = np.clip(1 - d / 0.95, 0, 1) ** 1.4
        nz = blur(np.random.default_rng(3).random((H, W)).astype(np.float32), 16 * k)
        nz = (nz - nz.mean()) / (nz.std() + 1e-6)
        edge_c = np.array([0.045, 0.05, 0.085])
        plate = edge_c[None, None, :] * (1 - haze[..., None]) + (tint * 0.42)[None, None, :] * haze[..., None]
        plate = plate * (1 + 0.08 * nz[..., None])
        # 원판 가장자리 바로 안쪽: 빛 색이 아주 옅게 감도는 띠 (위 · 왼쪽만, 칠한 반사)
        ring = np.clip(1 - np.abs(d - 0.97) / 0.035, 0, 1)
        ang = np.clip(((xx - cx) * -0.6 + (yy - cy) * -0.8) / (d * R + 1e-3), 0, 1)
        plate = plate + (tint * 0.22)[None, None, :] * (ring * ang)[..., None]
        out_a = np.clip((1.02 - d) / 0.04, 0, 1) * 0.97
        out_rgb = plate
        sh_ = blur(dilate(A, 4 * k), 12 * k) * 0.55
        out_rgb = out_rgb * (1 - sh_[..., None]) + HALO[None, None, :] * sh_[..., None]
    na = ga + out_a * (1 - ga)
    out_rgb = (gc * ga[..., None] + out_rgb * (out_a * (1 - ga))[..., None]) / np.maximum(na, 1e-4)[..., None]
    out_a = na
    na = A + out_a * (1 - A)
    out_rgb = (rgb * A[..., None] + out_rgb * (out_a * (1 - A))[..., None]) / np.maximum(na, 1e-4)[..., None]
    out_rgb = out_rgb + st[..., None] * (1 - out_rgb) * 0.95
    na = np.maximum(na, st)
    out = np.dstack([np.clip(out_rgb, 0, 1), np.clip(na, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
