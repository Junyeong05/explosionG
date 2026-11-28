/**
 * 합친 무기가 판을 덮나 (11-28 유저: "합성이 3단 4단까지 쉽게 훅훅 되고, 걔네가 완전 dominant 해져서 다른 것들 이펙트가 묻힌다. 무기를 추가했는데 제대로 안 보인다")
 * 보통 엔드리스 봇 판 (세이브 기본 합성 문 · 또는 RULE · LAB=1 이면 합성 시험판). 30초마다:
 *   몸(뿌리)마다 무기 수 · 그 30초 피해 몫 · 화면에 있는 물체 수 몫 · 반응/고리 수
 *   MEET_OUT=<폴더> [RULE=width|now|...] [LAB=1] npx tsx tools/meeting/dominance.ts <shard> <n> [판 수=24]
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import type { FuseRule } from '../../src/data/fuseRules';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const RULE = process.env.RULE as FuseRule | undefined;
const LAB = !!process.env.LAB;
const tag = `dom-${LAB ? 'lab' : RULE ?? 'save'}`;
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 24);
const rows: unknown[] = [];
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, ...(RULE ? { fuseRule: RULE } : {}), ...(LAB ? { fusionLab: true } : {}), recordEvents: true, rules: { chaos: true } });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const c = w.chaos!;
  const samples: unknown[] = [];
  let lastDmg = new Map<string, number>();
  let actorAcc = new Map<string, number>();
  let actorN = 0;
  let fx = new Map<string, number>();
  let acc = 0;
  let firstBody: Record<number, number> = {};
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    const evs = (w as unknown as { events: { type: string; src?: string }[] }).events;
    for (const ev of evs) if (ev.type === 'react' && ev.src) fx.set(c.rootOf(ev.src), (fx.get(c.rootOf(ev.src)) ?? 0) + 1);
    evs.length = 0;
    if (i % 6 === 0) {
      actorN++;
      for (const a of c.actors) if (a.t >= 0 && a.src && ARMS[a.src]) {
        const r = c.rootOf(a.src);
        actorAcc.set(r, (actorAcc.get(r) ?? 0) + 1);
      }
    }
    acc += FIXED_DT;
    if (acc >= 30) {
      acc = 0;
      const dmg = new Map<string, number>();
      for (const [k, v] of c.dmgBy) if (ARMS[k]) dmg.set(c.rootOf(k), (dmg.get(c.rootOf(k)) ?? 0) + v);
      const win = new Map<string, number>();
      let tot = 0;
      for (const [k, v] of dmg) {
        const d = v - (lastDmg.get(k) ?? 0);
        if (d > 0) (win.set(k, d), (tot += d));
      }
      lastDmg = dmg;
      const roots = c.owned().filter((id) => ARMS[id].cat !== 'passive' && c.rootOf(id) === id);
      const size = (r: string) => c.bodyMembers(r).length;
      for (const r of roots) {
        const n = size(r);
        for (let k = 2; k <= n; k++) if (firstBody[k] === undefined) firstBody[k] = +(w.time / 60).toFixed(2);
      }
      let aTot = 0;
      for (const v of actorAcc.values()) aTot += v;
      const top = [...win].sort((a, b) => b[1] - a[1])[0];
      const topA = [...actorAcc].sort((a, b) => b[1] - a[1])[0];
      samples.push({
        min: +(w.time / 60).toFixed(1), wave: w.wave, weapons: c.attackOwned().length, bodies: roots.length,
        maxBody: Math.max(1, ...roots.map(size)),
        topDmg: top ? +(top[1] / tot).toFixed(3) : 0, topDmgBody: top ? size(top[0]) : 0,
        topAct: topA ? +(topA[1] / Math.max(1, aTot)).toFixed(3) : 0, topActBody: topA ? size(topA[0]) : 0,
        fusedDmg: +([...win].filter(([k]) => size(k) > 1).reduce((t, [, v]) => t + v, 0) / Math.max(1, tot)).toFixed(3),
        fusedAct: +([...actorAcc].filter(([k]) => size(k) > 1).reduce((t, [, v]) => t + v, 0) / Math.max(1, aTot)).toFixed(3),
        reacts: [...fx.values()].reduce((a, b) => a + b, 0),
        idle: roots.filter((r) => (win.get(r) ?? 0) < tot * 0.02).length,
      });
      actorAcc = new Map();
      actorN = 0;
      fx = new Map();
    }
  }
  rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), firstBody, samples });
}
writeFileSync(`${OUT}/${tag}-${shard}.json`, JSON.stringify(rows));
console.log(`${tag} shard ${shard}: ${rows.length}`);
