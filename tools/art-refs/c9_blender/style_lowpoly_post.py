"""lowpoly 후처리: 외곽선 대신 아주 옅은 차가운 뒤빛 번짐 (판에서 떨어져 보이게, 스티커 테가 아니게)."""
from PIL import Image, ImageFilter

GLOW = (150, 186, 230)

def post(im):
    w, h = im.size
    r = max(3, int(max(w, h) * 0.012))
    pad = r * 4
    a = Image.new('L', (w + pad * 2, h + pad * 2), 0)
    a.paste(im.split()[3].point(lambda v: 255 if v > 100 else 0), (pad, pad))
    g = a.filter(ImageFilter.GaussianBlur(r * 0.5)).point(lambda v: 255 if v > 4 else 0)
    g = g.filter(ImageFilter.GaussianBlur(r * 0.45))
    out = Image.new('RGBA', a.size, GLOW + (0,))
    out.putalpha(g.point(lambda v: int(v * 0.55)))
    src = Image.new('RGBA', a.size, (0, 0, 0, 0)); src.paste(im, (pad, pad))
    out.alpha_composite(src)
    return out
