/**
 * 배선 테스트 (A1, data/wire.ts) 봇 판: 끝 웨이브 · 분 · 이음 수 · 이음마다 연 수 (갈래 A > 갈래 B).
 *   [WIRE=0|1] npx tsx tools/meeting/wire-bot.ts [판 수=16] [첫 씨앗=1]
 */
import { ARMS } from '../../src/data/chaos';
import { FIXED_DT } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';

const WIRE = process.env.WIRE !== '0';
const runs = Number(process.argv[2] ?? 16);
const first = Number(process.argv[3] ?? 1);
const waves: number[] = [];
const mins: number[] = [];
const wiresN: number[] = [];
const byCat = new Map<string, { opened: number; runs: number; sec: number }>();
for (let s = first; s < first + runs; s++) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, rules: { chaos: true }, fuseRule: 'now', wire: WIRE });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const since = new Map<string, number>();
  for (let i = 0; i < 60 * 60 * 30 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    w.drainEvents();
    if (i % 60 === 0) for (const [a, b] of w.chaos!.wires()) if (!since.has(`${a}>${b}`)) since.set(`${a}>${b}`, w.time);
  }
  const c = w.chaos!;
  waves.push(w.wave);
  mins.push(w.time / 60);
  wiresN.push(c.wires().length);
  for (const [a, b] of c.wires()) {
    const k = `${ARMS[a].cat}>${ARMS[b].cat}`;
    const o = byCat.get(k) ?? { opened: 0, runs: 0, sec: 0 };
    o.opened += c.opened.get(`${a}>${b}`) ?? 0;
    o.runs++;
    o.sec += w.time - (since.get(`${a}>${b}`) ?? w.time);
    byCat.set(k, o);
  }
  console.log(`seed ${s}: wave ${w.wave} · ${(w.time / 60).toFixed(1)}분 · 이음 ${c.wires().map(([a, b]) => `${ARMS[a].name}>${ARMS[b].name}(${c.opened.get(`${a}>${b}`) ?? 0})`).join(', ')}`);
}
const avg = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / Math.max(1, xs.length);
console.log(`\nWIRE=${WIRE ? 1 : 0} 판 ${runs}: 끝 웨이브 ${avg(waves).toFixed(2)} · ${avg(mins).toFixed(2)}분 · 이음 ${avg(wiresN).toFixed(1)}`);
console.log('갈래 A>B: 이음 수 · 초당 연 수');
for (const [k, o] of [...byCat].sort((a, b) => b[1].runs - a[1].runs)) console.log(`  ${k}: ${o.runs} · ${(o.opened / Math.max(1, o.sec)).toFixed(2)}/s`);
