"""c10 `paint` 후처리: 물감 뭉개기(쿠와하라) · 빛 번짐(bloom) · 물체 색으로 물든 부드러운 빛 테."""
import numpy as np
from PIL import Image, ImageFilter


def _box(a, r):
    """a (H,W,C) 의 (2r+1)^2 상자 평균 — 적분 영상."""
    H, W = a.shape[:2]
    p = np.pad(a, ((r + 1, r), (r + 1, r), (0, 0)), mode='edge')
    s = p.cumsum(0).cumsum(1)
    k = 2 * r + 1
    return (s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]) / (k * k)


def kuwahara(pm, r):
    """pm: 미리 곱한 RGBA (H,W,4). 네 사분면 중 밝기 흩어짐이 가장 적은 곳의 평균."""
    H, W = pm.shape[:2]
    lum = (pm[..., :3] @ np.array([0.3, 0.59, 0.11]))[..., None]
    st = np.concatenate([pm, lum, lum * lum], axis=2)
    hr = r // 2
    m = _box(st, hr)
    best = None; bestv = None
    for dy in (-hr, hr):
        for dx in (-hr, hr):
            sh = np.roll(np.roll(m, dy, 0), dx, 1)
            v = sh[..., 5] - sh[..., 4] ** 2
            if best is None:
                best = sh[..., :4].copy(); bestv = v
            else:
                k = v < bestv
                best[k] = sh[..., :4][k]; bestv = np.where(k, v, bestv)
    return best


def _blur(a, s):
    """a (H,W) 0..1 float -> 가우스 흐림 (PIL, 16비트 정도 정밀도로 두 번 나눠)."""
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(s)), dtype=np.float32) / 255


SH = np.array([0.09, 0.15, 0.36])   # 그늘 물들임 (깊은 남청)
HI = np.array([1.0, 0.87, 0.64])    # 빛 물들임 (호박)


def grade(rgb):
    """한 가족 색 규칙: 그늘은 남청으로 가라앉히고 빛은 호박으로 데움 (소프트 라이트) + 채도 조금."""
    L = rgb @ np.array([0.3, 0.59, 0.11])
    t = np.clip(L, 0, 1)[..., None]
    gm = SH * (1 - t) ** 1.2 + HI * (1 - (1 - t) ** 1.2)
    sl = (1 - 2 * gm) * rgb * rgb + 2 * gm * rgb
    rgb = rgb * 0.35 + sl * 0.65
    L2 = (rgb @ np.array([0.3, 0.59, 0.11]))[..., None]
    rgb = L2 + (rgb - L2) * 1.08
    # 살짝 S 곡선
    rgb = np.clip(rgb, 0, 1)
    rgb = rgb + (rgb - rgb * rgb) * (rgb - 0.5) * 0.6
    return np.clip(rgb, 0, 1)


def post(im):
    W0, H0 = im.size
    pad = 80
    big = Image.new('RGBA', (W0 + 2 * pad, H0 + 2 * pad), (0, 0, 0, 0))
    big.paste(im, (pad, pad))
    a = np.asarray(big, dtype=np.float32) / 255
    al = a[..., 3:4]
    pm = np.concatenate([a[..., :3] * al, al], axis=2)
    pm = kuwahara(pm, 8)
    al = pm[..., 3:4]
    rgb = np.where(al > 1e-3, pm[..., :3] / np.maximum(al, 1e-3), 0)
    rgb = grade(rgb)
    # 빛 번짐: 밝은 곳만
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    br = np.clip((lum - 0.68) / 0.32, 0, 1) * al[..., 0]
    bloom = np.zeros_like(rgb); ba = np.zeros_like(lum)
    for s, w in ((10, 0.4), (34, 0.45)):
        bb = _blur(br, s)
        for c in range(3):
            bloom[..., c] += _blur(rgb[..., c] * br, s) * w
        ba += bb * w
    # 빛 테: 물체 색을 밝혀 부드럽게 두름 (어두운 판에서 떠 보이게)
    A = al[..., 0]
    ha = _blur(A, 9)
    hc = np.stack([_blur(rgb[..., c] * A, 14) for c in range(3)], -1) / np.maximum(_blur(A, 14), 1e-3)[..., None]
    hc = hc * 0.45 + np.array([1.0, 0.95, 0.84]) * 0.55
    halo_a = np.clip(ha * 0.75, 0, 0.75)
    # 합치기: 빛 테 위에 물체, 그 위에 번짐(더하기)
    out_a = A + halo_a * (1 - A)
    out_rgb = (rgb * A[..., None] + hc * (halo_a * (1 - A))[..., None]) / np.maximum(out_a, 1e-3)[..., None]
    # 번짐은 더하기 (밖으로 번진 만큼 알파도)
    bcol = bloom / np.maximum(ba, 1e-3)[..., None]
    bstr = np.clip(ba, 0, 1)
    out_rgb = out_rgb * out_a[..., None] + bcol * bstr[..., None] * 0.6
    out_a = np.clip(out_a + bstr * 0.6 * (1 - out_a), 0, 1)
    # 아주 옅은 번짐 꼬리는 잘라 (자르기 상자가 커지지 않게)
    cut = np.clip((out_a - 0.05) / 0.95, 0, 1)
    out_rgb = out_rgb * (cut / np.maximum(out_a, 1e-3))[..., None]
    out_a = cut
    out_rgb = np.clip(out_rgb / np.maximum(out_a, 1e-3)[..., None], 0, 1)
    o = np.concatenate([out_rgb, out_a[..., None]], -1)
    return Image.fromarray((o * 255 + 0.5).astype(np.uint8), 'RGBA')
