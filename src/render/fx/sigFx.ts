import { ARMS, CATEGORY_COLOR } from '../../data/chaos';
import { SIG } from '../../data/fix-sig';
import type { SimEvent } from '../../sim/events';
import type { SigFxKind } from '../../sim/sig';
import type { Enemy } from '../../sim/types';
import type { World } from '../../sim/World';
import { rgba, shade } from '../palette';
import { INK } from './toon';

/**
 * 개선 sig 그림: 무기 맛마다 한눈에 다른 표시 (data/fix-sig.ts).
 *   - 적에게 남는 것 (Enemy.sig): 표적 십자 · 금 · 핏방울 · 독 방울 · 별 · 늪 웅덩이 · 소용돌이 · 묶은 줄 · 전기 · 돌 · 폭탄 · 납작 · 튕김
 *   - 터지는 순간 ('sig' 이벤트): 베기 · 여섯째 고리 · 얼음 파편 · 메아리 · 끌기 · 밀치기 · 공포 물결 …
 * 색은 그 무기 색 (고유 색, chaosDraw.srcCol), 어두운 테두리를 깔아 셀 · 그림체 판에서도 읽히게.
 */

interface Burst {
  k: SigFxKind;
  x: number;
  y: number;
  x2: number;
  y2: number;
  n: number;
  col: string;
  t: number;
  life: number;
  seed: number;
}

const LIFE: Partial<Record<SigFxKind, number>> = {
  execute: 0.4, nth: 0.45, shatter: 0.4, echoHit: 0.35, pull: 0.35, scatter: 0.35, launch: 0.35, staticArc: 0.22, spread: 0.3,
  refire: 0.45, nova: 0.5, fear: 0.5, hopLand: 0.35, corpse: 0.3, poisonPop: 0.4, bombPop: 0.3, soul: 0.3, raise: 0.5, ramp: 0.25,
};

export class SigFx {
  private bursts: Burst[] = [];
  private time = 0;

  constructor(
    private readonly ctx: CanvasRenderingContext2D,
    private readonly colorOf: (src: string, fallback: string) => string,
  ) {}

  reset(): void {
    this.bursts = [];
  }

  private col(src: string): string {
    return this.colorOf(src, ARMS[src]?.p.color ?? CATEGORY_COLOR[ARMS[src]?.cat ?? 'gun'] ?? '#ffffff');
  }

  consume(e: SimEvent): void {
    if (e.type !== 'sig') return;
    if (this.bursts.length > 90) this.bursts.shift();
    this.bursts.push({ k: e.verb, x: e.x, y: e.y, x2: e.x2, y2: e.y2, n: e.n, col: this.col(e.src), t: 0, life: LIFE[e.verb] ?? 0.3, seed: (e.x * 13 + e.y * 7) % 6.28 });
  }

  update(dt: number): void {
    this.time += dt;
    for (const b of this.bursts) b.t += dt;
    this.bursts = this.bursts.filter((b) => b.t < b.life);
  }

  /** 적을 그리기 전 자세 (Renderer.drawEnemy 가 translate 한 뒤): 튕김은 위로, 납작은 눌림 */
  pose(e: Enemy): void {
    const s = e.sig;
    if (!s) return;
    if (s.hop > 0) {
      const k = 1 - s.hop / SIG.hop.sec;
      this.ctx.translate(0, -Math.sin(k * Math.PI) * 26);
    }
    if (s.flat > 0) {
      const k = Math.min(1, (SIG.flat.sec - s.flat) / 0.08);
      this.ctx.translate(0, e.radius * 0.45 * k);
      this.ctx.scale(1 + 0.4 * k, 1 - 0.55 * k);
    }
  }

  // ─── 그리기 ───

  private line(x1: number, y1: number, x2: number, y2: number, w: number, col: string, a: number): void {
    const ctx = this.ctx;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.strokeStyle = rgba(INK, 0.8 * a);
    ctx.lineWidth = w + 2.2;
    ctx.stroke();
    ctx.strokeStyle = rgba(col, a);
    ctx.lineWidth = w;
    ctx.stroke();
  }

  private ring(x: number, y: number, r: number, w: number, col: string, a: number, dash?: number[]): void {
    const ctx = this.ctx;
    ctx.beginPath();
    ctx.arc(x, y, Math.max(0.5, r), 0, Math.PI * 2);
    if (dash) ctx.setLineDash(dash);
    ctx.strokeStyle = rgba(INK, 0.7 * a);
    ctx.lineWidth = w + 2;
    ctx.stroke();
    ctx.strokeStyle = rgba(col, a);
    ctx.lineWidth = w;
    ctx.stroke();
    if (dash) ctx.setLineDash([]);
  }

