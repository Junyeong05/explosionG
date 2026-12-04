"""다크 고딕 후처리: 불씨 (눈 · 심지) 둘레에 붉은 번짐 — 어두운 그림 속 불씨 하나가 작은 크기에서도 보이게."""
from PIL import Image, ImageFilter, ImageChops


def post(im):
    r, g, b, a = im.split()
    # 불씨 색 (붉고 밝은 화소) 만 뽑기
    hot = Image.eval(ImageChops.subtract(r, b), lambda v: 255 if v > 110 else 0)
    hot = ImageChops.multiply(hot, Image.eval(r, lambda v: 255 if v > 170 else 0))
    W = max(im.size)
    glow = hot.filter(ImageFilter.GaussianBlur(W * 0.014))
    glow = Image.eval(glow, lambda v: min(255, v * 3))
    col = Image.new('RGBA', im.size, (226, 84, 40, 0))
    col.putalpha(Image.eval(glow, lambda v: int(v * 0.8)))
    base = Image.new('RGBA', im.size, (0, 0, 0, 0))
    base.alpha_composite(col)
    base.alpha_composite(im)
    # 그림 위에도 살짝 (빛이 번져 나온 듯)
    over = Image.new('RGBA', im.size, (240, 120, 60, 0))
    over.putalpha(Image.eval(glow, lambda v: int(v * 0.35)))
    base.alpha_composite(over)
    return base
