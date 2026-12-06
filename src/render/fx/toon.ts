import { TAU } from '../../core/math';
import { LOOK, mixHex, rgba, shade, toonRGB } from '../palette';
import { ART, artRGB } from './artSkin';
import { artChevron, artDecal } from './artMarks';
import { MOTIF, circleOf, motifGlyph, motifOf, motifRing, setPlain } from './artMotif';

/**
 * 셀(툰) 연출 결 (12-03 c9 Blender 셀 렌더에 맞춤): 평평한 2~3톤 · 거의 흰 밝은 칸 · 닫힌 남색 외곽선(#0e1019) · 빛은 왼쪽 위.
 * LOOK.toon 일 때만 쓴다. 끄면 아무것도 바꾸지 않는다 (갈고리도 그대로 넘긴다).
 *
 * 두 갈래:
 * 1) 공통 그리기 (여기 도우미 + effects.ts 의 Rings · Particles · Bolts · Puffs) — 폭발 · 고리 · 파편 · 번개
 * 2) ctx 갈고리 (installToonHooks): 연출을 그리는 동안(TOON.ink) 선마다 남색 외곽선을 깔고, 작은 점은 외곽선 낀 각진 조각,
 *    부드러운 그러데이션은 계단 3칸, 가는 점선은 굵은 토막으로. 무기 80여 곳이 손대지 않아도 같은 결을 받는다
 */

/** 외곽선 남색 (c9 렌더와 같은 색) */
export const INK = '#0e1019';
/** 밝은 칸 (따뜻한 거의 흰색) */
export const HI = '#fff8e2';

/** 연출을 그리는 동안만 켠다 (적 · HUD · 글자는 그대로) — Renderer.draw 가 켜고 끈다 */
export const TOON = { ink: false, mute: false };

/**
 * 갈고리를 지나는 색 (선 · 칠 · 작은 점 · 그러데이션) 을 셀 색 (palette.ts toonColor) 으로: 같은 색조, 채도 0.6, 따뜻한 물감 쪽.
 * 아주 어두운 색 (외곽선 · 그림자) 과 잴 수 없는 색 (hsla …) 은 그대로
 */
const muteCache = new Map<string, string>();
export function muteStyle(s: string): string {
  let v = muteCache.get(s);
  if (v === undefined) {
    const c = parseCol(s);
    if (!c || c.l < 0.12) v = s;
    else {
      const [r, g, b] = toonRGB(c.r, c.g, c.b);
      v = `rgba(${r}, ${g}, ${b}, ${c.a})`;
    }
    if (muteCache.size > 6000) muteCache.clear();
    muteCache.set(s, v);
  }
  return v;
}

/** 그림체 결 (artSkin.ts): 지금 그림체 물감으로. 어두운 선 색이 없는 그림체면 투명 */
const artCache = new Map<string, string>();
export function artStyle(s: string): string {
  const sk = ART.skin;
  if (!sk) return s;
  const key = sk.key + s;
  let v = artCache.get(key);
  if (v === undefined) {
    const c = parseCol(s);
    if (!c) v = s;
    else {
      const m = artRGB(sk, c.r, c.g, c.b);
      v = m ? `rgba(${m[0]}, ${m[1]}, ${m[2]}, ${c.a})` : 'rgba(0, 0, 0, 0)';
    }
    if (artCache.size > 8000) artCache.clear();
    artCache.set(key, v);
  }
  return v;
}

/** 여러 톤을 손으로 겹쳐 그리는 곳: 그동안 갈고리를 끈다 (안쪽 톤에 외곽선이 또 깔리지 않게) */
/** 읽힘 4 (12-06 유저 "공격 위치 표기하는 원 테두리 얇게"): 공격 자리 표시 (decal · chevron) 를 그리는 동안 켜짐. Renderer 선 두께 갈고리가 markK 를 곱한다 */
export const MARK = { on: false };
/** 게임 기본 표시 원 선 두께 배율 (12-06 유저가 시안 mark 에서 ×0.5 고름). 미리보기 readab.markK 로 바꿀 수 있다 (1 = 예전) */
export const MARK_K = 0.5;
function marking(fn: () => void): void {
  const was = MARK.on;
  MARK.on = true;
  try {
    fn();
  } finally {
    MARK.on = was;
  }
}

