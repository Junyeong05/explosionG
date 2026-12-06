import { rgba } from '../palette';
import { ART, MOTIF, type ArtSkin } from './artSkin';

export { MOTIF };

/**
 * 그림체 무늬 표시 (12-06 유저: "공격 위치 마크해 주는 동그란 거나 빨아들이는 이펙트가 색깔 정도로만 차이가 있고 애매하다.
 * 그림체에 맞는 이펙트로 그려서 해 볼 수도 있나?").
 *
 * 그림체 결 (artSkin · artMarks) 은 색 · 선 굵기만 바꿔서, 원은 어느 그림체든 원이었다. 여기서는 모양을 그림체마다 다르게:
 *  - 바닥 원 (떨어질 자리 · 포격 자리 · 깔린 함정 · 끌림 범위): 그림체 무늬 테 (수묵 원상 · 우키요에 물결 · 단청 꽃잎 · 그리스 뇌문 …)
 *  - 조여 드는 갈매기: 그 무늬 조각 (꽃잎 · 물결 · 룬 · 십자수 …)
 *  - 끌어모으기 소용돌이: 그 조각들이 나선을 따라 빨려 들어간다
 * 그림체 25 가지 모두 (c12 아홉 포함). 스위치 MOTIF.on (Renderer.motif, 미리보기 motif: true). 시안 motif
 */


export type MotifKey =
  | 'enso' | 'wave' | 'petal' | 'hatch' | 'scope' | 'meander' | 'sun' | 'step' | 'bands' | 'burst' | 'rose' | 'impasto' | 'vine'
  | 'rune' | 'pix' | 'dim' | 'bridge' | 'radar' | 'filigree' | 'specimen' | 'knot' | 'fan' | 'girih' | 'cut' | 'stitch';

/** 그림체 → 무늬 */
export const MOTIF_OF: Record<string, MotifKey> = {
  sumi: 'enso', ukiyo: 'wave', dancheong: 'petal', pen: 'hatch', noir: 'scope', greek: 'meander', egypt: 'sun', codex: 'step',
  poster: 'bands', popart: 'burst', glass: 'rose', oil: 'impasto', nouveau: 'vine', gameicon: 'rune', pixel: 'pix', blueprint: 'dim',
  stencil: 'bridge', retrosf: 'radar', palekh: 'filigree', natural: 'specimen', norse: 'knot', deco: 'fan', persian: 'girih',
  papercut: 'cut', tapestry: 'stitch',
};

/** 무늬 이름 (시안 표) */
export const MOTIF_NAME: Record<MotifKey, string> = {
  enso: '원상 (붓으로 한 번에 그은 원)', wave: '청해파 물결', petal: '단청 꽃잎', hatch: '동판 빗금 테', scope: '조준경 (그림자 진 붉은 테)',
  meander: '뇌문 (그리스 띠)', sun: '태양 원반 · 빛살', step: '계단 무늬', bands: '과녁 띠', burst: '터짐 별 (만화 효과)',
  rose: '장미창 (납선 유리 조각)', impasto: '두껍게 바른 붓 자국', vine: '덩굴 · 잎', rune: '마법진 룬', pix: '픽셀 원',
  dim: '도면 치수 원', bridge: '스텐실 끊긴 테 · 스프레이', radar: '레이더 훑기', filigree: '금박 덩굴 소용돌이', specimen: '도판 눈금 원',
  knot: '매듭 띠', fan: '부채 빛살 (아르데코)', girih: '팔각 별 타일', cut: '전지 (오려 낸 붉은 종이)', stitch: '자수 땀',
};

const TAU = Math.PI * 2;
/** 정해진 흔들림 (같은 자리 = 같은 값) */
const hs = (i: number): number => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

interface Ink {
  sk: ArtSkin;
  /** 표시 색 */
  m: string;
  /** 외곽선 (없는 그림체는 어두운 색) */
  ol: string;
  L: string;
  P: readonly string[];
  t: number;
}
function inkOf(sk: ArtSkin, ink?: string): Ink {
  return { sk, m: ink ?? sk.mark, ol: sk.outline ?? '#0b0b0e', L: sk.light, P: sk.pal, t: MOTIF.t };
}

/** 갈고리 (색 바꾸기 · 외곽선 덧칠) 를 끄고 그린다 */
let off: ((fn: () => void) => void) | null = null;
export function setPlain(fn: (fn: () => void) => void): void {
  off = fn;
}
function bare(fn: () => void): void {
  const sk = ART.skin;
  ART.skin = null;
  try {
    if (off) off(fn);
    else fn();
  } finally {
    ART.skin = sk;
  }
}

/** 극좌표 점 */
const px = (r: number, a: number): [number, number] => [Math.cos(a) * r, Math.sin(a) * r];

function stroke2(g: CanvasRenderingContext2D, under: string | null, uw: number, col: string, w: number): void {
  if (under) {
    g.strokeStyle = under;
    g.lineWidth = w + uw;
    g.stroke();
  }
  g.strokeStyle = col;
  g.lineWidth = w;
  g.stroke();
}
function circ(g: CanvasRenderingContext2D, r: number): void {
  g.beginPath();
  g.arc(0, 0, Math.max(0.5, r), 0, TAU);
}
/** 둘레에 놓을 개수 (간격 sp px) */
const count = (r: number, sp: number, min: number): number => Math.max(min, Math.round((TAU * r) / sp));

// ─── 바닥 원 ────────────────────────────────────────────────

type Ring = (g: CanvasRenderingContext2D, r: number, c: Ink) => void;

