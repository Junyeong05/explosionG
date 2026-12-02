import { describe, expect, it } from 'vitest';
import { ARMS } from '../src/data/chaos';
import { IDENT } from '../src/data/fix-ident';
import { fuseId } from '../src/data/combineV4';
import { WEAPON_PALETTE, WeaponColors, identBase, identMark } from '../src/render/weaponColors';
import { shade } from '../src/render/palette';
import type { World } from '../src/sim/World';
import { sandbox, stepFor } from './helpers';

/** 개선 ident2: 그리기만 바꾼다 — 같은 색 무기의 무늬 규칙 · 판 결과 그대로 */
function arena(weapons: string[], fuse: [string, string][] = [], olds: string[] = []): World {
  const w = sandbox({ rules: { chaos: true }, olds });
  (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
  for (const id of weapons) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  for (const [a, b] of fuse) expect(w.chaos!.fuse4(a, b)).toBe(true);
  return w;
}

function paint(w: World, wc = new WeaponColors()): { wc: WeaponColors; roots: string[] } {
  const c = w.chaos!;
  wc.update(c);
  wc.identFix(c);
  wc.ident2Mark();
  return { wc, roots: c.owned().filter((id) => ARMS[id].cat !== 'passive' && c.rootOf(id) === id) };
}

/** 봇 엔드리스 판 (씨앗 3) 무기 열여섯: 몸 15, 팔레트 11 */
const B16 = ['arm_a_moon', 'arm_pistol', 'arm_g_spread', 'arm_flamer', 'arm_c_ambulance', 'arm_archer', 'arm_glauncher', 'arm_sw_ladybug', 'arm_tornado', 'arm_whale', 'arm_bomb', 'arm_mine', 'arm_zap', 'arm_flame', 'arm_snipe', 'arm_slash'];

describe('개선 ident2: 같은 색 무기에 무늬', () => {
  it('무기 16: 나중에 그 색을 받은 몸만 무늬, 색은 눈으로 같고 (색 · 무늬) 짝은 모두 다르다', () => {
    const w = arena(B16, [['arm_a_moon', 'arm_pistol']]);
    const { wc, roots } = paint(w);
    expect(roots.length).toBeGreaterThan(WEAPON_PALETTE.length);
    const seen = new Set<string>();
    let marked = 0;
    for (const r of roots) {
      const col = wc.of(r)!;
      const base = identBase(col);
      expect(WEAPON_PALETTE).toContain(base);
      // 한 채널 2 단위 안 (눈으로 같은 색)
      const d = [16, 8, 0].map((sh) => Math.abs(((parseInt(col.slice(1), 16) >> sh) & 255) - ((parseInt(base.slice(1), 16) >> sh) & 255)));
      expect(Math.max(...d)).toBeLessThanOrEqual(2);
      const key = `${base}|${identMark(col)}`;
      expect(seen.has(key), `${r} ${key}`).toBe(false);
      seen.add(key);
      if (identMark(col)) marked++;
    }
    expect(marked).toBe(roots.length - new Set(roots.map((r) => identBase(wc.of(r)!))).size);
    expect(marked).toBeGreaterThan(0);
  });

  it('터짐 불똥 색 (× bitsShade) 에도 무늬가 실리고, 본디 색 불똥은 무늬 없음', () => {
    const w = arena(B16, [['arm_a_moon', 'arm_pistol']]);
    const { wc, roots } = paint(w);
    for (const r of roots) {
      const col = wc.of(r)!;
      expect(identMark(shade(col, IDENT.bitsShade))).toBe(identMark(col));
      expect(identMark(shade(identBase(col), IDENT.bitsShade))).toBe(0);
    }
  });

  it('무기 11 이하는 무늬 없음, 다시 불러도 색이 그대로', () => {
    const w = arena(B16.slice(0, 12), [['arm_a_moon', 'arm_pistol']]);
    const wc = new WeaponColors();
    const { roots } = paint(w, wc);
    expect(roots.every((r) => identMark(wc.of(r)!) === 0)).toBe(true);
    const w2 = arena(B16, [['arm_a_moon', 'arm_pistol']]);
    const wc2 = new WeaponColors();
    const first = paint(w2, wc2).roots.map((r) => wc2.of(r));
    for (let k = 0; k < 4; k++) paint(w2, wc2);
    expect(paint(w2, wc2).roots.map((r) => wc2.of(r))).toEqual(first);
  });
});

describe('개선 ident2: 판 결과는 전 (olds ident2) 과 같다', () => {
  it('무기 열여섯 · 레벨 업 카드 · 새 무기 · 합성 카드: 피해 · 처치 같음', () => {
    const run = (olds: string[]) => {
      const w = arena(B16, [['arm_a_moon', 'arm_pistol']], olds);
      w.chaos!.fusion.drama = true;
      w.chaos!.fusion.v5 = true;
      for (let i = 0; i < 24; i++) w.spawnEnemy('normal', 30 + (i % 12) * 27, 120 + Math.floor(i / 12) * 60, 20);
      const pick = (id: string) => {
        const a = w as unknown as { offer: unknown; phase: string };
        a.offer = { kind: 'level', choices: [id] };
        a.phase = 'choosing';
        stepFor(w, 0.5, [{ t: 'choose', index: 0 }]);
      };
      stepFor(w, 2);
      pick('arm_whale');
      pick('arm_rocket');
      expect(w.chaos!.applyFuse(fuseId('arm_flamer', 'arm_tornado'))).toBe(true);
      stepFor(w, 4);
      let dmg = 0;
      for (const v of w.chaos!.dmgBy.values()) dmg += v;
      return { kills: w.kills, dmg: Math.round(dmg), lv: w.augments.stacks('arm_whale') };
    };
    expect(run([])).toEqual(run(['ident2']));
  });
});
