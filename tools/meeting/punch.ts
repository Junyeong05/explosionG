/**
 * 타격감 (개선 punch, 12-02 유저: "타격감이 좀 덜하다", "도파민이었는데 루즈하다").
 * 봇 엔드리스 도파민 판에서 "묵직한 순간" (흔들림 · 멈칫 · 큰 터짐 · 연쇄 표시) 이 초당 몇 번인지, 전 (고치기 전 그림 규칙) / 지금 (src/feedback/Punch.ts).
 * 그림만 바뀌므로 판은 한 번 돌리고 같은 이벤트로 둘 다 센다. 초반 = 첫 60초, 후반 = 마지막 120초 (MIN 분까지 산 판).
 *   [SEEDS=1,2,..] [MIN=8] npx tsx tools/meeting/punch.ts
 *  - 흔들림: 화면이 1px 넘게 흔들리기 시작한 수 (Renderer 흔들림 규칙 그대로: 트라우마² × 7px, 초당 1.8 식음)
 *  - 멈칫: 히트스톱 · 슬로모션 시작
 *  - 큰 터짐: 반경 60+ 고리 · (지금) 넘친 피해 1배+ 로 크게 튀는 처치 · 보스 처치
 *  - 연쇄 표시: 위 가운데 연쇄 숫자가 새로 뜸 · (지금) 그 자리 "연쇄 ×N" 이 새로 뜸
 *  - 묵직한 순간 = 위 넷 중 하나라도 있는 0.1초 칸 (초당, 최대 10)
 */
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { PUNCH } from '../../src/data/fix-punch';
import { Punch } from '../../src/feedback/Punch';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import type { SimEvent } from '../../src/sim/events';
import { World } from '../../src/sim/World';

const seeds = (process.env.SEEDS ?? '1,2,3,4,5,6,7,8,9,10,11,12').split(',').map(Number);
const MIN = Number(process.env.MIN ?? 8);
const KEYS = ['shake', 'stop', 'big', 'chain', 'heavy'] as const;
type Row = Record<string, number>;
const sum: Record<string, number[]> = {};
const why: Record<string, number> = {};