const RINGS: Record<MotifKey, Ring> = {
  enso(g, r, c) {
    // 붓을 눌러 시작해 가늘게 빠지는 열린 원 + 마른 붓 실선
    const a0 = -2.3 + c.t * 0.25;
    const span = TAU * 0.82;
    const N = 30;
    g.lineCap = 'round';
    for (let i = 0; i < N; i++) {
      const q0 = i / N;
      const q1 = (i + 1.15) / N;
      g.beginPath();
      g.arc(0, 0, r + (hs(i) - 0.5) * 0.9, a0 + span * q0, a0 + span * q1);
      g.strokeStyle = rgba(c.m, 0.92);
      g.lineWidth = 0.7 + 4.8 * Math.pow(Math.sin(Math.PI * Math.min(1, 0.12 + q0)), 0.6) * (1 - 0.55 * q0);
      g.stroke();
    }
    for (const [dr, s0, s1] of [[1.8, 0.1, 0.55], [-1.7, 0.3, 0.8]] as const) {
      g.beginPath();
      g.arc(0, 0, r + dr, a0 + span * s0, a0 + span * s1);
      g.strokeStyle = rgba(c.m, 0.35);
      g.lineWidth = 0.6;
      g.stroke();
    }
  },
  wave(g, r, c) {
    // 청해파: 바깥으로 겹친 반원 물결 (파랑 · 흰 속선), 천천히 돈다
    const N = count(r, 8.5, 8);
    const s = ((TAU * r) / N) * 0.62;
    const rot = c.t * 0.25;
    for (let i = 0; i < N; i++) {
      const a = rot + (i / N) * TAU;
      const [x, y] = px(r, a);
      g.beginPath();
      g.arc(x, y, s, a - Math.PI / 2, a + Math.PI / 2);
      g.closePath();
      g.fillStyle = rgba(c.P[0], 0.9);
      g.fill();
      g.strokeStyle = c.ol;
      g.lineWidth = 1.1;
      g.stroke();
      g.beginPath();
      g.arc(x, y, s * 0.55, a - Math.PI / 2, a + Math.PI / 2);
      g.strokeStyle = rgba(c.L, 0.9);
      g.lineWidth = 0.8;
      g.stroke();
    }
    circ(g, r);
    stroke2(g, c.ol, 1.4, c.m, 1.2);
  },
  petal(g, r, c) {
    // 단청 꽃잎: 둘레에 색을 돌려 칠한 꽃잎, 흰 테
    const N = count(r, 9.5, 8);
    const w = ((TAU * r) / N) * 0.34;
    const rot = c.t * 0.15;
    for (let i = 0; i < N; i++) {
      const a = rot + (i / N) * TAU;
      const [x, y] = px(r + 1, a);
      g.beginPath();
      g.ellipse(x, y, 4.2, w, a, 0, TAU);
      g.fillStyle = c.P[i % 4];
      g.fill();
      g.strokeStyle = c.L;
      g.lineWidth = 0.9;
      g.stroke();
    }
    circ(g, r - 4.5);
    stroke2(g, null, 0, rgba(c.L, 0.85), 0.9);
  },
  hatch(g, r, c) {
    // 동판: 두 겹 테 사이 촘촘한 빗금
    const N = count(r, 3.2, 16);
    g.beginPath();
    for (let i = 0; i < N; i++) {
      const a = (i / N) * TAU;
      const [x0, y0] = px(r - 4, a);
      const [x1, y1] = px(r, a + 0.07);
      g.moveTo(x0, y0);
      g.lineTo(x1, y1);
    }
    g.strokeStyle = rgba(c.m, 0.85);
    g.lineWidth = 0.7;
    g.stroke();
    for (const rr of [r, r - 4]) {
      circ(g, rr);
      stroke2(g, c.ol, 1.6, c.m, 0.9);
    }
  },
  scope(g, r, c) {
    // 느와르 조준경: 네 토막 붉은 테 + 십자 눈금, 오른쪽 아래로 진한 그림자
    const draw = (col: string, w: number) => {
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * TAU;
        g.beginPath();
        g.arc(0, 0, r, a + 0.22, a + Math.PI / 2 - 0.22);
        g.strokeStyle = col;
        g.lineWidth = w;
        g.stroke();
      }
      g.beginPath();
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * TAU;
        const [x0, y0] = px(r + 3.5, a);
        const [x1, y1] = px(r - 5, a);
        g.moveTo(x0, y0);
        g.lineTo(x1, y1);
      }
      g.lineWidth = w * 0.8;
      g.stroke();
    };
    g.save();
    g.translate(2, 2);
    draw('rgba(0,0,0,0.8)', 2.6);
    g.restore();
    draw(c.m, 1.8);
  },
  meander(g, r, c) {
    // 그리스 뇌문: 두 줄 사이 갈고리 띠
    const ri = r - 5.5;
    const N = count(r, 9, 6);
    const du = TAU / N;
    const P = (i: number, u: number, v: number) => px(ri + v * (r - ri), (i + u) * du);
    g.beginPath();
    for (let i = 0; i < N; i++) {
      const pts: [number, number][] = [[0, 0], [0, 1], [0.78, 1], [0.78, 0.3], [0.42, 0.3], [0.42, 0.68]];
      pts.forEach(([u, v], k) => {
        const [x, y] = P(i, u, v);
        if (k === 0) g.moveTo(x, y);
        else g.lineTo(x, y);
      });
      const [a, b] = P(i, 0, 0);
      const [e, f] = P(i, 1, 0);
      g.moveTo(a, b);
      g.lineTo(e, f);
    }
    g.lineJoin = 'miter';
    stroke2(g, c.ol, 1.8, c.m, 1.1);
    circ(g, r + 2);
    stroke2(g, c.ol, 1.4, c.m, 0.9);
  },
  sun(g, r, c) {
    // 이집트 태양 원반: 금 · 청 빛살 세모가 돌아가며
    const N = count(r, 7.5, 10);
    const du = TAU / N;
    const rot = c.t * 0.12;
    for (let i = 0; i < N; i++) {
      const a = rot + i * du;
      const [x0, y0] = px(r, a - du * 0.32);
      const [x1, y1] = px(r, a + du * 0.32);
      const [x2, y2] = px(r + 5.5, a);
      g.beginPath();
      g.moveTo(x0, y0);
      g.lineTo(x2, y2);
      g.lineTo(x1, y1);
      g.closePath();
      g.fillStyle = i % 2 ? c.P[0] : c.P[1];
      g.fill();
      g.strokeStyle = c.ol;
      g.lineWidth = 0.8;
      g.stroke();
    }
    circ(g, r);
    stroke2(g, c.ol, 1.4, c.m, 1.3);
  },
  step(g, r, c) {
    // 코덱스 계단 무늬: 들쭉날쭉 네모 띠 + 점
    const N = count(r, 8, 8);
    const du = TAU / N;
    g.beginPath();
    for (let i = 0; i < N; i++) {
      const a = i * du;
      const pts: [number, number][] = [[r, a], [r, a + du / 2], [r - 4, a + du / 2], [r - 4, a + du], [r, a + du]];
      pts.forEach(([rr, aa], k) => {
        const [x, y] = px(rr, aa);
        if (i === 0 && k === 0) g.moveTo(x, y);
        else g.lineTo(x, y);
      });
    }
    g.closePath();
    g.lineJoin = 'miter';
    stroke2(g, c.ol, 1.8, c.m, 1.2);
    for (let i = 0; i < N; i++) {
      const [x, y] = px(r + 3.2, (i + 0.25) * du);
      g.beginPath();
      g.arc(x, y, 1.1, 0, TAU);
      g.fillStyle = c.P[0];
      g.fill();
    }
  },
  bands(g, r, c) {
    // 포스터 과녁: 굵은 붉은 띠 둘 + 가운데 점, 크림 속선
    for (const rr of [r, r * 0.56]) {
      circ(g, rr);
      stroke2(g, c.ol, 1.8, c.m, 2.4);
      circ(g, rr - 2);
      stroke2(g, null, 0, rgba(c.L, 0.8), 0.6);
    }
    circ(g, Math.max(1.5, r * 0.12));
    g.fillStyle = c.m;
    g.fill();
  },
  burst(g, r, c) {
    // 팝아트 터짐 별: 뾰족한 별 테 + 노란 망점 칠
    const N = count(r, 6.5, 12);
    const rot = c.t * 0.35;
    g.beginPath();
    for (let i = 0; i < N * 2; i++) {
      const [x, y] = px(i % 2 ? r - 2 : r + 4, rot + (i / (N * 2)) * TAU);
      if (i === 0) g.moveTo(x, y);
      else g.lineTo(x, y);
    }
    g.closePath();
    g.fillStyle = rgba(c.P[1], 0.22);
    g.fill();
    g.lineJoin = 'miter';
    stroke2(g, c.ol, 2, c.m, 1.3);
    // 망점
    g.fillStyle = rgba(c.P[1], 0.75);
    const step = 4.2;
    for (let y = -r + 3; y < r - 3; y += step) {
      for (let x = -r + 3 + ((y / step) % 2 ? step / 2 : 0); x < r - 3; x += step) {
        const d = Math.hypot(x, y) / r;
        if (d > 0.82) continue;
        g.beginPath();
        g.arc(x, y, 0.5 + 0.7 * d, 0, TAU);
        g.fill();
      }
    }
  },
  rose(g, r, c) {
    // 장미창: 유리 조각 띠 (보석 색) 를 납선이 나눈다
    const N = count(r, 10, 8);
    const du = TAU / N;
    const ri = r - 6;
    const rot = c.t * 0.18;
    for (let i = 0; i < N; i++) {
      const a = rot + i * du;
      g.beginPath();
      g.arc(0, 0, r, a, a + du);
      g.arc(0, 0, ri, a + du, a, true);
      g.closePath();
      g.fillStyle = rgba(c.P[i % 5], 0.8);
      g.fill();
    }
    g.beginPath();
    for (let i = 0; i < N; i++) {
      const a = rot + i * du;
      const [x0, y0] = px(ri, a);
      const [x1, y1] = px(r, a);
      g.moveTo(x0, y0);
      g.lineTo(x1, y1);
    }
    g.strokeStyle = c.ol;
    g.lineWidth = 1.8;
    g.stroke();
    for (const rr of [r, ri]) {
      circ(g, rr);
      g.strokeStyle = c.ol;
      g.lineWidth = 2;
      g.stroke();
    }
    g.beginPath();
    g.arc(0, 0, r - 1.6, -2.4, -1.5);
    g.strokeStyle = rgba(c.L, 0.85);
    g.lineWidth = 0.8;
    g.stroke();
  },
  impasto(g, r, c) {
    // 유화: 반지름이 흔들리는 두꺼운 붓 자국 셋 겹 + 밝은 물감 결
    g.lineCap = 'round';
    const layers: [string, number, number][] = [[c.P[1], 4.2, 0], [c.m, 2.8, 1.7], [c.L, 0.9, 3.1]];
    layers.forEach(([col, w, a0], k) => {
      g.beginPath();
      const span = TAU * (0.78 - k * 0.12);
      const S = 36;
      for (let s = 0; s <= S; s++) {
        const a = a0 + c.t * 0.1 + (s / S) * span;
        const rr = r + (Math.sin(a * 3 + k) + hs(s + k * 40) - 0.5) * 1.1;
        const [x, y] = px(rr, a);
        if (s === 0) g.moveTo(x, y);
        else g.lineTo(x, y);
      }
      g.strokeStyle = rgba(col, k === 2 ? 0.7 : 0.85);
      g.lineWidth = w;
      g.stroke();
    });
  },
  vine(g, r, c) {
    // 아르누보 덩굴: 물결치는 줄기 + 마루마다 잎
    const K = Math.max(7, Math.round((TAU * r) / 14));
    const rot = c.t * 0.2;
    g.beginPath();
    for (let s = 0; s <= 160; s++) {
      const a = (s / 160) * TAU;
      const [x, y] = px(r + 1.3 * Math.sin(K * a + rot), a);
      if (s === 0) g.moveTo(x, y);
      else g.lineTo(x, y);
    }
    stroke2(g, c.ol, 1.3, c.P[0], 1.1);
    for (let k = 0; k < K; k++) {
      const a = (Math.PI / 2 - rot) / K + (k / K) * TAU;
      const [x, y] = px(r + 3.6, a);
      g.beginPath();
      g.ellipse(x, y, 3.4, 1.4, a + Math.PI / 2 + 0.5, 0, TAU);
      g.fillStyle = k % 2 ? c.P[0] : c.P[2];
      g.fill();
      g.strokeStyle = c.ol;
      g.lineWidth = 0.7;
      g.stroke();
    }
  },
  rune(g, r, c) {
    // 마법진: 빛나는 두 겹 테 사이 룬 눈금이 돈다
    const prev = g.globalCompositeOperation;
    g.globalCompositeOperation = 'lighter';
    for (const rr of [r, r - 5]) {
      circ(g, rr);
      stroke2(g, null, 0, rgba(c.m, 0.22), 3.6);
      g.strokeStyle = rgba(c.m, 0.9);
      g.lineWidth = 1;
      g.stroke();
    }
    const N = count(r, 8, 8);
    const rot = c.t * 0.5;
    g.beginPath();
    for (let i = 0; i < N; i++) {
      const a = rot + (i / N) * TAU;
      const [x0, y0] = px(r - 4, a);
      const [x1, y1] = px(r - 1, a);
      g.moveTo(x0, y0);
      g.lineTo(x1, y1);
      if (i % 2) {
        const [x2, y2] = px(r - 2.5, a + 0.12);
        g.moveTo(x1, y1);
        g.lineTo(x2, y2);
      } else {
        const [x2, y2] = px(r - 2.5, a - 0.12);
        g.moveTo(x0, y0);
        g.lineTo(x2, y2);
      }
    }
    g.strokeStyle = rgba(c.L, 0.95);
    g.lineWidth = 0.8;
    g.stroke();
    g.globalCompositeOperation = prev;
  },
  pix(g, r, c) {
    // 픽셀 원: 3px 칸으로 찍은 원, 칸 넷마다 밝은 칸이 돈다
    const q = 3;
    const seen = new Set<string>();
    const cells: [number, number][] = [];
    const N = Math.ceil(TAU * r);
    for (let i = 0; i < N; i++) {
      const [x, y] = px(r, (i / N) * TAU);
      const cx = Math.round(x / q) * q;
      const cy = Math.round(y / q) * q;
      const k = cx + ',' + cy;
      if (!seen.has(k)) (seen.add(k), cells.push([cx, cy]));
    }
    g.fillStyle = '#000000';
    for (const [x, y] of cells) g.fillRect(x - q / 2 - 1, y - q / 2 - 1, q + 2, q + 2);
    const lit = Math.floor(c.t * 8);
    cells.forEach(([x, y], i) => {
      g.fillStyle = (i + lit) % 4 === 0 ? c.P[2] : c.m;
      g.fillRect(x - q / 2, y - q / 2, q, q);
    });
  },
  dim(g, r, c) {
    // 도면: 일점쇄선 원 · 중심선 · 반지름 치수 화살 · 30° 눈금
    g.setLineDash([7, 2, 1.5, 2]);
    circ(g, r);
    g.strokeStyle = c.m;
    g.lineWidth = 0.9;
    g.stroke();
    g.setLineDash([5, 2, 1, 2]);
    g.beginPath();
    g.moveTo(-r - 5, 0);
    g.lineTo(r + 5, 0);
    g.moveTo(0, -r - 5);
    g.lineTo(0, r + 5);
    g.strokeStyle = rgba(c.m, 0.6);
    g.lineWidth = 0.6;
    g.stroke();
    g.setLineDash([]);
    g.beginPath();
    for (let i = 0; i < 12; i++) {
      const [x0, y0] = px(r, (i / 12) * TAU);
      const [x1, y1] = px(r + (i % 3 ? 2 : 4), (i / 12) * TAU);
      g.moveTo(x0, y0);
      g.lineTo(x1, y1);
    }
    const a = -Math.PI / 4 + c.t * 0.2;
    const [ex, ey] = px(r, a);
    const [h1x, h1y] = px(r - 4, a - 0.12);
    const [h2x, h2y] = px(r - 4, a + 0.12);
    g.moveTo(0, 0);
    g.lineTo(ex, ey);
    g.moveTo(h1x, h1y);
    g.lineTo(ex, ey);
    g.lineTo(h2x, h2y);
    g.strokeStyle = c.m;
    g.lineWidth = 0.9;
    g.stroke();
  },
  bridge(g, r, c) {
    // 스텐실: 다리로 끊긴 굵은 테 넷 + 스프레이 튄 점
    g.lineCap = 'butt';
    for (let i = 0; i < 4; i++) {
      const a = Math.PI / 4 + (i / 4) * TAU;
      g.beginPath();
      g.arc(0, 0, r, a + 0.16, a + Math.PI / 2 - 0.16);
      g.strokeStyle = c.m;
      g.lineWidth = 3.4;
      g.stroke();
    }
    g.fillStyle = rgba(c.m, 0.55);
    const N = count(r, 4, 14);
    for (let i = 0; i < N; i++) {
      const [x, y] = px(r + (hs(i) - 0.5) * 9, hs(i + 99) * TAU);
      g.beginPath();
      g.arc(x, y, 0.4 + hs(i + 7) * 0.8, 0, TAU);
      g.fill();
    }
  },
  radar(g, r, c) {
    // 70년대 SF 레이더: 동심원 셋 + 도는 훑기 부채
    const rot = c.t * 2.4;
    g.beginPath();
    g.moveTo(0, 0);
    g.arc(0, 0, r, rot - 0.8, rot);
    g.closePath();
    g.fillStyle = rgba(c.P[2], 0.28);
    g.fill();
    g.beginPath();
    g.moveTo(0, 0);
    g.lineTo(...px(r, rot));
    g.strokeStyle = c.P[2];
    g.lineWidth = 1.1;
    g.stroke();
    for (const k of [0.66, 0.33]) {
      circ(g, r * k);
      g.strokeStyle = rgba(c.P[2], 0.6);
      g.lineWidth = 0.7;
      g.stroke();
    }
    circ(g, r);
    stroke2(g, c.ol, 1.6, c.m, 1.4);
    g.beginPath();
    for (let i = 0; i < 12; i++) {
      const [x0, y0] = px(r + 1.5, (i / 12) * TAU);
      const [x1, y1] = px(r + 4, (i / 12) * TAU);
      g.moveTo(x0, y0);
      g.lineTo(x1, y1);
    }
    g.strokeStyle = c.m;
    g.lineWidth = 0.9;
    g.stroke();
  },
  filigree(g, r, c) {
    // 팔레흐: 가는 금 테 + 바깥으로 말린 금 덩굴 · 붉은 점
    circ(g, r);
    stroke2(g, c.ol, 1.5, c.m, 0.9);
    const N = count(r, 12, 6);
    const rot = c.t * 0.12;
    for (let i = 0; i < N; i++) {
      const a = rot + (i / N) * TAU;
      const [x, y] = px(r + 2.6, a);
      g.beginPath();
      g.arc(x, y, 2.2, a - Math.PI * 0.9, a + Math.PI * 0.75);
      const [ix, iy] = px(r + 2.6 + 0.9, a + 0.05);
      g.moveTo(ix + 0.6, iy);
      g.arc(ix, iy, 0.6, 0, TAU);
      stroke2(g, c.ol, 1.2, c.m, 0.8);
      const [dx, dy] = px(r + 1.8, a + Math.PI / N);
      g.beginPath();
      g.arc(dx, dy, 1, 0, TAU);
      g.fillStyle = c.P[1];
      g.fill();
    }
  },
  specimen(g, r, c) {
    // 박물학 도판: 두 겹 가는 원 + 각도 눈금 + 가운데 핀
    circ(g, r);
    stroke2(g, c.ol, 1.2, c.m, 0.9);
    circ(g, r - 2.6);
    stroke2(g, null, 0, rgba(c.m, 0.75), 0.6);
    g.beginPath();
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * TAU;
      const [x0, y0] = px(r, a);
      const [x1, y1] = px(r + (i % 3 ? 2 : 4.5), a);
      g.moveTo(x0, y0);
      g.lineTo(x1, y1);
    }
    g.strokeStyle = rgba(c.m, 0.85);
    g.lineWidth = 0.6;
    g.stroke();
    g.beginPath();
    g.moveTo(-3, 0);
    g.lineTo(3, 0);
    g.moveTo(0, -3);
    g.lineTo(0, 3);
    g.strokeStyle = c.m;
    g.lineWidth = 0.7;
    g.stroke();
  },
  knot(g, r, c) {
    // 노르드 매듭: 두 가닥이 엇갈려 감긴 띠
    const K = Math.max(5, Math.round((TAU * r) / 15));
    const rot = c.t * 0.15;
    const strand = (sgn: number, a0: number, a1: number) => {
      g.beginPath();
      const S = Math.max(4, Math.ceil(((a1 - a0) / TAU) * 120));
      for (let s = 0; s <= S; s++) {
        const a = a0 + ((a1 - a0) * s) / S;
        const [x, y] = px(r + sgn * 2.6 * Math.sin(K * (a - rot)), a);
        if (s === 0) g.moveTo(x, y);
        else g.lineTo(x, y);
      }
    };
    strand(-1, 0, TAU);
    stroke2(g, c.ol, 1.8, c.P[1], 1.5);
    strand(1, 0, TAU);
    stroke2(g, c.ol, 1.8, c.m, 1.5);
    // 엇갈림: 짝수 교차점에서는 아래 가닥이 위로
    for (let j = 0; j < 2 * K; j += 2) {
      const a = rot + (j * Math.PI) / K;
      strand(-1, a - 0.16, a + 0.16);
      stroke2(g, c.ol, 1.8, c.P[1], 1.5);
    }
  },
  fan(g, r, c) {
    // 아르데코: 두 겹 금 테 + 여덟 부채 빛살
    for (const rr of [r, r - 2.8]) {
      circ(g, rr);
      stroke2(g, c.ol, 1.4, c.m, 0.8);
    }
    g.beginPath();
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * TAU + Math.PI / 8;
      const [bx, by] = px(r + 1, a);
      for (let k = -2; k <= 2; k++) {
        const [x, y] = px(r + 6 - Math.abs(k) * 0.8, a + k * 0.09);
        g.moveTo(bx, by);
        g.lineTo(x, y);
      }
    }
    stroke2(g, c.ol, 1, c.m, 0.8);
  },
  girih(g, r, c) {
    // 페르시아 팔각 별 타일 + 안쪽 원 · 꼭짓점 금 점
    const rot = c.t * 0.12;
    g.beginPath();
    for (let i = 0; i < 16; i++) {
      const [x, y] = px(i % 2 ? r * 0.8 : r + 1, rot + (i / 16) * TAU);
      if (i === 0) g.moveTo(x, y);
      else g.lineTo(x, y);
    }
    g.closePath();
    g.fillStyle = rgba(c.P[1], 0.22);
    g.fill();
    g.lineJoin = 'miter';
    stroke2(g, c.ol, 1.6, c.m, 1.1);
    circ(g, r * 0.6);
    stroke2(g, null, 0, c.P[2], 0.8);
    for (let i = 0; i < 8; i++) {
      const [x, y] = px(r + 1, rot + (i / 8) * TAU);
      g.beginPath();
      g.arc(x, y, 1.2, 0, TAU);
      g.fillStyle = c.P[2];
      g.fill();
    }
  },
  cut(g, r, c) {
    // 중국 전지: 바깥이 물결로 오려진 붉은 종이 띠, 속에 오려 낸 구멍
    const N = count(r, 7, 10);
    g.beginPath();
    const S = N * 6;
    for (let s = 0; s <= S; s++) {
      const a = (s / S) * TAU;
      const [x, y] = px(r + 1.2 + 1.6 * Math.abs(Math.cos((N * a) / 2)), a);
      if (s === 0) g.moveTo(x, y);
      else g.lineTo(x, y);
    }
    g.closePath();
    g.moveTo(r - 4, 0);
    g.arc(0, 0, r - 4, 0, TAU, true);
    for (let i = 0; i < N; i++) {
      const a = ((i + 0.5) / N) * TAU;
      const [x, y] = px(r - 1.2, a);
      g.moveTo(x + 0.9, y);
      g.arc(x, y, 0.9, 0, TAU);
    }
    g.fillStyle = rgba(c.m, 0.92);
    g.fill('evenodd');
  },
  stitch(g, r, c) {
    // 바이외 자수: 굵은 실 땀 두 줄 + 바깥 십자수
    g.lineCap = 'round';
    g.setLineDash([3.2, 2.2]);
    circ(g, r);
    stroke2(g, c.ol, 1.2, c.m, 1.7);
    g.setLineDash([2.4, 2]);
    g.lineDashOffset = 1.5;
    circ(g, r - 3.6);
    stroke2(g, null, 0, c.P[0], 1.3);
    g.setLineDash([]);
    g.lineDashOffset = 0;
    const N = count(r, 11, 6);
    g.beginPath();
    for (let i = 0; i < N; i++) {
      const [x, y] = px(r + 3.6, (i / N) * TAU);
      g.moveTo(x - 1.4, y - 1.4);
      g.lineTo(x + 1.4, y + 1.4);
      g.moveTo(x + 1.4, y - 1.4);
      g.lineTo(x - 1.4, y + 1.4);
    }
    stroke2(g, null, 0, c.P[2], 1);
  },
};

