"""mech 후처리: 가는 어두운 외곽선 바깥에 가는 차가운 강철색 테 (판에서 떨어져 보이게)."""
from PIL import Image, ImageFilter

RIM = (150, 162, 174)
K_RIM = 0.010

def post(im):
    w, h = im.size
    r = max(2, int(max(w, h) * K_RIM))
    pad = r * 3
    a = Image.new('L', (w + pad * 2, h + pad * 2), 0)
    a.paste(im.split()[3].point(lambda v: 255 if v > 100 else 0), (pad, pad))
    g = a.filter(ImageFilter.GaussianBlur(r * 0.55)).point(lambda v: 255 if v > 5 else 0)
    g = g.filter(ImageFilter.GaussianBlur(0.8))
    out = Image.new('RGBA', a.size, RIM + (0,))
    out.putalpha(g.point(lambda v: int(v * 0.85)))
    src = Image.new('RGBA', a.size, (0, 0, 0, 0)); src.paste(im, (pad, pad))
    out.alpha_composite(src)
    return out
