import { describe, expect, it } from 'vitest';
import { ARMS } from '../src/data/chaos';
import { THIN } from '../src/data/fix-thin';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

function sandbox(ids: string[], olds: string[] = []): World {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  for (const id of ids) w.augments.acquire(id, w);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  return w;
}

describe('개선 thin: 수 · 발사 속도 · 남는 시간 줄이고 한 발을 세게', () => {
  it('한 번에 나가는 수는 절반 (반올림), 쿨다운 ×1.4, 피해는 더 세다', () => {
    const now = sandbox(['arm_su_wolf', 'arm_pistol']);
    const old = sandbox(['arm_su_wolf', 'arm_pistol'], ['thin']);
    const wolf = ARMS.arm_su_wolf;
    expect(old.chaos!.eff(wolf).p.count).toBe(3);
    expect(now.chaos!.eff(wolf).p.count).toBe(2);
    expect(now.chaos!.cooldownOf('arm_pistol')).toBeCloseTo(old.chaos!.cooldownOf('arm_pistol') * THIN.cd, 5);
    expect(now.chaos!.dmgMul(wolf)).toBeGreaterThan(old.chaos!.dmgMul(wolf));
  });

  it('손 무기는 쿨다운 그대로', () => {
    const now = sandbox(['arm_zap']);
    const old = sandbox(['arm_zap'], ['thin']);
    expect(now.chaos!.cooldownOf('arm_zap')).toBeCloseTo(old.chaos!.cooldownOf('arm_zap'), 5);
  });
});