// ─── 조각 (갈매기 · 소용돌이에 빨려 드는 것): +x 쪽을 가리킨다 ───────────

type Glyph = (g: CanvasRenderingContext2D, s: number, c: Ink, i: number) => void;

function arrowHead(g: CanvasRenderingContext2D, s: number): void {
  g.beginPath();
  g.moveTo(s * 0.6, 0);
  g.lineTo(-s * 0.5, -s * 0.55);
  g.lineTo(-s * 0.2, 0);
  g.lineTo(-s * 0.5, s * 0.55);
  g.closePath();
}
function fillOl(g: CanvasRenderingContext2D, col: string, ol: string | null, w = 1.2): void {
  g.lineJoin = 'miter';
  if (ol) {
    g.strokeStyle = ol;
    g.lineWidth = w;
    g.stroke();
  }
  g.fillStyle = col;
  g.fill();
}
function tiwaz(g: CanvasRenderingContext2D, s: number): void {
  g.beginPath();
  g.moveTo(-s * 0.7, 0);
  g.lineTo(s * 0.6, 0);
  g.moveTo(0, -s * 0.5);
  g.lineTo(s * 0.6, 0);
  g.lineTo(0, s * 0.5);
}

const GLYPHS: Record<MotifKey, Glyph> = {
  enso(g, s, c) {
    g.beginPath();
    g.moveTo(-s * 0.9, -s * 0.3);
    g.quadraticCurveTo(-s * 0.1, -s * 0.36, s * 0.7, 0);
    g.quadraticCurveTo(-s * 0.1, s * 0.18, -s * 0.8, s * 0.2);
    g.closePath();
    g.fillStyle = c.m;
    g.fill();
  },
  wave(g, s, c) {
    g.beginPath();
    g.arc(0, 0, s * 0.55, Math.PI * 0.15, Math.PI * 1.85);
    stroke2(g, c.ol, 1.4, c.P[0], 1.6);
    g.beginPath();
    g.arc(s * 0.12, 0, s * 0.22, 0, TAU);
    g.fillStyle = c.L;
    g.fill();
  },
  petal(g, s, c, i) {
    g.beginPath();
    g.moveTo(s * 0.7, 0);
    g.quadraticCurveTo(-s * 0.2, -s * 0.6, -s * 0.6, 0);
    g.quadraticCurveTo(-s * 0.2, s * 0.6, s * 0.7, 0);
    g.fillStyle = c.P[i % 4];
    g.fill();
    g.strokeStyle = c.L;
    g.lineWidth = 0.9;
    g.stroke();
  },
  hatch(g, s, c) {
    arrowHead(g, s);
    fillOl(g, c.m, c.ol, 1.8);
  },
  scope(g, s, c) {
    g.beginPath();
    g.moveTo(-s * 0.7, 0);
    g.lineTo(s * 0.6, 0);
    g.moveTo(s * 0.1, -s * 0.35);
    g.lineTo(s * 0.1, s * 0.35);
    stroke2(g, 'rgba(0,0,0,0.85)', 1.6, c.m, 1.6);
  },
  meander(g, s, c) {
    g.beginPath();
    g.moveTo(-s * 0.6, s * 0.45);
    g.lineTo(-s * 0.6, -s * 0.45);
    g.lineTo(s * 0.5, -s * 0.45);
    g.lineTo(s * 0.5, s * 0.15);
    g.lineTo(0, s * 0.15);
    g.lineJoin = 'miter';
    stroke2(g, c.ol, 1.6, c.m, 1.2);
  },
  sun(g, s, c, i) {
    g.beginPath();
    g.moveTo(s * 0.7, 0);
    g.lineTo(-s * 0.5, -s * 0.45);
    g.lineTo(-s * 0.5, s * 0.45);
    g.closePath();
    fillOl(g, i % 2 ? c.P[0] : c.P[1], c.ol, 1);
  },
  step(g, s, c) {
    g.beginPath();
    g.moveTo(s * 0.6, 0);
    g.lineTo(s * 0.2, -s * 0.2);
    g.lineTo(s * 0.2, -s * 0.5);
    g.lineTo(-s * 0.5, -s * 0.5);
    g.lineTo(-s * 0.5, s * 0.5);
    g.lineTo(s * 0.2, s * 0.5);
    g.lineTo(s * 0.2, s * 0.2);
    g.closePath();
    fillOl(g, c.m, c.ol, 1.4);
  },
  bands(g, s, c) {
    arrowHead(g, s * 1.15);
    fillOl(g, c.m, c.ol, 2);
  },
  burst(g, s, c) {
    g.beginPath();
    g.moveTo(s * 0.8, 0);
    g.lineTo(-s * 0.5, -s * 0.3);
    g.lineTo(-s * 0.3, 0);
    g.lineTo(-s * 0.5, s * 0.3);
    g.closePath();
    fillOl(g, c.P[1], c.ol, 1.6);
  },
  rose(g, s, c, i) {
    g.beginPath();
    g.moveTo(s * 0.6, 0);
    g.lineTo(0, -s * 0.38);
    g.lineTo(-s * 0.6, 0);
    g.lineTo(0, s * 0.38);
    g.closePath();
    fillOl(g, c.P[i % 5], c.ol, 1.8);
  },
  impasto(g, s, c, i) {
    g.beginPath();
    g.ellipse(0, 0, s * 0.6, s * 0.36, 0, 0, TAU);
    g.fillStyle = rgba(i % 2 ? c.P[1] : c.m, 0.9);
    g.fill();
    g.beginPath();
    g.moveTo(-s * 0.3, -s * 0.1);
    g.lineTo(s * 0.3, -s * 0.15);
    g.strokeStyle = rgba(c.L, 0.8);
    g.lineWidth = 0.8;
    g.stroke();
  },
  vine(g, s, c, i) {
    g.beginPath();
    g.ellipse(0, 0, s * 0.7, s * 0.3, 0, 0, TAU);
    fillOl(g, i % 2 ? c.P[0] : c.P[2], c.ol, 0.8);
    g.beginPath();
    g.moveTo(-s * 0.6, 0);
    g.lineTo(s * 0.6, 0);
    g.strokeStyle = rgba(c.ol, 0.8);
    g.lineWidth = 0.6;
    g.stroke();
  },
  rune(g, s, c) {
    const prev = g.globalCompositeOperation;
    g.globalCompositeOperation = 'lighter';
    tiwaz(g, s);
    g.lineCap = 'round';
    stroke2(g, rgba(c.m, 0.25), 2.6, rgba(c.L, 0.95), 1);
    g.globalCompositeOperation = prev;
  },
  pix(g, s, c) {
    const q = Math.max(2, Math.round(s / 3));
    for (const [x, y] of [[q, 0], [0, -q], [0, q], [-q, -2 * q], [-q, 2 * q]] as const) {
      g.fillStyle = '#000000';
      g.fillRect(x - q / 2 - 1, y - q / 2 - 1, q + 2, q + 2);
      g.fillStyle = c.m;
      g.fillRect(x - q / 2, y - q / 2, q, q);
    }
  },
  dim(g, s, c) {
    g.beginPath();
    g.moveTo(-s * 0.9, 0);
    g.lineTo(s * 0.6, 0);
    g.moveTo(s * 0.1, -s * 0.3);
    g.lineTo(s * 0.6, 0);
    g.lineTo(s * 0.1, s * 0.3);
    g.moveTo(-s * 0.9, -s * 0.35);
    g.lineTo(-s * 0.9, s * 0.35);
    g.strokeStyle = c.m;
    g.lineWidth = 0.9;
    g.stroke();
  },
  bridge(g, s, c) {
    g.beginPath();
    g.moveTo(s * 0.7, 0);
    g.lineTo(s * 0.05, -s * 0.55);
    g.lineTo(s * 0.05, s * 0.55);
    g.closePath();
    g.rect(-s * 0.75, -s * 0.2, s * 0.6, s * 0.4);
    g.fillStyle = c.m;
    g.fill();
  },
  radar(g, s, c) {
    g.beginPath();
    g.moveTo(s * 0.6, 0);
    g.lineTo(-s * 0.4, -s * 0.45);
    g.lineTo(-s * 0.4, s * 0.45);
    g.closePath();
    stroke2(g, null, 0, c.m, 1.1);
    g.beginPath();
    g.arc(-s * 0.05, 0, s * 0.16, 0, TAU);
    g.fillStyle = c.P[2];
    g.fill();
  },
  filigree(g, s, c) {
    g.beginPath();
    g.arc(0, 0, s * 0.45, Math.PI * 0.3, Math.PI * 2.1);
    g.lineTo(s * 0.7, 0);
    stroke2(g, c.ol, 1.2, c.m, 1);
    g.beginPath();
    g.arc(0, 0, s * 0.14, 0, TAU);
    g.fillStyle = c.P[1];
    g.fill();
  },
  specimen(g, s, c) {
    g.beginPath();
    g.moveTo(-s * 0.5, 0);
    g.lineTo(s * 0.7, 0);
    stroke2(g, c.ol, 1, c.m, 0.8);
    g.beginPath();
    g.arc(-s * 0.6, 0, s * 0.24, 0, TAU);
    fillOl(g, c.P[1], c.ol, 1);
  },
  knot(g, s, c) {
    tiwaz(g, s);
    g.lineCap = 'butt';
    stroke2(g, c.ol, 1.8, c.m, 1.4);
  },
  fan(g, s, c) {
    g.beginPath();
    for (const d of [0, 0.32, 0.64]) {
      g.moveTo(-s * (0.3 + d), -s * 0.45);
      g.lineTo(s * (0.5 - d), 0);
      g.lineTo(-s * (0.3 + d), s * 0.45);
    }
    g.lineJoin = 'miter';
    stroke2(g, c.ol, 1, c.m, 0.9);
  },
  girih(g, s, c) {
    g.beginPath();
    for (let i = 0; i < 16; i++) {
      const [x, y] = px(i % 2 ? s * 0.3 : s * 0.6, (i / 16) * TAU);
      if (i === 0) g.moveTo(x, y);
      else g.lineTo(x, y);
    }
    g.closePath();
    fillOl(g, c.P[1], c.ol, 1.2);
  },
  cut(g, s, c) {
    g.beginPath();
    g.moveTo(s * 0.7, 0);
    g.quadraticCurveTo(-s * 0.1, -s * 0.55, -s * 0.55, 0);
    g.quadraticCurveTo(-s * 0.1, s * 0.55, s * 0.7, 0);
    g.moveTo(s * 0.02, 0);
    g.arc(-s * 0.12, 0, s * 0.14, 0, TAU);
    g.fillStyle = c.m;
    g.fill('evenodd');
  },
  stitch(g, s, c) {
    g.beginPath();
    g.moveTo(-s * 0.45, -s * 0.45);
    g.lineTo(s * 0.45, s * 0.45);
    g.moveTo(s * 0.45, -s * 0.45);
    g.lineTo(-s * 0.45, s * 0.45);
    g.lineCap = 'round';
    stroke2(g, c.ol, 1, c.m, 1.5);
  },
};

