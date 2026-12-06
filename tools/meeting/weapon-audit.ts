/**
 * 무기 전수 점검 (개선 2라운드 audit): 공격 무기 (융합 포함) 하나씩 혼자 Lv1 · 3 · 5, 씨앗 여섯.
 * balance-sweep 과 같은 판 (18초, 적 14 유지, 적 체력 12, 손 무기는 0.45초마다 맨 앞 탭, 몫 상한 끔) 에서 더 잰다:
 *   피해 (제 이름 · 이름 없는 피해) · 처음 맞힌 시각 · 맞힌 수 · 물체 수 최대 · maxActors 에 닿은 프레임 · 물체 종류별 가장 오래 산 시간 ·
 *   장판 · 지뢰 수 최대 · 멈춤 · 느림 · 매혹 · 밀어냄 · 오류.
 *   MEET_OUT=<폴더> [SEC=18] [KEEP=14 (유지할 적 수)] [LVS=1,3,5] [SEEDS=12,31,47,58,71,93] [ONLY=<갈래>] [IDS=a,b] [OLDS=<꼬리표>] npx tsx tools/meeting/weapon-audit.ts <샤드> <샤드 수>
 */
import { writeFileSync } from 'node:fs';
import { ARMS, ATTACK_CATEGORIES } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { THIN } from '../../src/data/fix-thin';
import { NO_META } from '../../src/sim/stats';
import type { Command } from '../../src/sim/types';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

(FEEL_G as { on: boolean }).on = false;
// 개선 thin: THIN_COMP=0 이면 줄인 만큼 피해를 올리지 않는다 (보정 값 만들기용)
if (process.env.THIN_COMP === '0') THIN.comp = false;
const FW = BALANCE.field.width;
const SEC = Number(process.env.SEC ?? 18);
const CAP = BALANCE.chaos.maxActors;
const KEEP = Number(process.env.KEEP ?? 14);

type M = {
  dmg: number;
  own: number;
  raw: number;
  rawNo: number;
  first: number;
  hits: number;
  kills: number;
  leaks: number;
  stop: number;
  slow: number;
  charm: number;
  push: number;
  maxAct: number;
  capF: number;
  maxZ: number;
  maxMine: number;
  age: Record<string, number>;
  live: Record<string, number>;
  err?: string;
};

function sim(id: string, L: number, seed: number, hp: number): M {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds: (process.env.OLDS ?? '').split(',').filter(Boolean) });
  const ch = w.chaos!;
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  // 카드로 얻을 때처럼 능력치를 다시 잰다 (폭탄 탭 레벨: 반경 · 연쇄. 안 하면 레벨이 판에 안 먹는다)
  (w as unknown as { recomputeStats(): void }).recomputeStats();
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  const hand = ARMS[id].cat === 'hand';
  const m: M = { dmg: 0, own: 0, raw: 0, rawNo: 0, first: -1, hits: 0, kills: 0, leaks: 0, stop: 0, slow: 0, charm: 0, push: 0, maxAct: 0, capF: 0, maxZ: 0, maxMine: 0, age: {}, live: {} };
  const lastY = new Map<number, number>();
  let spawnT = 0;
  let tapT = 0.3;
  const W = w as unknown as { events: { type: string; amount?: number; src?: string }[]; zones: unknown[]; mines: unknown[]; life: number };
  for (let i = 0, steps = Math.round(SEC / FIXED_DT); i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < KEEP) {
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
    for (const ev of W.events) {
      if (ev.type === 'kill') m.kills++;
      else if (ev.type === 'leak') m.leaks++;
      else if (ev.type === 'hit') {
        const a = ev.amount ?? 0;
        if (!(a > 0)) continue;
        m.raw += a;
        if (!ev.src) m.rawNo += a;
        else {
          m.hits++;
          if (m.first < 0) m.first = +w.time.toFixed(2);
        }
      }
    }
    W.events.length = 0;
    const n = ch.actors.length;
    if (n > m.maxAct) m.maxAct = n;
    if (n >= CAP * 0.98) m.capF++;
    if (W.zones.length > m.maxZ) m.maxZ = W.zones.length;
    if (W.mines.length > m.maxMine) m.maxMine = W.mines.length;
    if (i % 6 === 0)
      for (const a of ch.actors) {
        if (a.t > (m.age[a.kind] ?? 0)) m.age[a.kind] = +a.t.toFixed(1);
      }
    for (const e of w.enemies) {
      if (e.dead) continue;
      if (e.frozen > 0 || e.held > 0) m.stop += FIXED_DT;
      if (e.infest > 0 || e.poly > 0) m.slow += FIXED_DT;
      if (e.charm > 0) m.charm += FIXED_DT;
      const py = lastY.get(e.id);
      if (py !== undefined && py > e.y) m.push += py - e.y;
      lastY.set(e.id, e.y);
    }
    skip();
    W.life = w.stats.maxLife;
  }
  for (const a of ch.actors) m.live[a.kind] = (m.live[a.kind] ?? 0) + 1;
  for (const [k, v] of ch.dmgBy) {
    m.dmg += v;
    if (k === id) m.own += v;
  }
  return m;
}

