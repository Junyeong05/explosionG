import { describe, expect, it } from 'vitest';
import { BALANCE, FIXED_DT } from '../src/data/balance';
import { TENSION, tensionOnFor } from '../src/data/fix-tension';
import { Tension, type TensionWorld } from '../src/feedback/Tension';
import type { SimEvent } from '../src/sim/events';
import { NO_META } from '../src/sim/stats';
import type { Enemy } from '../src/sim/types';
import { World } from '../src/sim/World';
import { sandbox } from './helpers';

/** 개선 tension (data/fix-tension.ts): 방어선 앞 긴장 — 신호 고르기 · 아슬 경험치 · 멈칫 */
const LINE = BALANCE.field.defenseLineY;

function run(olds: string[] = [], wall = false): World {
  const w = new World({ seed: 5, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: true, olds, wall });
  (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
  return w;
}
const kill = (w: World, e: Enemy) => (w as unknown as { killEnemy(e: Enemy, id: number): void }).killEnemy(e, w.newChain());
const foe = (x: number, y: number, r = 10): Enemy => ({ id: Math.round(x * 1000 + y), x, y, radius: r, dead: false, atWall: false }) as unknown as Enemy;
const tw = (enemies: Enemy[], life = 5, time = 1): TensionWorld => ({ enemies, life, stats: { maxLife: 5 }, time });

describe('개선 tension: 신호 고르기', () => {
  it('선 zone 안 적 아래에만 선 눈금, close 안 가장 가까운 몇 마리에만 꺾쇠', () => {
    const t = new Tension();
    const far = foe(50, LINE - TENSION.zone - 20);
    const mid = foe(330, LINE - 100);
    const close = Array.from({ length: TENSION.mark.max + 3 }, (_, i) => foe(20 + i * 30, LINE - 10 - i * 5));
    const m = t.step(tw([far, mid, ...close]), [], FIXED_DT);
    expect(m.ticks).toBeGreaterThan(0);
    // 먼 적 칸 (x 50 ± 10) 은 비어 있다 · 가운데 적 칸은 가까움 (1 − 100/zone)
    expect(t.cells[Math.floor(330 / TENSION.tick.cell)]).toBeCloseTo(1 - 100 / TENSION.zone, 3);
    expect(m.marks).toBe(TENSION.mark.max);
    // 가장 가까운 것들만
    const qs = t.marks.map((k) => k.q).sort((a, b) => b - a);
    expect(qs[0]).toBeCloseTo(1 - 10 / TENSION.close, 3);
    const none = new Tension().step(tw([far]), [], FIXED_DT);
    expect(none.ticks + none.marks).toBe(0);
  });

  it('적이 사라지면 눈금은 바로 안 꺼지고 tick.fall 로 내려간다', () => {
    const t = new Tension();
    t.step(tw([foe(100, LINE - 10)]), [], FIXED_DT);
    const i = Math.floor(100 / TENSION.tick.cell);
    const v0 = t.cells[i];
    t.step(tw([]), [], 0.1);
    expect(t.cells[i]).toBeCloseTo(v0 - TENSION.tick.fall * 0.1, 3);
  });

  it('마지막 목숨이면 박동 (가까운 적이 있으면 빨리), 아니면 없음', () => {
    // 10초 동안 박동 수 (frame → take)
    const h = new Tension();
    let n = 0;
    for (let k = 0; k < 600; k++) (h.frame(tw([], 1), FIXED_DT), (n += h.take().beat));
    expect(n).toBeGreaterThanOrEqual(Math.floor(10 / TENSION.heart.period));
    const f = new Tension();
    let nf = 0;
    for (let k = 0; k < 600; k++) (f.frame(tw([foe(100, LINE - 20)], 1), FIXED_DT), (nf += f.take().beat));
    expect(nf).toBeGreaterThan(n);
    const ok = new Tension();
    let n2 = 0;
    for (let k = 0; k < 600; k++) (ok.frame(tw([], 2), FIXED_DT), (n2 += ok.take().beat));
    expect(n2).toBe(0);
  });

  it('목숨이 깎이면 멈칫 (gap 안에 또 깎여도 한 번), 선 바로 앞 아슬은 짧은 멈칫', () => {
    const t = new Tension();
    const leak: SimEvent = { type: 'leak', x: 100, damage: 1 };
    expect(t.step(tw([]), [leak], FIXED_DT).stop).toBe(TENSION.leak.stop);
    expect(t.update(0.01)).toBe(0);
    expect(t.step(tw([]), [leak], FIXED_DT).stop).toBe(0);
    const c = new Tension();
    const near: SimEvent = { type: 'clutch', x: 100, y: LINE - 10, d: 10, xp: 1 };
    const mid: SimEvent = { type: 'clutch', x: 100, y: LINE - 60, d: 60, xp: 1 };
    expect(c.step(tw([]), [mid], FIXED_DT).stop).toBe(0);
    expect(c.step(tw([]), [near], FIXED_DT).stop).toBe(TENSION.clutch.stop);
  });

  it('아슬이 이어지면 같은 글의 ×N 이 오른다 (새 글은 하나)', () => {
    const t = new Tension();
    const ev = (x: number): SimEvent => ({ type: 'clutch', x, y: LINE - 40, d: 40, xp: 1 });
    let shown = 0;
    for (let k = 0; k < 4; k++) shown += t.step(tw([], 5, 1 + k * 0.1), [ev(100 + k * 5)], FIXED_DT).clutchShown;
    expect(shown).toBe(1);
    expect(t.tags[0].n).toBe(4);
  });
});

describe('개선 tension: 아슬 (sim)', () => {
  it('선 zone 안에서 잡으면 경험치 막대가 xpFrac 더 차고 clutch 이벤트, 멀면 없음', () => {
    const w = run();
    const near = w.spawnEnemy('normal', 100, LINE - 30)!;
    const far = w.spawnEnemy('normal', 200, 200)!;
    w.drainEvents();
    const need = w.xpNeeded;
    const x0 = w.xp;
    kill(w, far);
    const afterFar = w.xp;
    expect(w.drainEvents().some((e) => e.type === 'clutch')).toBe(false);
    kill(w, near);
    const evs = w.drainEvents();
    const c = evs.find((e) => e.type === 'clutch') as Extract<SimEvent, { type: 'clutch' }>;
    expect(c).toBeTruthy();
    expect(c.d).toBeCloseTo(30, 3);
    // 처치 경험치 (먼 것과 같은 몫) + 막대의 xpFrac
    expect(w.xp - afterFar - (afterFar - x0)).toBeCloseTo(need * TENSION.clutch.xpFrac, 3);
  });

  it('판 시간 1초에 perSec 번까지만 경험치 (넘으면 글만)', () => {
    const w = run();
    const es = Array.from({ length: TENSION.clutch.perSec + 3 }, (_, i) => w.spawnEnemy('normal', 30 + i * 30, LINE - 20)!);
    w.drainEvents();
    for (const e of es) kill(w, e);
    const cs = w.drainEvents().filter((e) => e.type === 'clutch') as Extract<SimEvent, { type: 'clutch' }>[];
    expect(cs.length).toBe(es.length);
    expect(cs.filter((c) => c.xp > 0).length).toBe(TENSION.clutch.perSec);
  });

  it('고치기 전 모습 (olds tension) · 벽 · 미리보기 sandbox 판은 아슬 없음, 그림도 꺼짐', () => {
    for (const w of [run(['tension']), run([], true), sandbox({ rules: { chaos: true }, recordEvents: true })]) {
      const e = w.spawnEnemy('normal', 100, LINE - 20)!;
      w.drainEvents();
      kill(w, e);
      expect(w.drainEvents().some((x) => x.type === 'clutch')).toBe(false);
    }
    expect(tensionOnFor(run())).toBe(true);
    expect(tensionOnFor(run(['tension']))).toBe(false);
    expect(tensionOnFor(run([], true))).toBe(false);
    expect(tensionOnFor(sandbox({ rules: { chaos: true } }))).toBe(true);
    expect(tensionOnFor(sandbox({ rules: { chaos: true }, fxOld: true }))).toBe(false);
  });

  it('같은 씨앗이면 같은 판 (결정론)', () => {
    const a = run();
    const b = run();
    for (let i = 0; i < 60 * 40; i++) {
      a.step(FIXED_DT, []);
      b.step(FIXED_DT, []);
    }
    expect(a.kills).toBe(b.kills);
    expect(a.xp).toBe(b.xp);
    expect(a.life).toBe(b.life);
  });
});