// ─── 밖에서 부르는 것 ─────────────────────────────────────────

export function motifOf(sk: ArtSkin | null): MotifKey | null {
  return sk ? MOTIF_OF[sk.key] ?? null : null;
}

/** path() 가 원 하나만 그리면 그 원 (x, y, r). 아니면 null */
export function circleOf(ctx: CanvasRenderingContext2D, path: () => void): [number, number, number] | null {
  const own = Object.getOwnPropertyDescriptors(ctx);
  const names = ['arc', 'ellipse', 'moveTo', 'lineTo', 'rect', 'quadraticCurveTo', 'bezierCurveTo', 'arcTo', 'roundRect'] as const;
  let found: [number, number, number] | null = null;
  let other = false;
  const c = ctx as unknown as Record<string, unknown>;
  for (const n of names) {
    c[n] =
      n === 'arc'
        ? (x: number, y: number, r: number, a0: number, a1: number) => {
            if (found || Math.abs(a1 - a0) < TAU - 1e-3) other = true;
            else found = [x, y, r];
          }
        : () => {
            other = true;
          };
  }
  try {
    path();
  } finally {
    for (const n of names) {
      if (own[n]) Object.defineProperty(ctx, n, own[n]);
      else delete c[n];
    }
  }
  return other ? null : found;
}

