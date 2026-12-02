import { ARMS } from '../../../src/data/chaos';
import type { ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites } from './themes-art';
import { STYLE_ART, STYLE_GROUPS, STYLE_PICKS, type StyleArt } from './styles-data';
import { STYLE_ART2 } from './styles-data2';
import { GAME_HOW } from './styles-game';

/**
 * 화풍별 실제 게임 샘플.
 * v1 (12-01 유저: "샘플들로 각각 테마에서 5개 정도씩 실제 게임에서 어떻게 나올지"): 화풍 34 마다 무기 다섯쯤을 그 화풍으로 그려 끼움.
 * v2 (12-01 유저: "게임에서 쓸 법한 느낌의 비주얼이 아니다, 계속 디벨롭하면서 게임에 적합하게 제대로"): 같은 무기를 게임 에셋 문법으로 다시
 * (docs/design/concept-art/c8/brief.md). 위 단추로 전/지금을 바꾸면 모든 카드의 그림이 바뀐다. 규칙 · 적 · 폭발은 지금 게임 그대로.
 */
const v1 = new Map(STYLE_ART.map((a) => [a.id, a]));
const v2 = new Map(STYLE_ART2.map((a) => [a.id, a]));
/** v2 가 아직 없는 무기는 v1 그대로 (전부 그려지면 이 줄은 아무것도 하지 않는다) */
const NOW: StyleArt[] = STYLE_ART.map((a) => v2.get(a.id) ?? a);
const SET: ThemeSet = { sprites: sprites('color', NOW, 'styles2'), mount: 1.5, unit: 1.2 };

function controls(host: HTMLElement): void {
  const box = document.createElement('div');
  box.className = 'stylebar';
  box.innerHTML = '<span>그림</span>';
  for (const [key, label] of [['v2', '지금 (게임 에셋)'], ['v1', '전 (v1)']] as const) {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(key === 'v2'));
    b.onclick = () => {
      SET.sprites = key === 'v2' ? sprites('color', NOW, 'styles2') : sprites('color', STYLE_ART, 'styles');
      for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    box.append(b);
  }
  const st = document.createElement('style');
  st.textContent = `.stylebar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 0;font-size:14px}
.stylebar button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:3px 10px;font:inherit;cursor:pointer}
.stylebar button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:600}
.closeups{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:10px;margin-top:10px}
.closeup{background:#1a1d25;border-radius:10px;padding:10px 12px;color:#e9e7e2;min-width:0}
.closeup h4{margin:0 0 2px;font-size:14px}.closeup p{margin:0;font-size:12px;color:#a7a291}
.closeup .lab{font-size:11px;color:#8f8a7c;margin-top:8px}
.closeup .row{display:flex;flex-wrap:wrap;gap:8px 12px;margin-top:4px}
.closeup figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:3px;width:64px}
.closeup img{height:60px;max-width:64px;object-fit:contain}
.closeup .old figure{width:44px}.closeup .old img{height:34px;max-width:44px;opacity:.85}
.closeup .mounts{display:flex;gap:6px;margin-top:6px}
.closeup .mounts span{width:34px;height:34px;border-radius:50%;background:#131724;border:2.5px solid #00ccee;display:grid;place-items:center}
.closeup .mounts img{width:26px;height:26px;object-fit:contain}
.closeup figcaption{font-size:11px;line-height:1.2;text-align:center;color:#d6d2c6;word-break:keep-all}`;
  host.append(st, box);
}

