import type { SimEvent } from '../sim/events';
// 개선 punch
import { PUNCH } from '../data/fix-punch';
// 개선 tension
import { TENSION } from '../data/fix-tension';
import type { TensionCue } from './Tension';

/**
 * 진동. 기획서: 탭·보스 처치·전설(에픽/프리즘) 증강 획득에만.
 * 웹은 Android 크롬만 navigator.vibrate 지원. 앱 빌드에서는 Capacitor Haptics 로 교체.
 */
export class Haptics {
  enabled = true;

  consume(events: readonly SimEvent[]): void {
    if (!this.enabled) return;
    for (const e of events) {
      if (e.type === 'tap') this.vibrate(8);
      else if (e.type === 'bossKill') this.vibrate([30, 40, 60]);
      else if (e.type === 'overload') this.vibrate([40, 30, 40]);
      else if (e.type === 'augment' && (e.rarity === 'epic' || e.rarity === 'prism')) this.vibrate([20, 30, 20]);
    }
  }

  private vibrate(pattern: number | number[]): void {
    try {
      navigator.vibrate?.(pattern);
    } catch {
      /* 미지원 */
    }
  }

  // ─── 개선 punch: 큰 순간만 짧게 (멈칫과 같이, 간격 상한). 보스 처치는 위 consume 그대로 ───
  private punchLast = -9;

  /** heavy = 그림 쪽이 고른 큰 순간 세기 (0 없음 · 1 · 2 · 3 보스 처치) */
  punch(heavy: number): void {
    if (!this.enabled || heavy <= 0 || heavy >= 3) return;
    const H = PUNCH.haptic;
    const now = performance.now() / 1000;
    if (now - this.punchLast < (heavy >= 2 ? H.gap : H.smallGap)) return;
    this.punchLast = now;
    this.vibrate(heavy >= 2 ? H.big : H.small);
  }

  // ─── 개선 tension: 목숨 깎일 때 · 마지막 목숨 박동 (간격 상한) ───
  private tzBeat = -9;

  tension(c: TensionCue, on: boolean): void {
    if (!on || !this.enabled) return;
    const H = TENSION.haptic;
    if (c.leak > 0) this.vibrate(H.leak);
    else if (c.beat > 0) {
      const now = performance.now() / 1000;
      if (now - this.tzBeat < H.beatGap) return;
      this.tzBeat = now;
      this.vibrate(H.beat);
    }
  }
}
