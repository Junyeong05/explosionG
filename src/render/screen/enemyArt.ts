import type { EnemySprite } from '../themeSprites';

/**
 * 판 화면 시안 (12-07 screen) 의 적 그림: 캔버스로 한 번 그려 두는 종류별 그림 (무대 그림 EnemySprite 와 같은 꼴).
 * 실루엣 둘: 생물 (두건 졸개 · 사냥개 · 방패병 · 화약 짐꾼 · 결계 술사 · 무리 덩어리 · 새끼 · 장군) 과 결정 (조각 · 창 · 판 · 핵 · 군집 · 비석).
 * 생물 실루엣은 재질 셋으로: 먹 (ink, 종이 판) · 쇠 (iron, 밤 성벽) · 판화 (engrave, 무채색). 결정은 전시실.
 * 동글동글 · 귀여움 없이 각진 실루엣 (유저 12-04 "유아틱 금지"), 종류는 모양으로 먼저 갈리고 색은 거들기만.
 */

export type EnemyMat = 'ink' | 'iron' | 'engrave' | 'crystal';
export const ENEMY_KINDS = ['normal', 'rusher', 'armored', 'explosive', 'shielded', 'splitter', 'splitling', 'boss'] as const;
export type EnemyKind = (typeof ENEMY_KINDS)[number];

/** 종류 색 (거드는 색: 눈 · 테 · 금) */
export const KIND_COL: Record<EnemyKind, string> = {
  normal: '#d8434b',
  rusher: '#e3b23c',
  armored: '#5b86e0',
  explosive: '#f07a2a',
  shielded: '#3cc9c0',
  splitter: '#a56ee8',
  splitling: '#bf95f2',
  boss: '#e0303a',
};

type Pt = [number, number];
type Poly = Pt[];

/** 오른쪽 반 (위 가운데 → 아래 가운데) 을 좌우로 접어 한 바퀴 */
function mirror(half: Pt[]): Poly {
  const out: Poly = [...half];
  for (let i = half.length - 2; i >= 1; i--) out.push([-half[i][0], half[i][1]]);
  return out;
}
const move = (p: Poly, dx: number, dy: number, k: number): Poly => p.map(([x, y]) => [x * k + dx, y * k + dy]);

interface Shape {
  /** 몸 (여럿이면 겹친 덩어리) */
  polys: Poly[];
  /** 눈 (가는 틈) 자리 */
  eyes: Pt[];
  /** 거드는 선 (방패 문장 · 두건 띠 · 이음매) */
  marks: Pt[][];
  /** 화약 핵 · 결계 고리 */
  core?: Pt;
  ward?: boolean;
}

// ─── 생물 실루엣 ─────────────────────────────────────────────

const IMP = mirror([[0, -0.7], [0.16, -0.94], [0.3, -0.52], [0.62, -0.3], [0.5, 0.1], [0.42, 0.62], [0.18, 0.82], [0, 0.56]]);

