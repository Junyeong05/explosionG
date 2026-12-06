/**
 * 무기 개수 · 초반 긴장 (12-05, 유저: "합성 없이 무기만 여러 개 골라도 초반부터 밸류가 다 높다. 무기 갯수 제한?").
 * 보통 엔드리스 봇 판. 웨이브마다: 공격 무기 수 · 몸 수 · 무기 레벨 합 · 합성 수 · 적이 방어선에 가장 가까이 온 정도 (0 위 ~ 1 선) ·
 * 새어 나간 적 · 적 잡는 시간 · 화면 적 수. 판 끝 웨이브 · 분.
 *   [CAP=4] [CAPB=1] [OLDS=..] MEET_OUT=<폴더> npx tsx tools/meeting/arm-count.ts <샤드> <샤드 수> [판 수=48]
 * CAP = 공격 무기 몸 상한 (RunConfig.armCap), CAPB = 보스(5웨이브)마다 늘어나는 자리
 */
import { writeFileSync } from 'node:fs';
import { ARMS } from '../../src/data/chaos';
import { FIXED_DT } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { THIN } from '../../src/data/fix-thin';
import { OUT, shardArgs } from './common';

// 개선 thin: THIN_BOOST · THIN_CD · THIN_COUNT="a,b,c,d,e" (Lv1~5) 로 바꿔 본다
if (process.env.THIN_BOOST) THIN.boost = process.env.THIN_BOOST.split(',').map(Number);
if (process.env.THIN_CD) THIN.cd = process.env.THIN_CD.split(',').map(Number);
if (process.env.THIN_COUNT) THIN.count = process.env.THIN_COUNT.split(',').map(Number);

const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
const CAP = Number(process.env.CAP ?? 0);
const CAPB = Number(process.env.CAPB ?? 0);
const WMAX = 30;
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 48);
const rows: unknown[] = [];
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, recordEvents: true, rules: { chaos: true }, fuseRule: 'now', olds: OLDS, armCap: CAP || undefined, armCapPerBoss: CAPB || undefined });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const W = Array.from({ length: WMAX + 1 }, () => ({ arms: 0, bodies: 0, lv: 0, fus: 0, near: 0, leak: 0, alive: 0, n: 0, ttk: [] as number[], kills: 0 }));
  const born = new Map<number, { t: number; e: { dead: boolean; hp: number }; boss: boolean }>();
  let fus = 0;
  for (let i = 0; i < 60 * 60 * 30 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    const B = W[Math.min(WMAX, w.wave)];
    const c = w.chaos!;
    const line = c.LINE;
    for (const e of w.enemies) {
      if (!born.has(e.id)) born.set(e.id, { t: w.time, e, boss: !!e.def.boss });
      if (!e.def.boss && !e.dead) B.near = Math.max(B.near, e.y / line);
    }
    if (i % 3 === 0)
      for (const [id, o] of born)
        if (o.e.dead) {
          if (!o.boss && o.e.hp <= 0) B.ttk.push(w.time - o.t);
          born.delete(id);
        }
    for (const ev of w.drainEvents() as { type: string; damage?: number }[]) {
      if (ev.type === 'leak') B.leak += ev.damage ?? 1;
      else if (ev.type === 'kill') B.kills++;
      else if (ev.type === 'fuse' || ev.type === 'fusion') fus++;
    }
    if (i % 30 === 0) {
      const arms = c.owned().filter((id) => ARMS[id].cat !== 'passive' && !ARMS[id].fusion);
      B.arms += arms.length;
      B.bodies += c.bodyCount();
      B.lv += arms.reduce((t, id) => t + c.lv(id), 0);
      B.fus += fus;
      B.alive += w.enemies.length;
      B.n++;
    }
  }
  const med = (a: number[]) => (a.length ? a.sort((x, y) => x - y)[a.length >> 1] : null);
  rows.push({
    seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2),
    waves: W.map((b) => (b.n ? { arms: b.arms / b.n, bodies: b.bodies / b.n, lv: b.lv / b.n, fus: b.fus / b.n, near: b.near, leak: b.leak, alive: b.alive / b.n, ttk: med(b.ttk), kills: b.kills } : null)),
  });
}
const tag = (CAP ? `cap${CAP}${CAPB ? `+${CAPB}` : ''}` : 'now') + (OLDS.length ? `-old-${OLDS.join('+')}` : '');
writeFileSync(`${OUT}/arm-${tag}-${shard}.json`, JSON.stringify(rows));
console.log(`arm-count ${tag} shard ${shard}: ${rows.length} 판`);