export interface MotifOpt {
  /** 테 진하기 (0~1) */
  rim: number;
  /** 칠 (0~0.3) */
  fill: number;
  /** 원소 무기 색 */
  ink?: string;
  /** 차오름 (0~1): 그만큼만 무늬를 진하게 (나머지는 옅은 밑그림). 없으면 다 */
  prog?: number;
}

/** 그림체 무늬 바닥 원 */
export function motifRing(ctx: CanvasRenderingContext2D, sk: ArtSkin, key: MotifKey, x: number, y: number, r: number, o: MotifOpt): void {
  if (o.rim <= 0 && o.fill <= 0) return;
  const c = inkOf(sk, o.ink);
  bare(() => {
    ctx.save();
    ctx.translate(x, y);
    ctx.lineCap = 'butt';
    ctx.lineJoin = 'round';
    ctx.setLineDash([]);
    if (o.fill > 0) {
      circ(ctx, r);
      ctx.globalAlpha = 1;
      ctx.fillStyle = rgba(c.m, Math.min(0.32, o.fill * 1.2));
      ctx.fill();
    }
    const rr = Math.max(6, r);
    if (o.prog === undefined || o.prog >= 1) {
      ctx.globalAlpha = Math.min(1, o.rim);
      RINGS[key](ctx, rr, c);
    } else {
      // 차오름: 옅은 밑그림 위로 12시부터 시계 방향으로 무늬가 그려진다
      ctx.globalAlpha = Math.min(1, o.rim) * 0.26;
      RINGS[key](ctx, rr, c);
      if (o.prog > 0) {
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.arc(0, 0, rr + 14, -Math.PI / 2, -Math.PI / 2 + TAU * o.prog);
        ctx.closePath();
        ctx.clip();
        ctx.globalAlpha = Math.min(1, o.rim);
        RINGS[key](ctx, rr, c);
        ctx.restore();
      }
    }
    ctx.restore();
  });
}

