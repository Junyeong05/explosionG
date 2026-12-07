/**
 * 초반 (웨이브 1~5) 봇 판: 맞힘마다 배율을 쪼개 기록 + 화면 숫자 합치기를 Renderer 처럼 흉내.
 *   npx tsx <this> [판 수=12] [끝 웨이브=5] [OLDS=..]
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { ARMS } from '../../src/data/chaos';
import { FIXED_DT } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { NORM, GROW } from '../../src/data/fix-norm';
import { RAMP } from '../../src/data/fix-early';

const RUNS = Number(process.argv[2] ?? 12);
const WEND = Number(process.argv[3] ?? 5);
const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
const OUT = process.env.MEET_OUT ?? 'out/early-hits';
mkdirSync(OUT, { recursive: true });

interface Ctx {
  src: string; source: string; inAmt: number; exp: number; infest: number; poly: number; indir: number;
  sig: number; feel: number; hp: number; maxHp: number; frozen: boolean; sigOn: boolean;
}
interface HitRec {
  run: number; t: number; x: number; y: number; wave: number; src: string; source: string; amount: number; inAmt: number;
  exp: number; infest: number; poly: number; indir: number; sig: number; feel: number; tcap: number;
  hp: number; maxHp: number; nominal: number; lv: number; fused: boolean; quiet: boolean; nArms: number; frozen: boolean;
  wmul: { eff: number; norm: number; grow: number; ramp: number; fuse: number; dmgMul: number; pdmg: number };
}
const hits: HitRec[] = [];
const kills: { run: number; wave: number; src: string; chainKills: number }[] = [];
const expl: Record<string, number> = {};
const hpByWave: Record<number, number[]> = {};
const boostLog: { run: number; t: number; wave: number; boost: number; capF: number; boosted: string[]; capped: string | null; nArms: number }[] = [];
const armsLog: { run: number; wave: number; t: number; arms: [string, number][] }[] = [];

for (let run = 1; run <= RUNS; run++) {
  const cfg = createRunConfig(defaultSave(), 'endless', run);
  const w = new World({ ...cfg, recordEvents: true, rules: { chaos: true }, fuseRule: 'now', olds: OLDS } as never);
  const bot = new Bot({ seed: run, pressDelay: [0.12, 0.28] });
  const W = w as unknown as Record<string, any>;
  const c = w.chaos as unknown as Record<string, any>;
  const stack: Ctx[] = [];
  // 무기 배율 캐시 (0.25초)
  const cache = new Map<string, { at: number; v: HitRec['wmul']; nominal: number; lv: number; fused: boolean }>();
  const wm = (src: string) => {
    const k = cache.get(src);
    if (k && w.time - k.at < 0.25) return k;
    const spec = ARMS[src];
    const lv = Math.min(5, Math.max(1, c.lv(src)));
    const eff = c.eff(spec);
    const norm = NORM[src] ?? 1;
    const g = GROW[src];
    const grow = g ? g ** ((lv - 3) / 2) : 1;
    const ramp = RAMP[lv] ?? 1;
    const dmgMul = c.dmgMul(spec);
    const fuse = dmgMul / (eff.dmg * norm * grow * ramp * (spec.cat === 'summon' ? 1 + 0.2 * c.lv('arm_summoner') : 1));
    const pdmg = eff.p.dmg ?? eff.p.dps ?? 1;
    const v = { eff: eff.dmg, norm, grow, ramp, fuse, dmgMul, pdmg };
    const r = { at: w.time, v, nominal: w.stats.tapDamage * dmgMul * pdmg, lv: c.lv(src), fused: !!c.fusion?.has(src) };
    cache.set(src, r);
    return r;
  };
  const origHit = W.hitEnemy.bind(w);
  W.hitEnemy = (e: any, amount: number, source: string, chainId: number, crit: boolean, depth: number, ex?: any) => {
    stack.push({
      src: W.chainSrc.get(chainId) ?? '', source, inAmt: amount, exp: 1, infest: e.infest > 0 ? 1.5 : 1, poly: e.poly > 0 ? 2 : 1,
      indir: 1, sig: 1, feel: 1, hp: e.hp, maxHp: e.maxHp, frozen: e.frozen > 0, sigOn: false,
    });
    (stack[stack.length - 1] as any).quiet = c.sig.quiet.has(chainId);
    try {
      origHit(e, amount, source, chainId, crit, depth, ex);
    } finally {
      stack.pop();
    }
  };
  const exp = W.exp;
  const origMod = exp.modifyDamage.bind(exp);
  exp.modifyDamage = (e: any, dmg: number, tag: any, ct: any) => {
    const r = origMod(e, dmg, tag, ct);
    const top = stack[stack.length - 1];
    if (top && dmg > 0 && r >= 0) top.exp = r / dmg;
    return r;
  };
  const origPre = c.sig.pre.bind(c.sig);
  c.sig.pre = (e: any, src: any, dmg: number, chainId: number) => {
    const r = origPre(e, src, dmg, chainId);
    const top = stack[stack.length - 1];
    if (top && dmg > 0) top.sig = r / dmg;
    return r;
  };
  const origFeel = c.feelG.hit.bind(c.feelG);
  c.feelG.hit = (src: string, dmg: number, hp: number) => {
    const r = origFeel(src, dmg, hp);
    const top = stack[stack.length - 1];
    if (top && dmg > 0) top.feel = r / dmg;
    return r;
  };
  const origKill = W.killEnemy.bind(w);
  W.killEnemy = (e: any, chainId: number, overflow = 0, depth = 0) => {
    origKill(e, chainId, overflow, depth);
    const ch = W.chains.get(chainId);
    kills.push({ run, wave: w.wave, src: W.chainSrc.get(chainId) ?? '', chainKills: ch?.kills ?? 0 });
  };
  const origEmit = W.emit.bind(w);
  W.emit = (ev: any) => {
    if (ev.type === 'hit') {
      const top = stack[stack.length - 1];
      const src = ev.src ?? '';
      const m = src && ARMS[src] ? wm(src) : null;
      const arms = c.owned().filter((id: string) => ARMS[id].cat !== 'passive' && !ARMS[id].fusion);
      const indir = top && top.source !== 'tap' && top.source !== 'exp' ? 1 : 1;
      const base = top ? top.inAmt * top.exp * top.infest * top.poly * top.sig * top.feel * indir : ev.amount;
      hits.push({
        run, t: w.time, x: ev.x, y: ev.y, wave: w.wave, src, source: top?.source ?? '?', amount: ev.amount, inAmt: top?.inAmt ?? ev.amount,
        exp: top?.exp ?? 1, infest: top?.infest ?? 1, poly: top?.poly ?? 1, indir, sig: top?.sig ?? 1, feel: top?.feel ?? 1,
        tcap: base > 0 ? ev.amount / base : 1, hp: top?.hp ?? 0, maxHp: top?.maxHp ?? 0,
        nominal: m?.nominal ?? 0, lv: m?.lv ?? 0, fused: m?.fused ?? false, quiet: (top as any)?.quiet ?? false, nArms: arms.length, frozen: top?.frozen ?? false,
        wmul: m?.v ?? { eff: 1, norm: 1, grow: 1, ramp: 1, fuse: 1, dmgMul: 1, pdmg: 1 },
      });
    } else if (ev.type === 'explosion') {
      expl[ev.source] = (expl[ev.source] ?? 0) + 1;
    }
    return origEmit(ev);
  };
  const origSpawn = W.spawnEnemy.bind(w);
  W.spawnEnemy = (...a: any[]) => {
    const e = origSpawn(...a);
    if (e && !e.def.boss) (hpByWave[w.wave] ??= []).push(e.maxHp);
    return e;
  };
  let lastLog = -1;
  for (let i = 0; i < 60 * 60 * 15 && w.phase !== 'ended' && w.wave <= WEND; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    w.drainEvents();
    if (Math.floor(w.time) !== lastLog) {
      lastLog = Math.floor(w.time);
      const fg = c.feelG;
      const arms = c.owned().filter((id: string) => ARMS[id].cat !== 'passive' && !ARMS[id].fusion);
      boostLog.push({ run, t: w.time, wave: w.wave, boost: fg.boost, capF: fg.capF, boosted: [...fg.boosted], capped: fg.capped, nArms: arms.length });
      if (lastLog % 5 === 0) armsLog.push({ run, wave: w.wave, t: w.time, arms: c.owned().map((id: string) => [id, c.lv(id)]) });
    }
  }
  console.log(`run ${run}: wave ${w.wave} t ${w.time.toFixed(0)} hits ${hits.filter((h) => h.run === run).length}`);
}

// ─── 화면 숫자 흉내 (Renderer 'hit' → addSmall (D 미만, 36px, 0.7초 모음) / DamageNumbers.add (같은 색 · 26px · 0.15초 안이면 더함)) ───
interface Num { run: number; x: number; y: number; src: string; born: number; value: number; parts: HitRec[] }
const shown: Num[] = [];
const D0 = (wave: number) => 14 * 0.25 * 0.925 ** (wave - 1);
for (let run = 1; run <= RUNS; run++) {
  const hs = hits.filter((h) => h.run === run);
  const live: Num[] = [];
  const small: { src: string; x: number; y: number; sum: number; t0: number; parts: HitRec[] }[] = [];
  const add = (x: number, y: number, value: number, src: string, t: number, parts: HitRec[]) => {
    for (const n of live) {
      if (t - n.born > 0.65) continue;
      if (t - n.born > 0.15 || n.src !== src) continue;
      if ((n.x - x) ** 2 + (n.y - y) ** 2 <= 26 * 26) {
        n.value += value;
        n.parts.push(...parts);
        return;
      }
    }
    const n = { run, x, y, src, born: t, value, parts: [...parts] };
    live.push(n);
    shown.push(n);
    if (live.length > 200) live.splice(0, 100);
  };
  const flush = (t: number) => {
    for (let i = small.length - 1; i >= 0; i--) {
      const b = small[i];
      if (t - b.t0 >= 0.7) {
        add(b.x, b.y, b.sum, b.src, t, b.parts);
        small.splice(i, 1);
      }
    }
  };
  for (const h of hs) {
    flush(h.t);
    const y = h.y - 8;
    if (h.src && h.amount < D0(h.wave)) {
      let done = false;
      for (const b of small) {
        if (b.src !== h.src) continue;
        if ((b.x - h.x) ** 2 + (b.y - y) ** 2 > 36 * 36) continue;
        b.sum += h.amount;
        b.x = h.x;
        b.y = y;
        b.parts.push(h);
        done = true;
        break;
      }
      if (!done) small.push({ src: h.src, x: h.x, y, sum: h.amount, t0: h.t, parts: [h] });
    } else add(h.x, y, h.amount, h.src, h.t, [h]);
  }
}
{
  const vals = shown.map((n) => n.value);
  const q2 = (a: number[], p: number) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * p))];
  const bigN = shown.filter((n) => n.value >= 60);
  console.log(`
== 화면 숫자 (흉내) ${shown.length}개: 중간 ${q2(vals, 0.5).toFixed(1)} p90 ${q2(vals, 0.9).toFixed(1)} p99 ${q2(vals, 0.99).toFixed(1)}, ≥60 ${bigN.length} (${((100 * bigN.length) / shown.length).toFixed(2)}%)`);
  for (let wv = 1; wv <= WEND; wv++) {
    const a = shown.filter((n) => n.parts[0].wave === wv);
    const b = a.filter((n) => n.value >= 60);
    console.log(`  w${wv}: 숫자 ${a.length}, ≥60 ${b.length} (${((100 * b.length) / Math.max(1, a.length)).toFixed(1)}%), 무기 수 평균 ${(a.reduce((t, n) => t + n.parts[0].nArms, 0) / Math.max(1, a.length)).toFixed(1)}`);
  }
  // ≥60 숫자 원인 나누기
  let single = 0, merged = 0, overkill = 0;
  const cause = new Map<string, number>();
  const bySrc = new Map<string, number>();
  for (const n of bigN) {
    const mx = Math.max(...n.parts.map((p) => p.amount));
    const enemies = new Set(n.parts.map((p) => `${p.maxHp.toFixed(3)}:${p.hp.toFixed(3)}`)).size;
    if (mx >= 60) single++;
    else merged++;
    // 체력 넘은 몫
    const eff = n.parts.reduce((t, p) => t + Math.min(p.amount, Math.max(0, p.hp)), 0);
    if (eff < 60) overkill++;
    const top = n.parts.reduce((a, b) => (b.amount > a.amount ? b : a));
    const tags: string[] = [];
    if (mx < 60) tags.push(n.parts.length > 1 ? '여러 맞힘 합침' : '?');
    if (n.parts.some((p) => p.exp > 1.01)) tags.push('얼음×2.5');
    if (n.parts.some((p) => p.feel > 1.01)) tags.push('넘침 나눔');
    if (n.parts.some((p) => p.sig > 1.01)) tags.push('맛(sig)');
    if (n.parts.some((p) => p.infest > 1 || p.poly > 1)) tags.push('떼/변이');
    if (n.parts.some((p) => p.fused)) tags.push('합성');
    if (mx >= 60 && !tags.length) tags.push('한 방 자체가 큼');
    for (const t of tags) cause.set(t, (cause.get(t) ?? 0) + 1);
    const k = `${top.src}${top.fused ? '(합)' : ''}`;
    bySrc.set(k, (bySrc.get(k) ?? 0) + 1);
    void enemies;
  }
  console.log(`≥60 숫자: 한 맞힘이 60+ ${single} · 60 아래 맞힘을 합친 것 ${merged} · 적 체력 넘긴 몫 빼면 60 아래 ${overkill}`);
  console.log('≥60 숫자 원인 (겹침 있음):', [...cause].sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${v} (${((100 * v) / bigN.length).toFixed(0)}%)`).join(' · '));
  console.log('≥60 숫자 무기:', [...bySrc].sort((a, b) => b[1] - a[1]).slice(0, 15));
  const parts = bigN.map((n) => n.parts.length);
  console.log(`≥60 숫자 하나에 든 맞힘 수: 중간 ${q2(parts, 0.5)} p90 ${q2(parts, 0.9)} max ${Math.max(...parts)}`);
  console.log('≥60 숫자 예:', bigN.slice(0, 15).map((n) => `w${n.parts[0].wave} ${n.src} ${n.value.toFixed(0)} = ${n.parts.length}맞힘 [${n.parts.slice(0, 6).map((p) => p.amount.toFixed(0)).join('+')}${n.parts.length > 6 ? '+…' : ''}] 실제깎임 ${n.parts.reduce((t, p) => t + Math.min(p.amount, Math.max(0, p.hp)), 0).toFixed(0)}`));
  writeFileSync(`${OUT}/shown-big.json`, JSON.stringify(bigN.map((n) => ({ ...n, parts: n.parts.map((p) => ({ src: p.src, a: +p.amount.toFixed(1), in: +p.inAmt.toFixed(1), nom: +p.nominal.toFixed(1), hp: +p.hp.toFixed(1), max: +p.maxHp.toFixed(1), exp: p.exp, feel: +p.feel.toFixed(2), sig: +p.sig.toFixed(2), tcap: +p.tcap.toFixed(2), lv: p.lv, fused: p.fused, source: p.source, wave: p.wave, nArms: p.nArms })) }))));
}
writeFileSync(`${OUT}/hits.json`, JSON.stringify({ hits: hits.length }));

// ─── 요약 ───
const q = (a: number[], p: number) => (a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * p))] : NaN);
console.log('\n== 적 체력 (보스 뺌) 웨이브별 중간 · 90% ==');
for (const [wv, a] of Object.entries(hpByWave)) console.log(`w${wv}: n ${a.length} 중간 ${q(a, 0.5).toFixed(1)} p90 ${q(a, 0.9).toFixed(1)} max ${Math.max(...a).toFixed(1)}`);
console.log('\n== 맞힘 하나 (화면 합치기 전) ==');
const amts = hits.map((h) => h.amount);
console.log(`맞힘 ${hits.length}, 중간 ${q(amts, 0.5).toFixed(1)}, p90 ${q(amts, 0.9).toFixed(1)}, p99 ${q(amts, 0.99).toFixed(1)}, ≥60 ${amts.filter((a) => a >= 60).length} (${((100 * amts.filter((a) => a >= 60).length) / hits.length).toFixed(2)}%)`);
const big = hits.filter((h) => h.amount >= 60);
const by = (arr: HitRec[], f: (h: HitRec) => string) => {
  const m = new Map<string, number>();
  for (const h of arr) m.set(f(h), (m.get(f(h)) ?? 0) + 1);
  return [...m].sort((a, b) => b[1] - a[1]);
};
console.log('≥60 맞힘 무기별:', by(big, (h) => `${h.src}${h.fused ? '(합)' : ''} L${h.lv}`).slice(0, 15));
const flag = (h: HitRec) => {
  const f: string[] = [];
  if (h.exp > 1.01) f.push(`얼음×${h.exp.toFixed(2)}`);
  if (h.infest > 1) f.push('떼×1.5');
  if (h.poly > 1) f.push('변이×2');
  if (h.sig > 1.01) f.push(`맛×${h.sig.toFixed(2)}`);
  if (h.feel > 1.01) f.push(`넘침×${h.feel.toFixed(2)}`);
  if (h.tcap < 0.99) f.push(`tcap×${h.tcap.toFixed(2)}`);
  if (h.nominal > 0 && h.inAmt / h.nominal > 1.3) f.push(`무기안×${(h.inAmt / h.nominal).toFixed(1)}`);
  if (h.fused) f.push('합성');
  return f.length ? f.join(' ') : '없음';
};
console.log('≥60 맞힘 붙은 배율:', by(big, (h) => flag(h).replace(/×[\d.]+/g, '')).slice(0, 15));
console.log('≥60 맞힘 예:', big.slice(0, 12).map((h) => `${h.src} L${h.lv} ${h.amount.toFixed(0)} (들어옴 ${h.inAmt.toFixed(0)}, 기준 ${h.nominal.toFixed(0)}, hp ${h.hp.toFixed(0)}/${h.maxHp.toFixed(0)}) ${flag(h)}`));
// 모든 맞힘에서 배율 빈도
const all = (pred: (h: HitRec) => boolean) => ((100 * hits.filter(pred).length) / hits.length).toFixed(1) + '%';
console.log(`\n모든 맞힘: 얼음 ${all((h) => h.exp > 1.01)} · 떼 ${all((h) => h.infest > 1)} · 변이 ${all((h) => h.poly > 1)} · 맛>1 ${all((h) => h.sig > 1.01)} · 넘침>1 ${all((h) => h.feel > 1.01)} · tcap<1 ${all((h) => h.tcap < 0.99)} · 합성 ${all((h) => h.fused)}`);
const fb = hits.filter((h) => h.feel > 1.01).map((h) => h.feel);
if (fb.length) console.log(`넘침 배율 (붙은 맞힘): 중간 ${q(fb, 0.5).toFixed(2)} p90 ${q(fb, 0.9).toFixed(2)} max ${Math.max(...fb).toFixed(2)}`);
console.log('\n== 넘침 나눔 (feelG) 1초 표본 ==');
const bl = boostLog.filter((b) => b.boost > 1.01);
console.log(`켜진 초 ${bl.length}/${boostLog.length}, 무기 5+ 초 ${boostLog.filter((b) => b.nArms >= 5).length}`);
for (let wv = 1; wv <= WEND; wv++) {
  const a = boostLog.filter((b) => b.wave === wv);
  const on = a.filter((b) => b.boost > 1.01).map((b) => b.boost);
  console.log(`w${wv}: 무기 수 평균 ${(a.reduce((t, b) => t + b.nArms, 0) / Math.max(1, a.length)).toFixed(1)}, 넘침 켜짐 ${((100 * on.length) / Math.max(1, a.length)).toFixed(0)}%, 배율 중간 ${q(on, 0.5)?.toFixed?.(2)} max ${on.length ? Math.max(...on).toFixed(2) : '-'}`);
}
console.log('\n== 폭발 source ==', expl);
const kc = kills.filter((k) => k.chainKills >= 3);
console.log(`\n== 연쇄 ×N (처치 ${kills.length}, N≥3 인 처치 ${kc.length}) 무기별 ==`, by(kc as never, (k: any) => k.src).slice(0, 12));
const maxBySrc = new Map<string, number>();
for (const k of kills) maxBySrc.set(k.src, Math.max(maxBySrc.get(k.src) ?? 0, k.chainKills));
console.log('연쇄 ×N 최대 (무기별):', [...maxBySrc].sort((a, b) => b[1] - a[1]).slice(0, 12));
writeFileSync(`${OUT}/hits-raw.json`, JSON.stringify({ hits, armsLog }));