const CREATURE: Record<EnemyKind, Shape> = {
  // 두건 쓴 졸개: 뾰족한 두건 · 넓은 어깨 · 늘어진 팔
  normal: {
    polys: [mirror([[0, -0.94], [0.2, -0.7], [0.3, -0.45], [0.62, -0.38], [0.84, -0.04], [0.74, 0.24], [0.6, 0.12], [0.56, 0.5], [0.36, 0.9], [0.2, 0.88], [0.16, 0.58], [0, 0.62]])],
    eyes: [[-0.13, -0.3], [0.13, -0.3]],
    marks: [[[-0.36, -0.08], [0, 0.04], [0.36, -0.08]]],
  },
  // 사냥개: 꼬리가 위, 머리가 아래 (선 쪽으로 달려든다)
  rusher: {
    polys: [mirror([[0, -0.98], [0.08, -0.62], [0.3, -0.56], [0.54, -0.74], [0.42, -0.4], [0.3, -0.1], [0.28, 0.24], [0.56, 0.3], [0.4, 0.48], [0.22, 0.54], [0.18, 0.82], [0.08, 0.98], [0, 0.96]])],
    eyes: [[-0.1, 0.68], [0.1, 0.68]],
    marks: [[[0, -0.5], [0, 0.3]]],
  },
  // 방패병: 큰 탑 방패를 앞세운다
  armored: {
    polys: [mirror([[0, -0.98], [0.14, -0.78], [0.3, -0.72], [0.34, -0.62], [0.8, -0.58], [0.82, 0.36], [0.52, 0.7], [0, 0.95]])],
    eyes: [[-0.1, -0.8], [0.1, -0.8]],
    marks: [[[0, -0.5], [0, 0.78]], [[-0.6, -0.08], [0.6, -0.08]], [[-0.7, -0.5], [0.7, -0.5]]],
  },
  // 화약 짐꾼: 통을 진 덩치, 심지가 위로
  explosive: {
    polys: [mirror([[0, -0.62], [0.08, -0.96], [0.16, -0.62], [0.5, -0.52], [0.74, -0.2], [0.74, 0.3], [0.5, 0.62], [0.2, 0.8], [0, 0.8]])],
    eyes: [[-0.16, -0.36], [0.16, -0.36]],
    marks: [[[-0.6, -0.1], [0.6, -0.1]], [[-0.6, 0.32], [0.6, 0.32]]],
    core: [0, 0.1],
  },
  // 결계 술사: 가는 몸 + 둘레에 떠 도는 부적 조각
  shielded: {
    polys: [mirror([[0, -0.82], [0.14, -0.56], [0.24, -0.48], [0.4, -0.2], [0.34, 0.08], [0.42, 0.56], [0.28, 0.8], [0, 0.74]])],
    eyes: [[-0.09, -0.4], [0.09, -0.4]],
    marks: [[[-0.28, 0.2], [0, 0.34], [0.28, 0.2]]],
    ward: true,
  },
  // 무리 덩어리: 큰 몸 하나에 새끼 둘이 붙어 있다 (죽으면 갈라짐)
  splitter: {
    polys: [move(IMP, 0, -0.18, 0.82), move(IMP, -0.5, 0.42, 0.5), move(IMP, 0.5, 0.42, 0.5)],
    eyes: [[-0.1, -0.36], [0.1, -0.36], [-0.56, 0.32], [0.44, 0.32]],
    marks: [],
  },
  splitling: { polys: [IMP], eyes: [[-0.12, -0.24], [0.12, -0.24]], marks: [] },
  // 장군: 뿔 투구 · 가시 어깨 · 망토
  boss: {
    polys: [mirror([[0, -0.72], [0.1, -0.8], [0.3, -0.99], [0.28, -0.66], [0.42, -0.58], [0.9, -0.64], [0.78, -0.3], [0.92, 0.1], [0.64, 0.2], [0.62, 0.7], [0.3, 0.97], [0, 0.86]])],
    eyes: [[-0.12, -0.44], [0.12, -0.44]],
    marks: [[[-0.5, -0.2], [0, 0.0], [0.5, -0.2]], [[0, 0.0], [0, 0.7]]],
  },
};

// ─── 결정 실루엣 (전시실) ─────────────────────────────────────

const SHARD = mirror([[0, -0.95], [0.5, -0.25], [0.38, 0.45], [0, 0.95]]);
const CRYSTAL: Record<EnemyKind, Shape> = {
  normal: { polys: [SHARD], eyes: [], marks: [[[0, -0.6], [0.12, 0], [0, 0.55]]] },
  rusher: { polys: [mirror([[0, -0.72], [0.34, -0.36], [0.2, 0.3], [0, 1]])], eyes: [], marks: [[[0, -0.4], [0, 0.7]]] },
  armored: { polys: [mirror([[0, -0.86], [0.76, -0.46], [0.76, 0.46], [0, 0.86]])], eyes: [], marks: [[[-0.4, -0.2], [0, 0.1], [0.4, -0.2]]] },
  explosive: { polys: [mirror([[0, -0.82], [0.58, -0.58], [0.82, 0], [0.58, 0.58], [0, 0.82]])], eyes: [], marks: [], core: [0, 0] },
  shielded: { polys: [move(SHARD, 0, 0, 0.72)], eyes: [], marks: [[[0, -0.4], [0, 0.4]]], ward: true },
  splitter: { polys: [move(SHARD, 0, -0.2, 0.7), move(SHARD, -0.46, 0.34, 0.5), move(SHARD, 0.46, 0.34, 0.5)], eyes: [], marks: [] },
  splitling: { polys: [move(SHARD, 0, 0, 0.8)], eyes: [], marks: [] },
  boss: {
    polys: [mirror([[0, -0.98], [0.18, -0.7], [0.4, -0.92], [0.45, -0.55], [0.72, -0.76], [0.62, -0.2], [0.6, 0.6], [0.3, 0.96], [0, 0.9]])],
    eyes: [],
    marks: [[[0, -0.6], [-0.2, 0], [0.1, 0.5]]],
    core: [0, -0.1],
  },
};

