/**
 * 개선 fusevis 세기 맞추기: 재료(B) 갈래 하나를 다른 갈래 몸에 넣은 판을 전(olds fusevis)/지금 둘 다 돌려 피해 합 · B 몫을 견준다.
 * balance-sweep 과 같은 판 (18초, 적 14 유지, 적 체력 12 × 무기 수, 극적 · v5, 몫 상한 끔).
 *   npx tsx tools/carry/fusevis-cal.ts <갈래> [짝 수=30] [씨앗=12,31,47]
 */
import { ARMS, ATTACK_CATEGORIES } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';
import { rng } from '../meeting/harness';

(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const CATS = ATTACK_CATEGORIES as readonly string[];
const ALL = Object.values(ARMS).filter((w) => CATS.includes(w.cat) && !w.fusion).map((w) => w.id).sort();

function sim(A: string, B: string, seed: number, old: boolean): { dmg: number; b: number; kills: number; leaks: number } {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds: old ? ['fusevis'] : [] });
  const ch = w.chaos!;
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (const id of [A, B]) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  ch.fuse4(A, B);
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  const hand = ARMS[A].cat === 'hand' || ARMS[B].cat === 'hand';
  let spawnT = 0;
  let tapT = 0.3;
  let kills = 0;
  let leaks = 0;
  for (let i = 0, steps = Math.round(18 / FIXED_DT); i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 24);
      }
    }
    const cmds: { t: string; x: number; y: number }[] = [];
    if (hand) {
      tapT -= FIXED_DT;
      if (tapT <= 0) {
        tapT = 0.45;
        let best: { x: number; y: number } | null = null;
        for (const e of w.enemies) if (!e.dead && e.y > 60 && (!best || e.y > best.y)) best = e;
        if (best) cmds.push({ t: 'press', x: best.x, y: best.y }, { t: 'release', x: best.x, y: best.y });
      }
    }
    skip();
    w.step(FIXED_DT, cmds as never);
    const evs = (w as unknown as { events: { type: string }[] }).events;
    for (const ev of evs) if (ev.type === 'kill') kills++;
    else if (ev.type === 'leak') leaks++;
    evs.length = 0;
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  let dmg = 0;
  for (const v of ch.dmgBy.values()) dmg += v;
  return { dmg, b: ch.dmgBy.get(B) ?? 0, kills, leaks };
}

const cat = process.argv[2];
const N = Number(process.argv[3] ?? 30);
const seeds = (process.argv[4] ?? '12,31,47').split(',').map(Number);
const R = rng(777);
const Bs = ALL.filter((x) => ARMS[x].cat === cat);
const As = ALL.filter((x) => ARMS[x].cat !== cat && ARMS[x].cat !== 'hand');
const rat: number[] = [];
const ratB: number[] = [];
let o = 0;
let n = 0;
let lo = 0;
let ln = 0;
for (let i = 0; i < N; i++) {
  const B = Bs[i % Bs.length];
  const A = As[Math.floor(R.next() * As.length)];
  let a = { dmg: 0, b: 0, kills: 0, leaks: 0 };
  let b = { dmg: 0, b: 0, kills: 0, leaks: 0 };
  for (const s of seeds) {
    const x = sim(A, B, s, true);
    const y = sim(A, B, s, false);
    a = { dmg: a.dmg + x.dmg, b: a.b + x.b, kills: a.kills + x.kills, leaks: a.leaks + x.leaks };
    b = { dmg: b.dmg + y.dmg, b: b.b + y.b, kills: b.kills + y.kills, leaks: b.leaks + y.leaks };
  lo += a.leaks;
  ln += b.leaks;
  }
  o += a.dmg;
  n += b.dmg;
  rat.push(b.dmg / Math.max(1, a.dmg));
  ratB.push(b.b / Math.max(1, a.b));
  if (process.env.V) console.log(`${A} + ${B}: 전 ${a.dmg.toFixed(0)} (B ${a.b.toFixed(0)}) → ${b.dmg.toFixed(0)} (B ${b.b.toFixed(0)})`);
}
const med = (xs: number[]) => [...xs].sort((p, q) => p - q)[Math.floor(xs.length / 2)];
console.log(`${cat}: 피해 합 전 ${o.toFixed(0)} → 지금 ${n.toFixed(0)} (×${(n / o).toFixed(3)}), 짝마다 가운데 ×${med(rat).toFixed(3)}, B 피해 가운데 ×${med(ratB).toFixed(3)}, 놓침 ${lo} → ${ln}`);
