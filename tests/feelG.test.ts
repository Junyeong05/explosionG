import { describe, expect, it } from 'vitest';
import { BALANCE, FIXED_DT } from '../src/data/balance';
import { FEEL_G } from '../src/data/feel-g';
import { ARMS } from '../src/data/chaos';
import { levelStep } from '../src/sim/feelG';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 체감 (G · 성장): 몫 상한 + 넘침 나눔 · 새 무기 따라잡기 · 죽은 카드 거르기 · 카드 칩 (src/sim/feelG.ts) */
function sand(weapons: Record<string, number>, fuse: [string, string][] = [], seed = 12): World {
  // 몫 상한 장치를 보는 판이라 총 간격 (개선 gunrate, 12-07) 과 넘침 나눔 끔 (spill, 12-07) 은 고치기 전으로
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, olds: ['gunrate', 'spill'] });
  for (const [id, L] of Object.entries(weapons)) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  for (const [a, b] of fuse) w.chaos!.fuse4(a, b);
  w.chaos!.fusion.drama = true;
  w.chaos!.fusion.v5 = true;
  return w;
}
function run(w: World, seconds: number): void {
  let spawnT = 0;
  for (let i = 0; i < Math.round(seconds / FIXED_DT); i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0 && w.enemies.filter((e) => !e.dead).length < 14) {
      spawnT = 1 / 8;
      w.spawnEnemy('normal', w.rng.range(30, BALANCE.field.width - 30), w.rng.range(90, BALANCE.field.height * 0.52), 3);
    }
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
    w.step(FIXED_DT, []);
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
}
function topShare(w: World): number {
  const c = w.chaos!;
  const by = new Map<string, number>();
  let tot = 0;
  for (const [k, v] of c.dmgBy) {
    if (!ARMS[k]) continue;
    by.set(c.rootOf(k), (by.get(c.rootOf(k)) ?? 0) + v);
    tot += v;
  }
  return Math.max(...by.values()) / tot;
}