// ─── 그리기 ───────────────────────────────────────────────

function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function path(g: CanvasRenderingContext2D, p: Poly, s: number, jit = 0, r?: () => number): void {
  g.beginPath();
  p.forEach(([x, y], i) => {
    const jx = jit && r ? (r() - 0.5) * jit : 0;
    const jy = jit && r ? (r() - 0.5) * jit : 0;
    if (i === 0) g.moveTo((x + jx) * s, (y + jy) * s);
    else g.lineTo((x + jx) * s, (y + jy) * s);
  });
  g.closePath();
}
function allPath(g: CanvasRenderingContext2D, sh: Shape, s: number): void {
  g.beginPath();
  for (const p of sh.polys) {
    p.forEach(([x, y], i) => (i === 0 ? g.moveTo(x * s, y * s) : g.lineTo(x * s, y * s)));
    g.closePath();
  }
}
function line(g: CanvasRenderingContext2D, pts: Pt[], s: number): void {
  g.beginPath();
  pts.forEach(([x, y], i) => (i === 0 ? g.moveTo(x * s, y * s) : g.lineTo(x * s, y * s)));
}
function slit(g: CanvasRenderingContext2D, [x, y]: Pt, s: number, w: number, col: string): void {
  g.beginPath();
  g.moveTo((x - 0.07) * s, (y - 0.02) * s);
  g.lineTo((x + 0.07) * s, (y + 0.02) * s);
  g.strokeStyle = col;
  g.lineWidth = w;
  g.lineCap = 'round';
  g.stroke();
}
/** 결계 조각 여섯 (몸 둘레) */
function ward(g: CanvasRenderingContext2D, s: number, fill: string, stroke: string, lw: number): void {
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2 + 0.3;
    const x = Math.cos(a) * 0.86 * s;
    const y = Math.sin(a) * 0.86 * s;
    g.save();
    g.translate(x, y);
    g.rotate(a);
    g.beginPath();
    g.moveTo(-0.07 * s, 0);
    g.lineTo(0, -0.12 * s);
    g.lineTo(0.07 * s, 0);
    g.lineTo(0, 0.12 * s);
    g.closePath();
    g.fillStyle = fill;
    g.fill();
    g.strokeStyle = stroke;
    g.lineWidth = lw;
    g.stroke();
    g.restore();
  }
}

