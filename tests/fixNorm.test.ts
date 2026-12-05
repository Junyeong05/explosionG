import { describe, expect, it } from 'vitest';
import { ARMS } from '../src/data/chaos';
import { GROW, NORM } from '../src/data/fix-norm';
import { UNIT } from '../src/data/fix-unit';
import { UNITW } from '../src/data/fix-unitw';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 개선 unit · norm (12-05, data/fix-unit.ts · fix-norm.ts) */
const make = (olds: string[] = [], chaos = true) =>
  new World({ seed: 3, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos }, recordEvents: false, fuseRule: 'now', olds });

describe('개선 unit: 피해 단위', () => {
  it('도파민 모드는 기본 피해와 적 체력이 같은 배율 (꼬리표 unit 이면 예전)', () => {
    const a = make();
    const b = make(['unit']);
    expect(a.stats.tapDamage).toBeCloseTo(b.stats.tapDamage * UNIT.mul, 6);
    expect(a.spawnEnemy('normal', 100, 100)!.maxHp).toBeCloseTo(b.spawnEnemy('normal', 100, 100)!.maxHp * UNIT.mul, 6);
  });

  it('다른 모드는 그대로', () => {
    expect(make([], false).stats.tapDamage).toBeCloseTo(make(['unit'], false).stats.tapDamage, 6);
  });
});

describe('개선 unitw: 웨이브마다 단위', () => {
  it('웨이브 w 에서 피해 단위와 새 적 체력이 g^(w-1) 배 (꼬리표 unitw 면 그대로)', () => {
    const [a, b] = [make(), make(['unitw'])];
    for (const w of [a, b]) {
      w.wave = 9;
      (w as unknown as { recomputeStats(): void }).recomputeStats();
    }
    const k = UNITW.g ** 8;
    expect(a.stats.tapDamage).toBeCloseTo(b.stats.tapDamage * k, 6);
    expect(a.spawnEnemy('normal', 100, 100)!.maxHp).toBeCloseTo(b.spawnEnemy('normal', 100, 100)!.maxHp * k, 6);
  });

  it('웨이브 1 은 그대로', () => {
    expect(make().stats.tapDamage).toBeCloseTo(make(['unitw']).stats.tapDamage, 6);
  });
});

describe('개선 norm: 무기 딜 고르기', () => {
  it('표의 배율이 무기 피해 배율에 곱해진다 (Lv3 은 성장 고르기 없이)', () => {
    const id = 'arm_th_volley';
    const [a, b] = [make(), make(['norm'])];
    for (const w of [a, b]) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
    expect(a.chaos!.dmgMul(ARMS[id])).toBeCloseTo(b.chaos!.dmgMul(ARMS[id]) * NORM[id], 6);
  });

  it('성장 고르기: Lv5 / Lv1 이 GROW² 만큼 바뀐다', () => {
    const id = Object.keys(GROW)[0];
    const ratio = (olds: string[]) => {
      const w = make(olds);
      w.augments.acquire(id, w);
      const d1 = w.chaos!.dmgMul(ARMS[id]);
      for (let i = 0; i < 4; i++) w.augments.acquire(id, w);
      return w.chaos!.dmgMul(ARMS[id]) / d1;
    };
    expect(ratio([])).toBeCloseTo(ratio(['norm']) * GROW[id] ** 2, 5);
  });

  it('배율은 ×2 를 넘지 않고, 합성 레시피 무기는 표에 없다', () => {
    for (const [k, v] of Object.entries(NORM)) {
      expect(v, k).toBeLessThanOrEqual(2);
      expect(ARMS[k]?.fusion, k).toBeFalsy();
    }
  });
});
