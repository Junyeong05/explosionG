import type { EnemyLook } from '../render/art/c9Theme';

/**
 * 그림 설정 (12-03 c9 그림체를 게임에): 새 그림 (셀 연출 · Blender 무기 · 무대 · 체력 바) ↔ 예전 그림, 적 결 중간 ↔ 전부.
 * 세이브와 따로 localStorage 한 칸 (지워져도 기본값으로 돈다). 기본 = 새 그림 (c11 그림체) · 적 전부
 */
export interface LookPrefs {
  /** 새 그림 (false = 예전: 네온 뺀 flat · 격자 · 도형 적 · 이모지 무기, 체력 바 없음) */
  art: boolean;
  /** 새 그림의 무기 결: c11 = 무기마다 그림체 + 판 다듬기 (12-05) · c9 = 셀 Blender (12-03) */
  brush: 'c11' | 'c9';
  enemies: EnemyLook;
}

const KEY = 'explosion.look.v1';
export const DEFAULT_LOOK: LookPrefs = { art: true, brush: 'c11', enemies: 'full' };

export function loadLook(): LookPrefs {
  try {
    const raw = globalThis.localStorage?.getItem(KEY);
    if (!raw) return { ...DEFAULT_LOOK };
    const v = JSON.parse(raw) as Partial<LookPrefs>;
    return {
      art: typeof v.art === 'boolean' ? v.art : DEFAULT_LOOK.art,
      brush: v.brush === 'c9' || v.brush === 'c11' ? v.brush : DEFAULT_LOOK.brush,
      enemies: v.enemies === 'mid' || v.enemies === 'full' ? v.enemies : DEFAULT_LOOK.enemies,
    };
  } catch {
    return { ...DEFAULT_LOOK };
  }
}

export function saveLook(p: LookPrefs): void {
  try {
    globalThis.localStorage?.setItem(KEY, JSON.stringify(p));
  } catch {
    // 사생활 보호 모드 등: 저장 못 해도 이번 판은 그대로
  }
}
