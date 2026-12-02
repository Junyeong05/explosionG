/**
 * 방어선 앞 긴장 (개선 tension, 12-02 유저: "전장 자체가 루즈해서 도파민 맛이 안 난다").
 * 봇 엔드리스 도파민 판에서: 선 140px 안에 적이 있는 초 · 그중 플레이어가 알아챌 신호가 있는 초 · 마지막 목숨 초 ·
 * 새기 전 경고 시간 · 선 가까이서 잡은 처치 (아슬) 수 · 그 경험치.
 *   [OLDS=꼬리표] [SEEDS=1,..] [JSON=파일] npx tsx tools/meeting/tension.ts
 * 신호: 전 = 예전 그림 규칙 (목숨이 깎인 그 초에 선이 0.4초 굵어짐 · 흔들림 0.35 뿐, 다가오는 적에는 아무것도 없음),
 *       지금 = src/feedback/Tension.ts 가 고른 그대로 (선 눈금 · 적 표시 · 마지막 목숨 심장 · 아슬 · 깎일 때 쿵).
 * 판이 끝나기 전 1분 (몸통) 과 마지막 1분 (무너짐) 을 나눠 센다 (봇 판은 목숨이 마지막에 몰려 깎인다).
 */
import { writeFileSync } from 'node:fs';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { TENSION } from '../../src/data/fix-tension';
import { Tension } from '../../src/feedback/Tension';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import type { SimEvent } from '../../src/sim/events';
import { World } from '../../src/sim/World';

const L = BALANCE.field.defenseLineY;
const Z = TENSION.zone;
const seeds = (process.env.SEEDS ?? '1,2,3,4,5,6,7,8').split(',').map(Number);
const olds = (process.env.OLDS ?? '').split(',').filter(Boolean);
const rows: Record<string, number>[] = [];

interface Sec { near: boolean; n70: boolean; sigOld: boolean; sigNow: boolean; last: boolean; c70: number; clutch: number; leak: number }

for (const s of seeds) {
  const w = new World({ ...createRunConfig(defaultSave(), 'endless', s), recordEvents: true, rules: { chaos: true }, olds });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const ten = new Tension();
  // 적마다 마지막 자리 · 선 140 · 70 안에 처음 들어온 판 시각 (새기 전 경고 시간)
  const seen = new Map<number, { y: number; t140: number; t70: number }>();
  const leads: number[] = [];
  const leads70: number[] = [];
  const per: Sec[] = [];
  const blank = (): Sec => ({ near: false, n70: false, sigOld: false, sigNow: false, last: false, c70: 0, clutch: 0, leak: 0 });
  let cur = blank();
  let acc = 0, stops = 0, shown = 0, beatSec = 0;
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    const evs = (w as unknown as { events: SimEvent[] }).events;
    let leakNow = false;
    for (const e of evs) {
      if (e.type === 'kill' && !e.boss && L - e.y <= TENSION.close && L - e.y >= 0) cur.c70++;
      if (e.type === 'leak') ((leakNow = true), (cur.leak += e.damage));
      if (e.type === 'clutch') cur.clutch++;
    }
    const m = ten.step(w, evs, FIXED_DT);
    evs.length = 0;
    const alive = new Set<number>();
    let n140 = false, n70 = false;
    for (const e of w.enemies) {
      if (e.dead || e.atWall) continue;
      alive.add(e.id);
      let r = seen.get(e.id);
      if (!r) seen.set(e.id, (r = { y: e.y, t140: -1, t70: -1 }));
      r.y = e.y;
      if (e.y >= L - Z) ((n140 = true), r.t140 < 0 && (r.t140 = w.time));
      if (e.y >= L - TENSION.close) ((n70 = true), r.t70 < 0 && (r.t70 = w.time));
    }
    for (const [id, r] of seen) {
      if (alive.has(id)) continue;
      seen.delete(id);
      if (leakNow && r.y >= L - 8) {
        leads.push(r.t140 >= 0 ? w.time - r.t140 : 0);
        leads70.push(r.t70 >= 0 ? w.time - r.t70 : 0);
      }
    }
    cur.near ||= n140;
    cur.n70 ||= n70;
    cur.sigOld ||= leakNow;
    cur.sigNow ||= m.ticks > 0 || m.marks > 0 || m.beat || m.clutch > 0 || m.leak > 0;
    cur.last ||= m.beat;
    if (m.beat) beatSec += FIXED_DT;
    if (m.stop > 0) stops++;
    shown += m.clutchShown;
    acc += FIXED_DT;
    if (acc >= 1) ((acc -= 1), per.push(cur), (cur = blank()));
  }
  const body = per.slice(0, Math.max(0, per.length - 60));
  const tail = per.slice(Math.max(0, per.length - 60));
  const frac = (xs: Sec[], f: (r: Sec) => boolean) => (xs.length ? +(xs.filter(f).length / xs.length).toFixed(3) : 0);
  const share = (xs: Sec[], f: (r: Sec) => boolean, g: (r: Sec) => boolean) => {
    const a = xs.filter(f);
    return a.length ? +(a.filter(g).length / a.length).toFixed(3) : NaN;
  };
  const sum = (xs: Sec[], k: 'c70' | 'clutch' | 'leak') => xs.reduce((a, r) => a + r[k], 0);
  const mean = (xs: number[]) => (xs.length ? +(xs.reduce((a, b) => a + b, 0) / xs.length).toFixed(2) : NaN);
  const row = {
    seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), sec: per.length, kills: w.kills,
    near: frac(per, (r) => r.near), nearBody: frac(body, (r) => r.near), nearTail: frac(tail, (r) => r.near), n70: frac(per, (r) => r.n70),
    sigOld: share(per, (r) => r.near, (r) => r.sigOld), sigNow: share(per, (r) => r.near, (r) => r.sigNow),
    lead: mean(leads), lead70: mean(leads70), leaks: sum(per, 'leak'),
    lastSec: per.filter((r) => r.last).length, beatSec: +beatSec.toFixed(1),
    c70: sum(per, 'c70'), c70Body: sum(body, 'c70'), clutch: sum(per, 'clutch'), clutchBody: sum(body, 'clutch'), shown, stops,
    xp: Math.round((w as unknown as { tensionXpAll: number }).tensionXpAll), level: w.level,
  };
  rows.push(row);
  console.log(JSON.stringify(row));
}
const n = rows.length;
const avg: Record<string, number> = {};
for (const r of rows) for (const [k, v] of Object.entries(r)) if (k !== 'seed' && Number.isFinite(v)) avg[k] = (avg[k] ?? 0) + v / n;
console.log('평균', JSON.stringify(Object.fromEntries(Object.entries(avg).map(([k, v]) => [k, +v.toFixed(3)]))));
if (process.env.JSON) writeFileSync(process.env.JSON, JSON.stringify(rows));
