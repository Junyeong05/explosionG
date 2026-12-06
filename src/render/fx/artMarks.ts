import { rgba } from '../palette';
import { ART, type ArtSkin } from './artSkin';

/**
 * 그림체 공격 자리 표시 (12-05 2차 유저: "공격 떨어질 위치에 보이는 게 지금 디자인 다듬는 거에서 잘 안 맞잖아").
 * 셀 바닥 표시 (toon.ts decal: 남색 테 + 제 색 띠) · 조여 드는 갈매기 (chevron) 를, 그 무기 그림체가 있으면 그 결로 그린다.
 *  - 붓 (수묵 · 우키요에): 번진 먹 칠 + 끊긴 붓 테, 갈매기 대신 붓끝 획
 *  - 잉크 (펜 · 느와르 · 그리스 · 이집트 · 코덱스 · 단청): 해칭 칠 + 단단한 테, 칠한 화살촉
 *  - 망점 (포스터 · 팝아트): 망점 칠 + 굵은 테
 *  - 납선 (유리): 보석 색 칠 + 굵은 납 테 + 빛 한 줄, 마름모 조각
 *  - 칠 (유화 · 아르누보 · 아이콘): 테 없이 번지는 빛 띠, 둥근 점
 *  - 픽셀: 각진 테 · 네모 토막, 네모 세 칸 V
 *  - 도면: 가는 흰 선 · 일점쇄선, 치수 화살
 * 색은 그림체 표시 색 하나 (ArtSkin.mark): 무기마다 다른 고유 색 대신 그 그림체 물감으로 (유화 망치 원이 파랬던 것)
 */

export interface DecalOpt {
  fill?: number;
  rim?: number;
  w?: number;
  dash?: number[];
  dashOff?: number;
  alpha?: number;
  /** 그림 맞추기 (12-06): 원소 무기 장판은 그림체 물감 대신 이 색 (불은 불색). 무늬 칠은 이 색으로 */
  ink?: string;
}

/** 해칭 · 망점 무늬 (그림체 · 색마다 한 장) */
const pats = new Map<string, CanvasPattern | null>();
function texture(ctx: CanvasRenderingContext2D, sk: ArtSkin): CanvasPattern | null {
  const key = sk.key;
  if (pats.has(key)) return pats.get(key)!;
  let p: CanvasPattern | null = null;
  if ((sk.tex === 'hatch' || sk.tex === 'dots') && typeof document !== 'undefined') {
    const n = sk.tex === 'hatch' ? 7 : 6;
    const c = document.createElement('canvas');
    c.width = c.height = n;
    const g = c.getContext('2d');
    if (g) {
      g.fillStyle = sk.mark;
      g.strokeStyle = sk.mark;
      if (sk.tex === 'hatch') {
        // 45° 빗금 (이어지게 모서리까지)
        g.lineWidth = 1.3;
        g.beginPath();
        g.moveTo(-1, n + 1);
        g.lineTo(n + 1, -1);
        g.moveTo(-1, 1);
        g.lineTo(1, -1);
        g.moveTo(n - 1, n + 1);
        g.lineTo(n + 1, n - 1);
        g.stroke();
      } else {
        g.beginPath();
        g.arc(n / 2, n / 2, 1.5, 0, Math.PI * 2);
        g.fill();
      }
      p = ctx.createPattern(c, 'repeat');
    }
  }
  pats.set(key, p);
  return p;
}

/** ART.skin 을 잠깐 끄고 (갈고리가 다시 색을 바꾸지 않게) 그린다 */
function raw(fn: () => void): void {
  const sk = ART.skin;
  ART.skin = null;
  try {
    fn();
  } finally {
    ART.skin = sk;
  }
}