/**
 * 공격 자리 표시 (12-06 2차 유저: "위치 표기 크기가 줄어들면 어색하니 알아서 세팅"):
 * 크기는 실제로 맞는 범위 그대로 두고, 무늬가 12시부터 시계 방향으로 차오른다 (= 남은 시간). 칠은 차오를수록 짙게,
 * 조각 넷이 바깥에서 테로 다가오고, 다 차면 (prog > 0.86) 두 번 깜박여 "곧" 을 알린다.
 */
export function motifMark(ctx: CanvasRenderingContext2D, sk: ArtSkin, key: MotifKey, x: number, y: number, R: number, prog: number, alpha = 1, ink?: string, spin = 0): void {
  const p = Math.max(0, Math.min(1, prog));
  const blink = p > 0.86 ? (Math.floor((p - 0.86) * 28) % 2 ? 1 : 0.55) : 1;
  motifRing(ctx, sk, key, x, y, R, { rim: alpha * blink, fill: (0.04 + 0.12 * p) * alpha, ink, prog: p < 0.86 ? p / 0.86 : 1 });
  const d = R + 3 + 14 * (1 - p);
  for (let i = 0; i < 4; i++) {
    const g = (i / 4) * TAU + Math.PI / 4 + spin;
    motifGlyph(ctx, sk, key, x + Math.cos(g) * d, y + Math.sin(g) * d, g + Math.PI, 6, (0.45 + 0.5 * p) * alpha, i);
  }
}

