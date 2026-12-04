import { ARMS } from '../../../src/data/chaos';
import type { EnemyKind } from '../../../src/data/enemies';
import type { EnemySprite, StageArt, ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites, type Art } from './themes-art';
import { C11_SHOW, type C11Pic, type C11Img } from './c11-data';
import { C9_STAGE, type StagePic } from './c9-stage-data';

/**
 * c11 그림체 16종 × 대표 무기 넷, 실제 판에서 (12-05 유저: "늑대 · 드래곤 · 총으로만 돌리니 어떤 무기에 맞는 그림체인지 감이 안 잡힌다.
 * 잘 어울릴 무기로 다시, 그리고 실제 인게임에서 어떻게 보일지도 같이"). 배정표 docs/design/weapon-style-map.md,
 * 대표 무기 tools/art-refs/c11_page/showcase.json, 그림 docs/design/concept-art/c11 (카드 컷) · c11board (판 컷).
 */

interface StyleDef { key: string; name: string; fits: string; look: string }
const STYLES: StyleDef[] = [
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
const SN = Object.fromEntries(STYLES.map((s) => [s.key, s.name]));

const toArt = (which: 'card' | 'board') => (pics: C11Pic[]): Art[] =>
  pics.filter((p) => ARMS[p.id] && p[which]).map((p) => {
    const im = p[which] as C11Img;
    return { id: p.id, cat: ARMS[p.id].cat, face: 1, w: im.w, h: im.h, src: im.src } as Art;
  });
const BOARD = sprites('color', toArt('board')(C11_SHOW), 'c11board');
const CARD = sprites('color', toArt('card')(C11_SHOW), 'c11card');
for (const p of C11_SHOW) if (p.style === 'pixel') for (const m of [BOARD, CARD]) { const sp = m.get(p.id); if (sp) sp.pixel = true; }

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
const STAGE: StageArt = { key: 'full', bg: img(C9_STAGE.bg.full), enemies: enemySet(C9_STAGE.beast), scale: 1.3, sway: true };
const MIX: [EnemyKind, number][] = [
  ['normal', 40], ['armored', 12], ['rusher', 12], ['explosive', 12], ['shielded', 10], ['splitter', 8], ['splitling', 6],
];
const SET: ThemeSet = { sprites: BOARD, mount: 1.5, unit: 1.2, stage: STAGE };

const MODES: [string, string, () => Map<string, unknown>][] = [
  ['board', '판 컷 (대상만)', () => BOARD],
  ['card', '카드 컷 (받침째)', () => CARD],
  ['glyph', '글리프 (지금)', () => new Map()],
];

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

function css(host: HTMLElement): void {
  const st = document.createElement('style');
  st.textContent = `.stylebar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 0;font-size:14px}
.stylebar button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:3px 10px;font:inherit;cursor:pointer}
.stylebar button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:600}
.px{image-rendering:pixelated}
.lvl{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px;max-width:560px}
.lvl .c{background:linear-gradient(#262a35,#1a1d25);border:1.5px solid #c9a54a;border-radius:12px;padding:8px 6px 10px;display:grid;justify-items:center;gap:4px;color:#ece8de;min-width:0}
.lvl .c img{width:100%;max-width:120px;aspect-ratio:1;object-fit:contain}
.lvl .c b{font-size:13px}.lvl .c i{font-style:normal;font-size:11px;color:#a7a291}.lvl .c p{margin:0;font-size:11px;color:#cfcabe;text-align:center;line-height:1.35}
.c11grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:10px;margin-top:10px}
.c11w{background:#1a1d25;border-radius:10px;padding:10px 12px;color:#e9e7e2;min-width:0;display:grid;gap:6px}
.c11w h4{margin:0;font-size:14px}.c11w h4 span{font-weight:400;color:#a7a291;font-size:12px;margin-left:6px}
.c11w .pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.c11w figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0}
.c11w .big{width:100%;height:120px;object-fit:contain}
.c11w figcaption{font-size:11px;color:#a7a291;text-align:center}
.c11w .mounts{display:flex;gap:10px;align-items:center;justify-content:center}
.c11w .mounts span{width:34px;height:34px;border-radius:50%;background:#131724;border:2.5px solid #c9a54a;display:grid;place-items:center}
.c11w .mounts img{width:26px;height:26px;object-fit:contain}
.c11w .mounts .u img{width:22px;height:22px}
.c11w .mounts .u{border:0;background:none;width:auto}
.c11w p{margin:0;font-size:12px;color:#b9b4a6}
.c11all{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,88px),1fr));gap:8px;margin-top:10px}
.c11all figure{margin:0;background:#1a1d25;border-radius:8px;padding:6px;display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0}
.c11all img{width:68px;height:68px;object-fit:contain}
.c11all figcaption{font-size:10px;color:#a7a291;text-align:center;line-height:1.25}`;
  host.append(st);
}

function controls(host: HTMLElement): void {
  css(host);
  const box = document.createElement('div');
  box.className = 'stylebar';
  box.innerHTML = '<span>판 위 그림</span>';
  for (const [key, label, make] of MODES) {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(key === 'board'));
    b.onclick = () => {
      SET.sprites = make() as ThemeSet['sprites'];
      for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    box.append(b);
  }
  host.append(box);
}

/** 레벨 업 카드처럼: 카드 컷 셋씩 두 줄 */
function levelup(host: HTMLElement): void {
  const pick = (keys: string[]) => keys.map((k) => C11_SHOW.find((p) => p.style === k && p.card)).filter(Boolean) as C11Pic[];
  for (const row of [pick(['sumi', 'popart', 'glass']), pick(['noir', 'dancheong', 'blueprint'])]) {
    const g = document.createElement('div');
    g.className = 'lvl';
    for (const p of row) {
      const c = document.createElement('div');
      c.className = 'c';
      c.innerHTML = `<img${p.style === 'pixel' ? ' class="px"' : ''} src="${p.card!.src}" alt="${esc(p.name)}"><b>${esc(p.name)}</b><i>${esc(p.cat)} · ${esc(SN[p.style])}</i><p>${esc(ARMS[p.id]?.desc ?? p.desc)}</p>`;
      g.append(c);
    }
    host.append(g);
  }
}

function overview(host: HTMLElement): void {
  const g = document.createElement('div');
  g.className = 'c11all';
  for (const s of STYLES) {
    for (const p of C11_SHOW.filter((a) => a.style === s.key && a.card)) {
      const f = document.createElement('figure');
      f.innerHTML = `<img${s.key === 'pixel' ? ' class="px"' : ''} src="${p.card!.src}" alt=""><figcaption>${esc(p.name)}<br>${esc(s.name)}</figcaption>`;
      g.append(f);
    }
  }
  host.append(g);
}

function cards(key: string): (host: HTMLElement) => void {
  return (host) => {
    const grid = document.createElement('div');
    grid.className = 'c11grid';
    const px = key === 'pixel' ? ' class="px"' : '';
    for (const p of C11_SHOW.filter((a) => a.style === key)) {
      const b = p.board ?? p.card;
      const card = document.createElement('div');
      card.className = 'c11w';
      card.innerHTML = `<h4>${esc(p.name)}<span>${esc(p.cat)}</span></h4>
<div class="pair">${p.card ? `<figure><img class="big${key === 'pixel' ? ' px' : ''}" src="${p.card.src}" alt=""><figcaption>카드 컷 (레벨 업 · 도감)</figcaption></figure>` : ''}${p.board ? `<figure><img class="big${key === 'pixel' ? ' px' : ''}" src="${p.board.src}" alt=""><figcaption>판 컷 (받침 · 유닛)</figcaption></figure>` : ''}</div>
${b ? `<span class="mounts"><span><img${px} src="${b.src}" alt=""></span><span class="u"><img${px} src="${b.src}" alt=""></span><span class="u" style="transform:scaleX(-1)"><img${px} src="${b.src}" alt=""></span></span><figcaption>받침 28 · 걸어 다니는 유닛 22</figcaption>` : ''}
<p>${esc(ARMS[p.id]?.desc ?? p.desc)}</p>`;
      grid.append(card);
    }
    if (!grid.children.length) grid.innerHTML = '<p style="color:#8a8576">아직 굽는 중</p>';
    host.append(grid);
  };
}

const ids = (key: string): string[] => C11_SHOW.filter((a) => a.style === key && ARMS[a.id]).map((a) => a.id);
const MIXED = STYLES.map((s) => ids(s.key)[0]).filter(Boolean);
const MIXED2 = STYLES.map((s) => ids(s.key)[1]).filter(Boolean);

const board = (title: string, weapons: string[], desc: string, keep = 18): Scene => ({
  title, tag: '실제 판', weapons, keep, seconds: 20, desc, theme: SET, colors: true, toon: true, hpBars: true, mix: MIX,
});

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 보나',
    list: [
      '그림체 16종마다 "이 그림체는 이런 무기에" 를 보여 주는 대표 무기 넷. 무기 307 은 배정표대로 무기마다 그림체가 다르다 (갈래로 묶지 않음).',
      '게임에서 쓰는 꼴 두 가지: 카드 컷 (종이 · 도기 조각 · 후광 같은 받침 매체째) 은 레벨 업 카드 · 도감에, 판 컷 (받침 없이 대상만) 은 판 위 받침 28px 과 판을 걸어 다니는 유닛에.',
      '판 카드는 실제 게임이 돈다 (지금 무대 · 셀 연출 · 체력 바). 위 단추로 판 위 그림을 판 컷 · 카드 컷 · 지금 글리프로 바꿔 비교. 누르면 처음부터.',
    ],
    table: [['그림체', '이런 무기에', '알아보는 점'], ...STYLES.map((s) => [s.name, s.fits, s.look])],
    render: controls,
    scenes: [],
  },
  { id: 'levelup', title: '레벨 업 카드에서', lead: '카드 컷을 고르는 카드에 넣으면 (그림체가 달라도 카드 틀이 묶어 줌)', render: levelup, scenes: [] },
  { id: 'all', title: '한눈에', lead: '그림체 16 × 대표 무기 넷 (카드 컷)', render: overview, scenes: [] },
  {
    id: 'mixed',
    title: '섞어 보기 (실제 판)',
    lead: '그림체마다 하나씩 한 판에. 서로 달라도 한 게임처럼 보이는지, 받침 · 유닛이 읽히는지',
    scenes: [
      board('16 그림체 한 판 (첫째 무기)', MIXED, '그림체마다 대표 무기 첫째.', 24),
      board('16 그림체 한 판 (둘째 무기)', MIXED2, '그림체마다 대표 무기 둘째.', 24),
    ],
  },
  ...STYLES.map((s): Section => ({
    id: s.key,
    title: s.name,
    lead: `${s.fits} · ${s.look}`,
    render: cards(s.key),
    scenes: [board(`${s.name} 넷`, ids(s.key), `이런 무기에: ${s.fits}.`)],
  })),
];

const page: Page = {
  name: '그림체 16 · 실제 판',
  title: '그림체마다 어울리는 무기, 실제 판에서',
  lead: '그림체 16종마다 가장 잘 맞는 무기 넷을 Blender 로 구워, 카드 컷 (레벨 업 카드) 과 판 컷 (받침 · 유닛) 으로 실제 판에 세웠다.',
  sections,
};

mount(page);