/** 바닥 표시 (decal) 그림체 판. path 는 지금 경로를 만든다 */
export function artDecal(ctx: CanvasRenderingContext2D, sk: ArtSkin, path: () => void, o: DecalOpt): void {
  const al = o.alpha ?? 1;
  if (al <= 0) return;
  const w = o.w ?? 2;
  const rim = Math.min(1, (o.rim ?? 0.9) * al);
  const fill = (o.fill ?? 0) * al;
  const m = o.ink ?? sk.mark;
  raw(() => {
    ctx.save();
    ctx.globalAlpha = 1;
    path();
    // 칠
    if (fill > 0) {
      const tex = o.ink ? null : texture(ctx, sk);
      if (tex) {
        ctx.fillStyle = tex;
        ctx.globalAlpha = Math.min(1, fill * 4.2);
        ctx.fill();
        ctx.globalAlpha = 1;
      } else if (sk.line !== 'tech' || o.ink) {
        ctx.fillStyle = rgba(m, Math.min(0.5, fill * (sk.line === 'paint' || sk.line === 'brush' ? 1.5 : 1.2)));
        ctx.fill();
      }
    }
    const dash = o.dash ? sk.dash.map((d) => d * (sk.line === 'pixel' ? 1 : Math.max(1, w * 0.7))) : null;
    const setDash = (on: boolean) => {
      ctx.setLineDash(on && dash ? dash : []);
      ctx.lineDashOffset = on ? o.dashOff ?? 0 : 0;
    };
    switch (sk.line) {
      case 'brush': {
        // 번진 먹 한 겹 + 끊긴 붓 테 + 마른 붓 실선 (조금 비켜)
        ctx.lineCap = 'round';
        setDash(false);
        ctx.strokeStyle = rgba(m, rim * 0.22);
        ctx.lineWidth = w * 2.6 + 3;
        ctx.stroke();
        if (sk.outline) {
          ctx.strokeStyle = rgba(sk.outline, rim * 0.55);
          ctx.lineWidth = w + 2.4;
          ctx.stroke();
        }
        ctx.setLineDash(dash ?? [w * 11, w * 1.6, w * 4, w * 2.2, w * 16, w * 3]);
        ctx.lineDashOffset = o.dashOff ?? 0;
        ctx.strokeStyle = rgba(m, rim * 0.9);
        ctx.lineWidth = w + 0.6;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.translate(0.9, -0.7);
        ctx.strokeStyle = rgba(m, rim * 0.35);
        ctx.lineWidth = Math.max(0.8, w * 0.4);
        ctx.stroke();
        break;
      }
      case 'ink': {
        setDash(true);
        ctx.lineCap = 'butt';
        if (sk.outline) {
          ctx.strokeStyle = rgba(sk.outline, rim);
          ctx.lineWidth = w + sk.edge;
          ctx.stroke();
        }
        ctx.strokeStyle = rgba(m, rim);
        ctx.lineWidth = w;
        ctx.stroke();
        break;
      }
      case 'lead': {
        setDash(true);
        ctx.strokeStyle = rgba(sk.outline ?? '#120e0c', rim);
        ctx.lineWidth = w + sk.edge;
        ctx.stroke();
        ctx.strokeStyle = rgba(m, rim);
        ctx.lineWidth = w + 0.6;
        ctx.stroke();
        ctx.strokeStyle = rgba(sk.light, rim * 0.6);
        ctx.lineWidth = Math.max(0.8, w * 0.3);
        ctx.stroke();
        break;
      }
      case 'paint': {
        // 테 없이: 넓고 옅은 빛 띠 → 가운데 칠한 띠
        setDash(true);
        ctx.lineCap = 'round';
        ctx.strokeStyle = rgba(m, rim * 0.12);
        ctx.lineWidth = w * 5 + 4;
        ctx.stroke();
        ctx.strokeStyle = rgba(m, rim * 0.26);
        ctx.lineWidth = w * 2.6 + 1;
        ctx.stroke();
        if (sk.outline && sk.key === 'nouveau') {
          ctx.strokeStyle = rgba(sk.outline, rim * 0.7);
          ctx.lineWidth = w + 1.6;
          ctx.stroke();
        }
        ctx.strokeStyle = rgba(m, rim * 0.85);
        ctx.lineWidth = w;
        ctx.stroke();
        break;
      }
      case 'pixel': {
        ctx.setLineDash(o.dash ? [4, 4] : []);
        ctx.lineDashOffset = Math.round(o.dashOff ?? 0);
        ctx.lineCap = 'square';
        ctx.lineJoin = 'miter';
        ctx.strokeStyle = rgba('#000000', rim);
        ctx.lineWidth = w + 2;
        ctx.stroke();
        ctx.strokeStyle = rgba(m, rim);
        ctx.lineWidth = Math.max(2, Math.round(w));
        ctx.stroke();
        break;
      }
      case 'tech': {
        // 가는 흰 선 하나 (점선이면 일점쇄선)
        setDash(true);
        if (!dash) ctx.setLineDash([]);
        ctx.strokeStyle = rgba(m, rim * 0.95);
        ctx.lineWidth = 1;
        ctx.stroke();
        break;
      }
    }
    ctx.restore();
  });
}