/** 먹: 번진 테 · 거친 붓 가장자리 · 마른 붓 결 · 주홍 한 획 · 종이빛 눈 */
function inkMat(g: CanvasRenderingContext2D, sh: Shape, s: number, kind: EnemyKind, seed: number): void {
  const r = rng(seed);
  const col = KIND_COL[kind];
  if (sh.ward) {
    // 붓으로 그린 원상 (끊긴 고리)
    g.beginPath();
    g.arc(0, 0, 0.86 * s, -1.2, 4.4);
    g.strokeStyle = 'rgba(23, 19, 15, 0.75)';
    g.lineWidth = 0.07 * s;
    g.lineCap = 'round';
    g.stroke();
  }
  for (const p of sh.polys) {
    path(g, p.map(([x, y]) => [x * 1.07, y * 1.07] as Pt), s, 0.05, r);
    g.fillStyle = 'rgba(28, 22, 16, 0.16)';
    g.fill();
  }
  for (let k = 0; k < 3; k++) {
    for (const p of sh.polys) {
      path(g, p, s, k === 0 ? 0 : 0.045, r);
      g.fillStyle = k === 0 ? '#17130f' : 'rgba(23, 19, 15, 0.55)';
      g.fill();
    }
  }
  // 마른 붓 결: 몸을 가로지르는 종이빛 가는 틈
  g.save();
  allPath(g, sh, s);
  g.clip();
  for (let i = 0; i < 7; i++) {
    const y0 = (r() * 1.8 - 0.9) * s;
    g.beginPath();
    g.moveTo(-s, y0);
    g.bezierCurveTo(-0.3 * s, y0 + (r() - 0.5) * 0.3 * s, 0.3 * s, y0 + (r() - 0.5) * 0.3 * s, s, y0 + (r() - 0.5) * 0.2 * s);
    g.strokeStyle = `rgba(233, 224, 204, ${0.08 + r() * 0.12})`;
    g.lineWidth = 0.012 * s + r() * 0.02 * s;
    g.stroke();
  }
  g.restore();
  // 주홍 · 쪽빛 한 획 (종류 색)
  g.lineCap = 'round';
  g.lineJoin = 'round';
  for (const m of sh.marks) {
    line(g, m, s);
    g.strokeStyle = col;
    g.globalAlpha = 0.9;
    g.lineWidth = 0.09 * s;
    g.stroke();
    g.globalAlpha = 1;
  }
  if (sh.core) {
    g.beginPath();
    g.arc(sh.core[0] * s, sh.core[1] * s, 0.16 * s, 0, Math.PI * 2);
    g.fillStyle = col;
    g.fill();
  }
  if (!sh.marks.length && !sh.core) {
    // 표식 없는 종류 (무리 · 새끼): 등에 짧은 한 획
    line(g, [[-0.18, 0.1], [0.18, 0.02]], s);
    g.strokeStyle = col;
    g.lineWidth = 0.08 * s;
    g.stroke();
  }
  for (const e of sh.eyes) slit(g, e, s, 0.05 * s, kind === 'boss' ? '#e0303a' : '#efe6d2');
}

/** 쇠: 위왼쪽 빛 · 굵은 검은 테 · 테두리 빛 · 이음매 · 빛나는 눈 (종류 색) */
function ironMat(g: CanvasRenderingContext2D, sh: Shape, s: number, kind: EnemyKind): void {
  const col = KIND_COL[kind];
  if (sh.ward) {
    g.save();
    g.shadowColor = col;
    g.shadowBlur = 0.12 * s;
    ward(g, s, '#2a2e36', col, 0.03 * s);
    g.restore();
  }
  const grad = g.createLinearGradient(-s, -s, s, s);
  grad.addColorStop(0, '#8a92a3');
  grad.addColorStop(0.5, '#4a505c');
  grad.addColorStop(1, '#262930');
  for (const p of sh.polys) {
    path(g, p, s);
    g.fillStyle = grad;
    g.fill();
    g.strokeStyle = '#0a0b0d';
    g.lineWidth = 0.08 * s;
    g.lineJoin = 'round';
    g.stroke();
  }
  // 테두리 빛 (위왼쪽 가장자리만)
  g.save();
  allPath(g, sh, s);
  g.clip();
  g.translate(0.05 * s, 0.06 * s);
  for (const p of sh.polys) {
    path(g, p, s);
    g.strokeStyle = 'rgba(200, 210, 228, 0.75)';
    g.lineWidth = 0.06 * s;
    g.stroke();
  }
  g.restore();
  g.lineCap = 'round';
  for (const m of sh.marks) {
    line(g, m, s);
    g.strokeStyle = '#0d0e11';
    g.lineWidth = 0.06 * s;
    g.stroke();
    line(g, m, s);
    g.strokeStyle = col;
    g.globalAlpha = 0.55;
    g.lineWidth = 0.025 * s;
    g.stroke();
    g.globalAlpha = 1;
  }
  g.save();
  g.shadowColor = col;
  g.shadowBlur = 0.2 * s;
  if (sh.core) {
    g.beginPath();
    g.arc(sh.core[0] * s, sh.core[1] * s, 0.15 * s, 0, Math.PI * 2);
    g.fillStyle = col;
    g.fill();
    g.beginPath();
    g.arc(sh.core[0] * s, sh.core[1] * s, 0.06 * s, 0, Math.PI * 2);
    g.fillStyle = '#ffe9c8';
    g.fill();
  }
  for (const e of sh.eyes) slit(g, e, s, 0.06 * s, col);
  g.restore();
}

