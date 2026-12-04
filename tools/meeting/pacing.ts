/**
 * 판 템포 (12-02 유저: "게임이 좀 루즈해지는 느낌. 아이디어는 도파민이었는데 무대 전장 자체가 루즈해서").
 * 봇 엔드리스 판에서 초마다: 화면 적 수 · 방어선 근처 적 (150px 안) · 처치 · 폭발 · 흔들림. 처치 0 인 초 몫 · 선 근처 0 인 초 몫 · 첫 1분.
 *   [OLDS=꼬리표] [SEEDS=1,2,3] [WALL=1] [JSON=파일] npx tsx tools/meeting/pacing.ts
 * 둘째 줄 (12-02 템포 개선 목표): 첫 3분 처치 0 인 초 · 첫 3분 선 근처 적이 있는 초 · 화면 안 (y>0) 적 · 웨이브 10 · 25~30 화면 적 · 처치 y · 목숨이 깎인 때
 */
import { writeFileSync } from 'node:fs';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
const L = BALANCE.field.defenseLineY;
console.log('field', BALANCE.field.width, 'x', BALANCE.field.height, 'line', L);
const rows: Record<string, number>[] = [];
for (const s of (process.env.SEEDS ?? '1,2,3,4,5,6').split(',').map(Number)) {
  const w = new World({ ...createRunConfig(defaultSave(), 'endless', s), recordEvents: true, rules: { chaos: true }, wall: process.env.WALL === '1', olds: (process.env.OLDS ?? '').split(',').filter(Boolean) });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const per: { t: number; alive: number; near: number; kills: number; chain: number; dmgN: number; big: number; vis: number; nearMax: number; wave: number }[] = [];
  let secK = 0, secC = 0, secD = 0, secBig = 0, acc = 0, aliveS = 0, nearS = 0, visS = 0, nearMax = 0, n = 0;
  let killY = 0, killN = 0, firstKill = -1;
  const leaks: number[] = [];
  const lv: Record<number, [number, number]> = {};
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    const evs = (w as unknown as { events: { type: string; amount?: number; chain?: number; depth?: number; y?: number; boss?: boolean }[] }).events;
    for (const e of evs) {
      if (e.type === 'kill') {
        secK++;
        if (!e.boss) { killY += e.y ?? 0; killN++; }
        if (firstKill < 0) firstKill = w.time;
      }
      if (e.type === 'explosion') secC++;
      if (e.type === 'shake') secBig++;
      if (e.type === 'leak' || e.type === 'wallHit') leaks.push(w.time);
    }
    evs.length = 0;
    let a = 0, nr = 0, v = 0;
    for (const e of w.enemies) if (!e.dead) { a++; if (e.y > -e.radius) v++; if (e.y > L - 150) nr++; }
    aliveS += a; nearS += nr; visS += v; n++;
    if (nr > nearMax) nearMax = nr;
    acc += FIXED_DT;
    if (acc >= 1 && [60, 180, 360].includes(per.length + 1)) lv[per.length + 1] = [w.level, w.chaos!.owned().length];
    if (acc >= 1) { per.push({ t: per.length, alive: aliveS / n, near: nearS / n, kills: secK, chain: secC, dmgN: secD, big: secBig, vis: visS / n, nearMax, wave: w.wave }); secK = secC = secD = secBig = 0; aliveS = nearS = visS = 0; nearMax = 0; n = 0; acc -= 1; }
  }
  const avg = (k: keyof (typeof per)[0]) => per.reduce((t, r) => t + (r[k] as number), 0) / per.length;
  const quiet = per.filter((r) => r.kills === 0).length / per.length;
  const lowNear = per.filter((r) => r.near < 1).length / per.length;
  const early = per.slice(0, 60);
  console.log(`seed ${s} wave ${w.wave} ${(w.time / 60).toFixed(1)}분 | 화면 적 평균 ${avg('alive').toFixed(1)} · 선 근처 ${avg('near').toFixed(1)} | 처치/초 ${avg('kills').toFixed(1)} · 폭발/초 ${avg('chain').toFixed(1)} · 흔들림/초 ${avg('big').toFixed(2)} | 처치 0 인 초 ${(quiet * 100).toFixed(0)}% · 선 근처 0 인 초 ${(lowNear * 100).toFixed(0)}% | 첫 1분 처치/초 ${(early.reduce((t, r) => t + r.kills, 0) / Math.max(1, early.length)).toFixed(1)} · 적 ${(early.reduce((t, r) => t + r.alive, 0) / Math.max(1, early.length)).toFixed(1)}`);
  // 둘째 줄: 템포 목표
  const f3 = per.slice(0, 180);
  const frac = (xs: typeof per, f: (r: (typeof per)[0]) => boolean) => (xs.length ? xs.filter(f).length / xs.length : 0);
  const mean = (xs: typeof per, k: keyof (typeof per)[0]) => (xs.length ? xs.reduce((t, r) => t + (r[k] as number), 0) / xs.length : NaN);
  const w10 = per.filter((r) => r.wave >= 9 && r.wave <= 11);
  const w25 = per.filter((r) => r.wave >= 25 && r.wave <= 30);
  const row = {
    seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2),
    quiet3: +frac(f3, (r) => r.kills === 0).toFixed(3),
    quietAll: +quiet.toFixed(3),
    k60: +(early.reduce((t, r) => t + r.kills, 0) / Math.max(1, early.length)).toFixed(2),
    k3: +mean(f3, 'kills').toFixed(2),
    near3: +frac(f3, (r) => r.nearMax > 0).toFixed(3),
    nearAll: +frac(per, (r) => r.nearMax > 0).toFixed(3),
    lowNear: +lowNear.toFixed(3),
    alive60: +mean(early, 'alive').toFixed(1), vis60: +mean(early, 'vis').toFixed(1),
    vis10: +mean(w10, 'vis').toFixed(1), k10: +mean(w10, 'kills').toFixed(1),
    vis25: +mean(w25, 'vis').toFixed(1), alive25: +mean(w25, 'alive').toFixed(1), k25: +mean(w25, 'kills').toFixed(1),
    killY: +(killY / Math.max(1, killN)).toFixed(0), firstKill: +firstKill.toFixed(1),
    lv60: lv[60]?.[0] ?? NaN, lv180: lv[180]?.[0] ?? NaN, lv360: lv[360]?.[0] ?? NaN, wp180: lv[180]?.[1] ?? NaN, wp360: lv[360]?.[1] ?? NaN,
    leak1: +(leaks[0] ?? -1).toFixed(0), leakSpan: leaks.length ? +(leaks[leaks.length - 1] - leaks[0]).toFixed(0) : -1, leaks: leaks.length,
  };
  rows.push(row);
  console.log(`  └ 첫 3분 처치 0 ${(row.quiet3 * 100).toFixed(0)}% · 처치/초 ${row.k3} · 선 근처 있는 초 ${(row.near3 * 100).toFixed(0)}% (판 ${(row.nearAll * 100).toFixed(0)}%) | 화면 안 적 첫 1분 ${row.vis60} · 웨이브 10 ${row.vis10} · 25~30 ${row.vis25} (처치/초 ${row.k10} · ${row.k25}) | 처치 y ${row.killY} · 첫 처치 ${row.firstKill}초 | 깎임 ${row.leaks}번 첫 ${row.leak1}초 ~ 마지막까지 ${row.leakSpan}초 | 레벨 1·3·6분 ${row.lv60}·${row.lv180}·${row.lv360} 무기 3·6분 ${row.wp180}·${row.wp360}`);
}
if (process.env.JSON) writeFileSync(process.env.JSON, JSON.stringify(rows));