/** 조여 드는 표시 (chevron) 그림체 판: x,y 에서 ang 쪽 (안쪽) 을 가리킨다 */
export function artChevron(ctx: CanvasRenderingContext2D, sk: ArtSkin, x: number, y: number, ang: number, s: number, alpha: number): void {
  if (alpha <= 0) return;
  const c = Math.cos(ang);
  const sn = Math.sin(ang);
  const m = sk.mark;
  raw(() => {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);
    ctx.globalAlpha = Math.min(1, alpha);
    switch (sk.line) {
      case 'brush': {
        // 붓끝 획: 바깥에서 눌러 안쪽으로 빠지는 가는 꼬리
        ctx.beginPath();
        ctx.moveTo(-s * 0.9, -s * 0.28);
        ctx.quadraticCurveTo(-s * 0.1, -s * 0.34, s * 0.7, 0);
        ctx.quadraticCurveTo(-s * 0.1, s * 0.2, -s * 0.8, s * 0.22);
        ctx.closePath();
        if (sk.outline) {
          ctx.strokeStyle = sk.outline;
          ctx.lineWidth = 1.6;
          ctx.stroke();
        }
        ctx.fillStyle = m;
        ctx.fill();
        break;
      }
      case 'ink': {
        // 칠한 화살촉
        ctx.beginPath();
        ctx.moveTo(s * 0.6, 0);
        ctx.lineTo(-s * 0.5, -s * 0.55);
        ctx.lineTo(-s * 0.25, 0);
        ctx.lineTo(-s * 0.5, s * 0.55);
        ctx.closePath();
        ctx.lineJoin = 'miter';
        if (sk.outline) {
          ctx.strokeStyle = sk.outline;
          ctx.lineWidth = 2.4;
          ctx.stroke();
        }
        ctx.fillStyle = m;
        ctx.fill();
        break;
      }
      case 'lead': {
        // 유리 조각 마름모
        ctx.beginPath();
        ctx.moveTo(s * 0.6, 0);
        ctx.lineTo(0, -s * 0.38);
        ctx.lineTo(-s * 0.6, 0);
        ctx.lineTo(0, s * 0.38);
        ctx.closePath();
        ctx.lineJoin = 'round';
        ctx.strokeStyle = sk.outline ?? '#120e0c';
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.fillStyle = m;
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(-s * 0.3, -s * 0.08);
        ctx.lineTo(s * 0.05, -s * 0.24);
        ctx.strokeStyle = rgba(sk.light, 0.8);
        ctx.lineWidth = 1;
        ctx.stroke();
        break;
      }
      case 'paint': {
        // 둥근 빛 점
        ctx.beginPath();
        ctx.arc(0, 0, s * 0.75, 0, Math.PI * 2);
        ctx.fillStyle = rgba(m, 0.22);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(s * 0.1, 0, s * 0.36, 0, Math.PI * 2);
        ctx.fillStyle = m;
        ctx.fill();
        break;
      }
      case 'pixel': {
        // 네모 세 칸 V (화면 격자에 맞춰)
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        const q = Math.max(2, Math.round(s / 3));
        const px = -sn;
        const py = c;
        const cells: [number, number][] = [
          [x + c * q, y + sn * q],
          [x - c * q * 0.2 + px * q * 1.2, y - sn * q * 0.2 + py * q * 1.2],
          [x - c * q * 0.2 - px * q * 1.2, y - sn * q * 0.2 - py * q * 1.2],
        ];
        for (const [cx, cy] of cells) {
          const rx = Math.round(cx - q / 2);
          const ry = Math.round(cy - q / 2);
          ctx.fillStyle = '#000000';
          ctx.fillRect(rx - 1, ry - 1, q + 2, q + 2);
          ctx.fillStyle = m;
          ctx.fillRect(rx, ry, q, q);
        }
        break;
      }
      case 'tech': {
        // 치수 화살: 가는 선 + 속 빈 화살촉 + 끝 눈금
        ctx.strokeStyle = m;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(-s * 0.9, 0);
        ctx.lineTo(s * 0.6, 0);
        ctx.moveTo(s * 0.1, -s * 0.3);
        ctx.lineTo(s * 0.6, 0);
        ctx.lineTo(s * 0.1, s * 0.3);
        ctx.moveTo(-s * 0.9, -s * 0.35);
        ctx.lineTo(-s * 0.9, s * 0.35);
        ctx.stroke();
        break;
      }
    }
    ctx.restore();
  });
}