for (const s of seeds) {
  const w = new World({ ...createRunConfig(defaultSave(), 'endless', s), recordEvents: true, rules: { chaos: true } });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const punch = new Punch();
  // 전 / 지금 흔들림 트라우마 · 위 가운데 연쇄 숫자
  const tr = { old: 0, now: 0 };
  const shaking = { old: false, now: false };
  let hudOn = false;
  let hudT = 0;
  const slowFired = new Set<number>();
  const per: { old: Row; now: Row }[] = [];
  let cur = { old: {} as Row, now: {} as Row };
  let bin = { old: false, now: false };
  let binT = 0;
  let acc = 0;
  const add = (r: Row, k: string, v = 1) => (r[k] = (r[k] ?? 0) + v);
  const hp = new Map<number, { x: number; y: number; hp: number; max: number }>();
  for (let i = 0; i < 60 * 60 * MIN && w.phase !== 'ended'; i++) {
    hp.clear();
    for (const e of w.enemies) if (!e.dead) hp.set(e.id, { x: e.x, y: e.y, hp: e.hp, max: e.maxHp });
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    punch.update(FIXED_DT);
    const evs = (w as unknown as { events: SimEvent[] }).events;
    const o = cur.old;
    const n = cur.now;
    let lastHit: { x: number; y: number; a: number } | null = null;
    let over = 0;
    for (const e of evs) {
      switch (e.type) {
        case 'explosion': {
          const bigTap = e.source === 'tap' && e.radius > BALANCE.tap.radius * 1.5;
          const a = bigTap ? 0.7 : e.source === 'tap' ? 0.12 : e.source === 'mine' ? 0.15 : 0.025 * (e.radius / BALANCE.chain.radius);
          tr.old += a;
          tr.now += a;
          if (e.radius >= 60) (add(o, 'big'), add(n, 'big'));
          if (e.chainKills >= BALANCE.fx.slowmoChain && !slowFired.has(e.chainId)) {
            slowFired.add(e.chainId);
            add(o, 'stop');
            add(n, 'stop');
          }
          break;
        }
        case 'hit':
          lastHit = { x: e.x, y: e.y, a: e.amount };
          break;
        case 'kill': {
          // 지금: 넘친 피해 1배 넘게 (크게 튐) · 그 자리 연쇄 ×N 새로 뜸
          let best: { hp: number; max: number } | null = null;
          let bd = 400;
          for (const q of hp.values()) {
            const d = (q.x - e.x) ** 2 + (q.y - e.y) ** 2;
            if (d < bd) ((bd = d), (best = q));
          }
          const ov = best && lastHit && lastHit.x === e.x && lastHit.y === e.y ? (lastHit.a - best.hp) / Math.max(1, best.max) : 0;
          if (ov >= 1) add(n, 'big');
          over = Math.max(over, ov);
          if (e.chainKills === PUNCH.chain.min) add(n, 'chain');
          break;
        }
        case 'bossKill':
          tr.old += 0.9;
          tr.now += 0.9;
          add(o, 'big');
          add(n, 'big');
          break;
        case 'chainEnd':
          if (e.kills >= 5) hudT = 1;
          break;
        case 'leak':
          tr.old += 0.35;
          tr.now += 0.35;
          break;
        case 'bossSpawn':
          tr.old += 0.3;
          tr.now += 0.3;
          break;
        case 'overload':
          tr.old += 0.6;
          tr.now += 0.6;
          break;
        case 'shake':
          tr.old += e.power;
          tr.now += e.power;
          break;
        default:
          break;
      }
    }
    const m = punch.step(evs, w, over);
    if (m) {
      if (m.stop > 0) {
        add(n, 'stop');
        why[m.why] = (why[m.why] ?? 0) + 1;
        add(n, 'stopSec', m.stop);
      }
      if (m.shake > 0 && tr.now < PUNCH.shake.cap) tr.now = Math.min(PUNCH.shake.cap, tr.now + m.shake);
    }
    evs.length = 0;
    // 위 가운데 연쇄 숫자 (전 · 지금 같음)
    const on = w.currentChain().kills >= 3 || hudT > 0;
    if (on && !hudOn) (add(o, 'chain'), add(n, 'chain'));
    hudOn = on;
    hudT = Math.max(0, hudT - FIXED_DT);
    for (const k of ['old', 'now'] as const) {
      tr[k] = Math.min(1, tr[k]);
      const sh = tr[k] * tr[k] * 7 >= 1;
      if (sh && !shaking[k]) add(cur[k], 'shake');
      shaking[k] = sh;
      if (sh) add(cur[k], 'shakeSec', FIXED_DT);
      tr[k] = Math.max(0, tr[k] - FIXED_DT * 1.8);
    }
    // 0.1초 칸: 넷 중 하나라도 새로 있었나
    for (const k of ['old', 'now'] as const) {
      const r = cur[k];
      const tot = (r.shake ?? 0) + (r.stop ?? 0) + (r.big ?? 0) + (r.chain ?? 0);
      if (tot > (r._seen ?? 0)) bin[k] = true;
      r._seen = tot;
    }
    binT += FIXED_DT;
    if (binT >= 0.1 - 1e-9) {
      binT = 0;
      for (const k of ['old', 'now'] as const) if (bin[k]) add(cur[k], 'heavy');
      bin = { old: false, now: false };
    }
    acc += FIXED_DT;
    if (acc >= 1 - 1e-9) {
      acc = 0;
      add(cur.old, 'kills', 0);
      per.push(cur);
      cur = { old: {}, now: {} };
    }
  }
  const avg = (rows: { old: Row; now: Row }[], k: 'old' | 'now', key: string) => rows.reduce((t, r) => t + (r[k][key] ?? 0), 0) / Math.max(1, rows.length);
  const early = per.slice(0, 60);
  const late = per.length >= 60 * MIN - 5 ? per.slice(per.length - 120) : [];
  const line = (rows: typeof per, k: 'old' | 'now') => [...KEYS, 'shakeSec', 'stopSec'].map((key) => `${key} ${avg(rows, k, key).toFixed(2)}`).join(' · ');
  console.log(`seed ${s} wave ${w.wave} ${(w.time / 60).toFixed(1)}분 ${w.phase}`);
  for (const [nm, rows] of [['초반', early], ['후반', late]] as const) {
    if (!rows.length) continue;
    for (const k of ['old', 'now'] as const) {
      console.log(`  ${nm} ${k === 'old' ? '전  ' : '지금'} ${line(rows, k)}`);
      for (const key of [...KEYS, 'shakeSec', 'stopSec']) (sum[`${nm}|${k}|${key}`] ??= []).push(avg(rows, k, key));
    }
  }
}
const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / Math.max(1, xs.length);
console.log('\n평균 (초당; shakeSec · stopSec 는 1초 중 흔들린 · 멈춘 초)');
for (const nm of ['초반', '후반']) {
  for (const k of ['old', 'now']) {
    const ks = [...KEYS, 'shakeSec', 'stopSec'];
    console.log(`${nm} ${k === 'old' ? '전  ' : '지금'} (판 ${sum[`${nm}|${k}|heavy`]?.length ?? 0}) ` + ks.map((key) => `${key} ${mean(sum[`${nm}|${k}|${key}`] ?? []).toFixed(2)}`).join(' · '));
  }
}
console.log('멈칫 까닭', why);
