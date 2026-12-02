/**
 * 전체 밸런스 측정 (11-30 유저: "무기들 합성 · 업그레이드 해서 밸런싱 쫙. 2개 · 3개 · 1+2 · 2+1 · 4개 · 3+1 · 2+2.
 * dps · 스턴 · cc 기 싹 반영. 합성하면 수치가 얼마나 오르고, 합성 주체(몸)인지 피합성(재료)인지 — 얘는 몸으로 쓰는 애, 쟤는 재료로 쓰는 애가 있을까").
 *
 * 일: solo (무기 하나 Lv1·3·5) · asA (몸, 다른 갈래 B 다섯) · asB (재료, 다른 갈래 몸 다섯) · 구조 (2+1 몸에 더함 · 2+1 사슬 · 1+2 · 3+1 · 2+2).
 * 짝 · 구조는 같은 무기를 합치지 않고 따로 가진 판과 견준다. 손공격은 0.45초마다 맨 앞 적을 누른다. 판 운영 보정(몫 상한 feelG)은 끔.
 * 잰 것: 피해 · 처치 · 놓침 · 멈춤(얼림 · 붙잡힘) · 느림(떼 약화 · 변이) · 매혹 적-초, 위로 밀어낸 거리, 무기마다 피해 몫, 반응 수.
 *   MEET_OUT=<폴더> [SEEDS=..] [OLDS=<꼬리표>] [NOSOLO=1] npx tsx tools/meeting/balance-sweep.ts <shard> <n> [짝 수=5] [구조 수=120]
 */
import { writeFileSync } from 'node:fs';
import { ARMS, ATTACK_CATEGORIES } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { NO_META } from '../../src/sim/stats';
import type { Command } from '../../src/sim/types';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';
import { rng } from './harness';

