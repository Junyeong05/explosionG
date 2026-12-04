import { ARMS } from '../../../src/data/chaos';
import type { EnemyKind } from '../../../src/data/enemies';
import type { EnemySprite, StageArt, ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites, type Art } from './themes-art';
import { C10_ART, C10_BEFORE, type C10Pic } from './c10-data';
import { C9_STAGE, type StagePic } from './c9-stage-data';

/**
 * c10 갈래별 그림체 (12-04 유저: "무기들 각각 어떤 컨셉으로 이어 줄지 정해 보고, 샘플들로도 3개 정도씩,
 * 확실하게 저런 그림체들이 구별되게"). 방향 고르기 https://claude.ai/artifact/XsEj38iKV2pQKwjizgHZLH 에서 좋음 9.
 * 갈래 → 그림체 표 docs/design/weapon-styles.md, 그림 docs/design/concept-art/c10/<그림체>/, 키트 tools/art-refs/c9_blender/style_<키>.py.
 */

interface StyleDef { key: string; name: string; cats: string; refs: string; look: string }
const STYLES: StyleDef[] = [
  { key: 'ink', name: '코믹 잉크 셀', cats: '총 · 음파', refs: 'Borderlands 3 · Ravenswatch', look: '굵은 검은 먹선 + 안쪽 윤곽선, 그늘은 손 해칭, 두세 단 색면. 낡고 거친 만화 컷.' },
  { key: 'mech', name: '메카 · 택티컬', cats: '포탑 · 광선 · 방벽', refs: 'Mechabellum · Into the Breach', look: '패널 선 · 경고 줄무늬 · 번호, 차가운 쇠 색에 신호색 하나. 무겁고 진지한 군용 장비.' },
  { key: 'lowpoly', name: '각진 로우폴리', cats: '돌격 · 공중', refs: 'Deep Rock Galactic · Risk of Rain 2', look: '면마다 한 색인 각진 덩어리, 질감 · 해칭 없이 빛 단계만. 깔끔한 요즘 게임 모델.' },
  { key: 'gothic', name: '다크 고딕', cats: '소환', refs: 'Darkest Dungeon II · Hades II', look: '검은 그림자가 형태 절반을 먹고 색은 두세 개, 핏빛 · 불씨 하나. 무섭고 무거운 짐승 · 병사.' },
  { key: 'mini', name: '미니어처 · 디오라마', cats: '함정 · 투척', refs: 'Bad North · Thronefall', look: '색칠한 탁상 모형: 무광 부드러운 명암, 틈 그늘, 작은 받침대. 차분하고 정돈된.' },
  { key: 'paint', name: '핸드페인트 (Ori 결)', cats: '장판', refs: 'Ori · Sea of Thieves', look: '붓 자국으로 번지는 명암, 빛나는 속과 둥근 번짐, 검은 선 없이 빛 테. 따뜻한 빛 · 차가운 그늘.' },
  { key: 'pixel', name: '3D → 픽셀', cats: '떼', refs: 'Enter the Gungeon · Nuclear Throne', look: '3D 를 작게 찍어 진짜 픽셀로: 적은 색, 1px 외곽선, 뭉개지지 않는 점. 판 위 18~24px 에서 가장 또렷.' },
  { key: 'print', name: '판화 · 1비트', cats: '마법', refs: 'Obra Dinn · Pentiment', look: '먹선과 점 · 해칭만, 종이 바탕에 색 하나. 오래된 주문서의 삽화.' },
  { key: 'anime', name: '애니 셀', cats: '정령 · 회전체', refs: 'Guilty Gear -Strive- · Hi-Fi RUSH', look: '날카로운 두 단 셀, 색 있는 선, 쇠 · 머리의 반짝 줄, 그늘 쪽 테두리 빛. 날렵하고 멋있게.' },
];

const art = (pics: C10Pic[]): Art[] =>
  pics.filter((p) => ARMS[p.id]).map((p) => ({ id: p.id, cat: ARMS[p.id].cat, face: 1, w: p.w, h: p.h, src: p.src }) as Art);
const NEW = sprites('color', art(C10_ART), 'c10');
for (const p of C10_ART) if (p.style === 'pixel') { const sp = NEW.get(p.id); if (sp) sp.pixel = true; }
const OLD = sprites('color', art(C10_BEFORE), 'c10old');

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
// 게임에 지금 켜진 무대 (전부: 생물 적 + bg_full)
const STAGE: StageArt = { key: 'full', bg: img(C9_STAGE.bg.full), enemies: enemySet(C9_STAGE.beast), scale: 1.3, sway: true };
const MIX: [EnemyKind, number][] = [
  ['normal', 40], ['armored', 12], ['rusher', 12], ['explosive', 12], ['shielded', 10], ['splitter', 8], ['splitling', 6],
];
const SET: ThemeSet = { sprites: NEW, mount: 1.5, unit: 1.2, stage: STAGE };

const MODES: [string, string, () => Map<string, unknown>][] = [
  ['new', '새 그림체 (c10)', () => NEW],
  ['old', '지금 (c9 셀)', () => OLD],
  ['glyph', '글리프', () => new Map()],
];

