/**
 * 개선 lvfix: 레벨 업 카드를 긴 판으로 (balance-sweep 의 18초 판은 쿨 15초+ 무기가 한두 번 쏘고 끝, 적 체력 12 라 한 방 무기 피해 업이 안 보인다).
 * 무기 혼자 Lv1~5, SEC 초 (기본 90), 적 체력 배율은 웨이브처럼 6초마다 ×1.15 (12 → 90초에 97), 적 14 유지, 씨앗 SEEDS (기본 여섯).
 *   [IDS=arm_nuke,...] [OLDS=lvfix] MEET_OUT=<폴더> npx tsx tools/meeting/level-long.ts <shard> <n>
 * IDS 를 안 주면 레벨 업 표를 바꾼 무기 (data/fix-lvfix.ts LVFIX_OLD_UP).
 */
import { writeFileSync } from 'node:fs';
import { ARMS } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { LVFIX_OLD_UP } from '../../src/data/fix-lvfix';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const SEC = Number(process.env.SEC ?? 90);
const SEEDS = (process.env.SEEDS ?? '12,31,47,58,71,93').split(',').map(Number);
const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
const IDS = process.env.IDS ? process.env.IDS.split(',') : Object.keys(LVFIX_OLD_UP);

function sim(id: string, lv: number, seed: number): { dmg: number; kills: number; leaks: number; stop: number } {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds: OLDS });
  const ch = w.chaos!;
  const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string; events: { type: string }[]; life: number };
  const skip = () => {
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (let i = 0; i < lv; i++) w.augments.acquire(id, w);
  const hand = ARMS[id].cat === 'hand';
  let spawnT = 0;
  let tapT = 0.3;
  const m = { dmg: 0, kills: 0, leaks: 0, stop: 0 };
  for (let i = 0, steps = Math.round(SEC / FIXED_DT); i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        const hp = 12 * Math.pow(1.15, w.time / 6);
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), hp);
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
    for (const ev of a.events) {
      if (ev.type === 'kill') m.kills++;
      else if (ev.type === 'leak') m.leaks++;
    }
    a.events.length = 0;
    for (const e of w.enemies) if (!e.dead && (e.frozen > 0 || e.held > 0)) m.stop += FIXED_DT;
    skip();
    a.life = w.stats.maxLife;
  }
  for (const v of ch.dmgBy.values()) m.dmg += v;
  return m;
}

const jobs: { id: string; lv: number }[] = [];
for (const id of IDS) for (let lv = 1; lv <= 5; lv++) jobs.push({ id, lv });
const { i: shard, mine } = shardArgs();
const rows: unknown[] = [];
const t0 = Date.now();
for (const j of mine(jobs)) {
  const m = { dmg: 0, kills: 0, leaks: 0, stop: 0 };
  for (const sd of SEEDS) {
    const x = sim(j.id, j.lv, sd);
    m.dmg += x.dmg;
    m.kills += x.kills;
    m.leaks += x.leaks;
    m.stop += x.stop;
  }
  rows.push({ w: j.id, lv: j.lv, m: { dmg: Math.round(m.dmg), kills: m.kills, leaks: m.leaks, stop: +m.stop.toFixed(1) } });
}
writeFileSync(`${OUT}/long-${shard}.json`, JSON.stringify(rows));
console.log(`long shard ${shard}: ${rows.length} 일, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
