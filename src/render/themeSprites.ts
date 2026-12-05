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
  /** 픽셀 그림 (c10 3D → 픽셀): 부드럽게 늘이지 않고 점 그대로 */
  pixel?: boolean;
  /**
   * 나는 것 (전투기 · 드론 · 폭격기): 그림 속 기수가 보는 각 (0 = 오른쪽, π/2 = 아래). 있으면 (theme.art 판에서)
   * 판 위 드론은 쏘는 쪽 · 가는 쪽으로 천천히 돌고, 쏠 때 커지지 않고 기수 반대로 살짝 밀린다. 받침 위면 튀지 않는다
   */
  nose?: number;
}

export interface ThemeSet {
  sprites: Map<string, ThemeSprite>;
  /** 받침 · 벽 총 그림 크기 배율 (지금 받침 그림 19px = 1) */
  mount: number;
  /** 날아가고 걸어가는 것 크기 배율 */
  unit: number;
  /** false 면 받침 · 벽 총에만 쓴다 (판 위를 움직이는 것은 지금 그림 그대로) */
  actors?: boolean;
  /** 판 · 적 그림 (12-03 c9 무대 시안, 미리보기 전용). 없으면 지금 격자 · 도형 */
  stage?: StageArt;
  /** 그림체 무기에 맞춘 판 다듬기 (12-05 c11 유저 피드백). 없으면 지금 그대로 */
  art?: ArtPass;
}

/**
 * 12-05 유저 (c11 실제 판을 보고): "유닛 움직일 때 비틀비틀 · 받침 색 테두리 촌스럽다 · 떨어지는 건 박혀 있어야 ·
 * 이펙트(공격 경로 점선 · 조준 원)가 그림체와 따로 논다 · 총알이 너무 빠른 때가 있다"
 */
export interface ArtPass {
  /** 걷고 달리는 것: 통통 튀기 · 좌우 흔들림을 빼고 부드럽게 따라간다 + 좌우 돌아보기에 여유 (휙휙 안 뒤집힘) */
  smooth: boolean;
  /** 받침: 무기 색 테 대신 어두운 돌 받침 + 레벨은 받침 위 작은 눈금 */
  plinth: boolean;
  /** 떨어진 것 (망치 · 닻 · 운석 …) 이 땅에 박혀 잠깐 남았다가 가라앉는다 */
  stick: boolean;
  /** 무기 id → 그림체 키 (c11): 그 무기의 연출 (점선 · 조준 원 · 고리 · 불똥) 을 그림체 결로 (fx/artSkin.ts) */
  styles: ReadonlyMap<string, string> | null;
  /** 떼 (갈래 swarm) 그림 크기 배율 (12-05 c12 유저: "떼 벌레가 너무 커서 떼 느낌이 덜하다"). 없으면 1. 1 보다 작으면 구름도 조금 넓게 */
  swarm?: number;
}

/** 그림체 판의 나는 것 · 떼 (12-05 c12 유저: "전투기들이 쏠 때 움찔 · 다들 오른쪽 아래만 본다") */
export const ART_UNIT = {
  /** 도는 빠르기 (rad/s) · 쏜 뒤 이만큼 (초) 쏜 쪽을 본다, 그 밖엔 가는 쪽 */
  turn: 6,
  hold: 1.2,
  /** 쏘지 않을 때: 위 (적 쪽) 를 보되 가는 쪽으로 이만큼 기움 (위 1 에 더하는 가는 쪽 단위 벡터 배) */
  lean: 0.7,
  /** 쏠 때 기수 반대로 밀림 (px) · 초. 시뮬 반동 (DRONE.recoil 7px) 은 이만큼만 남긴다 */
  nudge: 2,
  nudgeSec: 0.12,
  recoilKeep: 0.15,
  /** 떼가 작아진 만큼 구름을 넓게 (반지름 배) */
  swarmSpread: 1.18,
} as const;

/** 무대 그림: 바닥 한 장 (방어선 · 받침 칸까지 그려 넣은 판 크기) + 적 종류별 그림 */
export interface StageArt {
  /** 바뀌면 바닥을 다시 굽는다 */
  key: string;
  /** 판 전체 (FW × FH 에 맞춰 늘림). 없으면 지금 바닥 */
  bg?: CanvasImageSource | null;
  /** 적 종류 id (보스는 'boss') → 그림 + 맞을 때 덮는 흰 실루엣 */
  enemies?: Map<string, EnemySprite>;
  /** 적 그림 크기 = 반지름 × 2 × scale */
  scale?: number;
  /** 걸어오는 흔들림 (생물) */
  sway?: boolean;
}

export interface EnemySprite {
  img: CanvasImageSource;
  white: CanvasImageSource | null;
  w: number;
  h: number;
}

/** ctx 가 그림 가운데로 옮겨진 상태에서, size 칸 안에 비율을 지켜 그린다 */
export function drawThemeSprite(ctx: CanvasRenderingContext2D, t: ThemeSprite, size: number, flipX = false): void {
  const k = size / Math.max(t.w, t.h);
  const dw = t.w * k;
  const dh = t.h * k;
  if (flipX) ctx.scale(-1, 1);
  if (t.pixel) {
    const sm = ctx.imageSmoothingEnabled;
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(t.img, -dw / 2, -dh / 2, dw, dh);
    ctx.imageSmoothingEnabled = sm;
    return;
  }
  ctx.drawImage(t.img, -dw / 2, -dh / 2, dw, dh);
}