  private dot(x: number, y: number, r: number, col: string, a: number): void {
    const ctx = this.ctx;
    ctx.beginPath();
    ctx.arc(x, y, r + 1, 0, Math.PI * 2);
    ctx.fillStyle = rgba(INK, 0.75 * a);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = rgba(col, a);
    ctx.fill();
  }

  private star(x: number, y: number, r: number, col: string, a: number, rot: number): void {
    const ctx = this.ctx;
    ctx.beginPath();
    for (let i = 0; i < 10; i++) {
      const rr = i % 2 ? r * 0.45 : r;
      const an = rot + (i / 10) * Math.PI * 2 - Math.PI / 2;
      ctx.lineTo(x + Math.cos(an) * rr, y + Math.sin(an) * rr);
    }
    ctx.closePath();
    ctx.fillStyle = rgba(col, a);
    ctx.strokeStyle = rgba(INK, 0.8 * a);
    ctx.lineWidth = 1.2;
    ctx.fill();
    ctx.stroke();
  }

  private zig(x1: number, y1: number, x2: number, y2: number, col: string, a: number, seed: number): void {
    const ctx = this.ctx;
    const n = 6;
    const dx = x2 - x1;
    const dy = y2 - y1;
    const L = Math.hypot(dx, dy) || 1;
    const nx = -dy / L;
    const ny = dx / L;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    for (let i = 1; i < n; i++) {
      const j = Math.sin(seed * 31 + i * 12.9 + this.time * 40) * 6;
      ctx.lineTo(x1 + (dx * i) / n + nx * j, y1 + (dy * i) / n + ny * j);
    }
    ctx.lineTo(x2, y2);
    ctx.strokeStyle = rgba(INK, 0.7 * a);
    ctx.lineWidth = 3.4;
    ctx.stroke();
    ctx.strokeStyle = rgba(col, a);
    ctx.lineWidth = 1.6;
    ctx.stroke();
  }

