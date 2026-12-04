"""ink 후처리: 알파를 불려 굵은 먹 외곽선 + 그 바깥 바랜 종이색 테 (어두운 판에서 떨어져 보이게)."""
from PIL import Image, ImageFilter

INK = (13, 11, 10)
PAPER = (196, 184, 152)
K_INK = 0.022     # 먹선 굵기 / 긴 변
K_PAPER = 0.017   # 종이 테 굵기 / 긴 변

def _grow(a, r):
    return a.filter(ImageFilter.GaussianBlur(r * 0.55)).point(lambda v: 255 if v > 5 else 0)

def post(im):
    w, h = im.size
    L = max(w, h)
    r1 = max(3, int(L * K_INK)); r2 = max(2, int(L * K_PAPER))
    pad = (r1 + r2) * 2
    a = Image.new('L', (w + pad * 2, h + pad * 2), 0)
    a.paste(im.split()[3].point(lambda v: 255 if v > 100 else 0), (pad, pad))
    ink = _grow(a, r1)
    paper = _grow(ink, r2)
    soft = lambda m: m.filter(ImageFilter.GaussianBlur(1.0))
    out = Image.new('RGBA', a.size, PAPER + (0,))
    out.putalpha(soft(paper).point(lambda v: int(v * 0.9)))
    il = Image.new('RGBA', a.size, INK + (0,)); il.putalpha(soft(ink))
    out.alpha_composite(il)
    src = Image.new('RGBA', a.size, (0, 0, 0, 0)); src.paste(im, (pad, pad))
    out.alpha_composite(src)
    return out
