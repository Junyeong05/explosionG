import type { SimEvent } from '../../sim/events';
import type { World } from '../../sim/World';
import { rgba } from '../palette';
import { TOON } from './toon';

/**
 * 개선 ulook 3 (12-06, 유저: "네이팜 딱 봤는데 뭔지 잘 느껴지지 않는다"). 그림만 (판정 · 피해는 그대로 '비').
 * 전: 고추 그림이 비처럼 떨어져 작게 터짐. 지금: 폭격기가 위를 가로지르고 → 기름통이 굴러떨어져 →
 * 닿은 자리마다 옆으로 퍼지는 불 웅덩이가 2초 남아 넘실댄다 (그을린 바닥 · 불꽃 혀 · 검은 연기).
 */
export const NAPALM_ID = 'arm_a_chili';
const POOL_SEC = 2.2;
const PLANE_SEC = 1.15;

type Pool = { x: number; y: number; r: number; t: number; seed: number };
type Plane = { t: number; dir: number; y: number };

export class NapalmFx {
  private pools: Pool[] = [];
  private planes: Plane[] = [];
  private on = false;

  constructor(private readonly ctx: CanvasRenderingContext2D, private readonly width: () => number) {}

  reset(): void {
    this.pools.length = 0;
    this.planes.length = 0;
  }

  frame(w: World | null): void {
    this.on = !!w?.chaos && !w.config.fxOld && !w.isOld('ulook');
  }

  consume(e: SimEvent): void {
    if (!this.on) return;
    const ev = e as { type: string; id?: string; src?: string; x?: number; y?: number; radius?: number };
    if (ev.type === 'magic' && ev.id === NAPALM_ID) {
      this.planes.push({ t: 0, dir: Math.random() < 0.5 ? 1 : -1, y: 46 + Math.random() * 30 });
    } else if (ev.type === 'explosion' && ev.src === NAPALM_ID && ev.x !== undefined && ev.y !== undefined) {
      // 가까이 떨어진 것은 웅덩이 하나로 (12개가 판을 덮지 않게): 그 웅덩이를 조금 넓히고 다시 타오르게
      const r = (ev.radius ?? 28) * 0.8;
      const near = this.pools.find((p) => Math.hypot(p.x - ev.x!, (p.y - ev.y!) * 1.6) < p.r + r * 0.6);
      if (near) {
        near.r = Math.min(near.r * 1.12, r * 1.6);
        near.t = Math.min(near.t, 0.3);
        return;
      }
      if (this.pools.length > 16) this.pools.shift();
      this.pools.push({ x: ev.x, y: ev.y, r, t: 0, seed: Math.random() * 100 });
    }
  }

  update(dt: number): void {
    for (const p of this.pools) p.t += dt;
    for (const p of this.planes) p.t += dt;
    this.pools = this.pools.filter((p) => p.t < POOL_SEC);
    this.planes = this.planes.filter((p) => p.t < PLANE_SEC);
  }