  /** 적 위에 남은 맛 (Renderer: 적을 다 그린 뒤) */
  draw(w: World): void {
    const ctx = this.ctx;
    const T = w.time;
    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    for (const e of w.enemies) {
      const s = e.sig;
      if (!s || e.dead) continue;
      const r = e.radius;
      const x = e.x;
      const y = e.y - (s.hop > 0 ? Math.sin((1 - s.hop / SIG.hop.sec) * Math.PI) * 26 : 0);
      if (s.slow > 0) {
        // 늪: 발밑 갈색 웅덩이 + 끈적한 줄
        ctx.beginPath();
        ctx.ellipse(x, e.y + r * 0.8, r * 1.3, r * 0.45, 0, 0, Math.PI * 2);
        ctx.fillStyle = rgba('#6b4a1e', 0.55 * Math.min(1, s.slow * 2));
        ctx.fill();
        this.line(x - r * 0.5, e.y + r * 0.2, x - r * 0.55, e.y + r * 0.8, 1.6, '#8a6a2a', 0.7);
        this.line(x + r * 0.4, e.y + r * 0.25, x + r * 0.45, e.y + r * 0.8, 1.6, '#8a6a2a', 0.7);
      }
      if (s.tether > 0) {
        // 묶기: 묶인 말뚝에서 적까지 줄
        this.line(s.tetherX, s.tetherY + r, x, y, 1.4, '#e8dcc0', 0.9);
        this.dot(s.tetherX, s.tetherY + r, 2.5, '#b9a27a', 1);
        this.ring(x, y, r + 3, 1.2, '#e8dcc0', 0.8, [3, 3]);
      }
      if (s.stone > 0) {
        // 석화: 회색 돌 껍질 + 금
        ctx.beginPath();
        ctx.arc(x, y, r + 1, 0, Math.PI * 2);
        ctx.fillStyle = rgba('#8c8f96', 0.75);
        ctx.fill();
        this.line(x - r * 0.5, y - r * 0.3, x + r * 0.1, y + r * 0.1, 1, '#4a4d55', 0.9);
        this.line(x + r * 0.1, y + r * 0.1, x + r * 0.5, y - r * 0.4, 1, '#4a4d55', 0.9);
      }
      if (s.crack > 0) {
        // 금: 겹수만큼 갈라진 흰 선
        for (let i = 0; i < s.crack; i++) {
          const a0 = i * 1.26 + e.id;
          const x1 = x + Math.cos(a0) * r * 0.15;
          const y1 = y + Math.sin(a0) * r * 0.15;
          const xm = x + Math.cos(a0 + 0.35) * r * 0.6;
          const ym = y + Math.sin(a0 + 0.35) * r * 0.6;
          this.line(x1, y1, xm, ym, 1.1, '#f4f4f4', 0.9);
          this.line(xm, ym, x + Math.cos(a0 - 0.1) * r * 1.05, y + Math.sin(a0 - 0.1) * r * 1.05, 1.1, '#f4f4f4', 0.9);
        }
      }
      if (s.mark > 0) {
        // 표적: 도는 십자 조준
        const a = Math.min(1, s.mark * 3);
        const rr = r + 7;
        this.ring(x, y, rr, 1.5, '#ff4a4a', a);
        const rot = T * 2;
        for (let i = 0; i < 4; i++) {
          const an = rot + (i * Math.PI) / 2;
          this.line(x + Math.cos(an) * (rr - 4), y + Math.sin(an) * (rr - 4), x + Math.cos(an) * (rr + 5), y + Math.sin(an) * (rr + 5), 1.6, '#ff4a4a', a);
        }
      }
      if (s.bleed > 0) {
        // 출혈: 아래로 떨어지는 핏방울 (겹수만큼)
        for (let i = 0; i < s.bleedN; i++) {
          const ph = (T * 1.8 + i * 0.37 + e.id * 0.13) % 1;
          this.dot(x + (i - (s.bleedN - 1) / 2) * 5, y + r * 0.3 + ph * (r + 8), 1.8, '#d81e2c', 1 - ph);
        }
      }
      if (s.poison > 0) {
        // 독: 겹수만큼 도는 초록 방울 + 겹수 고리
        for (let i = 0; i < s.poisonN; i++) {
          const an = T * 3 + (i / SIG.poison.max) * Math.PI * 2;
          this.dot(x + Math.cos(an) * (r + 5), y + Math.sin(an) * (r + 5) * 0.6, 2.2, '#7dff5a', 0.95);
        }
      }
      if (s.stun > 0) {
        // 기절: 머리 위 도는 별 셋
        for (let i = 0; i < 3; i++) {
          const an = T * 7 + (i / 3) * Math.PI * 2;
          this.star(x + Math.cos(an) * (r * 0.8 + 4), y - r - 5 + Math.sin(an) * 3, 4, '#ffe14d', 1, T * 4);
        }
      }
      if (s.flat > 0) {
        // 납작: 옆으로 튀는 먼지
        this.ring(x, e.y + r * 0.7, r * 1.4, 1.2, '#d8c8a8', Math.min(1, s.flat * 2), [2, 4]);
      }
      if (s.back > 0) {
        // 혼란 · 공포: 머리 위 소용돌이
        ctx.beginPath();
        for (let i = 0; i < 18; i++) {
          const an = T * 8 + i * 0.6;
          const rr = 1 + i * 0.45;
          ctx.lineTo(x + Math.cos(an) * rr, y - r - 7 + Math.sin(an) * rr * 0.6);
        }
        ctx.strokeStyle = rgba(INK, 0.7);
        ctx.lineWidth = 3.2;
        ctx.stroke();
        ctx.strokeStyle = rgba('#c77dff', 1);
        ctx.lineWidth = 1.6;
        ctx.stroke();
      }
      if (s.static > 0) {
        // 대전: 몸 둘레 작은 번개 둘
        const a = Math.min(1, s.static * 2);
        for (let i = 0; i < 2; i++) {
          const an = T * 5 + i * Math.PI + e.id;
          this.zig(x + Math.cos(an) * r, y + Math.sin(an) * r, x + Math.cos(an + 0.9) * (r + 6), y + Math.sin(an + 0.9) * (r + 6), '#9fe8ff', a, e.id + i);
        }
      }
      if (s.bomb > 0) {
        // 시한폭탄: 머리 위 검은 폭탄, 남은 시간 고리, 끝에 갈수록 빠르게 깜빡
        const bx = x + r * 0.6;
        const by = y - r - 4;
        this.dot(bx, by, 4, '#1c1c22', 1);
        const k = s.bomb / SIG.bomb.sec;
        ctx.beginPath();
        ctx.arc(bx, by, 6.5, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * k);
        ctx.strokeStyle = rgba('#ff5a3c', 0.95);
        ctx.lineWidth = 1.6;
        ctx.stroke();
        if (Math.sin(T * (8 + 30 * (1 - k))) > 0) this.dot(bx + 2.5, by - 3.5, 1.6, '#ff3c3c', 1);
      }
    }
    // 터지는 순간
    for (const b of this.bursts) this.burst(b);
    ctx.restore();
  }