(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const SEC = 18;
type M = { dmg: number; kills: number; leaks: number; stop: number; slow: number; charm: number; push: number; alive: number; by: Record<string, number>; reacts: number; err?: string; lk?: Lk };
/**
 * 잠금 재기 (12-01 rulefix): 멈춤(stop) 은 판 끝에 held · frozen 이 켜진 적-초라, 제어 저항(ccImmune) 중인데 무기가 다시 켜 둔 것(실제로는 걷는다)과
 * 금방 죽는 적의 첫 1.5초(저항이 차기 전)가 섞인다. stopNI = 저항 아닐 때만, oldA · oldStop = 3.5초 넘게 산 적만 (저항 한 바퀴 뒤), adv = 아래로 다가간 px
 */
type Lk = { stopNI: number; oldA: number; oldStop: number; adv: number };

function sim(arms: [string, number][], fuse: [string, string][], seed: number, hp: number): M {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', fxOld: !!process.env.FXOLD, paceOld: !!process.env.PACEOLD, olds: (process.env.OLDS ?? '').split(',').filter(Boolean) });
  const ch = w.chaos!;
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (const [id, L] of arms) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  // 개선 audit: 카드로 얻을 때처럼 능력치를 다시 잰다 (폭탄 탭 레벨 = 반경 · 연쇄. 전엔 판에 안 먹어 Lv1~5 가 같았다)
  (w as unknown as { recomputeStats(): void }).recomputeStats();
  for (const [a, b] of fuse) if (!ch.fuse4(a, b)) throw new Error(`못 합침 ${a}>${b}`);
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  const hand = arms.some(([id]) => ARMS[id].cat === 'hand');
  const m: M = { dmg: 0, kills: 0, leaks: 0, stop: 0, slow: 0, charm: 0, push: 0, alive: 0, by: {}, reacts: 0, lk: { stopNI: 0, oldA: 0, oldStop: 0, adv: 0 } };
  const lk = m.lk!;
  const born = new Map<number, number>();
  const lastY = new Map<number, number>();
  let spawnT = 0;
  let tapT = 0.3;
  for (let i = 0, steps = Math.round(SEC / FIXED_DT); i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), hp);
      }
    }
    const cmds: Command[] = [];
    if (hand) {
      tapT -= FIXED_DT;
      if (tapT <= 0) {
        tapT = 0.45;
        let best: { x: number; y: number } | null = null;
        for (const e of w.enemies) if (!e.dead && e.y > 60 && (!best || e.y > best.y)) best = e;
        if (best) cmds.push({ t: 'press', x: best.x, y: best.y } as Command, { t: 'release', x: best.x, y: best.y } as Command);
      }
    }
    skip();
    w.step(FIXED_DT, cmds);
    const evs = (w as unknown as { events: { type: string }[] }).events;
    for (const ev of evs) {
      if (ev.type === 'react') m.reacts++;
      else if (ev.type === 'kill') m.kills++;
      else if (ev.type === 'leak') m.leaks++;
    }
    evs.length = 0;
    for (const e of w.enemies) {
      if (e.dead) continue;
      m.alive += FIXED_DT;
      if (e.frozen > 0 || e.held > 0) m.stop += FIXED_DT;
      {
        const st = (e.frozen > 0 || e.held > 0) && e.ccImmune <= 0;
        if (st) lk.stopNI += FIXED_DT;
        if (!born.has(e.id)) born.set(e.id, w.time);
        if (w.time - born.get(e.id)! > 3.5) {
          lk.oldA += FIXED_DT;
          if (st) lk.oldStop += FIXED_DT;
        }
        const py0 = lastY.get(e.id);
        if (py0 !== undefined) lk.adv += e.y - py0;
      }
      if (e.infest > 0 || e.poly > 0) m.slow += FIXED_DT;
      if (e.charm > 0) m.charm += FIXED_DT;
      const py = lastY.get(e.id);
      if (py !== undefined && py > e.y) m.push += py - e.y;
      lastY.set(e.id, e.y);
    }
    skip();
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  for (const [k, v] of ch.dmgBy) ((m.by[k] = Math.round(v)), (m.dmg += v));
  m.dmg = Math.round(m.dmg);
  return m;
}
function two(arms: [string, number][], fuse: [string, string][]): M {
  const hp = 4 * 3 * arms.length;
  try {
    // SEEDS=12,31,47,... 이면 씨앗 여럿 (앞 둘 a · b, 나머지는 a 에 더함)
    const seeds = (process.env.SEEDS ?? '12,31').split(',').map(Number);
    const a = sim(arms, fuse, seeds[0], hp);
    const b = sim(arms, fuse, seeds[1], hp);
    for (const sd of seeds.slice(2)) {
      const x = sim(arms, fuse, sd, hp);
      a.dmg += x.dmg; a.kills += x.kills; a.leaks += x.leaks; a.stop += x.stop; a.slow += x.slow; a.charm += x.charm; a.push += x.push; a.alive += x.alive; a.reacts += x.reacts;
      for (const k of ['stopNI', 'oldA', 'oldStop', 'adv'] as const) a.lk![k] += x.lk![k];
      for (const [k, v] of Object.entries(x.by)) a.by[k] = (a.by[k] ?? 0) + v;
    }
    const out: M = { dmg: a.dmg + b.dmg, kills: a.kills + b.kills, leaks: a.leaks + b.leaks, stop: +(a.stop + b.stop).toFixed(1), slow: +(a.slow + b.slow).toFixed(1), charm: +(a.charm + b.charm).toFixed(1), push: Math.round(a.push + b.push), alive: +(a.alive + b.alive).toFixed(1), by: { ...a.by }, reacts: a.reacts + b.reacts };
    out.lk = { stopNI: +(a.lk!.stopNI + b.lk!.stopNI).toFixed(1), oldA: +(a.lk!.oldA + b.lk!.oldA).toFixed(1), oldStop: +(a.lk!.oldStop + b.lk!.oldStop).toFixed(1), adv: Math.round(a.lk!.adv + b.lk!.adv) };
    for (const [k, v] of Object.entries(b.by)) out.by[k] = (out.by[k] ?? 0) + v;
    return out;
  } catch (e) {
    return { dmg: 0, kills: 0, leaks: 0, stop: 0, slow: 0, charm: 0, push: 0, alive: 0, by: {}, reacts: 0, err: String(e).slice(0, 140) };
  }
}

