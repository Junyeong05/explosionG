import { describe, expect, it } from 'vitest';
import { ARMS } from '../src/data/chaos';
import { V4D } from '../src/data/combineV4';
import { EARLY_TAIL, RAMP, earlyHp } from '../src/data/fix-early';
import { FUSEJ } from '../src/data/fix-fusej';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 개선 early · fusej (12-06, data/fix-early.ts · fix-fusej.ts) */
const make = (olds: string[] = []) =>
  new World({ seed: 3, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });

describe('개선 early', () => {
  it('새 무기는 Lv1 · 2 가 약하고 Lv3 부터 그대로', () => {
    const id = 'arm_pistol';
    const ratio = (L: number) => {
      const [a, b] = [make(), make(['early'])];
      for (const w of [a, b]) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
      return a.chaos!.dmgMul(ARMS[id]) / b.chaos!.dmgMul(ARMS[id]);
    };
    expect(ratio(1)).toBeCloseTo(RAMP[1], 6);
    expect(ratio(2)).toBeCloseTo(RAMP[2], 6);
    expect(ratio(3)).toBeCloseTo(1, 6);
  });

  it('웨이브별 적 체력 배율 (표 끝 뒤는 꼬리값)', () => {
    for (const wave of [1, 5, 12, 30]) {
      const [a, b] = [make(), make(['early'])];
      for (const w of [a, b]) w.wave = wave;
      expect(a.spawnEnemy('normal', 100, 100)!.maxHp / b.spawnEnemy('normal', 100, 100)!.maxHp).toBeCloseTo(earlyHp(wave), 6);
    }
    expect(earlyHp(99)).toBe(EARLY_TAIL);
  });
});

describe('개선 fusej', () => {
  it('극적 반응 배율이 낮아진다 (꼬리표 fusej 면 예전)', () => {
    expect(make().chaos!.fusion.dReact).toBe(FUSEJ.react);
    expect(make(['fusej']).chaos!.fusion.dReact).toBe(V4D.react);
  });
});