export function plain(fn: () => void): void {
  const ink = TOON.ink;
  TOON.ink = false;
  try {
    fn();
  } finally {
    TOON.ink = ink;
  }
}
setPlain(plain);

/** 색 한 칸: 밝은 칸 · 제 색 · 그늘 칸 */
export interface Tones {
  hi: string;
  mid: string;
  lo: string;
}
const toneCache = new Map<string, Tones>();
export function tones(col: string): Tones {
  let t = toneCache.get(col);
  if (!t) {
    const c = col[0] === '#' && col.length === 7 ? col : '#ffffff';
    t = { hi: mixHex(c, HI, 0.72), mid: c, lo: shade(c, 0.58) };
    if (toneCache.size > 500) toneCache.clear();
    toneCache.set(col, t);
  }
  return t;
}

/** 알파를 계단으로 (n 칸). 셀 애니처럼 스르르 대신 툭툭 옅어진다 */
export function stepA(a: number, n = 3): number {
  if (a <= 0) return 0;
  return Math.ceil(a * n - 1e-6) / n;
}

/** 별 · 터짐 다각형 경로 (n 끝) */
export function starPath(ctx: CanvasRenderingContext2D, x: number, y: number, ro: number, ri: number, n: number, rot: number): void {
  ctx.beginPath();
  for (let i = 0; i < n * 2; i++) {
    const r = i % 2 ? ri : ro;
    const a = rot + (i * Math.PI) / n;
    if (i === 0) ctx.moveTo(x + Math.cos(a) * r, y + Math.sin(a) * r);
    else ctx.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r);
  }
  ctx.closePath();
}

/** 번쩍 (총구 · 맞은 자리): 외곽선 낀 평평한 별 두 겹 (제 색 · 밝은 칸). 보통 겹치기 */
export function flashStar(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, col: string, alpha: number, rot = 0, n = 4): void {
  plain(() => {
    if (alpha <= 0 || r < 0.5) return;
    const t = tones(col);
    const a = stepA(alpha);
    starPath(ctx, x, y, r, r * 0.42, n, rot);
    ctx.globalAlpha = a;
    ctx.lineJoin = 'miter';
    ctx.strokeStyle = INK;
    ctx.lineWidth = 2.4;
    ctx.stroke();
    ctx.fillStyle = t.mid;
    ctx.fill();
    starPath(ctx, x - r * 0.06, y - r * 0.06, r * 0.55, r * 0.22, n, rot);
    ctx.fillStyle = t.hi;
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.lineJoin = 'round';
  });
}

/** 셀 원판: 남색 외곽선 + 그늘 칸 + 제 색 (왼쪽 위로) + 밝은 점 */
export function celDisc(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, col: string, alpha = 1, hi = true): void {
  plain(() => {
    if (r <= 0.3 || alpha <= 0) return;
    const t = tones(col);
    ctx.globalAlpha = alpha;
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.arc(x, y, r + 1.4, 0, TAU);
    ctx.fill();
    ctx.fillStyle = t.lo;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, TAU);
    ctx.fill();
    ctx.fillStyle = t.mid;
    ctx.beginPath();
    ctx.arc(x - r * 0.16, y - r * 0.16, r * 0.76, 0, TAU);
    ctx.fill();
    if (hi && r > 2) {
      ctx.fillStyle = t.hi;
      ctx.beginPath();
      ctx.arc(x - r * 0.34, y - r * 0.34, r * 0.3, 0, TAU);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  });
}

