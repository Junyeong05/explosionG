/**
 * 아웃게임 성장 기획 (11-30 유저: "인게임 성장은 했으니 아웃게임 성장도 기획해 봐, 시각화랑 같이").
 * 판 밖 강화 한 줄이 판을 얼마나 미나: 봇 엔드리스 판을 강화만 바꿔 같은 씨앗으로.
 *   D = 모든 무기 피해 배율 (MetaModifiers.tapDamageMul → chaos D), X = 경험치 배율 (BALANCE.chaos.xpMul 에 곱), L = 시작 목숨 +L
 *   CFG=D,X,L MEET_OUT=<폴더> npx tsx tools/meeting/meta-power.ts <shard> <n> [판 수=24]
 */
import { writeFileSync } from 'node:fs';
import { BALANCE, FIXED_DT, runReward } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import { FEEL_G } from '../../src/data/feel-g';
import { WALL } from '../../src/data/wall';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const [D, X, L] = (process.env.CFG ?? '1,1,0').split(',').map(Number);
(BALANCE.chaos as unknown as { xpMul: number }).xpMul *= X;
// CAP=0 이면 몫 상한 끔 (12-01 유저: "빡세게 키웠는데 왜 딜을 다른 데로 이월?")
if (process.env.CAP === '0') (FEEL_G as { capOn: boolean }).capOn = false;
// CAP=give 이면 깎지 않고 나눠 주기만
if (process.env.CAP === 'give') (FEEL_G as { noCut: boolean }).noCut = true;
if (process.env.WALLHP) (WALL as { hp: number }).hp = Number(process.env.WALLHP);
if (process.env.WALLLEAK) (WALL as { perLeak: number }).perLeak = Number(process.env.WALLLEAK);
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 24);
const rows: unknown[] = [];
const t0 = Date.now();
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  cfg.meta = { ...cfg.meta, tapDamageMul: D, bonusLife: L };
  // WALL=1 이면 벽 (12-01), WALLHP · WALLLEAK 로 체력 · 한 방 바꿔 보기
  const w = new World({ ...cfg, recordEvents: false, rules: { chaos: true }, wall: process.env.WALL === '1', olds: (process.env.OLDS ?? '').split(',').filter(Boolean) });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) w.step(FIXED_DT, bot.think(w, FIXED_DT));
  const c = w.chaos!;
  // 1등 몸의 피해 몫 · 그 몸이 낸 피해 (판 전체)
  const by = new Map<string, number>();
  let tot = 0;
  for (const [k, v] of c.dmgBy) if (ARMS[k]) { by.set(c.rootOf(k), (by.get(c.rootOf(k)) ?? 0) + v); tot += v; }
  const top = Math.max(0, ...by.values());
  rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), parts: runReward(w.wave, w.kills), level: w.level, weapons: c.owned().length, fused: c.parent.size, top: tot ? +(top / tot).toFixed(3) : 0, dmg: Math.round(tot) });
}
const tag = `${process.env.CAP === '0' ? '-nocap' : process.env.CAP === 'give' ? '-give' : ''}${process.env.WALL === '1' ? `-wall${process.env.WALLHP ?? ''}x${process.env.WALLLEAK ?? ''}` : ''}`;
writeFileSync(`${OUT}/meta-${D}-${X}-${L}${tag}-${shard}.json`, JSON.stringify(rows));
console.log(`meta ${D},${X},${L} shard ${shard}: ${rows.length} runs, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