  /** 바닥 불 웅덩이 (적 아래) */
  drawGround(): void {
    if (!this.pools.length) return;
    const ctx = this.ctx;
    // 셀 갈고리 (외곽선 · 채도 0.6) 를 끄고 불 색 그대로
    const [ink, mute] = [TOON.ink, TOON.mute];
    TOON.ink = TOON.mute = false;
    for (const p of this.pools) {
      const k = p.t / POOL_SEC;
      const fade = Math.min(1, (1 - k) / 0.3);
      const grow = Math.min(1, p.t / 0.18);
      const rx = p.r * (1.15 + 0.45 * grow);
      const ry = p.r * 0.5;
      // 그을린 바닥
      ctx.fillStyle = rgba('#1b0f08', 0.45 * fade);
      ctx.beginPath();
      ctx.ellipse(p.x, p.y + 2, rx * 1.08, ry * 1.1, 0, 0, Math.PI * 2);
      ctx.fill();
      // 타는 기름 (주황 → 노랑 속)
      ctx.fillStyle = rgba('#ff5a1a', 0.7 * fade);
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgba('#ffc23a', 0.75 * fade);
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, rx * 0.6, ry * 0.5, 0, 0, Math.PI * 2);
      ctx.fill();
      // 처음 닿은 순간: 하얗게 옆으로 튀는 기름
      if (p.t < 0.22) {
        const f = p.t / 0.22;
        ctx.fillStyle = rgba('#fff3c4', 0.85 * (1 - f));
        ctx.beginPath();
        ctx.ellipse(p.x, p.y, rx * (0.8 + 1.1 * f), ry * (0.7 + 0.5 * f), 0, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    TOON.ink = ink;
    TOON.mute = mute;
  }

  /** 불꽃 혀 · 연기 (적 위) · 폭격기 */
  drawTop(): void {
    if (!this.pools.length && !this.planes.length) return;
    const ctx = this.ctx;
    const [ink, mute] = [TOON.ink, TOON.mute];
    TOON.ink = TOON.mute = false;
    for (const p of this.pools) {
      const k = p.t / POOL_SEC;
      const fade = Math.min(1, (1 - k) / 0.3) * Math.min(1, p.t / 0.1);
      const rx = p.r * 1.3;
      const n = 4;
      for (let i = 0; i < n; i++) {
        const u = (i + 0.5) / n;
        const fx = p.x + (u * 2 - 1) * rx * 0.85;
        const edge = 1 - Math.abs(u * 2 - 1);
        const fl = Math.sin(p.t * 13 + p.seed + i * 1.9) * 0.5 + 0.5;
        const h = p.r * (0.45 + 0.6 * edge) * (0.7 + 0.5 * fl) * (1 - 0.4 * k);
        const wd = p.r * 0.32;
        this.tongue(fx, p.y + 1, wd, h, '#ff6a1f', 0.85 * fade);
        this.tongue(fx, p.y + 1, wd * 0.55, h * 0.6, '#ffd54a', 0.9 * fade);
      }
      // 검은 연기가 올라간다
      for (let i = 0; i < 3; i++) {
        const st = (p.t * 0.9 + i / 3) % 1;
        const sx = p.x + Math.sin(p.seed + i * 2.3) * p.r * 0.6;
        const sy = p.y - p.r * 0.6 - st * p.r * 2.2;
        ctx.fillStyle = rgba('#2a2420', 0.35 * (1 - st) * fade);
        ctx.beginPath();
        ctx.arc(sx, sy, p.r * (0.25 + 0.35 * st), 0, Math.PI * 2);
        ctx.fill();
      }
    }
    for (const pl of this.planes) this.plane(pl);
    TOON.ink = ink;
    TOON.mute = mute;
  }

  private tongue(x: number, y: number, w: number, h: number, col: string, a: number): void {
    const ctx = this.ctx;
    ctx.fillStyle = rgba(col, a);
    ctx.beginPath();
    ctx.moveTo(x - w, y);
    ctx.quadraticCurveTo(x - w * 0.9, y - h * 0.55, x, y - h);
    ctx.quadraticCurveTo(x + w * 0.9, y - h * 0.55, x + w, y);
    ctx.closePath();
    ctx.fill();
  }

  /** 위에서 내려다본 폭격기 실루엣 + 비행운 */
  private plane(pl: Plane): void {
    const ctx = this.ctx;
    const W = this.width();
    const f = pl.t / PLANE_SEC;
    const x = pl.dir > 0 ? -60 + (W + 120) * f : W + 60 - (W + 120) * f;
    const y = pl.y;
    ctx.strokeStyle = rgba('#e8edf2', 0.35);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x - pl.dir * 14, y - 9);
    ctx.lineTo(x - pl.dir * 110, y - 9);
    ctx.moveTo(x - pl.dir * 14, y + 9);
    ctx.lineTo(x - pl.dir * 110, y + 9);
    ctx.stroke();
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(pl.dir, 1);
    ctx.fillStyle = '#3b4248';
    ctx.strokeStyle = '#15191c';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    // 몸통
    ctx.moveTo(26, 0);
    ctx.lineTo(18, -4);
    ctx.lineTo(-22, -3);
    ctx.lineTo(-26, 0);
    ctx.lineTo(-22, 3);
    ctx.lineTo(18, 4);
    ctx.closePath();
    // 날개
    ctx.moveTo(6, -3);
    ctx.lineTo(-8, -24);
    ctx.lineTo(-14, -24);
    ctx.lineTo(-6, -3);
    ctx.moveTo(6, 3);
    ctx.lineTo(-8, 24);
    ctx.lineTo(-14, 24);
    ctx.lineTo(-6, 3);
    // 꼬리날개
    ctx.moveTo(-18, -2);
    ctx.lineTo(-26, -10);
    ctx.lineTo(-24, 0);
    ctx.lineTo(-26, 10);
    ctx.lineTo(-18, 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  /** 떨어지는 기름통 (낙하물 그림 대신) */
  static canister(ctx: CanvasRenderingContext2D, x: number, y: number, rot: number, size: number): void {
    const L = size * 0.62;
    const R = size * 0.2;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.fillStyle = '#4a5233';
    ctx.strokeStyle = '#151810';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(-L / 2 + R, -R);
    ctx.lineTo(L / 2 - R, -R);
    ctx.arc(L / 2 - R, 0, R, -Math.PI / 2, Math.PI / 2);
    ctx.lineTo(-L / 2 + R, R);
    ctx.arc(-L / 2 + R, 0, R, Math.PI / 2, -Math.PI / 2);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#ff7a1a';
    ctx.fillRect(-L * 0.12, -R, L * 0.16, R * 2);
    // 꼬리 날개
    ctx.fillStyle = '#2b301e';
    ctx.beginPath();
    ctx.moveTo(-L / 2, 0);
    ctx.lineTo(-L / 2 - R * 1.1, -R * 1.1);
    ctx.lineTo(-L / 2 - R * 1.1, R * 1.1);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }
}
