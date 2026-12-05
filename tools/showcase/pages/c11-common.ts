import { ARMS } from '../../../src/data/chaos';
import type { EnemyKind } from '../../../src/data/enemies';
import type { ArtPass, EnemySprite, StageArt, ThemeSet, ThemeSprite } from '../../../src/render/themeSprites';
import { sprites, type Art } from './themes-art';
import { C11_SHOW, type C11Pic, type C11Img } from './c11-data';
import { C9_STAGE, type StagePic } from './c9-stage-data';

/** c11 그림체 미리보기 공통 (styles-c11 · c11-pass): 그림체 16 · 판 컷 그림 · 무대 · 적 섞임 · 판 다듬기 */
export interface StyleDef { key: string; name: string; fits: string; look: string }
export const STYLES: StyleDef[] = [
  { key: 'ukiyo', name: '우키요에 목판화', fits: '일본 물건 · 파도 · 번개 · 표창 · 도리이 (정물 · 판화 구도)', look: '칼로 판 먹선, 바랜 물감, 보카시 띠, 무늬 칸' },
  { key: 'sumi', name: '수묵화', fits: '새 · 짐승 · 바람 · 얼음 (붓 몇 번으로 움직임)', look: '먹 농담 · 마른 붓, 빨간 낙관 하나' },
  { key: 'dancheong', name: '단청 · 민화', fits: '호랑이 · 거북 · 범종 · 신기전 (한국 전통 소재)', look: '오방색, 흰 테 선, 비늘 · 구름 무늬, 옻칠 널판' },
  { key: 'oil', name: '서양 판타지 유화', fits: '망치 · 도끼 · 마법사 · 곰 (영웅 판타지)', look: '선 없이 빛, 결 따라 붓 획, 역광 테' },
  { key: 'pen', name: '펜 · 흑연 다크 판타지', fits: '녹슨 쇠 · 톱 · 닻 · 코일 · 짐승 (거칠고 섬뜩한 것)', look: '흑백 해칭, 가는 떨리는 선, 먹 튐' },
  { key: 'greek', name: '그리스 흑회식 도기', fits: '궁수 · 방패 · 문어 · 제우스 (고대 · 신화)', look: '검은 옆모습, 긁어 낸 주황 선, 미앤더' },
  { key: 'glass', name: '중세 스테인드글라스', fits: '프리즘 · 천사 · 고리 · 빛 (성스럽고 신기한 것)', look: '보석 유리 조각, 납선, 비치는 빛' },
  { key: 'pixel', name: '3D → 픽셀', fits: 'UFO · 외계 드론 · 슬라임 · 쌍권총 (아케이드 감성)', look: '또렷한 픽셀 덩어리, sel-out 1px' },
  { key: 'noir', name: '하드 섀도 코믹', fits: '악마 · 좀비 · 재즈 · 리볼버 (어둠 · 호러 · 하드보일드)', look: '통짜 검은 그늘, 별색 하나, 별색 역광' },
  { key: 'poster', name: '구성주의 포스터', fits: '화염방사기 · 낙하산 폭탄 · 탐조등 · 기관차 (군대 · 산업 기계)', look: '잉크 넷 + 망점, 대각선 구도' },
  { key: 'popart', name: '팝아트 망점', fits: '로켓 · TNT · 폭주족 · 로봇 (펑 터지고 빠른 것, 50년대 SF)', look: '원색 셋 + 벤데이 점, 붓 먹선' },
  { key: 'codex', name: '아즈텍 코덱스', fits: '태양 · 독수리 · 뱀 · 해골 (해 · 피 · 깃털)', look: '광물 색 평면, 고른 검은 선, 아몬드 눈' },
  { key: 'egypt', name: '이집트 벽화', fits: '고양이 · 호루스 눈 · 아누비스 · 전갈 (이집트 신화)', look: '흙 안료 평면, 붉은 선, 상형문자' },
  { key: 'nouveau', name: '아르누보', fits: '사이렌 · 해파리 · 얼음 반지 · 매혹 (우아하고 신비한 것)', look: '채찍 곡선, 차분한 색 + 금' },
  { key: 'gameicon', name: '게임 아이템 아이콘', fits: '램프 · 모래시계 · 얼음 보석 · 황금 원반 (빛나는 마법 물건)', look: '칠한 아이콘, 색 하나가 빛남' },
  { key: 'blueprint', name: '청사진 도면', fits: '레일건 · 포탑 · 자석탑 · 미사일 포대 (설계한 기계)', look: '파란 종이에 흰 선, 치수 · 지시선' },
];
export const SN = Object.fromEntries(STYLES.map((s) => [s.key, s.name]));

