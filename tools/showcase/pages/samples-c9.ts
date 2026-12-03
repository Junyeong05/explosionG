import { ARMS } from '../../../src/data/chaos';
import type { ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites } from './themes-art';
import { C9_AI, C9_BLENDER, C9_WEAPONS, type C9Art } from './c9-data';

/**
 * c9 제작 수단 비교 (12-03 유저: "샘플들 한번 뽑아볼까 … 유아틱 · 동글동글 별로 · 무기마다 그림체 차이는 좋음 · 갑자기 실사스러운 건 싫음").
 * 같은 무기 20개 (총 · 공중 · 돌격 · 소환수 다섯씩) 를 AI 이미지 생성과 Blender 3D 렌더로 만들어 같은 판에 세운다.
 * 브리프 docs/design/concept-art/c9/brief.md. 위 단추로 판 카드 전체의 그림을 바꾼다.
 */
const ai = new Map(C9_AI.map((a) => [a.id, a]));
const bl = new Map(C9_BLENDER.map((a) => [a.id, a]));
const MODES = [
  ['ai', 'AI 생성', () => sprites('color', C9_AI, 'c9ai')],
  ['blender', 'Blender 렌더', () => sprites('color', C9_BLENDER, 'c9bl')],
  ['glyph', '지금 게임 (글리프)', () => new Map()],
] as const;
/** 처음 보이는 그림: AI 가 아직 없으면 Blender */
const START = C9_AI.length ? 0 : 1;
const SET: ThemeSet = { sprites: MODES[START][2](), mount: 1.5, unit: 1.2 };

function controls(host: HTMLElement): void {
  const box = document.createElement('div');
  box.className = 'stylebar';
  box.innerHTML = '<span>판 위 그림</span>';
  for (const [key, label, make] of MODES) {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(key === MODES[START][0]));
    if (key === 'ai' && !C9_AI.length) b.disabled = true, b.title = 'AI 그림은 아직 받는 중';
    b.onclick = () => {
      SET.sprites = make();
      for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    box.append(b);
  }
  const st = document.createElement('style');
  st.textContent = `.stylebar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 0;font-size:14px}
.stylebar button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:3px 10px;font:inherit;cursor:pointer}
.stylebar button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:600}
.c9grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:10px;margin-top:10px}
.c9w{background:#1a1d25;border-radius:10px;padding:10px 12px;color:#e9e7e2;min-width:0}
.c9w h4{margin:0 0 6px;font-size:14px}
.c9w .pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.c9w figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0}
.c9w .big{width:100%;height:110px;object-fit:contain}
.c9w figcaption{font-size:11px;color:#a7a291}
.c9w .mounts{display:flex;gap:8px;align-items:center;justify-content:center}
.c9w .mounts span{width:34px;height:34px;border-radius:50%;background:#131724;border:2.5px solid #f0b44c;display:grid;place-items:center}
.c9w .mounts img{width:26px;height:26px;object-fit:contain}
.c9w .tiny img{width:20px;height:20px;object-fit:contain}
.c9w .miss{height:110px;display:grid;place-items:center;font-size:12px;color:#6f6b60}`;
  host.append(st, box);
}

function pair(cat: string): (host: HTMLElement) => void {
  return (host) => {
    const grid = document.createElement('div');
    grid.className = 'c9grid';
    for (const [id, c, name] of C9_WEAPONS) {
      if (c !== cat) continue;
      const card = document.createElement('div');
      card.className = 'c9w';
      card.innerHTML = `<h4>${name}</h4>`;
      const row = document.createElement('div');
      row.className = 'pair';
      for (const [label, m] of [['AI 생성', ai], ['Blender 렌더', bl]] as const) {
        const a: C9Art | undefined = m.get(id);
        const f = document.createElement('figure');
        f.innerHTML = a
          ? `<img class="big" src="${a.src}" alt="${name} ${label}"><span class="mounts"><span><img src="${a.src}" alt=""></span><span class="tiny"><img src="${a.src}" alt=""></span></span><figcaption>${label} · 128 · 받침 28 · 20</figcaption>`
          : `<div class="miss">아직 없음</div><figcaption>${label}</figcaption>`;
        row.append(f);
      }
      card.append(row);
      grid.append(card);
    }
    host.append(grid);
  };
}

const CATS: [string, string, string][] = [
  ['gun', '총', '옆모습 · 총구 오른쪽. 산탄총 (서부 목판) · 저격총 (군용) · 미니건 (디젤펑크) · 로켓 런처 (포스터 평면) · 석궁 (중세 사본)'],
  ['air', '공중', '폭격기 (40년대 디젤펑크) · 위성 레이저 (레트로 SF) · 화산 (다크 판타지) · 독수리 (우키요에) · 닻 낙하 (해양 동판화)'],
  ['charge', '돌격', '기사단 (다크 판타지 잉크) · 코뿔소 (페인터리) · 폭주 기관차 (스팀펑크) · 폭주족 (거친 코믹) · 불도저 (중장비)'],
  ['summon', '소환수', '전투 로봇 (셀 메카) · 전투 곰 (북유럽 목판) · 늑대 무리 (수묵) · 강철 게 (스팀펑크) · 파쇄 골렘 (로우폴리)'],
];

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 보나',
    list: [
      '같은 무기 20개 (갈래 넷 × 다섯) 를 두 가지 수단으로 만들었다: AI 이미지 생성 (OpenAI) 과 Blender 3D 렌더 (툰 셰이딩 + 외곽선). 이번에 고를 것은 화풍이 아니라 만드는 수단이다.',
      '공통 규칙: 물건 하나가 칸을 채움 · 어른 비례에 각진 덩어리 (유아틱 · 동글동글 없이) · 실사 대신 끊어진 3단 명암과 닫힌 어두운 외곽선 · 빛은 왼쪽 위 · 판보다 밝은 면. 그림체 맛은 무기마다 조금씩 다르게 (목판 · 군용 · 디젤펑크 · 우키요에 · 수묵 · 로우폴리 …).',
      '아래 판 카드는 실제 게임이 돈다 (누르면 처음부터). 위 단추로 AI · Blender · 지금 게임(글리프)을 바꾸면 모든 판의 받침과 판 위 유닛 그림이 바뀐다. 갈래마다 위에 두 수단을 128 · 받침 28 · 20px 로 나란히.',
    ],
    render: controls,
    scenes: [],
  },
  ...CATS.map(([cat, title, lead]): Section => ({
    id: cat,
    title,
    lead,
    render: pair(cat),
    scenes: [
      {
        title: `${title} 다섯`,
        tag: '실제 판',
        weapons: C9_WEAPONS.filter(([, c]) => c === cat).map(([id]) => id).filter((id) => ARMS[id]),
        keep: 16,
        seconds: 20,
        desc: lead,
        theme: SET,
        colors: true,
      } satisfies Scene,
    ],
  })),
];

const page: Page = {
  name: '제작 수단 비교',
  title: '같은 무기 20개 — AI 생성 vs Blender 렌더',
  lead: '총 · 공중 · 돌격 · 소환수에서 다섯씩, 같은 무기를 두 수단으로 만들어 진짜 게임 판에 세웠다. 위 단추로 판 위 그림을 바꿔 본다.',
  sections,
};

mount(page);
