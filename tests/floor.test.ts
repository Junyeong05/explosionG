import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { ARMS } from '../src/data/chaos';
import { FLOOR } from '../src/data/fix-floor';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';
import type { Actor } from '../src/sim/chaos';

/** 미리보기 판 (sandbox): 무기를 L 레벨로, 카드는 건너뜀 */
function sandbox(ids: string[], L = 1, olds: string[] = []): World {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  for (const id of ids) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  (w as unknown as { recomputeStats(): void }).recomputeStats();
  skip(w);
  return w;
}
function skip(w: World): void {
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
}
type Priv = {
  flBeamAim(a: Actor, spec: unknown, from: { x: number; y: number; wall: number }, range: number): { id: number } | null;
  flDrop(p: unknown, range: number, D: number): { id: number } | null;
};

describe('개선 floor: 기본 무기 · 합성의 바닥', () => {
  it('충전 광선은 적이 가장 많이 선 줄로 (전: 가장 단단한 적 쪽)', () => {
    for (const old of [false, true]) {
      const w = sandbox(['arm_railgun'], 1, old ? ['floor'] : []);
      const c = w.chaos!;
      w.step(FIXED_DT);
      const m = c.mountOf('arm_railgun')!;
      // 왼쪽 위 단단한 적 하나, 바로 위 세로줄에 약한 적 넷
      const strong = w.spawnEnemy('armored', 60, 300, 20)!;
      const line = [0, 1, 2, 3].map((i) => w.spawnEnemy('normal', m.x, 200 + i * 60, 1)!);
      const a = c.actors.find((x) => x.src === 'arm_railgun') ?? ({ x: m.x, y: m.y } as Actor);
      const t = (c as unknown as Priv).flBeamAim(a, ARMS.arm_railgun, m, 600);
      if (old) expect(t).toBeNull();
      else expect(line.map((e) => e.id)).toContain(t!.id);
      expect(strong.dead).toBe(false);
    }
  });

  it('단단한 적 낙하는 끝낼 수 있는 적 먼저, 없으면 가장 단단한 적 중 가장 다친 적', () => {
    const w = sandbox(['arm_eagle']);
    const c = w.chaos!;
    const full = w.spawnEnemy('armored', 100, 300, 12)!;
    const hurt = w.spawnEnemy('armored', 200, 300, 12)!;
    hurt.hp = hurt.maxHp * 0.6;
    const p = ARMS.arm_eagle.p;
    expect((c as unknown as Priv).flDrop(p, 600, c.D)!.id).toBe(hurt.id);
    // 한 방 (가운데 피해 × killK) 으로 죽일 수 있으면 그 적
    const weak = w.spawnEnemy('normal', 300, 300, 12)!;
    weak.hp = (p.dmg ?? 6) * c.D * FLOOR.killK * 0.9;
    expect((c as unknown as Priv).flDrop(p, 600, c.D)!.id).toBe(weak.id);
    expect(full.dead).toBe(false);
  });

  it('쿨이 긴 시작 무기는 쿨 상한 (한 번의 세기 그대로), 시작 무기가 아니면 그대로', () => {
    const now = sandbox(['arm_meteor', 'arm_train'], 1, ['thin']);
    const old = sandbox(['arm_meteor', 'arm_train'], 1, ['floor', 'thin']);
    expect(ARMS.arm_meteor.starter).toBe(true);
    expect(now.chaos!.cooldownOf('arm_meteor')).toBeCloseTo(FLOOR.startCd, 5);
    expect(old.chaos!.cooldownOf('arm_meteor')).toBeCloseTo(ARMS.arm_meteor.cd, 5);
    expect(now.chaos!.cooldownOf('arm_train')).toBeCloseTo(old.chaos!.cooldownOf('arm_train'), 5);
  });

  it('블랙홀 구슬은 닿으면 멈춰 잠깐 빨아들인 뒤 터진다', () => {
    for (const old of [false, true]) {
      const w = sandbox(['arm_orbgun'], 1, old ? ['floor'] : []);
      const c = w.chaos!;
      const e = w.spawnEnemy('normal', 180, 330, 50)!;
      let touchedAt = -1;
      let goneAt = -1;
      for (let i = 0; i < 60 * 6 && goneAt < 0; i++) {
        w.step(FIXED_DT);
        skip(w);
        const orb = c.actors.find((a) => a.kind === 'bullet' && a.src === 'arm_orbgun');
        if (orb && touchedAt < 0 && Math.hypot(orb.x - e.x, orb.y - e.y) < e.radius + 8) touchedAt = w.time;
        if (touchedAt >= 0 && !orb) goneAt = w.time;
      }
      expect(touchedAt).toBeGreaterThan(0);
      if (old) expect(goneAt - touchedAt).toBeLessThan(0.1);
      else expect(goneAt - touchedAt).toBeGreaterThan(FLOOR.orbHold * 0.8);
    }
  });

  it('첫 웨이브: 사거리 안 적이 없으면 무리가 짧은 사거리 끝 안까지 (둘째 웨이브 · 전 모습은 그대로)', () => {
    const w = sandbox(['arm_s_guitar']);
    w.step(FIXED_DT);
    const c = w.chaos!;
    const y = c.flEntry(110);
    expect(y).toBeGreaterThan(250);
    expect(y).toBeLessThanOrEqual(FLOOR.entryMax);
    // 사거리 안에 적이 있으면 그대로
    w.spawnEnemy('normal', 180, 520, 1);
    expect(c.flEntry(110)).toBe(110);
    const w2 = sandbox(['arm_s_guitar']);
    w2.step(FIXED_DT);
    w2.wave = 2;
    expect(w2.chaos!.flEntry(110)).toBe(110);
    const o = sandbox(['arm_s_guitar'], 1, ['floor']);
    o.step(FIXED_DT);
    expect(o.chaos!.flEntry(110)).toBe(110);
  });

  it('블랙홀 건이 몸이면 구슬이 터질 때 합성 반응 (전: 한 번도 안 남)', () => {
    const fires = (olds: string[]) => {
      const w = sandbox(['arm_orbgun', 'arm_f_whirlpool'], 3, olds);
      const c = w.chaos!;
      expect(c.fuse4('arm_orbgun', 'arm_f_whirlpool')).toBe(true);
      c.fusion.drama = true;
      c.fusion.v5 = true;
      for (let i = 0; i < 60 * 12; i++) {
        if (w.enemies.filter((e) => !e.dead).length < 14) w.spawnEnemy('normal', w.rng.range(40, 320), w.rng.range(150, 420), 12);
        w.step(FIXED_DT);
        skip(w);
        (w as unknown as { life: number }).life = w.stats.maxLife;
      }
      return c.fusion.stat4.get('arm_orbgun>arm_f_whirlpool')?.fires ?? 0;
    };
    // 개선 fusej (몸 빨리 돌리기 상한) · gunrate (총 간격, 구슬이 덜 나간다) 는 둘 다 끄고 floor 만 견줌
    expect(fires(['fusej', 'gunrate'])).toBeGreaterThan(fires(['floor', 'fusej', 'gunrate']) + 1);
  });

  it('화면 쓸기 재료는 반응도 제 쓸기 (화면 폭 물결), 좁은 쓸기 · 다른 돌격은 아님', () => {
    const w = sandbox(['arm_pistol']);
    const c = w.chaos!;
    const n0 = c.actors.filter((a) => a.kind === 'sweep').length;
    expect(c.flSweepFrom(ARMS.arm_m_flood, 300, 1)).toBe(true);
    const s = c.actors.filter((a) => a.kind === 'sweep');
    expect(s.length).toBe(n0 + 1);
    expect(s[s.length - 1].r).toBeGreaterThanOrEqual(50);
    expect(c.flSweepFrom(ARMS.arm_bowling, 300, 1)).toBe(false);
    expect(c.flSweepFrom(ARMS.arm_c_bikers, 300, 1)).toBe(false);
  });
});