/** 굵은 띠 고리 (충격파 · 고리): 남색 바깥 · 제 색 띠 · 안쪽 밝은 가는 줄 */
export function band(ctx: CanvasRenderingContext2D, x: number, y: number, R: number, w: number, col: string, alpha: number): void {
  plain(() => {
    if (R <= 0.5 || alpha <= 0) return;
    const t = tones(col);
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.arc(x, y, R, 0, TAU);
    ctx.strokeStyle = INK;
    ctx.lineWidth = w + 3;
    ctx.stroke();
    ctx.strokeStyle = t.mid;
    ctx.lineWidth = w;
    ctx.stroke();
    if (w >= 3) {
      ctx.beginPath();
      ctx.arc(x, y, Math.max(0.5, R - w * 0.22), 0, TAU);
      ctx.strokeStyle = t.hi;
      ctx.lineWidth = Math.max(1, w * 0.28);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  });
}

/**
 * 바닥에 칠한 범위 표시 (데칼): 옅은 평평한 칠 + 두 톤 테 (남색 바깥 · 제 색 안) + 굵은 토막 테 (선택).
 * path 는 지금 경로를 만든다 (원 · 타원 · 사각 …). fill 은 0.10~0.18 쯤
 */
export function decal(
  ctx: CanvasRenderingContext2D,
  path: () => void,
  col: string,
  o: { fill?: number; rim?: number; w?: number; dash?: number[]; dashOff?: number; alpha?: number; elem?: boolean } = {},
): void {
  // 그림체 무기 (artMarks.ts): 그 결의 바닥 표시. elem (원소 무기 장판, 12-06 그림 맞추기) 이면 그 색으로
  if (ART.skin && LOOK.toon) {
    // 그림체 무늬 (artMotif.ts, 시안 motif): 원이면 그 그림체 무늬 테로
    const mk = MOTIF.on ? motifOf(ART.skin) : null;
    const c = mk ? circleOf(ctx, path) : null;
    if (mk && c) {
      const al = o.alpha ?? 1;
      return motifRing(ctx, ART.skin, mk, c[0], c[1], c[2], { rim: Math.min(1, (o.rim ?? 0.9) * al * 1.1), fill: (o.fill ?? 0) * al, ink: o.elem ? col : undefined });
    }
    return marking(() => artDecal(ctx, ART.skin!, path, o.elem ? { ...o, ink: col } : o));
  }
  marking(() => plain(() => {
    const t = tones(col);
    const al = o.alpha ?? 1;
    if (al <= 0) return;
    const w = o.w ?? 2;
    ctx.globalAlpha = 1;
    path();
    if (o.fill) {
      ctx.fillStyle = rgba(t.mid, o.fill * al);
      ctx.fill();
    }
    const rim = (o.rim ?? 0.9) * al;
    if (o.dash) {
      ctx.setLineDash(o.dash);
      ctx.lineDashOffset = o.dashOff ?? 0;
    }
    ctx.lineCap = 'butt';
    ctx.strokeStyle = rgba(INK, Math.min(1, rim * 0.95));
    ctx.lineWidth = w + 3;
    ctx.stroke();
    ctx.strokeStyle = rgba(t.mid, rim);
    ctx.lineWidth = w;
    ctx.stroke();
    if (o.dash) {
      ctx.setLineDash([]);
      ctx.lineDashOffset = 0;
    }
  }));
}

/** 갈매기 표시 (범위 가장자리에서 안쪽을 가리킨다): x,y 에서 ang 쪽을 향한 V */
export function chevron(ctx: CanvasRenderingContext2D, x: number, y: number, ang: number, s: number, col: string, alpha: number): void {
  if (ART.skin && LOOK.toon) {
    const mk = MOTIF.on ? motifOf(ART.skin) : null;
    if (mk) return motifGlyph(ctx, ART.skin, mk, x, y, ang, s, alpha, Math.round(ang * 2));
    return marking(() => artChevron(ctx, ART.skin!, x, y, ang, s, alpha));
  }
  marking(() => plain(() => {
    if (alpha <= 0) return;
    const c = Math.cos(ang);
    const sn = Math.sin(ang);
    const px = -sn;
    const py = c;
    ctx.beginPath();
    ctx.moveTo(x - c * s * 0.5 + px * s * 0.7, y - sn * s * 0.5 + py * s * 0.7);
    ctx.lineTo(x + c * s * 0.5, y + sn * s * 0.5);
    ctx.lineTo(x - c * s * 0.5 - px * s * 0.7, y - sn * s * 0.5 - py * s * 0.7);
    ctx.lineJoin = 'miter';
    ctx.lineCap = 'butt';
    ctx.strokeStyle = rgba(INK, alpha);
    ctx.lineWidth = 5;
    ctx.stroke();
    ctx.strokeStyle = rgba(tones(col).hi, alpha);
    ctx.lineWidth = 2.2;
    ctx.stroke();
    ctx.lineJoin = 'round';
  }));
}

// ─── ctx 갈고리 ────────────────────────────────────────────────

interface Rgba {
  r: number;
  g: number;
  b: number;
  a: number;
  /** 밝기 0~1 */
  l: number;
}
const colCache = new Map<string, Rgba | null>();
export function parseCol(s: string): Rgba | null {
  let v = colCache.get(s);
  if (v !== undefined) return v;
  v = null;
  if (s[0] === '#' && (s.length === 7 || s.length === 4)) {
    const h = s.length === 4 ? `#${s[1]}${s[1]}${s[2]}${s[2]}${s[3]}${s[3]}` : s;
    const n = parseInt(h.slice(1), 16);
    if (!Number.isNaN(n)) v = { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255, a: 1, l: 0 };
  } else {
    const m = /^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)$/.exec(s);
    if (m) v = { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4], l: 0 };
  }
  if (v) v.l = (0.299 * v.r + 0.587 * v.g + 0.114 * v.b) / 255;
  if (colCache.size > 6000) colCache.clear();
  colCache.set(s, v);
  return v;
}

