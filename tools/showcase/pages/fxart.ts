import { ARMS, WEAPONS } from '../../../src/data/chaos';
import { C11_STYLE } from '../../../src/render/art/c11';
import { mount, type Page, type Scene } from '../runtime';

/**
 * 공통 연출도 그림체로 (12-07, 유저: "그것도 구워"): 탄 · 광선 · 폭발 · 연기 · 충격 고리를 그림체 25종마다 구움.
 * 그림 src/render/art/c11fx.ts (tools/art/gen-c11-atk.py), 그리기 src/render/fx/fxArt.ts. 꼬리표 fxart.
 * 그림체마다 그 그림체 총 하나 + 광선 · 포 하나를 같은 판에서 전 (셀 도형) / 지금 (구운 그림).
 */
const LABEL: Record<string, string> = {
  sumi: '수묵', ukiyo: '우키요에', dancheong: '단청', pen: '펜 해칭', noir: '느와르', greek: '흑회식', egypt: '이집트 벽화',
  codex: '아즈텍 코덱스', poster: '선전 포스터', popart: '팝아트', glass: '스테인드글라스', oil: '유화', nouveau: '아르누보',
  gameicon: '게임 아이콘', pixel: '픽셀', blueprint: '도면', stencil: '스텐실', retrosf: '70년대 SF', palekh: '팔레흐',
  natural: '박물학 도판', norse: '노르드 목각', deco: '아르데코', persian: '페르시아 세밀화', papercut: '중국 전지', tapestry: '바이외 태피스트리',
};
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 18, hpMul: 5, seconds: 20, colors: true, art: true };
const pick = (style: string): string[] => {
  const mine = WEAPONS.filter((w) => C11_STYLE[w.id] === style);
  const tr = (w: (typeof mine)[number]) => (w.p as { tracer?: string }).tracer ?? '';
  // 탄이 보이는 총 (불꽃 · 이모지 탄은 구운 탄을 안 쓴다) 먼저
  const gun = mine.find((w) => w.kind === 'gun' && !['emoji', 'flame'].includes(tr(w))) ?? mine.find((w) => w.cat === 'gun');
  const big = mine.find((w) => w.kind === 'beam') ?? mine.find((w) => w.cat === 'turret') ?? mine.find((w) => w.cat === 'ray');
  const out = [gun, big].filter((w): w is (typeof mine)[number] => !!w).map((w) => w.id);
  return out.length ? out : mine.slice(0, 2).map((w) => w.id);
};
const sections = Object.keys(LABEL).map((style) => {
  const ids = pick(style);
  const b = { ...look, weapons: ids, levels: Object.fromEntries(ids.map((i) => [i, 3])) };
  const names = ids.map((i) => ARMS[i]?.name ?? i).join(' · ');
  return {
    id: style,
    title: `${LABEL[style]} (${names})`,
    scenes: [
      { ...b, olds: ['fxart'], title: `${LABEL[style]} · 전`, tag: '셀 도형', desc: '모든 무기가 같은 도형 (색 · 선만 그림체).' },
      { ...b, title: `${LABEL[style]} · 지금`, tag: '구움', desc: `탄 · 광선 · 폭발 · 연기 · 고리를 ${LABEL[style]} 그림으로.` },
    ],
  };
});
const page: Page = {
  name: '공통 연출 그림체',
  title: '탄 · 광선 · 폭발 · 연기 · 충격 고리도 그 무기 그림체로 (25종)',
  lead: '그림체마다 다섯 가지를 무기 카드와 같은 Blender 키트로 구웠다. 그 무기가 쏜 탄 · 광선, 그 무기가 시작한 연쇄 폭발 · 고리가 그 그림체로 나온다. 피해 · 범위는 그대로.',
  sections,
};
mount(page);
