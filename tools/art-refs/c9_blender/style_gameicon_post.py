"""c11 `gameicon` 후처리: 게임 아이템 아이콘 마감.

- 빛나는 심의 번짐 (bloom): 밝고 짙은 색 화소를 두 번 흐려 안쪽엔 더하고, 바깥엔 기운(aura) 으로 깖
- 뒤의 부드러운 검은 후광 (dark halo): 판(#1a1d25) 위에서 실루엣을 떼어 냄. 고른 테가 아니라 흐린 그림자
- 또렷하게: 가벼운 언샤프 + 대비 곡선 (밝은 곳은 더 밝게, 그늘은 더 깊게)
"""
import numpy as np
from PIL import Image, ImageFilter

HALO = np.array([0.012, 0.014, 0.022])
HALO_K = 0.8
PAINT_R = 6       # 붓칠 (쿠와하라) 반지름, 1024 기준 화소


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


def post(im):
    a = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255
    H0, W0 = a.shape[:2]
    k = max(H0, W0) / 1024.0
    P = int(max(H0, W0) * 0.06)
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    A = a[..., 3]
    rgb = a[..., :3]
    # --- 붓칠: 투명한 곳은 가까운 색으로 채운 뒤 쿠와하라 (실루엣 가장자리가 검게 먹히지 않게)
    fill = blur(rgb * A[..., None], 6 * k) / np.maximum(blur(A, 6 * k), 1e-3)[..., None]
    base = rgb * A[..., None] + fill * (1 - A[..., None])
    rgb = kuwahara(base, max(2, int(round(PAINT_R * k))))
    # --- 언샤프 (안쪽만) + 대비
    sm = blur(rgb * A[..., None], 2.2 * k) / np.maximum(blur(A, 2.2 * k), 1e-3)[..., None]
    rgb = np.clip(rgb + (rgb - sm) * 0.55 * A[..., None], 0, 1)
    rgb = np.clip(0.5 + (rgb - 0.5) * 1.06, 0, 1)
    # --- 번짐 원천: 밝고 (색이 짙거나 아주 하얀) 화소
    mx = rgb.max(-1); mn = rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    lum = rgb @ np.array([0.3, 0.55, 0.15])
    src_k = np.clip((mx - 0.72) / 0.25, 0, 1) * np.clip(sat * 1.6 + (lum > 0.9) * 0.4, 0, 1)
    src = rgb * (src_k * A)[..., None]
    b1 = blur(src, 7 * k)
    b2 = blur(src, 26 * k)
    bloom = b1 * 0.7 + b2 * 0.9
    # 안쪽: 스크린으로 더함
    rgb = 1 - (1 - rgb) * (1 - np.clip(bloom * 0.4, 0, 1))
    # --- 뒤 후광
    halo = blur(dilate(A, 4 * k), 12 * k) * HALO_K
    # 바깥 기운 (번짐 색) 알파
    ga = np.clip(bloom.max(-1) * 1.4, 0, 0.9)
    # 합치기: 후광 -> 기운 -> 그림
    out_a = halo
    out_rgb = np.ones_like(rgb) * HALO[None, None, :]
    gc = np.clip(bloom / np.maximum(bloom.max(-1, keepdims=True), 1e-3), 0, 1)
    na = ga + out_a * (1 - ga)
    out_rgb = (gc * ga[..., None] + out_rgb * (out_a * (1 - ga))[..., None]) / np.maximum(na, 1e-4)[..., None]
    out_a = na
    na = A + out_a * (1 - A)
    out_rgb = (rgb * A[..., None] + out_rgb * (out_a * (1 - A))[..., None]) / np.maximum(na, 1e-4)[..., None]
    out = np.dstack([np.clip(out_rgb, 0, 1), np.clip(na, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
