import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { WEAPONS } from '../src/data/chaos';
import { SIG_BY, VERB, type SigVerb } from '../src/data/fix-sig';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 개선 sig: 무기마다 맛 하나 (data/fix-sig.ts · sim/sig.ts) */
const make = (olds: string[] = []) => {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds });
  const skip = () => {
    const x = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    x.offerQueue.length = 0;
    if (x.phase === 'choosing') ((x.offer = null), (x.phase = 'playing'));
  };
  skip();
  return { w, skip };
};

/** 무기 하나를 Lv3 으로 들고 적을 계속 채우며 sec 초: 나온 맛 이벤트 */
const sigEvents = (id: string, sec: number, olds: string[] = []) => {
  const { w, skip } = make(olds);
  for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  const out: { verb: string; src: string }[] = [];
  for (let i = 0; i < Math.round(sec / FIXED_DT); i++) {
    skip();
    if (i % 30 === 0 && w.enemies.filter((e) => !e.dead).length < 14) {
      for (let k = 0; k < 4; k++) w.spawnEnemy('normal', 50 + ((i / 30 + k) % 8) * 40, 140 + k * 30, 30);
    }
    const tap = i % 27 === 0 ? [{ t: 'press', x: w.enemies.find((e) => !e.dead)?.x ?? 180, y: w.enemies.find((e) => !e.dead)?.y ?? 200 }, { t: 'release', x: 0, y: 0 }] : [];
    w.step(FIXED_DT, tap as never);
    for (const e of w.drainEvents() as { type: string; verb?: string; src?: string }[]) if (e.type === 'sig') out.push({ verb: e.verb!, src: e.src! });
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  return out;
};

describe('개선 sig: 무기마다 맛 하나', () => {
  it('공격 무기 전부 맛이 있고, 같은 틀 · 같은 수치 무리 안에서는 안 겹친다', () => {
    // 정령은 제 공격만 (개선 spirit), 맛 없음
    const attack = WEAPONS.filter((w) => w.cat !== 'passive' && w.cat !== 'spirit');
    for (const w of WEAPONS.filter((x) => x.cat === 'spirit')) expect(SIG_BY[w.id.slice(4)], w.id).toBeUndefined();
    for (const w of attack) expect(SIG_BY[w.id.slice(4)], w.id).toBeDefined();
    const FLAGS = ['boom', 'pierce', 'bounce', 'homing', 'ignite', 'freeze', 'knock', 'chain', 'popcorn', 'pullOrb', 'melee'] as const;
    const groups = new Map<string, SigVerb[]>();
    for (const w of attack) {
      const p = w.p as Record<string, unknown>;
      // 총은 44 라 수치 무리로, 나머지는 틀 하나 안에서
      const key = w.kind === 'gun' ? `${w.kind}/${FLAGS.filter((k) => p[k] !== undefined && p[k] !== false).join(',')}` : `${w.cat}/${w.kind}`;
      (groups.get(key) ?? groups.set(key, []).get(key)!).push(SIG_BY[w.id.slice(4)]);
    }
    for (const [k, v] of groups) expect(new Set(v).size, k).toBe(v.length);
    // 맛은 마흔 가지가 다 쓰인다
    expect(new Set(Object.values(SIG_BY)).size).toBe(Object.keys(VERB).length);
  });

  it('맞힐 · 잡을 · 나는 길 맛이 실제로 터진다 (꼬리표 sig 이면 없음)', () => {
    for (const [id, verb] of [['arm_sniper', 'execute'], ['arm_revolver', 'nth'], ['arm_su_crab', 'crack'], ['arm_tr_tnt', 'corpse'], ['arm_g_spread', 'fork'], ['arm_teslagun', 'static']] as const) {
      // 맛이 터지는지만 본다: 무기 딜 고르기 (norm) 로 한 방이 바뀌면 처형 창 (22% 아래) 에 드는 박자가 달라져 빼고 잰다
      // 수 줄이기 (thin) 도 한 방 세기를 바꿔 같은 까닭으로 뺀다
      const evs = sigEvents(id, 12, ['norm', 'thin', 'gun']);
      expect(evs.some((e) => e.src === id), `${id} ${verb}`).toBe(true);
      expect(sigEvents(id, 6, ['sig', 'norm']).length, `${id} old`).toBe(0);
    }
  });

  it('시한폭탄은 붙고 터진다 · 기절한 적은 멈춘다', () => {
    const { w, skip } = make();
    for (let i = 0; i < 3; i++) w.augments.acquire('arm_glauncher', w);
    w.spawnEnemy('normal', 180, 200, 400);
    const kinds = new Set<string>();
    for (let i = 0; i < Math.round(8 / FIXED_DT); i++) {
      skip();
      w.step(FIXED_DT, []);
      for (const e of w.drainEvents() as { type: string; verb?: string }[]) if (e.type === 'sig') kinds.add(e.verb!);
    }
    expect(kinds.has('bomb')).toBe(true);
    expect(kinds.has('bombPop')).toBe(true);
    const e = w.enemies[0];
    e.sig = { ...(e.sig ?? ({} as never)), stun: 0.5 } as never;
    const y0 = e.y;
    w.chaos!.sig.update(0);
    expect(w.chaos!.sig.move(e, FIXED_DT)).toBe(0);
    expect(e.y).toBe(y0);
  });
});
