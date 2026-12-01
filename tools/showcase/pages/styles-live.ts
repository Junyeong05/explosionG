import { ARMS } from '../../../src/data/chaos';
import type { ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites } from './themes-art';
import { STYLE_ART, STYLE_GROUPS, STYLE_PICKS } from './styles-data';

/**
 * 화풍별 실제 게임 샘플 (12-01 유저: "샘플들로 각각 테마에서 5개 정도씩 실제 게임에서 어떻게 나올지 샘플 뽑아 볼래").
 * 무기 그림체 배정(화풍 34)에서 화풍마다 무기 다섯쯤을 그 화풍으로 그려 실제 게임에 끼웠다. 그림만 바뀌고 규칙 · 적 · 폭발은 지금 게임 그대로.
 */
const art = new Map(STYLE_ART.map((a) => [a.id, a]));
/** 모든 카드가 같은 묶음을 본다: 위 단추로 테두리를 바꾸면 sprites 만 갈아 끼운다 */
const SET: ThemeSet = { sprites: sprites('color', STYLE_ART, 'styles'), mount: 1.5, unit: 1.2 };

function controls(host: HTMLElement): void {
  const box = document.createElement('div');
  box.className = 'stylebar';
  box.innerHTML = '<span>그림 둘레</span>';
  for (const [mode, label] of [['color', '테두리 없음'], ['light', '밝은 테두리'], ['dark', '어두운 테두리']] as const) {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(mode === 'color'));
    b.onclick = () => {
      SET.sprites = sprites(mode, STYLE_ART, 'styles');
      for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    box.append(b);
  }
  const st = document.createElement('style');
  st.textContent = `.stylebar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 0;font-size:14px}
.stylebar button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:3px 10px;font:inherit;cursor:pointer}
.stylebar button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:600}
.closeups{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin-top:10px}
.closeup{background:#07080d;border-radius:10px;padding:10px 12px;color:#e9e7e2;min-width:0}
.closeup h4{margin:0 0 2px;font-size:14px}.closeup p{margin:0;font-size:12px;color:#a7a291}
.closeup .row{display:flex;flex-wrap:wrap;gap:10px 14px;margin-top:8px}
.closeup figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:3px;width:64px}
.closeup img{height:56px;max-width:64px;object-fit:contain}
.closeup figcaption{font-size:11px;line-height:1.2;text-align:center;color:#d6d2c6;word-break:keep-all}
.closeup .re{color:#8f8a7c}`;
  host.append(st, box);
}

/** 가까이 본 그림: 화풍마다 검은 판 위에 56px (도감 크기) */
function closeUps(slugs: string[]): (host: HTMLElement) => void {
  return (host) => {
    const grid = document.createElement('div');
    grid.className = 'closeups';
    for (const slug of slugs) {
      const s = STYLE_PICKS.find((x) => x.slug === slug)!;
      const card = document.createElement('div');
      card.className = 'closeup';
      const h = document.createElement('h4');
      h.textContent = `${s.name} · ${s.theme}`;
      const p = document.createElement('p');
      p.textContent = s.how;
      const row = document.createElement('div');
      row.className = 'row';
      for (const id of s.ids) {
        const a = art.get(id)!;
        const f = document.createElement('figure');
        const img = document.createElement('img');
        img.src = a.src;
        img.alt = a.name;
        const c = document.createElement('figcaption');
        c.textContent = a.name;
        if (a.reused) c.className = 're';
        f.append(img, c);
        row.append(f);
      }
      card.append(h, p, row);
      grid.append(card);
    }
    host.append(grid);
  };
}

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 보나',
    list: [
      `무기 그림체 배정(화풍 34가지)에서 화풍마다 무기 다섯쯤을 그 화풍으로 그려 실제 게임에 끼웠다 (그림 ${STYLE_ART.length}개, 그중 ${STYLE_ART.filter((a) => a.reused).length}개는 지난 테마 시안 그림을 다시 씀 · 흐린 이름).`,
      '그림만 바뀐다. 규칙 · 적 · 폭발 · 바탕은 지금 게임 그대로, 무기 고유 색 켬. 받침 그림은 ×1.5 (28px).',
      '그림이 보이는 자리: 받침 위 무기 · 벽에서 겨누는 총 · 걸어가고 달리는 소환수 · 돌격 · 던져서 도는 것 · 회전체 · 정령. 포탄 · 빛줄기 · 장판 · 주문 연출은 지금 그대로라 그 무기들은 받침에만 보인다.',
      '갈래마다 위에는 가까이 본 그림(도감 크기), 아래에는 실제 판 카드. 페인터리 3D 는 무기가 모두 손공격(판 위 자리가 없음)이라 가까이 본 그림만.',
    ],
    render: controls,
    scenes: [],
  },
  ...STYLE_GROUPS.map(([gid, gname, glead]): Section => {
    const picks = STYLE_PICKS.filter((s) => s.group === gid);
    return {
      id: gid,
      title: gname,
      lead: glead,
      render: closeUps(picks.map((s) => s.slug)),
      scenes: picks
        .filter((s) => s.ids.some((id) => ARMS[id] && ARMS[id].cat !== 'hand'))
        .map((s): Scene => ({
          title: s.name,
          tag: s.theme,
          weapons: s.ids.filter((id) => ARMS[id]),
          keep: 16,
          seconds: 20,
          desc: `판 위 ${s.fit[0]} · 카드 ${s.fit[1]}. ${s.line}`,
          theme: SET,
          colors: true,
        })),
    };
  }),
];

const page: Page = {
  name: '화풍별 실제 게임',
  title: '화풍 34가지 — 무기 다섯씩 실제 게임에서',
  lead: '화풍마다 그 화풍으로 그린 무기를 진짜 게임 판에 세웠다. 카드마다 실제 게임이 돈다 (누르면 처음부터). 위 단추로 그림 둘레 테두리를 바꿔 볼 수 있다.',
  sections,
};

mount(page);