describe('체감 G (성장)', () => {
  // 몫 상한은 몸 5개부터 (FEEL_G.capMinBodies, 12-01)
  const BODY = { arm_mlrs: 4, arm_su_tiger: 4, arm_pistol: 2, arm_cannon: 2, arm_soldier: 2, arm_smg: 2 };
  const F: [string, string][] = [['arm_mlrs', 'arm_su_tiger']];

  it('몫 상한: 한 몸이 50% 를 넘으면 그 몸을 깎고 따로 무기에 넘침을 준다 → 1등 몸 몫이 내려간다', () => {
    const on = sand(BODY, F);
    run(on, 24);
    const f = on.chaos!.feelG;
    expect(f.capped).toBe('arm_mlrs');
    expect(f.capF).toBeLessThan(1);
    expect(f.boost).toBeGreaterThan(1);
    expect(f.spill()?.to.length).toBeGreaterThan(0);
    // 12-01 개선 lvfix: 씨앗 하나는 ±5% 흔들린다 (빠른 총 연사를 적힌 대로 고친 뒤 씨앗 12 는 켬 0.56 · 끔 0.52, 씨앗 열둘 평균은 0.47 · 0.54 로 전과 같음).
    // 그래서 씨앗 여섯 평균으로 견준다
    const SEEDS = [12, 13, 14, 15, 16, 17];
    const mean = (feel: boolean) =>
      SEEDS.map((sd) => {
        if (sd === 12 && feel) return topShare(on);
        const w = sand(BODY, F, sd);
        run(w, 24);
        return topShare(w);
      }).reduce((s, x) => s + x, 0) / SEEDS.length;
    const onS = mean(true);
    (FEEL_G as { on: boolean }).on = false;
    try {
      const offS = mean(false);
      expect(onS).toBeLessThan(offS);
      expect(onS).toBeLessThan(0.53);
    } finally {
      (FEEL_G as { on: boolean }).on = true;
    }
  });

  it('새 무기 따라잡기: 가진 몸 레벨 가운데 − 1 에서 시작', () => {
    const w = new World({ seed: 4, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: false });
    const c = w.chaos!;
    for (const id of ['arm_pistol', 'arm_cannon', 'arm_bees']) for (let i = 0; i < 4; i++) w.augments.acquire(id, w);
    expect(c.feelG.catchUpLevel()).toBe(3);
    const a = w as unknown as { offer: { kind: string; choices: string[] } | null; phase: string };
    a.offer = { kind: 'level', choices: ['arm_mortar', 'arm_rifle', 'arm_power'] };
    a.phase = 'choosing';
    w.step(FIXED_DT, [{ t: 'choose', index: 0 }]);
    expect(c.lv('arm_mortar')).toBe(3);
  });

  it('죽은 카드 거르기 · 칩: 카드는 늘 셋, 칩 글은 "화력 +N%" 또는 합성 "이 몸 ×…"', () => {
    const w = new World({ seed: 7, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: false, olds: ['gun'] });
    let offers = 0;
    for (let i = 0; i < 60 * 240 && w.phase !== 'ended'; i++) {
      if (w.phase === 'choosing' && w.offer) {
        expect(w.offer.choices.length).toBe(w.offer.kind === 'starter' ? w.offer.choices.length : 3);
        if (w.offer.kind !== 'starter') {
          offers++;
          for (const id of w.offer.choices) {
            const t = w.chaos!.feelG.chip(id);
            // 개선 audit: 피해가 아닌 단계 (얼림 · 밀어내기 · 퍼짐 · 속도 · 유도) 는 그 단계 글 그대로 ("얼림 +0.5초")
            const u = w.chaos!.feelG.auUtility(id);
            if (t) expect(t).toMatch(id.startsWith('fuse:') ? /^이 몸 ×[\d.~]+ · 판 \+\d+%$/ : u?.pure ? new RegExp(`^${u.label.replace(/[+.]/g, '\\$&')}$`) : /^화력 \+\d+%$/);
          }
        }
        w.step(FIXED_DT, [{ t: 'choose', index: 0 }]);
      } else w.step(FIXED_DT, []);
    }
    expect(offers).toBeGreaterThan(5);
  });

  it('레벨 걸음 어림: 피해 +30% 는 +30%, 마리 +1 (1 → 2) 은 크게, 총 관통은 0', () => {
    expect(levelStep({ ...ARMS.arm_pistol, up: [{ label: '', d: { dmg: 0.3 } }] }, 1)).toBeCloseTo(0.3);
    expect(levelStep({ ...ARMS.arm_pistol, up: [{ label: '', d: { count: 1 } }] }, 1)).toBeGreaterThan(0.5);
    expect(levelStep({ ...ARMS.arm_pistol, up: [{ label: '', d: { pierce: 1 } }] }, 1)).toBe(0);
    // 12-01 개선 lvfix: 줄기 광선 관통 · 도탄 튕김은 먹게 돼서 값이 있다 (고치기 전 꼬리표면 0)
    expect(levelStep({ ...ARMS.arm_laser, up: [{ label: '', d: { pierce: 1 } }] }, 1)).toBeGreaterThan(0.05);
    expect(levelStep({ ...ARMS.arm_laser, up: [{ label: '', d: { pierce: 1 } }] }, 1, true)).toBe(0);
    expect(levelStep({ ...ARMS.arm_bouncer, up: [{ label: '', d: { bounce: 1 } }] }, 1)).toBeGreaterThan(0.1);
  });
});

describe('개선 spill (12-07): 넘침 나눔 끔', () => {
  it('몸 다섯 · 한 몸이 몫을 다 먹어도 다른 무기에 배율이 안 붙는다', () => {
    const w = new World({ seed: 12, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false });
    for (const [id, L] of Object.entries({ arm_mlrs: 4, arm_su_tiger: 4, arm_pistol: 2, arm_cannon: 2, arm_soldier: 2, arm_smg: 2 })) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
    w.chaos!.fuse4('arm_mlrs', 'arm_su_tiger');
    run(w, 24);
    for (const id of ['arm_pistol', 'arm_cannon', 'arm_soldier', 'arm_smg']) expect(w.chaos!.feelG.mul(id)).toBe(1);
  });
});
