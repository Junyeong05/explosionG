/**
 * 개선 floor (4라운드): 시작 무기 하나로 엔드리스 첫 SEC 초 (템포 판 그대로: 웨이브 1~4 적 체력 · 수 · 빠르기).
 * 카드는 건너뛰고 (무기 하나 Lv1 그대로), 목숨은 매 프레임 채워 놓침만 센다. 손 무기는 0.45초마다 맨 앞 적을 탭.
 * 잰 것: 처치 · 첫 맞힘 · 첫 처치 · 놓침 · 맞힘 / 처치 (한 마리를 몇 번 때려 죽였나) · 화면 적 평균.
 * BOT=1: 봇이 카드도 고르는 보통 판 (시작 무기만 정해 줌), SEC 초까지 처치 · 첫 처치 · 잃은 목숨 · 끝난 판.
 *   MEET_OUT=<폴더> [IDS=a,b] [ALL=1] [BOT=1] [SEC=60] [SEEDS=1,2,3,4,5,6] [OLDS=floor] npx tsx tools/meeting/floor-start.ts <샤드> <샤드 수>
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { ARMS, ATTACK_CATEGORIES } from '../../src/data/chaos';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import type { Command } from '../../src/sim/types';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const SEC = Number(process.env.SEC ?? 60);
const seeds = (process.env.SEEDS ?? '1,2,3,4,5,6').split(',').map(Number);
const olds = (process.env.OLDS ?? '').split(',').filter(Boolean);

type R = { kills: number; firstHit: number; firstKill: number; leaks: number; hits: number; alive: number; hp1: number; dmg: number; k30: number };

function run(id: string, seed: number): R {
  const w = new World({ ...createRunConfig(defaultSave(), 'endless', seed), recordEvents: true, rules: { chaos: true }, olds });
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string; events: { type: string; amount?: number; src?: string }[]; life: number; recomputeStats(): void };
  const skip = () => {
    W.offerQueue.length = 0;
    if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  };
  skip();
  w.augments.acquire(id, w);
  W.recomputeStats();
  const hand = ARMS[id].cat === 'hand';
  const r: R = { kills: 0, firstHit: -1, firstKill: -1, leaks: 0, hits: 0, alive: 0, hp1: 0, dmg: 0, k30: 0 };
  let tapT = 0.3;
  let n = 0;
  for (let i = 0, steps = Math.round(SEC / FIXED_DT); i < steps; i++) {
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
    for (const e of w.enemies) if (!r.hp1 && !e.def.boss) r.hp1 = e.maxHp;
    for (const ev of W.events) {
      if (ev.type === 'kill') {
        r.kills++;
        if (w.time <= 30) r.k30++;
        if (r.firstKill < 0) r.firstKill = +w.time.toFixed(2);
      } else if (ev.type === 'leak' || ev.type === 'wallHit') r.leaks++;
      else if (ev.type === 'hit' && (ev.amount ?? 0) > 0 && ev.src) {
        r.hits++;
        if (r.firstHit < 0) r.firstHit = +w.time.toFixed(2);
      }
    }
    W.events.length = 0;
    let a = 0;
    for (const e of w.enemies) if (!e.dead && e.y > 0) a++;
    r.alive += a;
    n++;
    skip();
    W.life = w.stats.maxLife;
  }
  for (const v of w.chaos!.dmgBy.values()) r.dmg += v;
  r.alive /= n;
  return r;
}

type B = { kills: number; k30: number; firstKill: number; lost60: number; lost: number; ended: number; wave: number };
function runBot(id: string, seed: number): B {
  const w = new World({ ...createRunConfig(defaultSave(), 'endless', seed), recordEvents: true, rules: { chaos: true }, olds });
  const W = w as unknown as { offer: { kind: string; choices: string[] } | null; events: { type: string }[] };
  const bot = new Bot({ seed, pressDelay: [0.12, 0.28] });
  const r: B = { kills: 0, k30: 0, firstKill: -1, lost60: 0, lost: 0, ended: 0, wave: 0 };
  const max = w.stats.maxLife;
  for (let i = 0, steps = Math.round(SEC / FIXED_DT); i < steps && w.phase !== 'ended'; i++) {
    if (W.offer?.kind === 'starter') W.offer.choices = [id];
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    for (const ev of W.events) {
      if (ev.type !== 'kill') continue;
      r.kills++;
      if (w.time <= 30) r.k30++;
      if (r.firstKill < 0) r.firstKill = +w.time.toFixed(2);
    }
    W.events.length = 0;
    if (Math.abs(w.time - 60) < FIXED_DT / 2) r.lost60 = max - w.life;
  }
  r.lost = w.phase === 'ended' ? max : Math.max(0, w.stats.maxLife - w.life);
  r.ended = w.phase === 'ended' ? 1 : 0;
  r.wave = w.wave;
  return r;
}

const CATS = ATTACK_CATEGORIES as readonly string[];
const IDS = process.env.IDS?.split(',');
const ids = Object.values(ARMS)
  .filter((x) => (IDS ? IDS.includes(x.id) : process.env.ALL ? CATS.includes(x.cat) && x.cat !== 'wall' && !x.fusion : x.starter))
  .map((x) => x.id)
  .sort();
const { i: shard, mine } = shardArgs();
const rows: unknown[] = [];
const t0 = Date.now();
for (const id of mine(ids)) {
  if (process.env.BOT) {
    const per = seeds.map((s) => runBot(id, s));
    const avg = (k: keyof B) => +(per.reduce((t, x) => t + x[k], 0) / per.length).toFixed(2);
    rows.push({ w: id, kills: avg('kills'), k30: avg('k30'), firstKill: Math.max(...per.map((x) => x.firstKill)), firstKillAvg: avg('firstKill'), lost60: avg('lost60'), lost: avg('lost'), ended: avg('ended'), wave: avg('wave'), per: per.map((x) => x.kills) });
    continue;
  }
  const per = seeds.map((s) => run(id, s));
  const avg = (k: keyof R) => +(per.reduce((t, x) => t + x[k], 0) / per.length).toFixed(2);
  const kills = per.reduce((t, x) => t + x.kills, 0);
  rows.push({
    w: id,
    kills: avg('kills'),
    k30: avg('k30'),
    firstHit: Math.max(...per.map((x) => x.firstHit)),
    firstKill: Math.max(...per.map((x) => x.firstKill)),
    firstKillAvg: avg('firstKill'),
    leaks: avg('leaks'),
    hitsPerKill: +(per.reduce((t, x) => t + x.hits, 0) / Math.max(1, kills)).toFixed(2),
    alive: avg('alive'),
    hp1: Math.round(per[0].hp1),
    dmg: Math.round(avg('dmg')),
    per: per.map((x) => x.kills),
  });
}
writeFileSync(`${OUT}/start-${shard}.json`, JSON.stringify(rows));
console.log(`floor-start shard ${shard}: ${rows.length} 무기, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