const CATS = ATTACK_CATEGORIES as readonly string[];
const ALL = Object.values(ARMS).filter((w) => CATS.includes(w.cat) && !w.fusion).map((w) => w.id).sort();
const R = rng(20261130);
const pickOther = (avoid: string[]) => {
  const cs = new Set(avoid.map((x) => ARMS[x].cat));
  const xs = ALL.filter((x) => !cs.has(ARMS[x].cat));
  return xs[Math.floor(R.next() * xs.length)];
};
const K = Number(process.argv[4] ?? 5);
const S = Number(process.argv[5] ?? 120);
type Job = { kind: string; w: string; ids: string[]; fuse: [number, number][]; lv?: number };
const jobs: Job[] = [];
for (const w of ALL) for (const lv of [1, 3, 5]) jobs.push({ kind: 'solo', w, ids: [w], fuse: [], lv });
for (const w of ALL) for (let k = 0; k < K; k++) jobs.push({ kind: 'asA', w, ids: [w, pickOther([w])], fuse: [[0, 1]] });
for (const w of ALL) for (let k = 0; k < K; k++) jobs.push({ kind: 'asB', w, ids: [pickOther([w]), w], fuse: [[0, 1]] });
const SHAPES: [string, number, [number, number][]][] = [
  ['2+1 몸에 더함', 3, [[0, 1], [0, 2]]],
  ['2+1 사슬', 3, [[0, 1], [1, 2]]],
  ['1+2', 3, [[1, 2], [0, 1]]],
  ['3+1', 4, [[0, 1], [0, 2], [0, 3]]],
  ['2+2', 4, [[0, 1], [2, 3], [0, 2]]],
];
for (const [name, n, order] of SHAPES)
  for (let k = 0; k < S; k++) {
    const ids: string[] = [];
    for (let i = 0; i < n; i++) ids.push(i === 0 ? ALL[Math.floor(R.next() * ALL.length)] : pickOther(ids));
    jobs.push({ kind: name, w: ids[0], ids, fuse: order });
  }

const { i: shard, mine } = shardArgs();
const rows: unknown[] = [];
const t0 = Date.now();
// ONLY=<갈래> 이면 그 갈래 무기의 혼자 일만 (고친 뒤 다시 재기)
const ONLY = process.env.ONLY;
// ALLLV=1 이면 레벨 한 단계씩: 융합 무기까지 모든 공격 무기 Lv1~5 혼자 (레벨 업 카드가 실제로 뭘 바꾸나)
const ALLLV: Job[] = [];
if (process.env.ALLLV)
  for (const w of Object.values(ARMS).filter((x) => CATS.includes(x.cat) && (!ONLY || x.cat === ONLY)).map((x) => x.id).sort())
    for (const lv of (process.env.LVS ?? '1,2,3,4,5').split(',').map(Number)) ALLLV.push({ kind: 'solo', w, ids: [w], fuse: [], lv });
// NOSOLO=1 이면 혼자 일은 뺀다 (합성만 바꾼 뒤 다시 잴 때: 혼자는 전 결과를 옮겨 쓴다)
const pick = process.env.ALLLV ? ALLLV : ONLY ? jobs.filter((j) => j.kind === 'solo' && ARMS[j.w].cat === ONLY) : process.env.NOSOLO ? jobs.filter((j) => j.kind !== 'solo') : jobs;
for (const j of mine(pick)) {
  if (j.kind === 'solo') {
    rows.push({ kind: 'solo', w: j.w, lv: j.lv, m: two([[j.w, j.lv!]], []) });
    continue;
  }
  const arms = j.ids.map((id) => [id, 3] as [string, number]);
  const fuse = j.fuse.map(([a, b]) => [j.ids[a], j.ids[b]] as [string, string]);
  rows.push({ kind: j.kind, w: j.w, ids: j.ids, sep: two(arms, []), fu: two(arms, fuse) });
}
writeFileSync(`${OUT}/bal-${shard}.json`, JSON.stringify(rows));
console.log(`bal shard ${shard}: ${rows.length} 일, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