/** 판화: 뼈빛 몸 · 검은 테 · 그늘 쪽 빗금 (겹 빗금) · 검은 눈. 색은 화약 핵 · 장군 눈만 */
function engraveMat(g: CanvasRenderingContext2D, sh: Shape, s: number, kind: EnemyKind): void {
  if (sh.ward) ward(g, s, '#cfc8b8', '#0b0b0b', 0.035 * s);
  for (const p of sh.polys) {
    path(g, p, s);
    g.fillStyle = '#cdc6b6';
    g.fill();
  }
  g.save();
  allPath(g, sh, s);
  g.clip();
  g.strokeStyle = '#111';
  g.lineWidth = 0.028 * s;
  // 그늘 (오른아래): x + y > -0.1 쪽에 빗금, 더 깊은 쪽은 겹 빗금
  for (let i = -2.4; i < 2.4; i += 0.11) {
    g.beginPath();
    g.moveTo((i - 1.2) * s, -1.2 * s);
    g.lineTo((i + 1.2) * s, 1.2 * s);
    g.save();
    g.beginPath();
    g.moveTo(-0.2 * s, 1.4 * s);
    g.lineTo(1.4 * s, -0.2 * s);
    g.lineTo(1.4 * s, 1.4 * s);
    g.closePath();
    g.clip();
    g.beginPath();
    g.moveTo((i - 1.2) * s, -1.2 * s);
    g.lineTo((i + 1.2) * s, 1.2 * s);
    g.stroke();
    g.restore();
  }
  g.beginPath();
  g.moveTo(0.4 * s, 1.4 * s);
  g.lineTo(1.4 * s, 0.4 * s);
  g.lineTo(1.4 * s, 1.4 * s);
  g.closePath();
  g.clip();
  for (let i = -2.4; i < 2.4; i += 0.11) {
    g.beginPath();
    g.moveTo((i + 1.2) * s, -1.2 * s);
    g.lineTo((i - 1.2) * s, 1.2 * s);
    g.stroke();
  }
  g.restore();
  for (const p of sh.polys) {
    path(g, p, s);
    g.strokeStyle = '#0b0b0b';
    g.lineWidth = 0.07 * s;
    g.lineJoin = 'round';
    g.stroke();
  }
  g.lineCap = 'round';
  for (const m of sh.marks) {
    line(g, m, s);
    g.strokeStyle = '#0b0b0b';
    g.lineWidth = 0.045 * s;
    g.stroke();
  }
  if (sh.core) {
    g.beginPath();
    g.arc(sh.core[0] * s, sh.core[1] * s, 0.15 * s, 0, Math.PI * 2);
    g.fillStyle = '#d23a2a';
    g.fill();
    g.strokeStyle = '#0b0b0b';
    g.lineWidth = 0.04 * s;
    g.stroke();
  }
  for (const e of sh.eyes) slit(g, e, s, 0.06 * s, kind === 'boss' ? '#d23a2a' : '#0b0b0b');
}