const sum = (a: M, b: M): M => {
  const out = { ...a, age: { ...a.age }, live: { ...a.live } };
  for (const k of ['dmg', 'own', 'raw', 'rawNo', 'hits', 'kills', 'leaks', 'stop', 'slow', 'charm', 'push', 'capF'] as const) out[k] = a[k] + b[k];
  out.maxAct = Math.max(a.maxAct, b.maxAct);
  out.maxZ = Math.max(a.maxZ, b.maxZ);
  out.maxMine = Math.max(a.maxMine, b.maxMine);
  out.first = a.first < 0 ? b.first : b.first < 0 ? a.first : Math.max(a.first, b.first);
  for (const [k, v] of Object.entries(b.age)) out.age[k] = Math.max(out.age[k] ?? 0, v);
  for (const [k, v] of Object.entries(b.live)) out.live[k] = Math.max(out.live[k] ?? 0, v);
  if (b.err) out.err = b.err;
  return out;
};

const seeds = (process.env.SEEDS ?? '12,31,47,58,71,93').split(',').map(Number);
const lvs = (process.env.LVS ?? '1,3,5').split(',').map(Number);
const CATS = ATTACK_CATEGORIES as readonly string[];
const ONLY = process.env.ONLY;
const IDS = process.env.IDS?.split(',');
const ids = Object.values(ARMS)
  .filter((x) => CATS.includes(x.cat) && x.cat !== 'wall' && (!ONLY || x.cat === ONLY) && (!IDS || IDS.includes(x.id)))
  .map((x) => x.id)
  .sort();
const jobs: { w: string; lv: number }[] = [];
for (const w of ids) for (const lv of lvs) jobs.push({ w, lv });
const { i: shard, mine } = shardArgs();
const rows: unknown[] = [];
const t0 = Date.now();
for (const j of mine(jobs)) {
  let acc: M | null = null;
  const per: number[] = [];
  for (const sd of seeds) {
    let m: M;
    try {
      m = sim(j.w, j.lv, sd, 12);
    } catch (e) {
      m = { dmg: 0, own: 0, raw: 0, rawNo: 0, first: -1, hits: 0, kills: 0, leaks: 0, stop: 0, slow: 0, charm: 0, push: 0, maxAct: 0, capF: 0, maxZ: 0, maxMine: 0, age: {}, live: {}, err: String(e).slice(0, 160) };
    }
    per.push(Math.round(m.dmg));
    acc = acc ? sum(acc, m) : m;
  }
  const a = acc!;
  rows.push({ w: j.w, lv: j.lv, per, ...a, dmg: Math.round(a.dmg), own: Math.round(a.own), raw: Math.round(a.raw), rawNo: Math.round(a.rawNo), stop: +a.stop.toFixed(1), slow: +a.slow.toFixed(1), charm: +a.charm.toFixed(1), push: Math.round(a.push) });
}
writeFileSync(`${OUT}/audit-${shard}.json`, JSON.stringify(rows));
console.log(`audit shard ${shard}: ${rows.length} 일, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
