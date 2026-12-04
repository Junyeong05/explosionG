"""c10 lowpoly 샘플: 분쇄 트랙터 · 기관차 (돌격) · 폭격기 (공중).

같은 모델을 쓰되 둥근 것의 면 수를 줄여(원기둥 · 관 · 고리) 깎은 면이 크게 보이게 만든다.
"""
import contextlib
import rig, weapons, weapons_a
from rig import NAVY

def _cyl(r, h, *a, n=10, **kw):
    return rig.cyl(r, h, *a, n=max(6, int(round(n * 0.6))), **kw)

def _loft(secs, *a, n=8, **kw):
    return rig.loft(secs, *a, n=max(6, int(round(n * 0.75))), **kw)

def _torus(R, r, *a, n=8, m=5, **kw):
    return rig.torus(R, r, *a, n=max(8, int(round(n * 0.6))), m=4, **kw)

@contextlib.contextmanager
def _lowres(*mods):
    old = []
    for md in mods:
        for k, f in (('cyl', _cyl), ('loft', _loft), ('torus', _torus)):
            if hasattr(md, k):
                old.append((md, k, getattr(md, k)))
                setattr(md, k, f)
    try:
        yield
    finally:
        for md, k, f in old:
            setattr(md, k, f)

def arm_c_tractor():
    with _lowres(weapons_a):
        weapons_a.arm_c_tractor()

def arm_train():
    with _lowres(weapons):
        weapons.arm_train()

def arm_a_bomber():
    with _lowres(weapons):
        weapons.arm_a_bomber()

WEAPONS = {
    'arm_c_tractor': (arm_c_tractor, (8, 16), NAVY),
    'arm_train': (arm_train, (8, 16), NAVY),
    'arm_a_bomber': (arm_a_bomber, (38, 40), NAVY),
}