/** 가까이 본 그림: 화풍마다 지금(64px) · 받침 실제 크기(28px, 고유 색 고리) · 전(34px) */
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
      p.textContent = GAME_HOW[slug] ?? s.how;
      const row = (label: string, cls: string, pick: (id: string) => StyleArt | undefined, names: boolean): HTMLElement[] => {
        const lab = document.createElement('div');
        lab.className = 'lab';
        lab.textContent = label;
        const r = document.createElement('div');
        r.className = `row ${cls}`;
        for (const id of s.ids) {
          const a = pick(id);
          if (!a) continue;
          const f = document.createElement('figure');
          const img = document.createElement('img');
          img.src = a.src;
          img.alt = a.name;
          f.append(img);
          if (names) {
            const c = document.createElement('figcaption');
            c.textContent = a.name;
            f.append(c);
          }
          r.append(f);
        }
        return [lab, r];
      };
      const mounts = document.createElement('div');
      mounts.className = 'mounts';
      for (const id of s.ids) {
        const a = v2.get(id) ?? v1.get(id);
        if (!a) continue;
        const sp = document.createElement('span');
        const img = document.createElement('img');
        img.src = a.src;
        img.alt = '';
        sp.append(img);
        mounts.append(sp);
      }
      const mlab = document.createElement('div');
      mlab.className = 'lab';
      mlab.textContent = '받침 실제 크기 (판 위 28px)';
      card.append(h, p, ...row(v2.has(s.ids[0]) ? '지금' : '지금 (아직 v1)', 'now', (id) => v2.get(id) ?? v1.get(id), true), mlab, mounts, ...row('전 (v1)', 'old', (id) => v1.get(id), false));
      grid.append(card);
    }
    host.append(grid);
  };
}

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇이 바뀌었나',
    list: [
      'v1 이 게임 같지 않았던 이유: 삽화를 그렸다 (눈사태 = 산비탈, 해일 = 파도 풍경) · 미술 화풍을 그대로 옮겨 판 위 28px 에서 얼룩이 됐다 · 시점 · 빛 · 외곽선이 그림마다 달랐다 · 어두운 그림이 판에 묻혔다 · 매끈한 클립아트 느낌.',
      'v2 게임 에셋 문법 (모든 화풍 공통): 물건 하나가 상자를 꽉 채움 · 24px 그림자로도 무엇인지 · 닫힌 외곽선 한 굵기 · 빛은 왼쪽 위, 끊어진 3단 명암 · 판보다 확실히 밝은 면과 밝은 테 · 시점은 쓰임대로 (총은 옆 · 걷는 것은 오른쪽 · 회전체는 위 · 받침에만 놓이는 건 3/4).',
      '화풍은 그 문법 안에서: 그 화풍을 실제로 쓰는 게임의 에셋처럼 (유화 → 다키스트 던전 아이콘, 우키요에 → 오카미, 셀 → 하이파이 러시, 탑 → 킹덤 러시 …). 화풍마다 카드 위 한 줄이 옮기는 법.',
      '그린 쪽이 매 바퀴 실제 크기 점검판(그림자 24 · 받침 28 · 판 위 40 · 도감 72 · 카드 128 + 잰 값)을 보고 고쳐 다시 그렸다 (화풍마다 2~6바퀴, 시범 넷으로 문법을 먼저 다듬은 뒤 나머지 30). 162장 모두 마지막 점검에서 경고 없음. 위 단추로 전/지금을 바꾸면 아래 모든 판 카드의 그림이 바뀐다.',
      '본 것: 판 위 28px 에서는 붓 면 · 해칭 · 물감 번짐 같은 질감이 거의 사라지고, 화풍은 실루엣 · 색 · 외곽선 성격으로 갈린다. 픽셀 넷 · 실루엣 · 플랫 기하 · 로우폴리 · 우키요에 · 수채 · 홀로우 나이트 · 판화는 작게도 확실히 다르고, 외곽선 카툰 계열(코믹 페인터리 · 셀 · 다크 판타지 · 스팀펑크 · 뫼비우스 · 플래시 …)은 서로 비슷해진다. 유화 · 수채 · 판화의 손맛은 카드 · 도감 크기에서 산다.',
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
          desc: GAME_HOW[s.slug] ?? s.line,
          theme: SET,
          colors: true,
        })),
    };
  }),
];

const page: Page = {
  name: '화풍별 실제 게임',
  title: '화풍 34가지 — 게임 에셋으로 다시',
  lead: '화풍마다 무기 다섯쯤을 게임 에셋 문법으로 다시 그려 진짜 게임 판에 세웠다. 카드마다 실제 게임이 돈다 (누르면 처음부터). 위 단추로 전(v1)과 지금을 바꿔 본다.',
  sections,
};

mount(page);