/**
 * 끌려가는 적의 꼬리 (12-06 2차 유저: "끌어모으기는 중력 같은 거에 끌려갈 때 생기는 그런 거"):
 * 적 뒤로 그림체 결의 끌린 자국 (붓 · 납선 · 픽셀 · 도면 …) + 그 무늬 조각이 떨어져 나와 흩날린다.
 * (ex, ey) 적, (ux, uy) 끌려가는 쪽 (단위), len 꼬리 길이, er 적 반지름, id 적 번호
 */
export function motifDrag(ctx: CanvasRenderingContext2D, sk: ArtSkin, key: MotifKey, ex: number, ey: number, ux: number, uy: number, len: number, er: number, id: number): void {
  const c = inkOf(sk);
  const nx = -uy;
  const ny = ux;
  const bx = ex - ux * er * 0.5;
  const by = ey - uy * er * 0.5;
  const tx = ex - ux * len;
  const ty = ey - uy * len;
  const w0 = Math.max(2, er * 0.8);
  bare(() => {
    ctx.save();
    ctx.setLineDash([]);
    switch (sk.line) {
      case 'brush': {
        // 붓을 끌고 간 자국: 뿌리가 굵고 끝이 갈라진다
        ctx.beginPath();
        ctx.moveTo(bx + nx * w0, by + ny * w0);
        ctx.quadraticCurveTo(tx + nx * w0 * 0.3, ty + ny * w0 * 0.3, tx, ty);
        ctx.quadraticCurveTo(tx - nx * w0 * 0.3, ty - ny * w0 * 0.3, bx - nx * w0, by - ny * w0);
        ctx.closePath();
        ctx.globalAlpha = 0.5;
        ctx.fillStyle = c.m;
        ctx.fill();
        ctx.globalAlpha = 0.35;
        ctx.strokeStyle = c.m;
        ctx.lineWidth = 0.8;
        for (const o of [-0.6, 0.6]) {
          ctx.beginPath();
          ctx.moveTo(bx + nx * w0 * o, by + ny * w0 * o);
          ctx.lineTo(tx + nx * w0 * o * 1.6 - ux * 4, ty + ny * w0 * o * 1.6 - uy * 4);
          ctx.stroke();
        }
        break;
      }
      case 'pixel': {
        const q = 3;
        const n = Math.max(2, Math.floor(len / 5));
        for (let i = 0; i < n; i++) {
          const f = i / n;
          const x = Math.round((bx - ux * len * f) / q) * q;
          const y = Math.round((by - uy * len * f) / q) * q;
          ctx.globalAlpha = 0.85 * (1 - f);
          ctx.fillStyle = '#000000';
          ctx.fillRect(x - q / 2 - 1, y - q / 2 - 1, q + 2, q + 2);
          ctx.fillStyle = i % 3 ? c.m : c.P[2];
          ctx.fillRect(x - q / 2, y - q / 2, q, q);
        }
        break;
      }
      case 'tech': {
        // 도면: 이동 화살 (가는 선 + 끝 눈금 + 치수 눈금)
        ctx.globalAlpha = 0.8;
        ctx.strokeStyle = c.m;
        ctx.lineWidth = 0.8;
        ctx.beginPath();
        ctx.moveTo(bx, by);
        ctx.lineTo(tx, ty);
        ctx.moveTo(tx + nx * 3, ty + ny * 3);
        ctx.lineTo(tx - nx * 3, ty - ny * 3);
        for (let f = 0.25; f < 1; f += 0.25) {
          const x = bx + (tx - bx) * f;
          const y = by + (ty - by) * f;
          ctx.moveTo(x + nx * 1.5, y + ny * 1.5);
          ctx.lineTo(x - nx * 1.5, y - ny * 1.5);
        }
        ctx.stroke();
        break;
      }
      case 'paint': {
        ctx.lineCap = 'round';
        const g = ctx.createLinearGradient(bx, by, tx, ty);
        g.addColorStop(0, rgba(c.m, 0.55));
        g.addColorStop(1, rgba(c.m, 0));
        ctx.strokeStyle = g;
        ctx.lineWidth = w0 * 1.6;
        ctx.beginPath();
        ctx.moveTo(bx, by);
        ctx.lineTo(tx, ty);
        ctx.stroke();
        ctx.strokeStyle = rgba(c.L, 0.5);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(bx, by);
        ctx.lineTo(bx + (tx - bx) * 0.6, by + (ty - by) * 0.6);
        ctx.stroke();
        break;
      }
      default: {
        // 잉크 · 납선: 외곽선 진 속도선 둘
        ctx.lineCap = 'butt';
        for (const o of [-0.45, 0.45]) {
          ctx.beginPath();
          ctx.moveTo(bx + nx * w0 * o, by + ny * w0 * o);
          ctx.lineTo(bx + nx * w0 * o + (tx - bx) * (o < 0 ? 1 : 0.75), by + ny * w0 * o + (ty - by) * (o < 0 ? 1 : 0.75));
          ctx.globalAlpha = 0.85;
          stroke2(ctx, c.ol, sk.line === 'lead' ? 2.4 : 1.6, c.m, sk.line === 'lead' ? 1.8 : 1.2);
        }
      }
    }
    ctx.restore();
  });
  // 떨어져 나와 흩날리는 무늬 조각 둘 (꼬리를 따라 뒤로 밀려나며 흐려진다)
  const ang = Math.atan2(uy, ux);
  for (let j = 0; j < 2; j++) {
    const q = (c.t * 1.4 + j * 0.5 + id * 0.37) % 1;
    const side = (j ? 1 : -1) * w0 * (0.6 + 0.8 * q);
    const x = bx - ux * len * (0.3 + 0.8 * q) + nx * side;
    const y = by - uy * len * (0.3 + 0.8 * q) + ny * side;
    motifGlyph(ctx, sk, key, x, y, ang, 5.5 * (1 - 0.4 * q), 0.9 * (1 - q), j + id);
  }
}

