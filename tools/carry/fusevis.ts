/**
 * 개선 fusevis 진단 (12-01): 합성 반응(fire4 · 극적 drama4 · 성질 trait5)이 낸 물체를 갈래(재료 B)마다 센다.
 * "몸과 상관없이 새로 서는 것" = 몸이 닿은 자리와 따로 서서 제가 움직이는 것:
 *   post (서서 난사하는 총구) · drone (떠서 쏘는 혼불) · 닿은 자리에 박힌 줄기 (끝이 적이 아니라 빈 자리에 고정, 피해 있음)
 *   · 닿은 자리에서 쏘아 올린 포탄 (그 자리가 포대가 됨) · 화면 끝 · 아래에서 새로 들어오는 돌격
 * 놓는 게 본성인 갈래 (함정 · 장판 · 소환수 · 떼 · 회전체) 는 놓여도 되지만, 몸이 닿은 자리(점) · 고리 · 줄을 따르는지 본다.
 *   OLDS=fusevis MEET_OUT=<폴더> npx tsx tools/carry/fusevis.ts <샤드> <샤드 수> [무기 짝 k=2] [씨앗=12,31]
 *   npx tsx tools/carry/fusevis.ts sum <폴더>     (샤드 합쳐 표)
 */
import { readdirSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { ARMS } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';
import { Chaos, type Actor } from '../../src/sim/chaos';
import { Fusion } from '../../src/sim/fusion';
import { CATS, pairSample, shardArgs } from '../meeting/common';

(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const PLACE = new Set(['trap', 'field', 'summon', 'swarm', 'spinner']);

type Ctx = { B: string; A: string; x: number; y: number; drama: boolean; list: Actor[]; zones: { x: number; y: number }[]; shape?: string };
const stack: Ctx[] = [];
type Row = {
  reacts: number;
  drama: number;
  /** 새로 선 것 (몸과 상관없이) */
  stand: number;
  /** 종류별 수 */
  kinds: Record<string, number>;
  /** 문제 종류별 */
  bad: Record<string, number>;
  /** 놓는 것: 몸이 닿은 자리에서 몇 px (합 · 수) · 모양 (A 모양별 놓인 수 · 그 모양을 따른 수) */
  placeD: number;
  placeN: number;
  shapeN: Record<string, number>;
  shapeOk: Record<string, number>;
  /** 나온 자리가 닿은 자리에서 먼 것 (> 40px, 날아가는 것 빼고) */
  far: number;
  all: number;
};
const rows = new Map<string, Row>();
const row = (b: string): Row => {
  let r = rows.get(b);
  if (!r) rows.set(b, (r = { reacts: 0, drama: 0, stand: 0, kinds: {}, bad: {}, placeD: 0, placeN: 0, shapeN: {}, shapeOk: {}, far: 0, all: 0 }));
  return r;
};

// ─── 계측 ───
const F = Fusion.prototype as unknown as Record<string, (...a: unknown[]) => unknown>;
const C = Chaos.prototype as unknown as Record<string, (...a: unknown[]) => unknown>;
const oFire = F.fire4;
const oDrama = F.drama4;
const oLater = F.later;
const oAdd = C.add;
let curShape: string | undefined;
const oAct = F.act4;
F.act4 = function (this: Fusion, ...a: unknown[]) {
  const s = curShape;
  const sh = a[5] as { kind: string } | undefined;
  curShape = sh?.kind ?? 'point';
  try {
    return oAct.apply(this, a);
  } finally {
    curShape = s;
  }
};
F.fire4 = function (this: Fusion, ...a: unknown[]) {
  const A = a[0] as { id: string; cat: string };
  const B = a[1] as { id: string; cat: string };
  const ctx: Ctx = { A: A.cat, B: B.cat, x: a[2] as number, y: a[3] as number, drama: false, list: [], zones: [], shape: curShape };
  row(B.cat).reacts++;
  stack.push(ctx);
  try {
    return oFire.apply(this, a);
  } finally {
    stack.pop();
    judge(ctx);
  }
};
F.drama4 = function (this: Fusion, ...a: unknown[]) {
  const top = stack[stack.length - 1];
  if (top) {
    top.drama = true;
    row(top.B).drama++;
  }
  return oDrama.apply(this, a);
};
F.later = function (this: Fusion, sec: unknown, fn: unknown) {
  const top = stack[stack.length - 1];
  if (!top) return oLater.call(this, sec, fn);
  const f = fn as () => void;
  return oLater.call(this, sec, () => {
    const ctx: Ctx = { ...top, list: [], zones: [] };
    stack.push(ctx);
    try {
      f();
    } finally {
      stack.pop();
      judge(ctx);
    }
  });
};
C.add = function (this: Chaos, ...a: unknown[]) {
  const r = oAdd.apply(this, a) as Actor | null;
  const top = stack[stack.length - 1];
  if (r && top) top.list.push(r);
  return r;
};
const W = World.prototype as unknown as Record<string, (...a: unknown[]) => unknown>;
const oZone = W.addZone;
W.addZone = function (this: World, z: unknown) {
  const top = stack[stack.length - 1];
  const zz = z as { x: number; y: number };
  if (top) top.zones.push({ x: zz.x, y: zz.y });
  return oZone.call(this, z);
};

/** 한 반응이 낸 것 가리기 */
function judge(ctx: Ctx): void {
  const R = row(ctx.B);
  const place = PLACE.has(ctx.B);
  const bad = (k: string) => {
    R.bad[k] = (R.bad[k] ?? 0) + 1;
    R.stand++;
  };
  const placed = (x: number, y: number) => {
    const d = Math.hypot(x - ctx.x, y - ctx.y);
    R.placeD += d;
    R.placeN++;
    const s = ctx.shape ?? 'point';
    R.shapeN[s] = (R.shapeN[s] ?? 0) + 1;
    // 점: 닿은 자리 40 안, 고리 · 줄: 놓인 자리가 닿은 자리 근처 (모양 따라 놓으면 spots4 가 고리 위에 놓는다, 여기서는 닿은 자리 70 안이면 따른 것으로)
    if (d <= (s === 'point' ? 40 : 70)) R.shapeOk[s] = (R.shapeOk[s] ?? 0) + 1;
  };
  for (const a of ctx.list) {
    R.kinds[a.kind] = (R.kinds[a.kind] ?? 0) + 1;
    if (a.kind === 'ring' || a.kind === 'mark') continue;
    R.all++;
    const d0 = Math.hypot(a.x - ctx.x, a.y - ctx.y);
    switch (a.kind) {
      case 'post':
        bad('총구 (서서 난사)');
        break;
      case 'drone':
        if (place) placed(a.x, a.y + 30);
        else bad('혼불 (떠서 쏨)');
        break;
      case 'tether':
        // 끝이 빈 자리에 박힌 줄기 (피해 있음) = 닿은 자리에 새로 선 광선
        if (!a.target && a.dmg > 0) {
          if (d0 < 6) bad('닿은 자리에 박힌 줄기');
          else bad('빈 자리에 박힌 줄기');
        }
        break;
      case 'thrown': {
        // 포탄: 위에서 떨어지면 낙하 (ty 가 출발보다 90 넘게 아래, 가로 40 안), 아니면 쏘아 올림 (75 넘게 가는 것만: 극적 반응 파편은 터진 자리 둘레 60)
        const drop = a.ty - a.y > 90 && Math.abs(a.tx - a.x) < 40;
        if (!drop && d0 < 6 && Math.hypot(a.tx - a.x, a.ty - a.y) > 75) bad('닿은 자리에서 포탄을 쏨');
        else if (!drop && d0 >= 6) R.far++;
        break;
      }
      case 'stamp':
        // 닿은 자리에서 40 넘게 떨어진 곳에서 나왔고, 그 자리에 적도 없으면 (올가미로 끌려간 적에서 나온 것은 적에서 나온 것)
        if (d0 > 40 && !curW?.enemies.some((q) => !q.dead && Math.hypot(q.x - a.x, q.y - a.y) < 30)) bad('새로 들어오는 돌격');
        break;
      case 'walker':
      case 'trap':
      case 'swarm':
      case 'vortex':
      case 'bubble':
        if (place) placed(a.kind === 'trap' ? a.tx : a.x, a.kind === 'trap' ? a.ty : a.y);
        else bad(`${a.kind} (놓임)`);
        break;
      case 'saw':
        if (a.vx === 0 && a.vy === 0) {
          if (place) placed(a.x, a.y);
          else bad('도는 날 (놓임)');
        }
        break;
      case 'faller':
        if (Math.hypot(a.tx - ctx.x, a.ty - ctx.y) > 40) R.far++;
        break;
      default:
        if (d0 > 40) R.far++;
    }
  }
  for (const z of ctx.zones) {
    R.all++;
    R.kinds.zone = (R.kinds.zone ?? 0) + 1;
    if (place) placed(z.x, z.y);
  }
}

let curW: World | null = null;
function sim(A: string, B: string, seed: number): void {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds: (process.env.OLDS ?? '').split(',').filter(Boolean) });
  const ch = w.chaos!;
  curW = w;
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (const id of [A, B]) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  if (!ch.fuse4(A, B)) return;
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  const hand = ARMS[A].cat === 'hand' || ARMS[B].cat === 'hand';
  let spawnT = 0;
  let tapT = 0.3;
  for (let i = 0, steps = Math.round(18 / FIXED_DT); i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 24);
      }
    }
    const cmds: { t: string; x: number; y: number }[] = [];
    if (hand) {
      tapT -= FIXED_DT;
      if (tapT <= 0) {
        tapT = 0.45;
        let best: { x: number; y: number } | null = null;
        for (const e of w.enemies) if (!e.dead && e.y > 60 && (!best || e.y > best.y)) best = e;
        if (best) cmds.push({ t: 'press', x: best.x, y: best.y }, { t: 'release', x: best.x, y: best.y });
      }
    }
    skip();
    w.step(FIXED_DT, cmds as never);
    (w as unknown as { life: number }).life = w.stats.maxLife;
    (w as unknown as { events: unknown[] }).events.length = 0;
    maxA = Math.max(maxA, ch.actors.length);
  }
}
let maxA = 0;

