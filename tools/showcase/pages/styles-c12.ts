import { ARMS } from '../../../src/data/chaos';
import type { ThemeSet, ThemeSprite } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import type { C11Pic } from './c11-data';
import { C12_SHOW, C12_STYLES } from './c12-data';
import { C11_SHOW } from './c11-data';
import { BOARD, CARD, MIX, PASS, SET, SN, STAGE, STYLES, STYLE_OF, markCraft } from './c11-common';
import { sprites, type Art } from './themes-art';
import STYLE_MAP from '../../art-refs/c11_page/style-map.json';

/**
 * c12 새 그림체 9종 (12-05 유저: "무기가 300종 가까이니 16종이면 한 종류에 20개씩. 25개 정도로 늘리면 낫지 않을까" →
 * "추가로 해 볼 9종 디자인 뽑아서 그거부터 보자. 기존 16종이랑은 안 겹치게. 그리고 무기 선정도 제대로 해서").
 * 그림체마다 대표 무기 넷 (카드 컷 · 판 컷) + 실제 판 + 받아 올 무기 (어느 그림체에서 옮겨 오나) + 25종 섞어 보기.
 * 명세 tools/art-refs/c11_page/NEW_STYLES.md, 목록 showcase-c12.json, 데이터 gen_c12_data.py → c12-data.ts
 */

const toArt = (which: 'card' | 'board') => (pics: C11Pic[]): Art[] =>
  pics.filter((p) => ARMS[p.id] && p[which]).map((p) => {
    const im = p[which]!;
    return { id: p.id, cat: ARMS[p.id].cat, face: 1, w: im.w, h: im.h, src: im.src } as Art;
  });
const BOARD12 = markCraft(sprites('color', toArt('board')(C12_SHOW), 'c12board'));
const CARD12 = sprites('color', toArt('card')(C12_SHOW), 'c12card');
/** 16 + 9 판 컷 한 벌 (새 그림체가 같은 무기면 덮는다) */
const merge = (a: Map<string, ThemeSprite>, b: Map<string, ThemeSprite>) => new Map([...a, ...b]);
const STYLE12: ReadonlyMap<string, string> = new Map([...STYLE_OF, ...C12_SHOW.map((p) => [p.id, p.style] as [string, string])]);
const SET12: ThemeSet = { sprites: merge(BOARD, BOARD12), mount: SET.mount, unit: SET.unit, stage: STAGE, art: { ...PASS, styles: STYLE12 } };
const NAME: Record<string, string> = { ...SN, ...Object.fromEntries(C12_STYLES.map((s) => [s.key, s.name])) };

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