/** 그림체 무늬 조각 하나 (갈매기 자리): x,y 에서 ang 쪽을 가리킨다 */
export function motifGlyph(ctx: CanvasRenderingContext2D, sk: ArtSkin, key: MotifKey, x: number, y: number, ang: number, s: number, alpha: number, i = 0): void {
  if (alpha <= 0) return;
  const c = inkOf(sk);
  bare(() => {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);
    ctx.globalAlpha = Math.min(1, alpha);
    ctx.setLineDash([]);
    GLYPHS[key](ctx, s * 1.1, c, i);
    ctx.restore();
  });
}

/**
 * 끌어모으기: 그림체 조각들이 세 나선을 따라 안으로 빨려 든다 (바깥 범위 테는 decal → motifRing 이 그린다).
 * k = 0 → 1 (터지기까지), R = 범위, id = 물체 번호 (돌기 시작 각)
 */
export function motifVortex(ctx: CanvasRenderingContext2D, sk: ArtSkin, key: MotifKey, x: number, y: number, R: number, k: number, id: number): void {
  const c = inkOf(sk);
  const rot = c.t * 1.6 + id;
  const per = 5;
  bare(() => {
    ctx.save();
    ctx.translate(x, y);
    ctx.setLineDash([]);
    // 나선 길 (옅게)
    if (sk.line !== 'pixel') {
      for (let i = 0; i < 3; i++) {
        ctx.beginPath();
        for (let s = 0; s <= 20; s++) {
          const q = s / 20;
          const [px1, py1] = px(R * (1 - q) * 0.95 + 4, rot + (i * TAU) / 3 + q * 2.6);
          if (s === 0) ctx.moveTo(px1, py1);
          else ctx.lineTo(px1, py1);
        }
        ctx.globalAlpha = 0.35;
        ctx.strokeStyle = c.m;
        ctx.lineWidth = sk.line === 'brush' ? 1.6 : 0.8;
        ctx.stroke();
      }
    }
    // 빨려 드는 조각
    for (let i = 0; i < 3; i++) {
      for (let j = 0; j < per; j++) {
        const q = (j / per + c.t * 0.55 + i * 0.13) % 1;
        const a = rot + (i * TAU) / 3 + q * 2.6;
        const rr = R * (1 - q) * 0.95 + 4;
        // 가는 쪽 (안으로 감기는 접선)
        const [x1, y1] = px(rr, a);
        const [x2, y2] = px(R * (1 - q - 0.02) * 0.95 + 4, a + 0.052);
        const dir = Math.atan2(y2 - y1, x2 - x1);
        ctx.save();
        ctx.translate(x1, y1);
        ctx.rotate(dir);
        ctx.globalAlpha = Math.min(1, q * 5) * (1 - 0.5 * q);
        GLYPHS[key](ctx, 7 * (1 - 0.55 * q), c, i * per + j);
        ctx.restore();
      }
    }
    ctx.restore();
  });
  // 가운데: 그 그림체로 조여 드는 작은 무늬 원 (터지기 직전 밝게)
  const core = 7 + 6 * k;
  bare(() => {
    ctx.save();
    ctx.translate(x, y);
    circ(ctx, core);
    ctx.fillStyle = 'rgba(4, 4, 10, 0.8)';
    ctx.fill();
    ctx.restore();
  });
  motifRing(ctx, sk, key, x, y, core, { rim: 0.95, fill: 0 });
}
