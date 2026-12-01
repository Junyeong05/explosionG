/**
 * 무기 테마 그림 (12-01 갈래별 테마 시안, 미리보기 전용).
 * 무기 id → 그림. 렌더러에 theme 을 주지 않으면 게임은 지금 그림(glyphs.ts) 그대로다.
 * 시안 판(docs/design/concept-art/c6)에서 떼어 낸 그림을 받침 · 벽 총 · 날아가고 걸어가는 것에 쓴다.
 */
export interface ThemeSprite {
  img: CanvasImageSource;
  w: number;
  h: number;
  /** 옆모습 그림: 돌리지 않고 세운 채로, 가는 쪽으로 좌우만 뒤집는다 (회전체 · 투척 · 함정은 돌린다) */
  upright: boolean;
  /** 옆모습이 보는 쪽 (1 = 오른쪽, -1 = 왼쪽). 없으면 왼쪽 (이모지처럼) */
  face?: 1 | -1;
}

export interface ThemeSet {
  sprites: Map<string, ThemeSprite>;
  /** 받침 · 벽 총 그림 크기 배율 (지금 받침 그림 19px = 1) */
  mount: number;
  /** 날아가고 걸어가는 것 크기 배율 */
  unit: number;
  /** false 면 받침 · 벽 총에만 쓴다 (판 위를 움직이는 것은 지금 그림 그대로) */
  actors?: boolean;
}

/** ctx 가 그림 가운데로 옮겨진 상태에서, size 칸 안에 비율을 지켜 그린다 */
export function drawThemeSprite(ctx: CanvasRenderingContext2D, t: ThemeSprite, size: number, flipX = false): void {
  const k = size / Math.max(t.w, t.h);
  const dw = t.w * k;
  const dh = t.h * k;
  if (flipX) ctx.scale(-1, 1);
  ctx.drawImage(t.img, -dw / 2, -dh / 2, dw, dh);
}