function css(host: HTMLElement): void {
  const st = document.createElement('style');
  st.textContent = `.stylebar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 0;font-size:14px}
.stylebar button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:3px 10px;font:inherit;cursor:pointer}
.stylebar button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:600}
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
.c11w .mounts span{width:34px;height:34px;border-radius:50%;background:#2a2622;border:2px solid #4a443d;display:grid;place-items:center}
.c11w .mounts img{width:26px;height:26px;object-fit:contain}
.c11w .mounts .u img{width:22px;height:22px}
.c11w .mounts .u{border:0;background:none;width:auto}
.c11w p{margin:0;font-size:12px;color:#b9b4a6}
.takes{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.takes span{font-size:12px;background:var(--card);border:1px solid var(--line);border-radius:999px;padding:2px 9px}
.takes span i{font-style:normal;color:var(--muted,#8a8576);margin-left:4px}
.takes span.s{border-color:var(--accent)}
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
  const modes: [string, () => Map<string, ThemeSprite>][] = [
    ['판 컷 (대상만)', () => merge(BOARD, BOARD12)],
    ['카드 컷 (받침째)', () => merge(CARD, CARD12)],
  ];
  modes.forEach(([label, make], i) => {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(i === 0));
    b.onclick = () => {
      SET12.sprites = make();
      for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    box.append(b);
  });
  host.append(box);
}

function levelup(host: HTMLElement): void {
  const pick = (keys: string[]) => keys.map((k) => C12_SHOW.find((p) => p.style === k && p.card)).filter(Boolean) as C11Pic[];
  for (const row of [pick(['stencil', 'palekh', 'deco']), pick(['natural', 'papercut', 'tapestry']), pick(['retrosf', 'norse', 'persian'])]) {
    if (!row.length) continue;
    const g = document.createElement('div');
    g.className = 'lvl';
    for (const p of row) {
      const c = document.createElement('div');
      c.className = 'c';
      c.innerHTML = `<img src="${p.card!.src}" alt="${esc(p.name)}"><b>${esc(p.name)}</b><i>${esc(p.cat)} · ${esc(NAME[p.style])}</i><p>${esc(ARMS[p.id]?.desc ?? p.desc)}</p>`;
      g.append(c);
    }
    host.append(g);
  }
}

function overview(host: HTMLElement): void {
  const g = document.createElement('div');
  g.className = 'c11all';
  for (const s of C12_STYLES) {
    for (const p of C12_SHOW.filter((a) => a.style === s.key && a.card)) {
      const f = document.createElement('figure');
      f.innerHTML = `<img src="${p.card!.src}" alt=""><figcaption>${esc(p.name)}<br>${esc(s.name)}</figcaption>`;
      g.append(f);
    }
  }
  if (!g.children.length) g.innerHTML = '<p style="color:#8a8576">아직 굽는 중</p>';
  host.append(g);
}

function cards(key: string): (host: HTMLElement) => void {
  return (host) => {
    const grid = document.createElement('div');
    grid.className = 'c11grid';
    for (const p of C12_SHOW.filter((a) => a.style === key)) {
      const b = p.board ?? p.card;
      const card = document.createElement('div');
      card.className = 'c11w';
      card.innerHTML = `<h4>${esc(p.name)}<span>${esc(p.cat)}</span></h4>
<div class="pair">${p.card ? `<figure><img class="big" src="${p.card.src}" alt=""><figcaption>카드 컷 (레벨 업 · 도감)</figcaption></figure>` : ''}${p.board ? `<figure><img class="big" src="${p.board.src}" alt=""><figcaption>판 컷 (받침 · 유닛)</figcaption></figure>` : ''}</div>
${b ? `<span class="mounts"><span><img src="${b.src}" alt=""></span><span class="u"><img src="${b.src}" alt=""></span><span class="u" style="transform:scaleX(-1)"><img src="${b.src}" alt=""></span></span><figcaption>받침 28 · 걸어 다니는 유닛 22</figcaption>` : ''}
<p>${esc(ARMS[p.id]?.desc ?? p.desc)}</p>`;
      grid.append(card);
    }
    if (!grid.children.length) grid.innerHTML = '<p style="color:#8a8576">아직 굽는 중</p>';
    host.append(grid);
    // 받아 올 무기 (샘플은 테두리)
    const s = C12_STYLES.find((x) => x.key === key)!;
    const shown = new Set(C12_SHOW.filter((a) => a.style === key).map((a) => a.id));
    const t = document.createElement('div');
    t.className = 'takes';
    t.innerHTML = `<b style="font-size:12px;width:100%">이 그림체로 옮길 무기 ${s.takes.length} (지금 그림체)</b>` +
      s.takes.map((w) => `<span${shown.has(w.id) ? ' class="s"' : ''}>${esc(w.name)}<i>${esc(NAME[w.from] ?? w.from)}</i></span>`).join('');
    host.append(t);
  };
}

const ids = (key: string): string[] => C12_SHOW.filter((a) => a.style === key && ARMS[a.id] && a.board).map((a) => a.id);
const ids11 = (key: string): string[] => C11_SHOW.filter((a) => a.style === key && ARMS[a.id]).map((a) => a.id);
const NEW1 = C12_STYLES.map((s) => ids(s.key)[0]).filter(Boolean);
const NEW2 = C12_STYLES.map((s) => ids(s.key)[1]).filter(Boolean);
const ALL25 = [...STYLES.map((s) => ids11(s.key)[1]), ...C12_STYLES.map((s) => ids(s.key)[2])].filter(Boolean);

const board = (title: string, weapons: string[], desc: string, keep = 18): Scene => ({
  title, tag: '실제 판', weapons, keep, seconds: 20, desc, theme: SET12, colors: true, toon: true, hpBars: true, mix: MIX,
});

/** 옮긴 뒤 그림체마다 무기 수 */
function counts(): string[][] {
  const moved = new Map<string, number>();
  const gained = new Map<string, number>();
  for (const s of C12_STYLES) for (const w of s.takes) ((moved.set(w.from, (moved.get(w.from) ?? 0) + 1)), gained.set(s.key, (gained.get(s.key) ?? 0) + 1));
  const total: Record<string, number> = {};
  for (const [, st] of STYLE_ALL) total[st] = (total[st] ?? 0) + 1;
  const rows = STYLES.map((s) => [s.name, String(total[s.key] ?? 0), String((total[s.key] ?? 0) - (moved.get(s.key) ?? 0))]);
  for (const s of C12_STYLES) rows.push([`${s.name} (새)`, '0', String(gained.get(s.key) ?? 0)]);
  return [['그림체', '지금', '옮긴 뒤'], ...rows];
}
/** 무기 307 의 지금 그림체 (배정표) */
const STYLE_ALL: [string, string][] = (STYLE_MAP as { id: string; style: string }[]).map((w) => [w.id, w.style]);

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 보나',
    list: [
      '기존 16종과 매체 · 문화권 · 색이 겹치지 않는 9종. 몰린 그림체 (픽셀 34 · 펜 32 · 팝아트 27 · 그리스 22 …) 에서 결이 덜 맞던 무기 무리를 받는다.',
      '그림체마다 "이 그림체는 이런 무기에" 대표 무기 넷: 카드 컷 (레벨 업 · 도감) 과 판 컷 (받침 28 · 유닛 22) + 실제 판.',
      '각 그림체 아래 "옮길 무기" 는 배정표를 다시 짤 때 이 그림체로 옮길 후보 (테두리 = 대표로 구운 것). 고른 그림체만 옮긴다.',
    ],
    table: [['새 그림체', '이런 무기에', '알아보는 점'], ...C12_STYLES.map((s) => [s.name, s.fits, s.look])],
    render: controls,
    scenes: [],
  },
  { id: 'counts', title: '옮기면 그림체마다 무기 수', lead: '9종을 다 넣으면 (후보대로 옮길 때). 한 그림체 평균 20 → 12', table: counts(), scenes: [] },
  { id: 'levelup', title: '레벨 업 카드에서', lead: '새 그림체 카드 컷을 고르는 카드에 넣으면', render: levelup, scenes: [] },
  { id: 'all', title: '한눈에', lead: '새 그림체 9 × 대표 무기 넷 (카드 컷)', render: overview, scenes: [] },
  {
    id: 'mixed',
    title: '섞어 보기 (실제 판)',
    lead: '새 9종 한 판, 그리고 기존 16 + 새 9 = 25종 한 판. 서로 달라도 한 게임처럼 보이는지',
    scenes: [
      board('새 9종 한 판 (첫째 무기)', NEW1, '새 그림체마다 대표 무기 첫째.', 20),
      board('새 9종 한 판 (둘째 무기)', NEW2, '새 그림체마다 대표 무기 둘째.', 20),
      board('25종 한 판', ALL25, '기존 16종 둘째 무기 + 새 9종 셋째 무기.', 28),
    ],
  },
  ...C12_STYLES.map((s): Section => ({
    id: s.key,
    title: s.name,
    lead: `${s.fits} · ${s.look}`,
    render: cards(s.key),
    scenes: ids(s.key).length ? [board(`${s.name} 넷`, ids(s.key), `이런 무기에: ${s.fits}.`)] : [],
  })),
];

const page: Page = {
  name: '새 그림체 9',
  title: '새 그림체 9종: 어울리는 무기 넷, 실제 판에서',
  lead: '기존 16종과 겹치지 않는 그림체 9종을 Blender 로 구웠다. 그림체마다 대표 무기 넷 + 옮겨 올 무기 후보. 고른 것만 배정표에 넣어 25종 안팎으로.',
  sections,
};

mount(page);
