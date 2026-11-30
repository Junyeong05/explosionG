/**
 * 아웃게임 성장 기획 (11-30 유저: "인게임 성장은 했으니 아웃게임 성장도 기획해 봐, 시각화랑 같이").
 * 판 밖 강화 한 줄이 판을 얼마나 미나: 봇 엔드리스 판을 강화만 바꿔 같은 씨앗으로.
 *   D = 모든 무기 피해 배율 (MetaModifiers.tapDamageMul → chaos D), X = 경험치 배율 (BALANCE.chaos.xpMul 에 곱), L = 시작 목숨 +L
 *   CFG=D,X,L MEET_OUT=<폴더> npx tsx tools/meeting/meta-power.ts <shard> <n> [판 수=24]
 */
import { writeFileSync } from 'node:fs';
import { BALANCE, FIXED_DT, runReward } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const [D, X, L] = (process.env.CFG ?? '1,1,0').split(',').map(Number);
(BALANCE.chaos as unknown as { xpMul: number }).xpMul *= X;
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 24);
const rows: unknown[] = [];
const t0 = Date.now();
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  cfg.meta = { ...cfg.meta, tapDamageMul: D, bonusLife: L };
  const w = new World({ ...cfg, recordEvents: false, rules: { chaos: true } });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) w.step(FIXED_DT, bot.think(w, FIXED_DT));
  const c = w.chaos!;
  rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), parts: runReward(w.wave, w.kills), level: w.level, weapons: c.owned().length, fused: c.parent.size });
}
writeFileSync(`${OUT}/meta-${D}-${X}-${L}-${shard}.json`, JSON.stringify(rows));
console.log(`meta ${D},${X},${L} shard ${shard}: ${rows.length} runs, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