  private burst(b: Burst): void {
    const ctx = this.ctx;
    const k = b.t / b.life;
    const a = 1 - k;
    const { x, y, col } = b;
    switch (b.k) {
      case 'execute': {
        // 처형: 크게 긋는 사선 (흰 심 · 무기 색 테)
        const L = 26;
        const g = Math.min(1, k * 4);
        this.line(x - L, y - L, x - L + 2 * L * g, y - L + 2 * L * g, 4, col, a);
        this.line(x - L, y - L, x - L + 2 * L * g, y - L + 2 * L * g, 1.4, '#ffffff', a);
        break;
      }
      case 'nth': {
        // 여섯째: 금빛 고리 + 가시
        this.ring(x, y, 8 + 26 * k, 3, '#ffd24a', a);
        for (let i = 0; i < 8; i++) {
          const an = (i / 8) * Math.PI * 2 + b.seed;
          this.line(x + Math.cos(an) * (10 + 18 * k), y + Math.sin(an) * (10 + 18 * k), x + Math.cos(an) * (16 + 26 * k), y + Math.sin(an) * (16 + 26 * k), 2, '#fff2a0', a);
        }
        break;
      }
      case 'shatter':
        // 깨부수기: 얼음 조각이 튄다
        for (let i = 0; i < 7; i++) {
          const an = (i / 7) * Math.PI * 2 + b.seed;
          const d = 6 + SIG.shatter.r * k;
          ctx.save();
          ctx.translate(x + Math.cos(an) * d, y + Math.sin(an) * d);
          ctx.rotate(an + k * 6);
          ctx.beginPath();
          ctx.moveTo(-4, 0);
          ctx.lineTo(0, -2.5);
          ctx.lineTo(5, 0);
          ctx.lineTo(0, 2.5);
          ctx.closePath();
          ctx.fillStyle = rgba('#d8f6ff', a);
          ctx.strokeStyle = rgba(INK, 0.8 * a);
          ctx.lineWidth = 1;
          ctx.fill();
          ctx.stroke();
          ctx.restore();
        }
        break;
      case 'echoHit':
        // 메아리: 무기 색 점선 고리가 두 번 번진다
        this.ring(x, y, 10 + 14 * k, 2, col, a, [4, 3]);
        this.ring(x, y, 4 + 10 * k, 1.4, col, a * 0.7, [2, 3]);
        break;
      case 'pull':
        // 끌어오기: 바깥에서 안으로 모이는 화살
        for (let i = 0; i < 5; i++) {
          const an = (i / 5) * Math.PI * 2 + b.seed;
          const d1 = SIG.pull.r * (1 - k * 0.7);
          const d2 = d1 - 12;
          this.line(x + Math.cos(an) * d1, y + Math.sin(an) * d1, x + Math.cos(an) * d2, y + Math.sin(an) * d2, 2, col, a);
        }
        break;
      case 'scatter':
        // 흩어 놓기: 두껍게 번지는 충격 고리
        this.ring(x, y, 6 + SIG.scatter.r * k, 4 * a + 1, col, a);
        break;
      case 'launch':
        // 띄워 날리기: 위로 솟는 줄 셋 + 먼지
        for (let i = -1; i <= 1; i++) this.line(x + i * 7, y + 6 - 30 * k, x + i * 7, y + 18 - 30 * k, 2, col, a);
        this.ring(x, y + 10, 6 + 14 * k, 1.4, '#d8c8a8', a, [2, 3]);
        break;
      case 'staticArc':
        this.zig(x, y, b.x2, b.y2, '#bff2ff', a, b.seed);
        break;
      case 'spread':
        // 불 옮기기: 불이 건너가는 줄
        this.line(x, y, x + (b.x2 - x) * Math.min(1, k * 3), y + (b.y2 - y) * Math.min(1, k * 3), 2.4, '#ff8a3c', a);
        break;
      case 'refire': {
        // 바로 다시: 무기 자리에 도는 화살 고리
        const an = k * Math.PI * 2;
        ctx.beginPath();
        ctx.arc(x, y, 16, an, an + Math.PI * 1.5);
        ctx.strokeStyle = rgba(INK, 0.7 * a);
        ctx.lineWidth = 4.5;
        ctx.stroke();
        ctx.strokeStyle = rgba(col, a);
        ctx.lineWidth = 2.5;
        ctx.stroke();
        this.dot(x + Math.cos(an + Math.PI * 1.5) * 16, y + Math.sin(an + Math.PI * 1.5) * 16, 3, col, a);
        break;
      }
      case 'nova':
        // 얼음꽃: 여섯 꽃잎 별
        for (let i = 0; i < 6; i++) {
          const an = (i / 6) * Math.PI * 2 + b.seed;
          this.line(x, y, x + Math.cos(an) * SIG.nova.r * Math.min(1, k * 2.5), y + Math.sin(an) * SIG.nova.r * Math.min(1, k * 2.5), 2.4, '#bfefff', a);
        }
        this.ring(x, y, SIG.nova.r * Math.min(1, k * 2.5), 1.2, '#bfefff', a * 0.6);
        break;
      case 'fear':
        // 공포: 들쭉날쭉 번지는 검보라 물결
        ctx.beginPath();
        for (let i = 0; i <= 24; i++) {
          const an = (i / 24) * Math.PI * 2;
          const rr = (8 + SIG.fear.r * k) * (i % 2 ? 0.86 : 1);
          ctx.lineTo(x + Math.cos(an) * rr, y + Math.sin(an) * rr);
        }
        ctx.strokeStyle = rgba(INK, 0.7 * a);
        ctx.lineWidth = 4;
        ctx.stroke();
        ctx.strokeStyle = rgba('#a04dff', a);
        ctx.lineWidth = 2;
        ctx.stroke();
        break;
      case 'hopLand':
        this.ring(x, y + 6, 6 + SIG.hop.r * k, 2, col, a);
        this.ring(x, y + 6, 4 + SIG.hop.r * 0.6 * k, 1.2, '#d8c8a8', a, [2, 3]);
        break;
      case 'corpse':
        this.ring(x, y, 4 + SIG.corpse.r * k, 3, col, a);
        break;
      case 'poisonPop':
        for (let i = 0; i < 8; i++) {
          const an = (i / 8) * Math.PI * 2 + b.seed;
          this.dot(x + Math.cos(an) * SIG.poison.popR * k, y + Math.sin(an) * SIG.poison.popR * k, 3 * a + 1, '#7dff5a', a);
        }
        break;
      case 'bombPop':
        this.ring(x, y, 4 + SIG.bomb.r * k, 3, '#ff5a3c', a);
        break;
      case 'soul':
        this.ring(x, y - 10 * k, 4 + 6 * k, 1.4, '#e8f4ff', a);
        break;
      case 'raise':
        // 해골: 땅에서 솟는 어두운 고리
        ctx.beginPath();
        ctx.ellipse(x, y + 6, 14 * (0.5 + k), 5 * (0.5 + k), 0, 0, Math.PI * 2);
        ctx.fillStyle = rgba('#2a1f3a', 0.7 * a);
        ctx.fill();
        break;
      case 'ramp':
        // 달아오름: 단계만큼 튀는 불티
        for (let i = 0; i < 2 + Math.round(b.n * 6); i++) {
          const an = -Math.PI / 2 + Math.sin(b.seed * 9 + i * 2.1) * 1.2;
          this.dot(x + Math.cos(an) * 20 * k, y + Math.sin(an) * 20 * k, 1.6, b.n > 0.7 ? '#ffffff' : '#ffb347', a);
        }
        break;
      case 'drillHit':
        for (let i = 0; i < 3; i++) {
          const an = b.seed + i * 2.1 + k * 4;
          this.line(x, y, x + Math.cos(an) * 10 * (0.4 + k), y + Math.sin(an) * 10 * (0.4 + k), 1.2, '#fff0b0', a);
        }
        break;
      case 'fork':
      case 'return':
      case 'split':
      case 'breed':
      case 'splinter':
      case 'drill':
        this.ring(x, y, 3 + 8 * k, 1.4, col, a);
        break;
      case 'crack':
        this.ring(x, y, 6 + 6 * k, 1.2, '#f4f4f4', a);
        break;
      case 'stone':
        this.ring(x, y, 8 + 10 * k, 2.5, '#8c8f96', a);
        break;
      case 'shrink':
        this.ring(x, y, 22 - 12 * k, 1.6, col, a, [3, 3]);
        break;
      case 'ember':
        this.ring(x, y, SIG.ember.r * (0.5 + k * 0.5), 2, '#ff8a3c', a);
        break;
      default:
        // 표적 · 기절 · 묶기 · 대전 · 늪 · 혼란 · 폭탄 · 튕김 · 납작: 걸린 순간 짧은 고리 (나머지는 적 위 표시가 맡는다)
        this.ring(x, y, 10 + 10 * k, 1.6, shade(col, 1.1), a);
        break;
    }
  }
}