/** 결정: 면마다 빛 방향으로 밝기 (깎은 흑요석) · 검은 테 · 종류 색 금 · 핵 */
function crystalMat(g: CanvasRenderingContext2D, sh: Shape, s: number, kind: EnemyKind): void {
  const col = KIND_COL[kind];
  if (sh.ward) {
    g.save();
    g.shadowColor = col;
    g.shadowBlur = 0.14 * s;
    ward(g, s, '#2b2e38', col, 0.025 * s);
    g.restore();
  }
  const L: Pt = [-0.6, -0.8];
  const dark = [20, 21, 27];
  const lite = [88, 94, 112];
  for (const p of sh.polys) {
    let cx = 0;
    let cy = 0;
    for (const [x, y] of p) ((cx += x), (cy += y));
    cx /= p.length;
    cy /= p.length;
    for (let i = 0; i < p.length; i++) {
      const a = p[i];
      const b = p[(i + 1) % p.length];
      let nx = b[1] - a[1];
      let ny = -(b[0] - a[0]);
      const nl = Math.hypot(nx, ny) || 1;
      nx /= nl;
      ny /= nl;
      // 바깥쪽 법선이 가운데에서 멀어지는 쪽으로
      const mx = (a[0] + b[0]) / 2 - cx;
      const my = (a[1] + b[1]) / 2 - cy;
      if (nx * mx + ny * my < 0) ((nx = -nx), (ny = -ny));
      const k = Math.max(0, Math.min(1, 0.45 + 0.55 * (nx * L[0] + ny * L[1])));
      const c = dark.map((d, j) => Math.round(d + (lite[j] - d) * k));
      g.beginPath();
      g.moveTo(cx * s, cy * s);
      g.lineTo(a[0] * s, a[1] * s);
      g.lineTo(b[0] * s, b[1] * s);
      g.closePath();
      g.fillStyle = `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
      g.fill();
      g.strokeStyle = `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
      g.lineWidth = 0.01 * s;
      g.stroke();
    }
    path(g, p, s);
    g.strokeStyle = '#07080a';
    g.lineWidth = 0.06 * s;
    g.lineJoin = 'round';
    g.stroke();
  }
  g.save();
  g.shadowColor = col;
  g.shadowBlur = 0.16 * s;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  for (const m of sh.marks) {
    line(g, m, s);
    g.strokeStyle = col;
    g.lineWidth = 0.035 * s;
    g.stroke();
  }
  if (!sh.marks.length && !sh.core) {
    for (const p of sh.polys) {
      const [tx, ty] = p[0];
      const [bx, by] = p[Math.floor(p.length / 2)];
      line(g, [[tx * 0.6 + bx * 0.4, ty * 0.6 + by * 0.4], [tx * 0.25 + bx * 0.75 + 0.05, ty * 0.25 + by * 0.75]], s);
      g.strokeStyle = col;
      g.lineWidth = 0.035 * s;
      g.stroke();
    }
  }
  if (sh.core) {
    g.beginPath();
    g.arc(sh.core[0] * s, sh.core[1] * s, 0.17 * s, 0, Math.PI * 2);
    g.fillStyle = col;
    g.fill();
    g.beginPath();
    g.arc(sh.core[0] * s, sh.core[1] * s, 0.07 * s, 0, Math.PI * 2);
    g.fillStyle = '#fff1d6';
    g.fill();
  }
  g.restore();
}

const SIZE = 128;
/** 그림 안 몸 반지름 (나머지는 번짐 · 결계 자리) */
const BODY = 0.4;

/** 재질 하나로 여덟 종류 (보스는 'boss' 키, 무대 그림 enemies 와 같은 키) */
export function enemySprites(mat: EnemyMat): Map<string, EnemySprite> {
  const m = new Map<string, EnemySprite>();
  ENEMY_KINDS.forEach((kind, i) => {
    const c = document.createElement('canvas');
    c.width = c.height = SIZE;
    const g = c.getContext('2d')!;
    g.translate(SIZE / 2, SIZE / 2);
    const s = SIZE * BODY;
    const sh = (mat === 'crystal' ? CRYSTAL : CREATURE)[kind];
    if (mat === 'ink') inkMat(g, sh, s, kind, 11 + i * 7);
    else if (mat === 'iron') ironMat(g, sh, s, kind);
    else if (mat === 'engrave') engraveMat(g, sh, s, kind);
    else crystalMat(g, sh, s, kind);
    const w = document.createElement('canvas');
    w.width = w.height = SIZE;
    const wg = w.getContext('2d')!;
    wg.drawImage(c, 0, 0);
    wg.globalCompositeOperation = 'source-in';
    wg.fillStyle = '#ffffff';
    wg.fillRect(0, 0, SIZE, SIZE);
    m.set(kind, { img: c, white: w, w: SIZE, h: SIZE });
  });
  return m;
}
