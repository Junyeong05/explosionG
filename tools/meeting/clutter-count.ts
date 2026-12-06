/**
 * 판 위에 무기마다 몇 개가 떠 있나 (12-06, 유저: "무기 하나가 만드는 투사체가 판에 너무 많아서 맵을 뒤엎는 것 같다").
 * 읽힘 비교 페이지 판 그대로 (무기 10, 합친 몸 둘, 적 24 유지, 체력 ×9) 30초 × 씨앗 넷.
 * 무기 (합친 몸은 몸 하나) 마다: 화면에 동시에 떠 있는 물체 (actor) 평균 · 90% · 터짐 (explosion) 초당 · 피해 몫.
 *   [CAP=4] [OLDS=thin] [EARLY=1] npx tsx tools/meeting/clutter-count.ts  (CAP = RunConfig.actorCap)
 */
import { ARMS } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

const FW = BALANCE.field.width;
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels: Record<string, number> = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
// EARLY=1: 초반 판 (무기 10 모두 Lv1, 합성 없음)
const EARLY = process.env.EARLY === '1';
if (EARLY) for (const k of Object.keys(levels)) levels[k] = 1;
const fuse: [string, string][] = EARLY ? [] : [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const SEC = 30;
const SEEDS = [11, 12, 13, 14];

const on = new Map<string, number[]>();
const boom = new Map<string, number>();
const dmg = new Map<string, number>();
const kinds = new Map<string, Map<string, number>>();
let totals: number[] = [];
for (const seed of SEEDS) {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, actorCap: process.env.CAP ? +process.env.CAP : undefined, olds: process.env.OLDS ? process.env.OLDS.split(',') : undefined });
  const ch = w.chaos!;
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string; events: unknown[]; life: number };
  const skip = () => {
    W.offerQueue.length = 0;
    if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  };
  skip();
  for (const id of weapons) for (let i = 0; i < levels[id]; i++) w.augments.acquire(id, w);
  for (const [a, b] of fuse) if (!ch.fuse4(a, b)) throw new Error(`못 합침 ${a} ${b}`);
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  skip();
  let spawnT = 0;
  const steps = Math.round(SEC / FIXED_DT);
  for (let i = 0; i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 24) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 9);
      }
    }
    skip();
    w.step(FIXED_DT, []);
    W.life = w.stats.maxLife;
    for (const ev of W.events as { type: string; src?: string; amount?: number }[]) {
      if (!ev.src) continue;
      const r = ch.rootOf(ev.src);
      if (ev.type === 'explosion') boom.set(r, (boom.get(r) ?? 0) + 1);
      if (ev.type === 'hit') dmg.set(r, (dmg.get(r) ?? 0) + (ev.amount ?? 0));
    }
    W.events.length = 0;
    if (i * FIXED_DT < 3) continue; // 처음 3초는 빼고
    const cnt = new Map<string, number>();
    let tot = 0;
    for (const a of ch.actors) {
      if (a.t < 0 || !a.src || a.kind === 'czone' || a.kind === 'fzone' || a.kind === 'open') continue;
      const r = ch.rootOf(a.src);
      cnt.set(r, (cnt.get(r) ?? 0) + 1);
      tot++;
      const km = kinds.get(r) ?? new Map<string, number>();
      km.set(a.kind, (km.get(a.kind) ?? 0) + 1);
      kinds.set(r, km);
    }
    totals.push(tot);
    for (const id of new Set(weapons.map((x) => ch.rootOf(x)))) {
      const arr = on.get(id) ?? [];
      arr.push(cnt.get(id) ?? 0);
      on.set(id, arr);
    }
  }
}
const q = (a: number[], p: number) => [...a].sort((x, y) => x - y)[Math.floor(a.length * p)];
const mean = (a: number[]) => a.reduce((s, x) => s + x, 0) / a.length;
const dsum = [...dmg.values()].reduce((s, x) => s + x, 0);
const rows = [...on.entries()].map(([id, a]) => ({ id, name: ARMS[id]?.name ?? id, avg: mean(a), p90: q(a, 0.9), boom: (boom.get(id) ?? 0) / (SEC * SEEDS.length), share: (dmg.get(id) ?? 0) / dsum, kinds: [...(kinds.get(id) ?? new Map()).entries()].sort((x, y) => y[1] - x[1]).slice(0, 4).map(([k, v]) => `${k} ${(v / totals.length).toFixed(1)}`).join(', ') }));
rows.sort((a, b) => b.avg - a.avg);
console.log(`피해 합 ${(dsum / (SEC * SEEDS.length)).toFixed(0)}/초`);
console.log(`판 위 물체 합: 평균 ${mean(totals).toFixed(1)} · 90% ${q(totals, 0.9)} · 가장 많을 때 ${Math.max(...totals)}`);
console.log('무기 | 동시에 떠 있는 것 평균 / 90% | 터짐 초당 | 피해 몫 | 주로');
for (const r of rows) console.log(`${r.name} (${r.id}) | ${r.avg.toFixed(1)} / ${r.p90} | ${r.boom.toFixed(1)} | ${(r.share * 100).toFixed(0)}% | ${r.kinds}`);
