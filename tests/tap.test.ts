import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { TAP, type TapMode } from '../src/data/tap';
import { LANES, makeTapWorld, stepTapWorld } from '../tools/showcase/pages/tap-scene';
import type { World } from '../src/sim/World';

const press = (x: number, y: number) => [{ t: 'press' as const, x, y }, { t: 'release' as const, x, y }];
const world = (m: TapMode | undefined, sec = 0): World => {
  const w = makeTapWorld(m, LANES, 5);
  for (let i = 0; i < sec / FIXED_DT; i++) stepTapWorld(w, []);
  return w;
};
const after = (w: World, sec: number) => {
  for (let i = 0; i < sec / FIXED_DT; i++) stepTapWorld(w, []);
};

describe('탭 시안 (data/tap.ts)', () => {
  it('꺼져 있으면 (게임 기본) 탭 뿌리가 없고 눌러도 판이 그대로', () => {
    const a = world(undefined, 3);
    const b = world(undefined, 3);
    stepTapWorld(a, press(180, 200));
    stepTapWorld(b, []);
    after(a, 3);
    after(b, 3);
    expect(a.chaos!.tapRoot).toBeNull();
    expect([a.kills, a.enemies.length, a.taps]).toEqual([b.kills, b.enemies.length, 0]);
  });

  it('톡톡: 누르면 이은 무기가 차례로 하나씩, 몰아 눌러도 상한까지만', () => {
    const w = world('pop', 3);
    const T = w.chaos!.tapRoot!;
    for (let k = 0; k < 6; k++) {
      stepTapWorld(w, press(180, 200));
      after(w, 0.15);
    }
    expect(T.presses).toBe(6);
    expect(T.opens).toBeGreaterThanOrEqual(2);
    expect(T.opens).toBeLessThanOrEqual(TAP.pop.tokens + 1);
  });

  it('모아서: 빈 칸이면 헛탭, 다 차면 셋이 한꺼번에 열리고 비워진다', () => {
    const w = world('gather');
    const T = w.chaos!.tapRoot!;
    stepTapWorld(w, press(180, 200));
    expect(T.presses).toBe(0);
    after(w, 5);
    expect(T.loaded()).toBe(TAP.slots);
    stepTapWorld(w, press(180, 200));
    expect(T.gauge).toBeLessThan(0.1);
    after(w, 0.5);
    expect(T.opens).toBe(TAP.slots);
  });

  it('집중: 누른 곳의 적만 노리고, 시간이 지나면 풀린다', () => {
    const w = world('rally', 4);
    const T = w.chaos!.tapRoot!;
    const e = w.enemies.find((q) => !q.dead && q.y > 60)!;
    stepTapWorld(w, press(e.x, e.y));
    const pool = w.enemies.filter((q) => !q.dead);
    const aim = T.filter(pool);
    expect(aim.length).toBeGreaterThan(0);
    expect(aim.every((q) => T.marked(q))).toBe(true);
    after(w, TAP.rally.ttl + 0.1);
    expect(T.spot).toBeNull();
    expect(T.opens).toBeLessThanOrEqual(TAP.rally.max);
  });
});