if (process.argv[2] === 'sum') {
  const dir = process.argv[3];
  const tot = new Map<string, Row>();
  let mx = 0;
  for (const f of readdirSync(dir).filter((f) => f.startsWith('fv-') && f.endsWith('.json'))) {
    const j = JSON.parse(readFileSync(`${dir}/${f}`, 'utf8')) as { rows: Record<string, Row>; maxA: number };
    mx = Math.max(mx, j.maxA);
    for (const [b, r] of Object.entries(j.rows)) {
      const t = tot.get(b) ?? { reacts: 0, drama: 0, stand: 0, kinds: {}, bad: {}, placeD: 0, placeN: 0, shapeN: {}, shapeOk: {}, far: 0, all: 0 };
      for (const k of ['reacts', 'drama', 'stand', 'placeD', 'placeN', 'far', 'all'] as const) t[k] += r[k];
      for (const k of ['kinds', 'bad', 'shapeN', 'shapeOk'] as const) for (const [kk, v] of Object.entries(r[k])) t[k][kk] = (t[k][kk] ?? 0) + v;
      tot.set(b, t);
    }
  }
  const out: Record<string, unknown> = { maxActors: mx };
  console.log(`갈래 | 반응 | 극적 | 새로 선 것 / 반응 | 무엇 | 먼 데서 나옴 | 놓는 것: 닿은 자리에서 평균 px · 점/고리/줄 따름`);
  for (const b of CATS) {
    const r = tot.get(b);
    if (!r) continue;
    const per = r.stand / Math.max(1, r.reacts);
    const sh = ['point', 'ring', 'line'].map((s) => `${s} ${r.shapeOk[s] ?? 0}/${r.shapeN[s] ?? 0}`).join(' · ');
    console.log(`${b} | ${r.reacts} | ${r.drama} | ${r.stand} (${per.toFixed(2)}) | ${Object.entries(r.bad).map(([k, v]) => `${k} ${v}`).join(', ') || '-'} | ${r.far}/${r.all} | ${r.placeN ? `${(r.placeD / r.placeN).toFixed(0)}px · ${sh}` : '-'}`);
    out[b] = { reacts: r.reacts, drama: r.drama, stand: r.stand, per, bad: r.bad, far: r.far, all: r.all, placeAvg: r.placeN ? r.placeD / r.placeN : null, shapeN: r.shapeN, shapeOk: r.shapeOk, kinds: r.kinds };
  }
  console.log(`물체 수 최대 ${mx} (상한 ${BALANCE.chaos.maxActors})`);
  if (process.argv[4]) writeFileSync(process.argv[4], JSON.stringify(out, null, 1));
} else {
  const { i, n, mine } = shardArgs();
  const k = Number(process.argv[4] ?? 2);
  const seeds = (process.argv[5] ?? '12,31').split(',').map(Number);
  const pairs = mine(pairSample(k));
  const t0 = Date.now();
  for (const p of pairs) for (const s of seeds) sim(p.A, p.B, s);
  const dir = process.env.MEET_OUT ?? '/tmp/fusevis';
  mkdirSync(dir, { recursive: true });
  writeFileSync(`${dir}/fv-${i}.json`, JSON.stringify({ rows: Object.fromEntries(rows), maxA }));
  console.error(`샤드 ${i}/${n}: 짝 ${pairs.length} × 씨앗 ${seeds.length}, ${((Date.now() - t0) / 1000).toFixed(0)}초`);
}
