/**
 * 판 템포 (12-02 유저: "게임이 좀 루즈해지는 느낌. 아이디어는 도파민이었는데 무대 전장 자체가 루즈해서").
 * 봇 엔드리스 판에서 초마다: 화면 적 수 · 방어선 근처 적 (150px 안) · 처치 · 폭발 · 흔들림. 처치 0 인 초 몫 · 선 근처 0 인 초 몫 · 첫 1분.
 *   [OLDS=꼬리표] [SEEDS=1,2,3] npx tsx tools/meeting/pacing.ts
 */
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
const L = BALANCE.field.defenseLineY;
console.log('field', BALANCE.field.width, 'x', BALANCE.field.height, 'line', L);
for (const s of (process.env.SEEDS ?? '1,2,3,4,5,6').split(',').map(Number)) {
  const w = new World({ ...createRunConfig(defaultSave(), 'endless', s), recordEvents: true, rules: { chaos: true }, olds: (process.env.OLDS ?? '').split(',').filter(Boolean) });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const per: { t: number; alive: number; near: number; kills: number; chain: number; dmgN: number; big: number }[] = [];
  let secK = 0, secC = 0, secD = 0, secBig = 0, acc = 0, aliveS = 0, nearS = 0, n = 0;
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    const evs = (w as unknown as { events: { type: string; amount?: number; chain?: number; depth?: number }[] }).events;
    for (const e of evs) {
      if (e.type === 'kill') secK++;
      if (e.type === 'explosion') secC++;
      if (e.type === 'shake') secBig++;
    }
    evs.length = 0;
    let a = 0, nr = 0;
    for (const e of w.enemies) if (!e.dead) { a++; if (e.y > L - 150) nr++; }
    aliveS += a; nearS += nr; n++;
    acc += FIXED_DT;
    if (acc >= 1) { per.push({ t: per.length, alive: aliveS / n, near: nearS / n, kills: secK, chain: secC, dmgN: secD, big: secBig }); secK = secC = secD = secBig = 0; aliveS = nearS = 0; n = 0; acc -= 1; }
  }
  const avg = (k: keyof (typeof per)[0]) => per.reduce((t, r) => t + (r[k] as number), 0) / per.length;
  const quiet = per.filter((r) => r.kills === 0).length / per.length;
  const lowNear = per.filter((r) => r.near < 1).length / per.length;
  const early = per.slice(0, 60);
  console.log(`seed ${s} wave ${w.wave} ${(w.time / 60).toFixed(1)}분 | 화면 적 평균 ${avg('alive').toFixed(1)} · 선 근처 ${avg('near').toFixed(1)} | 처치/초 ${avg('kills').toFixed(1)} · 폭발/초 ${avg('chain').toFixed(1)} · 흔들림/초 ${avg('big').toFixed(2)} | 처치 0 인 초 ${(quiet * 100).toFixed(0)}% · 선 근처 0 인 초 ${(lowNear * 100).toFixed(0)}% | 첫 1분 처치/초 ${(early.reduce((t, r) => t + r.kills, 0) / Math.max(1, early.length)).toFixed(1)} · 적 ${(early.reduce((t, r) => t + r.alive, 0) / Math.max(1, early.length)).toFixed(1)}`);
}
