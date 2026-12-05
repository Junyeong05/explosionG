/**
 * 갈래별 실전 세기 (12-05 유저: "정령들이 너무 센 느낌, 엄청 많이 쏜다"): 봇 엔드리스 도파민 판, 판 끝에
 * 가진 공격 무기마다 제 이름 피해 몫 × 가진 무기 수 (1 = 평균 무기). 갈래별 가운데값 · 평균 · 무기 수 · 초당 쏜 탄.
 *   MEET_OUT=<폴더> [OLDS=a,b] npx tsx tools/meeting/cat-share.ts <shard> <n> [판 수=48]
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 48);
const rows: unknown[] = [];
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, recordEvents: false, rules: { chaos: true }, olds: OLDS });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const c = w.chaos!;
  const shots = new Map<string, number>();
  const seen = new Set<number>();
  const held = new Map<string, number>();
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    if (i % 3 === 0) {
      for (const a of c.actors) if (a.kind === 'bullet' && a.src && !seen.has(a.id)) (seen.add(a.id), shots.set(a.src, (shots.get(a.src) ?? 0) + 1));
      if (seen.size > 20000) seen.clear();
    }
    if (i % 60 === 0) for (const id of c.attackOwned()) held.set(id, (held.get(id) ?? 0) + 1);
  }
  const own = c.attackOwned();
  let tot = 0;
  for (const id of own) tot += c.dmgBy.get(id) ?? 0;
  rows.push({
    seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2),
    w: own.map((id) => ({ id, cat: ARMS[id].cat, lv: c.lv(id), fused: c.inBody(id), rel: +(((c.dmgBy.get(id) ?? 0) / Math.max(1, tot)) * own.length).toFixed(3), sps: +((shots.get(id) ?? 0) / Math.max(1, held.get(id) ?? 1)).toFixed(2) })),
  });
}
writeFileSync(`${OUT}/cat${OLDS.length ? '-' + OLDS.join('_') : ''}-${shard}.json`, JSON.stringify(rows));
console.log('done', shard);
