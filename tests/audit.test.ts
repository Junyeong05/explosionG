import { describe, expect, it } from 'vitest';
import { BALANCE, FIXED_DT } from '../src/data/balance';
import { ARMS } from '../src/data/chaos';
import { FEEL_G } from '../src/data/feel-g';
import { auditStep, levelStep } from '../src/sim/feelG';
import { NO_META } from '../src/sim/stats';
import type { Command } from '../src/sim/types';
import { World } from '../src/sim/World';

/** 무기 하나 혼자 (적 14 유지, 손 무기는 0.45초마다 맨 앞 탭): 무기마다 피해 · 이름 없는 맞힘 몫 */
function solo(id: string, L: number, sec: number, olds: string[] = []): { by: Map<string, number>; noName: number; total: number } {
  const w = new World({ seed: 12, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds });
  for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  (w as unknown as { recomputeStats(): void }).recomputeStats();
  const W = w as unknown as { events: { type: string; amount?: number; src?: string }[]; offerQueue: unknown[]; offer: unknown; phase: string; life: number };
  let spawnT = 0;
  let tapT = 0.3;
  let noName = 0;
  let total = 0;
  for (let i = 0; i < Math.round(sec / FIXED_DT); i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0 && w.enemies.filter((e) => !e.dead).length < 14) {
      spawnT = 1 / 8;
      w.spawnEnemy('normal', w.rng.range(30, 330), w.rng.range(90, 330), 12);
    }
    const cmds: Command[] = [];
    if (ARMS[id].cat === 'hand' && (tapT -= FIXED_DT) <= 0) {
      tapT = 0.45;
      let best: { x: number; y: number } | null = null;
      for (const e of w.enemies) if (!e.dead && e.y > 60 && (!best || e.y > best.y)) best = e;
      if (best) cmds.push({ t: 'press', x: best.x, y: best.y }, { t: 'release', x: best.x, y: best.y });
    }
    W.offerQueue.length = 0;
    if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
    w.step(FIXED_DT, cmds);
    for (const ev of W.events)
      if (ev.type === 'hit' && (ev.amount ?? 0) > 0) {
        total += ev.amount!;
        if (!ev.src) noName += ev.amount!;
      }
    W.events.length = 0;
    W.life = w.stats.maxLife;
  }
  return { by: w.chaos!.dmgBy, noName, total };
}

describe('개선 audit: 기본 무기 전수 점검', () => {
  it('카드 값 어림: 투척 튕김 · 총알 관통에 값 (전: 0 이라 죽은 카드로 걸러졌다)', () => {
    const toss = Object.values(ARMS).find((s) => s.kind === 'toss')!;
    const stepT = { ...toss, up: [{ label: '튕김 +1', d: { bounce: 1 } }] };
    expect(levelStep(stepT, 1)).toBe(0);
    expect(auditStep(stepT, 1)).toBeCloseTo(0.15, 2);
    // 총알 관통 0 → 1 은 크고 (+49~57% 잼), 이미 셋 뚫으면 작다
    expect(auditStep({ ...ARMS.arm_pistol, up: [{ label: '', d: { pierce: 1 } }] }, 1)).toBeCloseTo(0.6, 2);
    expect(auditStep({ ...ARMS.arm_crossbow, up: [{ label: '', d: { pierce: 1 } }] }, 1)).toBeLessThan(0.05);
    // 피해 단계는 levelStep 그대로
    expect(auditStep({ ...ARMS.arm_pistol, up: [{ label: '', d: { dmg: 0.3 } }] }, 1)).toBeCloseTo(0.3);
  });

  it('피해가 아닌 단계 (얼림 · 밀어내기 · 퍼짐 · 속도 · 유도) 는 거르지 않고 칩은 그 글 그대로', () => {
    const w = new World({ seed: 3, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: false });
    const c = w.chaos!;
    // 기관단총 Lv3 → 4 = 퍼짐 -30%
    for (let i = 0; i < 3; i++) w.augments.acquire('arm_smg', w);
    const u = c.feelG.auUtility('arm_smg');
    expect(u?.pure).toBe(true);
    expect(u?.label).toBe('퍼짐 -30%');
    // 고치기 전 꼬리표면 null
    const o = new World({ seed: 3, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: false, olds: ['audit'] });
    for (let i = 0; i < 3; i++) o.augments.acquire('arm_smg', o);
    expect(o.chaos!.feelG.auUtility('arm_smg')).toBeNull();
  });

  it('손 무기 · 불 · 매혹 피해에 무기 이름 (지뢰 손 · 폭탄 탭 · 매혹 · 화염방사기 불)', () => {
    expect(FEEL_G.on).toBe(true);
    for (const id of ['arm_mine', 'arm_bomb', 'arm_m_charm', 'arm_flamer']) {
      const now = solo(id, 3, 10);
      expect(now.by.get(id) ?? 0, id).toBeGreaterThan(0);
      expect(now.noName / Math.max(1, now.total), id).toBeLessThan(0.02);
    }
    // 고치기 전: 지뢰 손 · 폭탄 탭 · 매혹은 이름이 없었다
    for (const id of ['arm_mine', 'arm_bomb', 'arm_m_charm']) expect(solo(id, 3, 10, ['audit']).by.get(id) ?? 0, id).toBe(0);
  });

  it('줄기 광선 피해 박자 0.1초 (전: 7프레임 = 0.117초)', () => {
    const count = (olds: string[]) => {
      const w = new World({ seed: 1, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, olds });
      w.augments.acquire('arm_laser', w);
      const e = w.spawnEnemy('normal', 180, 400, 1e9)!;
      e.speed = 0;
      let n = 0;
      const W = w as unknown as { events: { type: string; src?: string }[]; offerQueue: unknown[]; offer: unknown; phase: string };
      for (let i = 0; i < Math.round(4 / FIXED_DT); i++) {
        W.offerQueue.length = 0;
        if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
        w.step(FIXED_DT, []);
        if (i * FIXED_DT >= 1) for (const ev of W.events) if (ev.type === 'hit' && ev.src === 'arm_laser') n++;
        W.events.length = 0;
      }
      return n / 3;
    };
    expect(count([])).toBeCloseTo(10, 0);
    expect(count(['audit'])).toBeCloseTo(60 / 7, 0);
    expect(BALANCE.chaos.rayRampMax).toBeGreaterThan(1);
  });
});