/** 이 밝기보다 어두운 선 · 칠은 이미 외곽선 노릇 (외곽선을 또 깔지 않는다) */
const DARK = 0.36;

/**
 * 렌더러 ctx 에 셀 갈고리를 건다 (한 번만). LOOK.toon && TOON.ink 일 때만 하는 일이 있고, 아니면 원래 함수를 그대로 부른다.
 * - stroke: 남색 외곽선을 밑에 (같은 경로를 겹쳐 그리는 두 번째 줄부터는 안 깐다: 경로 지문)
 * - fill: 꽉 찬 색 (알파 0.55 이상) 은 남색 외곽선을 밑에
 * - fillRect: 7px 이하 점은 외곽선 낀 각진 조각
 * - setLineDash: 가는 점선은 굵은 토막으로
 * - create*Gradient: 부드러운 그러데이션은 구간마다 3칸 계단
 */
export function installToonHooks(ctx: CanvasRenderingContext2D): void {
  if (Object.getOwnPropertyDescriptor(ctx, 'stroke')) return;
  const P = CanvasRenderingContext2D.prototype;
  // 원래 함수 (겹쳐 정의된 타입을 풀어서)
  const stroke0 = P.stroke as unknown as (this: CanvasRenderingContext2D, p?: Path2D) => void;
  const fill0 = P.fill as unknown as (this: CanvasRenderingContext2D, a?: Path2D | CanvasFillRule, b?: CanvasFillRule) => void;
  const on = () => LOOK.toon && TOON.ink;
  const muting = () => LOOK.toon && TOON.mute;
  /** 그림체 결: 셀 갈고리가 켜진 동안 지금 무기에 그림체가 있으면 */
  const arting = () => LOOK.toon && (TOON.ink || TOON.mute) && ART.skin !== null;
  /** 칠 · 선 색 바꾸기: 그림체 > 셀 물감 */
  const recolor = (st: unknown): string | null =>
    typeof st !== 'string' ? null : arting() ? artStyle(st) : muting() ? muteStyle(st) : null;
  let h = 0;
  let lastKey = NaN;
  const mix = (v: number) => {
    h = Math.imul(h ^ ((v * 8) | 0), 16777619) | 0;
  };
  const self = ctx as unknown as Record<string, unknown>;
  self.beginPath = function () {
    h = 0x811c9dc5 | 0;
    P.beginPath.call(ctx);
  };
  self.moveTo = function (x: number, y: number) {
    if (on()) ((mix(x), mix(y)));
    P.moveTo.call(ctx, x, y);
  };
  self.lineTo = function (x: number, y: number) {
    if (on()) ((mix(x), mix(y)));
    P.lineTo.call(ctx, x, y);
  };
  self.arc = function (x: number, y: number, r: number, a0: number, a1: number, ccw?: boolean) {
    if (on()) ((mix(x), mix(y), mix(r), mix(a0), mix(a1)));
    P.arc.call(ctx, x, y, r, a0, a1, ccw);
  };
  self.ellipse = function (x: number, y: number, rx: number, ry: number, rot: number, a0: number, a1: number, ccw?: boolean) {
    if (on()) ((mix(x), mix(y), mix(rx), mix(ry), mix(rot)));
    P.ellipse.call(ctx, x, y, rx, ry, rot, a0, a1, ccw);
  };
  self.rect = function (x: number, y: number, w: number, hh: number) {
    if (on()) ((mix(x), mix(y), mix(w), mix(hh)));
    P.rect.call(ctx, x, y, w, hh);
  };
  self.quadraticCurveTo = function (a: number, b: number, c: number, d: number) {
    if (on()) ((mix(a), mix(b), mix(c), mix(d)));
    P.quadraticCurveTo.call(ctx, a, b, c, d);
  };
  self.bezierCurveTo = function (a: number, b: number, c: number, d: number, e: number, f: number) {
    if (on()) ((mix(a), mix(b), mix(e), mix(f)));
    P.bezierCurveTo.call(ctx, a, b, c, d, e, f);
  };
  /** 지금 경로 + 자리 (translate 로 같은 모양을 여러 곳에 그리는 것을 가르려고) */
  const key = () => {
    const m = ctx.getTransform();
    return (h ^ Math.imul((m.e * 4) | 0, 73856093) ^ Math.imul((m.f * 4) | 0, 19349663) ^ Math.imul((m.a * 64) | 0, 83492791)) | 0;
  };
  self.stroke = function (path?: Path2D) {
    const ss = ctx.strokeStyle;
    const mu = recolor(ss);
    const sk = arting() ? ART.skin : null;
    const lw0 = ctx.lineWidth;
    // 도면: 가는 선
    if (sk?.line === 'tech') ctx.lineWidth = Math.min(lw0, 1.8);
    if (on()) {
      const k = key();
      if (k !== lastKey && typeof ss === 'string') {
        lastKey = k;
        const c = parseCol(ss) ?? { r: 255, g: 255, b: 255, a: 1, l: 0.8 };
        // 옅은 줄 (메아리 · 잔광 · 번짐 띠) 은 외곽선 없이 평평한 색만 (판이 덜 덮이게)
        if (c.l >= DARK && c.a * ctx.globalAlpha >= 0.3 && (!sk || sk.outline)) {
          const w = ctx.lineWidth;
          const cw = Math.max(w, sk?.line === 'tech' ? 1 : 1.8);
          ctx.strokeStyle = rgba(sk?.outline ?? INK, Math.min(1, c.a * 1.05));
          ctx.lineWidth = cw + (sk ? sk.edge : 3);
          if (path) stroke0.call(ctx, path);
          else stroke0.call(ctx);
          ctx.strokeStyle = ss;
          ctx.lineWidth = cw;
        }
      } else if (typeof ss !== 'string') lastKey = k;
    }
    if (mu) ctx.strokeStyle = mu;
    if (sk?.line === 'brush' && mu) {
      // 붓: 번진 테 한 겹 (먹이 종이에 번지듯 옅고 넓게)
      const ga = ctx.globalAlpha;
      const lw = ctx.lineWidth;
      ctx.globalAlpha = ga * 0.28;
      ctx.lineWidth = lw * 1.9 + 1.5;
      if (path) stroke0.call(ctx, path);
      else stroke0.call(ctx);
      ctx.globalAlpha = ga;
      ctx.lineWidth = lw;
    }
    if (path) stroke0.call(ctx, path);
    else stroke0.call(ctx);
    if (mu) ctx.strokeStyle = ss;
    ctx.lineWidth = lw0;
  };
  self.fill = function (a?: Path2D | CanvasFillRule, b?: CanvasFillRule) {
    const fs0 = ctx.fillStyle;
    const mu = recolor(fs0);
    if (mu) ctx.fillStyle = mu;
    fillInk(a, b);
    if (mu) ctx.fillStyle = fs0;
  };
  const fillInk = (a?: Path2D | CanvasFillRule, b?: CanvasFillRule) => {
    if (on()) {
      const fs = ctx.fillStyle;
      const c = typeof fs === 'string' ? parseCol(fs) : null;
      const sk = arting() ? ART.skin : null;
      if (c && c.l >= DARK && c.a >= 0.55 && (!sk || sk.outline)) {
        const ss = ctx.strokeStyle;
        const lw = ctx.lineWidth;
        const dash = ctx.getLineDash();
        const lj = ctx.lineJoin;
        ctx.strokeStyle = rgba(sk?.outline ?? INK, c.a);
        ctx.lineWidth = sk ? sk.edge : 2.6;
        if (sk?.line === 'pixel') ctx.lineJoin = 'miter';
        ctx.lineJoin = 'round';
        if (dash.length) P.setLineDash.call(ctx, []);
        if (a instanceof Path2D) stroke0.call(ctx, a);
        else stroke0.call(ctx);
        if (dash.length) P.setLineDash.call(ctx, dash);
        ctx.strokeStyle = ss;
        ctx.lineWidth = lw;
        ctx.lineJoin = lj;
      }
    }
    if (a instanceof Path2D) fill0.call(ctx, a, b);
    else if (a) fill0.call(ctx, a);
    else fill0.call(ctx);
  };
  self.fillRect = function (x: number, y: number, w: number, hh: number) {
    const fs0 = ctx.fillStyle;
    const mu = recolor(fs0);
    if (mu) ctx.fillStyle = mu;
    fillRectInk(x, y, w, hh);
    if (mu) ctx.fillStyle = fs0;
  };
  const fillRectInk = (x: number, y: number, w: number, hh: number) => {
    if (on() && w > 0 && hh > 0 && w <= 7 && hh <= 7) {
      const fs = ctx.fillStyle;
      const c = typeof fs === 'string' ? parseCol(fs) : null;
      const sk = arting() ? ART.skin : null;
      if (c && c.l >= DARK && c.a * ctx.globalAlpha > 0.05 && (!sk || sk.outline)) {
        // 각진 조각: 조금 키우고 (최소 2.4) 남색 테 (그림체면 그 선 색)
        const s = Math.max(0, 2.4 - Math.min(w, hh)) / 2;
        x -= s;
        y -= s;
        w += 2 * s;
        hh += 2 * s;
        ctx.fillStyle = rgba(sk?.outline ?? INK, Math.min(1, c.a));
        P.fillRect.call(ctx, x - 1.3, y - 1.3, w + 2.6, hh + 2.6);
        ctx.fillStyle = fs;
      }
    }
    P.fillRect.call(ctx, x, y, w, hh);
  };
  self.setLineDash = function (seg: number[]) {
    if (arting() && seg.length) {
      // 그림체 토막 (붓 · 납작 토막 · 도면 일점쇄선 · 픽셀 네모)
      const k = Math.max(1, seg.reduce((a, b) => a + b, 0) / 8);
      seg = ART.skin!.dash.map((v) => v * k);
    } else if (on() && seg.length) {
      seg = seg.map((v) => Math.max(v * 1.6, 5));
    }
    P.setLineDash.call(ctx, seg);
  };
  // 번지는 빛 (lighter 로 겹치는 빛 그림): 그림체마다 남기는 만큼만
  const drawImage0 = P.drawImage as unknown as (this: CanvasRenderingContext2D, ...a: unknown[]) => void;
  self.drawImage = function (...a: unknown[]) {
    if (arting() && ctx.globalCompositeOperation === 'lighter' && ART.skin!.glow < 1) {
      const ga = ctx.globalAlpha;
      ctx.globalAlpha = ga * ART.skin!.glow;
      drawImage0.apply(ctx, a);
      ctx.globalAlpha = ga;
      return;
    }
    drawImage0.apply(ctx, a);
  };
  const stepGrad = (g: CanvasGradient): CanvasGradient => {
    const add = CanvasGradient.prototype.addColorStop;
    let prev: { o: number; c: Rgba } | null = null;
    (g as unknown as { addColorStop: (o: number, c: string) => void }).addColorStop = (o: number, c: string) => {
      if (arting()) c = artStyle(c);
      else if (muting()) c = muteStyle(c);
      const v = parseCol(c);
      if (v && prev) {
        const N = 3;
        for (let i = 0; i < N; i++) {
          const f = (i + 0.5) / N;
          const cs = `rgba(${Math.round(prev.c.r + (v.r - prev.c.r) * f)}, ${Math.round(prev.c.g + (v.g - prev.c.g) * f)}, ${Math.round(prev.c.b + (v.b - prev.c.b) * f)}, ${(prev.c.a + (v.a - prev.c.a) * f).toFixed(3)})`;
          add.call(g, prev.o + ((o - prev.o) * i) / N, cs);
          add.call(g, prev.o + ((o - prev.o) * (i + 1)) / N, cs);
        }
      }
      add.call(g, o, c);
      prev = v ? { o, c: v } : null;
    };
    return g;
  };
  self.createLinearGradient = function (x0: number, y0: number, x1: number, y1: number) {
    const g = P.createLinearGradient.call(ctx, x0, y0, x1, y1);
    return on() || muting() ? stepGrad(g) : g;
  };
  self.createRadialGradient = function (x0: number, y0: number, r0: number, x1: number, y1: number, r1: number) {
    const g = P.createRadialGradient.call(ctx, x0, y0, r0, x1, y1, r1);
    return on() || muting() ? stepGrad(g) : g;
  };
}
