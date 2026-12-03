import { clamp } from '../core/math';
import type { Enemy } from '../sim/types';
import type { World } from '../sim/World';

/**
 * 적 머리 위 체력 바 (12-03 유저: "데미지가 얼마나 세게 박히고 있냐 이게 좀 체감이 되려면은 적군들 머리 위에도 약간 체력바 같은
 * 표시가 좀 있어줘야할거 같거든"). Renderer.hpBars 로 켠다.
 *
 * 판이 시끄러워서 (적 20~40 · 폭발) 조용하게:
 *   - 맞은 적만. 마지막으로 깎인 뒤 HP_BAR.hold 초 보이고 HP_BAR.fade 초 동안 사라진다. 보스는 위 HUD 바가 있어 뺀다
 *   - 몸 지름만 한 얇은 바 (높이 3, 남색 테). 남은 몫 색은 차분한 초록 → 호박 → 빨강
 *   - 깎인 몫은 옅은 크림 조각으로 남았다가 HP_BAR.delay 초 뒤 남은 몫 쪽으로 줄어든다: 큰 한 방 = 큰 조각
 *   - 장갑 (간접 피해 덜 받음) 은 테가 두껍고 왼쪽에 쇠 눈금, 보호막이 남았으면 위에 청록 줄
 */
export const HP_BAR = {
  /** 마지막으로 깎인 뒤 다 보이는 시간 · 사라지는 시간 (초, 게임 시간) */
  hold: 1.5,
  fade: 0.4,
  /** 깎인 조각이 줄기 시작할 때까지 (초) · 줄어드는 빠르기 (남은 차이의 몫 /초, 최소 최대 체력의 몫 /초) */
  delay: 0.25,
  drain: 7,
  drainMin: 0.6,
  /** 너비 = 몸 지름 × wMul (최소 · 최대), 높이, 몸 위 띄움 */
  wMul: 0.9,
  wMin: 14,
  wMax: 34,
  h: 3,
  gap: 3,
  ink: '#0e1019',
  track: '#3a3f50',
  chip: '#f1e6c8',
  /** 남은 몫 색: 많음 · 가운데 · 적음 */
  hi: '#8fbf6a',
  mid: '#dcae55',
  lo: '#d0644e',
  steel: '#a7aebd',
  shield: '#74cfc8',
} as const;

interface BarState {
  /** 지난 프레임 체력 · 깎인 조각 끝 · 마지막으로 깎인 때 */
  hp: number;
  chip: number;
  at: number;
  /** 마지막 그린 게임 시각 */
  seen: number;
}

function mixHex(a: string, b: string, t: number): string {
  const pa = parseInt(a.slice(1), 16);
  const pb = parseInt(b.slice(1), 16);
  const ch = (s: number) => {
    const x = (pa >> s) & 255;
    const y = (pb >> s) & 255;
    return Math.round(x + (y - x) * t);
  };
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
}

function fillColor(f: number): string {
  // 60% 넘게 남으면 초록, 35% 쯤 호박, 15% 아래 빨강
  if (f >= 0.6) return HP_BAR.hi;
  if (f >= 0.35) return mixHex(HP_BAR.mid, HP_BAR.hi, (f - 0.35) / 0.25);
  return mixHex(HP_BAR.lo, HP_BAR.mid, clamp((f - 0.15) / 0.2, 0, 1));
}

/** 적마다 깎인 조각 · 마지막 맞은 때를 기억하고 그린다. 판이 바뀌면 (새 World) 적 객체가 바뀌어 저절로 비워진다 */
export class HpBars {
  private st = new WeakMap<Enemy, BarState>();

  /**
   * world 좌표로 그린다 (Renderer 의 월드 변환 안에서). scale = 무대 그림 배율 (적 그림이 반지름 × 2 × scale 크기)
   */
  draw(ctx: CanvasRenderingContext2D, w: World, scale = 1): void {
    const now = w.time;
    const B = HP_BAR;
    ctx.save();
    ctx.globalCompositeOperation = 'source-over';
    for (const e of w.enemies) {
      if (e.dead || e.def.boss || e.pileCol >= 0) continue;
      let s = this.st.get(e);
      if (!s) {
        s = { hp: e.hp, chip: e.hp, at: -99, seen: now };
        this.st.set(e, s);
      }
      const dt = clamp(now - s.seen, 0, 0.25);
      s.seen = now;
      if (e.hp < s.hp - 1e-6) {
        // 새로 깎였다: 조각은 깎이기 전 자리에서 (이미 줄던 조각보다 높으면 그대로)
        s.chip = Math.max(s.chip, s.hp);
        s.at = now;
      } else if (e.hp > s.hp) s.chip = Math.max(s.chip, e.hp);
      s.hp = e.hp;
      if (now - s.at > B.delay && s.chip > e.hp) {
        const d = Math.max((s.chip - e.hp) * B.drain, e.maxHp * B.drainMin) * dt;
        s.chip = Math.max(e.hp, s.chip - d);
      }
      if (e.hp >= e.maxHp || e.y < 0) continue;
      const age = now - s.at;
      const a = age < B.hold ? 1 : 1 - (age - B.hold) / B.fade;
      if (a <= 0) continue;
      this.bar(ctx, e, s, scale, a);
    }
    ctx.restore();
  }

  private bar(ctx: CanvasRenderingContext2D, e: Enemy, s: BarState, scale: number, a: number): void {
    const B = HP_BAR;
    const r = e.radius * scale;
    const w = clamp(r * 2 * B.wMul, B.wMin, B.wMax);
    const h = B.h;
    // 픽셀에 맞춰 (얇은 바가 번지지 않게)
    const x = Math.round(e.x - w / 2);
    const y = Math.round(e.y - r - B.gap - h);
    const f = clamp(e.hp / e.maxHp, 0, 1);
    const c = clamp(s.chip / e.maxHp, 0, 1);
    const armored = (e.def.indirectDamageTakenMul ?? 1) < 1;
    const o = armored ? 1.6 : 1;
    ctx.globalAlpha = a;
    // 남색 테 + 어두운 바탕
    ctx.fillStyle = B.ink;
    ctx.fillRect(x - o, y - o, w + o * 2, h + o * 2);
    ctx.fillStyle = B.track;
    ctx.fillRect(x, y, w, h);
    // 깎인 조각 (막 맞은 순간은 더 밝게)
    if (c > f) {
      ctx.fillStyle = B.chip;
      ctx.globalAlpha = a * 0.9;
      ctx.fillRect(x + w * f, y, w * (c - f), h);
      ctx.globalAlpha = a;
    }
    // 남은 몫 + 위 1px 밝은 결 (셀 하이라이트)
    if (f > 0) {
      const fw = Math.max(1, w * f);
      ctx.fillStyle = fillColor(f);
      ctx.fillRect(x, y, fw, h);
      ctx.fillStyle = 'rgba(255,255,255,0.28)';
      ctx.fillRect(x, y, fw, 1);
    }
    if (armored) {
      // 장갑: 왼쪽 끝 쇠 눈금
      ctx.fillStyle = B.ink;
      ctx.fillRect(x - o - 3, y - o - 1, 3, h + o * 2 + 2);
      ctx.fillStyle = B.steel;
      ctx.fillRect(x - o - 2, y - o, 1.5, h + o * 2);
    }
    if (e.shield > 0) {
      // 보호막: 위에 얇은 청록 줄
      ctx.fillStyle = B.shield;
      ctx.fillRect(x, y - o - 1.5, w, 1.2);
    }
    ctx.globalAlpha = 1;
  }
}