function controls(host: HTMLElement): void {
  const box = document.createElement('div');
  box.className = 'stylebar';
  box.innerHTML = '<span>판 위 그림</span>';
  for (const [key, label, make] of MODES) {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(key === 'new'));
    b.onclick = () => {
      SET.sprites = make() as ThemeSet['sprites'];
      for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    box.append(b);
  }
  const st = document.createElement('style');
  st.textContent = `.stylebar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 0;font-size:14px}
.stylebar button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:3px 10px;font:inherit;cursor:pointer}
.stylebar button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:600}
.c10grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:10px;margin-top:10px}
.c10w{background:#1a1d25;border-radius:10px;padding:10px 12px;color:#e9e7e2;min-width:0;display:grid;gap:6px}
.c10w h4{margin:0;font-size:14px}
.c10w .pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.c10w .pair.one{grid-template-columns:1fr}
.c10w figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0}
.c10w .big{width:100%;height:120px;object-fit:contain}
.c10w .px{image-rendering:pixelated}
.c10w figcaption{font-size:11px;color:#a7a291;text-align:center}
.c10w .mounts{display:flex;gap:8px;align-items:center;justify-content:center}
.c10w .mounts span{width:34px;height:34px;border-radius:50%;background:#131724;border:2.5px solid #c9a54a;display:grid;place-items:center}
.c10w .mounts img{width:26px;height:26px;object-fit:contain}
.c10w .tiny img{width:20px;height:20px;object-fit:contain}
.c10all{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,96px),1fr));gap:8px;margin-top:10px}
.c10all figure{margin:0;background:#1a1d25;border-radius:8px;padding:6px;display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0}
.c10all img{width:72px;height:72px;object-fit:contain}
.c10all figcaption{font-size:10px;color:#a7a291;text-align:center}`;
  host.append(st, box);
}

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const fig = (p: C10Pic, label: string, px: boolean): string =>
  `<figure><img class="big${px ? ' px' : ''}" src="${p.src}" alt="${esc(label)}"><span class="mounts"><span><img${px ? ' class="px"' : ''} src="${p.src}" alt=""></span><span class="tiny"><img${px ? ' class="px"' : ''} src="${p.src}" alt=""></span></span><figcaption>${esc(label)} · 128 · 받침 28 · 20</figcaption></figure>`;

function cards(key: string): (host: HTMLElement) => void {
  return (host) => {
    const grid = document.createElement('div');
    grid.className = 'c10grid';
    for (const p of C10_ART.filter((a) => a.style === key)) {
      const name = ARMS[p.id]?.name ?? p.id;
      const before = C10_BEFORE.find((b) => b.id === p.id);
      const card = document.createElement('div');
      card.className = 'c10w';
      card.innerHTML = `<h4>${esc(name)}</h4><div class="pair${before ? '' : ' one'}">${fig(p, '새 그림체', key === 'pixel')}${before ? fig(before, '지금 (c9)', false) : ''}</div>`;
      grid.append(card);
    }
    if (!grid.children.length) grid.innerHTML = '<p style="color:#8a8576">아직 굽는 중</p>';
    host.append(grid);
  };
}

/** 27장 한눈에 (그림체 순서) */
function overview(host: HTMLElement): void {
  const g = document.createElement('div');
  g.className = 'c10all';
  for (const s of STYLES) {
    for (const p of C10_ART.filter((a) => a.style === s.key)) {
      const f = document.createElement('figure');
      f.innerHTML = `<img${s.key === 'pixel' ? ' style="image-rendering:pixelated"' : ''} src="${p.src}" alt=""><figcaption>${esc(s.name)}<br>${esc(ARMS[p.id]?.name ?? p.id)}</figcaption>`;
      g.append(f);
    }
  }
  host.append(g);
}

const ids = (key: string): string[] => C10_ART.filter((a) => a.style === key && ARMS[a.id]).map((a) => a.id);
// 섞어 보기: 그림체마다 하나씩 (같은 판에서 한 게임처럼 보이나)
const MIXED = STYLES.map((s) => ids(s.key)[0]).filter(Boolean);

const board = (title: string, weapons: string[], desc: string, keep = 18): Scene => ({
  title, tag: '실제 판', weapons, keep, seconds: 20, desc, theme: SET, colors: true, toon: true, hpBars: true, mix: MIX,
});

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 보나',
    list: [
      '방향 고르기에서 좋음 9 를 갈래에 하나씩 이었다. 한 그림체 안의 무기는 선 · 색 규칙 · 빛 · 마감이 같아 한 가족처럼, 그림체끼리는 한눈에 구별되게.',
      '같이 가져가는 것: 유아틱 금지 (큰 머리 · 동그란 눈 · 볼터치 없음) · 실사 금지 · 어두운 판에서 떠 보이는 밝은 테 · 받침 28px 에서 읽히는 실루엣 · 네온 없는 채도.',
      '판 카드는 실제 게임이 돈다 (지금 게임과 같은 무대 · 셀 연출 · 체력 바). 위 단추로 판 위 그림을 새 그림체 · 지금 (c9) · 글리프로 바꾼다. 누르면 처음부터.',
    ],
    table: [['갈래', '그림체'], ...STYLES.map((s) => [s.cats, `${s.name} (${s.refs})`]), ['손 · 강화', '받침이 없어 그림 없음']],
    render: controls,
    scenes: [],
  },
  { id: 'all', title: '한눈에', lead: '그림체 아홉 × 셋', render: overview, scenes: [] },
  {
    id: 'mixed',
    title: '섞어 보기',
    lead: '그림체마다 하나씩 한 판에. 서로 달라도 한 게임처럼 보이는지',
    scenes: [board('아홉 그림체 한 판', MIXED, '그림체마다 첫 샘플 하나씩.', 24)],
  },
  ...STYLES.map((s): Section => ({
    id: s.key,
    title: s.name,
    lead: `${s.cats} · ${s.look}`,
    render: cards(s.key),
    scenes: [board(`${s.name} 셋`, ids(s.key), `${s.cats} 갈래에 쓸 결. 참고: ${s.refs}.`)],
  })),
];

const page: Page = {
  name: '갈래별 그림체',
  title: '무기 갈래마다 다른 그림체',
  lead: '고른 방향 아홉을 갈래에 이어, 그림체마다 무기 셋을 Blender 로 구워 실제 판에 세웠다.',
  sections,
};

mount(page);
