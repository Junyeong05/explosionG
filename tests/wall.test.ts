import { describe, expect, it } from 'vitest';
import { BALANCE, FIXED_DT } from '../src/data/balance';
import { ARMS } from '../src/data/chaos';
import { WALL, WALL_ONLY, WALL_UP } from '../src/data/wall';
import type { World } from '../src/sim/World';
import { sandbox, stepFor } from './helpers';

/** 벽 (12-01, RunConfig.wall · data/wall.ts): 목숨 대신 벽 체력, 닿은 적은 벽에 붙어 친다 */
function wallWorld(wall = true): World {
  const w = sandbox({ rules: { chaos: true }, wall });
  (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
  return w;
}
const L = BALANCE.field.defenseLineY;

describe('벽', () => {
  it('벽 체력으로 시작하고, 닿은 적은 사라지지 않고 붙어서 친다', () => {
    const w = wallWorld();
    expect(w.stats.maxLife).toBe(WALL.hp);
    expect(w.life).toBe(WALL.hp);
    const e = w.spawnEnemy('normal', 200, L - 20)!;
    stepFor(w, 2.5);
    expect(e.dead).toBe(false);
    expect(e.atWall).toBe(true);
    expect(e.y).toBeLessThan(L);
    expect(w.life).toBeLessThan(WALL.hp);
    expect(WALL.hp - w.life).toBeGreaterThanOrEqual(WALL.perLeak);
  });

  it('벽이 꺼진 판은 예전처럼 닿으면 목숨 −1 이고 적은 사라진다', () => {
    const w = wallWorld(false);
    const e = w.spawnEnemy('normal', 200, L - 5)!;
    stepFor(w, 1);
    expect(e.dead).toBe(true);
    expect(w.life).toBe(BALANCE.life.start - 1);
  });

  it('위로 세게 밀리면 벽에서 떨어진다', () => {
    const w = wallWorld();
    const e = w.spawnEnemy('normal', 200, L - 20)!;
    stepFor(w, 2);
    expect(e.atWall).toBe(true);
    e.ky = -200;
    w.step(FIXED_DT);
    expect(e.atWall).toBe(false);
  });

  it('두꺼운 벽은 받는 피해를 줄이고, 가시 박기는 친 적을 다치게 한다', () => {
    const plain = wallWorld();
    plain.spawnEnemy('normal', 200, L - 20);
    stepFor(plain, 3);
    const lostPlain = WALL.hp - plain.life;

    const w = wallWorld();
    for (let i = 0; i < 3; i++) w.augments.acquire('arm_wl_brace', w);
    for (let i = 0; i < 3; i++) w.augments.acquire('arm_wl_thorn', w);
    const e = w.spawnEnemy('normal', 200, L - 20)!;
    e.hp = e.maxHp = 1e6;
    stepFor(w, 3);
    const lost = w.stats.maxLife - w.life;
    expect(lost).toBeLessThan(lostPlain);
    expect(lost).toBeCloseTo(lostPlain * Math.pow(1 - WALL_UP.bracePer, 3), 0);
    expect(e.hp).toBeLessThan(e.maxHp);
  });

  it('벽 보강은 최대 체력을 늘리고 늘어난 만큼 채운다, 벽 수리는 차오른다', () => {
    const w = wallWorld();
    w.life = 50;
    w.augments.acquire('arm_wl_hp', w);
    w.step(FIXED_DT);
    expect(w.stats.maxLife).toBe(Math.round(WALL.hp * (1 + WALL_UP.hpPer)));
    expect(w.life).toBe(50 + w.stats.maxLife - WALL.hp);
    w.augments.acquire('arm_wl_mend', w);
    const before = w.life;
    stepFor(w, 2);
    expect(w.life).toBeGreaterThan(before + 0.5);
  });

  it('방벽 · 벽 강화 카드는 벽 켠 판에서만 뜬다', () => {
    const seen = (wall: boolean) => {
      const ids = new Set<string>();
      for (let s = 1; s <= 40; s++) {
        const w = sandbox({ seed: s, rules: { chaos: true }, wall });
        (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
        w.augments.acquire('arm_pistol', w);
        for (let k = 0; k < 6; k++) for (const id of w.chaos!.roll('level')) ids.add(id);
      }
      return [...ids].filter((id) => WALL_ONLY.has(id));
    };
    expect(seen(false)).toHaveLength(0);
    expect(seen(true).length).toBeGreaterThan(0);
  });

  it('방벽 무기는 방벽 갈래이고 벽 앞 적을 친다', () => {
    for (const id of ['arm_wa_wire', 'arm_wa_mines', 'arm_wa_shield']) {
      expect(ARMS[id].cat).toBe('wall');
      const w = wallWorld();
      w.augments.acquire(id, w);
      const e = w.spawnEnemy('normal', 200, L - 30)!;
      e.hp = e.maxHp = 1e6;
      stepFor(w, 4);
      expect(e.hp, id).toBeLessThan(e.maxHp);
    }
  });
});
