import { ARMS } from '../../../src/data/chaos';
import type { ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { C11_SHOW, type C11Pic } from './c11-data';
import { BOARD, CARD, MIX, PASS, SET, SN, STYLES } from './c11-common';

/**
 * c11 그림체 16종 × 대표 무기 넷, 실제 판에서 (12-05 유저: "늑대 · 드래곤 · 총으로만 돌리니 어떤 무기에 맞는 그림체인지 감이 안 잡힌다.
 * 잘 어울릴 무기로 다시, 그리고 실제 인게임에서 어떻게 보일지도 같이"). 배정표 docs/design/weapon-style-map.md,
 * 대표 무기 tools/art-refs/c11_page/showcase.json, 그림 docs/design/concept-art/c11 (카드 컷) · c11board (판 컷).
 */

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
  // 12-05 판 다듬기 (c11-pass): 유닛 안 비틀 · 돌 받침 · 박히는 낙하 · 그림체 연출. 나는 것 빠르기는 판마다 처음부터라 여기선 그대로
  const bar = document.createElement('div');
  bar.className = 'stylebar';
  bar.innerHTML = '<span>판 다듬기</span>';
  for (const [on, label] of [[true, '켬 (12-05)'], [false, '끔 (전)']] as const) {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(on));
    b.onclick = () => {
      SET.art = on ? PASS : undefined;
      for (const x of bar.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    bar.append(b);
  }
  host.append(bar);
}
SET.art = PASS;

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
