import { describe, expect, it } from 'vitest';
import { ARMS } from '../src/data/chaos';
import { GUN, GUN_RATE } from '../src/data/fix-gun';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

function sandbox(ids: string[], olds: string[] = [], L = 1): World {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  for (const id of ids) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  return w;
}

describe('개선 gun: 총은 덜 자주 · 덜 많이 · 느린 탄 · 한 발 세게', () => {
  it('Lv5 기관단총: 쿨다운 ×GUN.cd, 피해는 세진다', () => {
    const now = sandbox(['arm_smg'], ['gunrate'], 5);
    const old = sandbox(['arm_smg'], ['gun', 'gunrate'], 5);
    expect(now.chaos!.cooldownOf('arm_smg')).toBeCloseTo(old.chaos!.cooldownOf('arm_smg') * GUN.cd, 5);
    expect(now.chaos!.dmgMul(ARMS.arm_smg)).toBeGreaterThan(old.chaos!.dmgMul(ARMS.arm_smg));
  });

  it('개선 gunrate: 빠른 총도 간격 0.5초 바닥 · 초당 탄 3발 상한, 늦춘 만큼 세진다 (Lv5)', () => {
    for (const id of ['arm_gatling', 'arm_minigun', 'arm_smg', 'arm_shotgun', 'arm_pistol']) {
      const now = sandbox([id], [], 5);
      const old = sandbox([id], ['gunrate'], 5);
      const cd = now.chaos!.cooldownOf(id);
      const e = now.chaos!.eff(ARMS[id]);
      expect(cd).toBeGreaterThanOrEqual(GUN_RATE.minCd - 1e-9);
      expect(((e.p.count ?? 1) * (e.p.burst ?? 1)) / cd).toBeLessThanOrEqual(GUN_RATE.maxRate + 1e-9);
      expect(cd).toBeGreaterThanOrEqual(old.chaos!.cooldownOf(id) * GUN_RATE.cd - 1e-9);
      expect(e.dmg).toBeGreaterThan(old.chaos!.eff(ARMS[id]).dmg);
    }
  });

  it('산탄총 산탄 수 0.7 배 (Lv5)', () => {
    const now = sandbox(['arm_shotgun'], [], 5);
    const old = sandbox(['arm_shotgun'], ['gun'], 5);
    const n0 = old.chaos!.eff(ARMS.arm_shotgun).p.count!;
    expect(now.chaos!.eff(ARMS.arm_shotgun).p.count).toBe(Math.max(1, Math.round(n0 * GUN.count)));
  });

  it('총 아닌 무기는 그대로', () => {
    const now = sandbox(['arm_su_wolf'], [], 5);
    const old = sandbox(['arm_su_wolf'], ['gun'], 5);
    expect(now.chaos!.cooldownOf('arm_su_wolf')).toBeCloseTo(old.chaos!.cooldownOf('arm_su_wolf'), 5);
  });

  it('총알이 느리다', () => {
    const speed = (olds: string[]) => {
      const w = sandbox(['arm_pistol'], olds, 5);
      const b = w.chaos!.bullet('arm_pistol', 100, 300, 0, ARMS.arm_pistol.p ?? {}, 1, 400, 0)!;
      return Math.hypot(b.vx, b.vy);
    };
    expect(speed([])).toBeCloseTo(speed(['gun']) * GUN.speed, 3);
  });
});