const toArt = (which: 'card' | 'board') => (pics: C11Pic[]): Art[] =>
  pics.filter((p) => ARMS[p.id] && p[which]).map((p) => {
    const im = p[which] as C11Img;
    return { id: p.id, cat: ARMS[p.id].cat, face: 1, w: im.w, h: im.h, src: im.src } as Art;
  });
export const BOARD = sprites('color', toArt('board')(C11_SHOW), 'c11board');
export const CARD = sprites('color', toArt('card')(C11_SHOW), 'c11card');
for (const p of C11_SHOW) if (p.style === 'pixel') for (const m of [BOARD, CARD]) { const sp = m.get(p.id); if (sp) sp.pixel = true; }

/**
 * 판 컷의 나는 것: 그림 속 기수 각 (0 = 오른쪽, π/2 = 아래, themeSprites.ts ThemeSprite.nose). 판 위에서 쏘는 쪽 · 가는 쪽으로 돈다.
 * 12-05 c12 유저: "전투기들이 다들 오른쪽 아래만 보고 있는데 방향에 맞춰 발사". 새로 구운 비행기 판 컷은 여기 더한다 (카드 컷은 받침째라 안 돌린다)
 */
export const CRAFT_NOSE: Record<string, number> = {
  arm_drone: 0.14, // retrosf 드론 편대: 비스듬한 옆모습, 기수 오른쪽 조금 아래
  arm_a_galaxy: 0, // retrosf 은하 레이저 모선: 옆모습 (받침)
  arm_a_bomber: -Math.PI / 2, // deco 폭격기: 위에서 본 모습, 기수 위 (받침)
};
export function markCraft(m: Map<string, ThemeSprite>): Map<string, ThemeSprite> {
  for (const [id, n] of Object.entries(CRAFT_NOSE)) { const sp = m.get(id); if (sp) sp.nose = n; }
  return m;
}
markCraft(BOARD);

function img(p: StagePic | undefined): HTMLImageElement | null {
  if (!p) return null;
  const i = new Image();
  i.src = p.src;
  return i;
}
function enemySet(pics: Record<string, StagePic>): Map<string, EnemySprite> {
  const m = new Map<string, EnemySprite>();
  for (const [kind, p] of Object.entries(pics)) {
    const i = img(p)!;
    const sp: EnemySprite = { img: i, white: null, w: p.w, h: p.h };
    i.onload = () => {
      const c = document.createElement('canvas');
      c.width = i.naturalWidth;
      c.height = i.naturalHeight;
      const g = c.getContext('2d')!;
      g.drawImage(i, 0, 0);
      g.globalCompositeOperation = 'source-in';
      g.fillStyle = '#ffffff';
      g.fillRect(0, 0, c.width, c.height);
      sp.white = c;
    };
    m.set(kind, sp);
  }
  return m;
}
export const STAGE: StageArt = { key: 'full', bg: img(C9_STAGE.bg.full), enemies: enemySet(C9_STAGE.beast), scale: 1.3, sway: true };
export const MIX: [EnemyKind, number][] = [
  ['normal', 40], ['armored', 12], ['rusher', 12], ['explosive', 12], ['shielded', 10], ['splitter', 8], ['splitling', 6],
];
export const SET: ThemeSet = { sprites: BOARD, mount: 1.5, unit: 1.2, stage: STAGE };


/** 무기 id → 그림체 (대표 무기 64) */
export const STYLE_OF: ReadonlyMap<string, string> = new Map(C11_SHOW.map((p) => [p.id, p.style]));
/** 12-05 판 다듬기 다 켬 (themeSprites.ts ArtPass). swarm: 떼 그림 크기 (12-05 c12 유저: "떼 벌레가 너무 커 보인다") */
export const PASS: ArtPass = { smooth: true, plinth: true, stick: true, styles: STYLE_OF, swarm: 0.6 };
/** 그림체 판 + 판 다듬기 (부분만 켜려면 over) */
export const passSet = (over: Partial<ArtPass> = {}): ThemeSet => ({ ...SET, art: { ...PASS, ...over } });
/** 그 그림체 대표 무기 id */
export const idsOf = (key: string): string[] => C11_SHOW.filter((a) => a.style === key && ARMS[a.id]).map((a) => a.id);
