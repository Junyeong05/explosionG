import { describe, expect, it } from 'vitest';
import { BALANCE, FIXED_DT } from '../src/data/balance';
import { Chaos, type Actor } from '../src/sim/chaos';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 개선 fusevis: 합성 반응은 몸이 닿은 자리에서 터진다 (새로 서서 따로 쏘는 것 없음, src/data/fix-fusevis.ts) */
function run(a: string, b: string, old: boolean, sec = 10): { born: Actor[]; maxActors: number } {
  const w = new World({ seed: 12, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, olds: old ? ['fusevis', 'norm', 'fusej', 'gun'] : ['norm', 'fusej', 'gun'] });
  const ch = w.chaos!;
  const skip = () => {
    const x = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    x.offerQueue.length = 0;
    if (x.phase === 'choosing') ((x.offer = null), (x.phase = 'playing'));
  };
  skip();
  for (const id of [a, b]) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  expect(ch.fuse4(a, b)).toBe(true);
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  const seen = new Set<number>();
  const born: Actor[] = [];
  let spawnT = 0;
  let maxActors = 0;
  for (let i = 0; i < Math.round(sec / FIXED_DT); i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0 && w.enemies.filter((e) => !e.dead).length < 14) {
      spawnT = 1 / 8;
      w.spawnEnemy('normal', w.rng.range(30, BALANCE.field.width - 30), w.rng.range(90, BALANCE.field.height * 0.52), 24);
    }
    skip();
    w.step(FIXED_DT, []);
    (w as unknown as { life: number }).life = w.stats.maxLife;
    for (const x of ch.actors)
      if (!seen.has(x.id)) {
        seen.add(x.id);
        born.push(x);
      }
    maxActors = Math.max(maxActors, ch.actors.length);
  }
  return { born, maxActors };
}

describe('개선 fusevis: 합성 반응이 몸이 닿은 자리에서', () => {
  it('테슬라 코일 + 산탄총: 총구(post)가 서지 않고 산탄이 터진다 (전: 총구)', () => {
    const now = run('arm_tesla', 'arm_shotgun', false);
    const old = run('arm_tesla', 'arm_shotgun', true);
    expect(old.born.filter((x) => x.kind === 'post').length).toBeGreaterThan(0);
    expect(now.born.filter((x) => x.kind === 'post').length).toBe(0);
    expect(now.born.filter((x) => x.kind === 'bullet' && x.src === 'arm_shotgun').length).toBeGreaterThan(0);
    expect(now.maxActors).toBeLessThanOrEqual(BALANCE.chaos.maxActors);
  });

  it('정령 재료: 혼불(떠서 쏘는 정령)이 서지 않는다 (전: 혼불)', () => {
    const now = run('arm_pistol', 'arm_sl_fairy', false);
    const old = run('arm_pistol', 'arm_sl_fairy', true);
    const orbs = (r: ReturnType<typeof run>) => r.born.filter((x) => x.kind === 'drone' && x.src === 'arm_sl_fairy').length;
    expect(orbs(old)).toBeGreaterThan(0);
    expect(orbs(now)).toBe(0);
  });

  it('광선 재료: 피해 주는 줄기는 늘 적에서 시작한다 (전: 빈 자리에 박힘)', () => {
    const now = run('arm_smg', 'arm_laser', false);
    const old = run('arm_smg', 'arm_laser', true);
    const lines = (r: ReturnType<typeof run>) => r.born.filter((x) => x.kind === 'tether' && x.src === 'arm_laser' && x.dmg > 0);
    expect(lines(old).some((x) => !x.target)).toBe(true);
    expect(lines(now).length).toBeGreaterThan(0);
    expect(lines(now).every((x) => !!x.target)).toBe(true);
  });

  it('포격 재료: 닿은 자리에서 다른 적으로 쏘아 올리지 않고 위에서 떨어진다 (극적 반응 파편은 터진 자리 둘레로만)', () => {
    // 포탄이 날아갈 때 (나온 자리 → 목표)
    const shots = (old: boolean): number[][] => {
      const C = Chaos.prototype as unknown as { lob: (...a: unknown[]) => unknown };
      const o = C.lob;
      const out: number[][] = [];
      C.lob = function (this: Chaos, ...a: unknown[]) {
        if (this.curSrc === 'arm_mortar') out.push(a.slice(1, 5) as number[]);
        return o.apply(this, a);
      };
      try {
        run('arm_smg', 'arm_mortar', old);
      } finally {
        C.lob = o;
      }
      return out;
    };
    // 쏘아 올림 = 목표가 나온 자리보다 60 넘게 아래가 아니고 (떨어짐이 아니고) 75 넘게 감 (파편이 아님)
    const launched = (xs: number[][]) => xs.filter(([x, y, tx, ty]) => !(ty > y + 60) && Math.hypot(tx - x, ty - y) > 75).length;
    const now = shots(false);
    expect(now.length).toBeGreaterThan(0);
    expect(launched(shots(true))).toBeGreaterThan(0);
    expect(launched(now)).toBe(0);
  });
});
