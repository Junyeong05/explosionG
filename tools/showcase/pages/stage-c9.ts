import { ARMS } from '../../../src/data/chaos';
import type { EnemyKind } from '../../../src/data/enemies';
import type { EnemySprite, StageArt, ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites } from './themes-art';
import { C9_BLENDER, C9_WEAPONS } from './c9-data';
import { C9_STAGE, type StagePic } from './c9-stage-data';

/**
 * c9 무대 (12-03 유저: "배경이랑 적군들 그리고 기본 베이스 화면들도 … 지금 디자인들의 느낌이랑 괴리감이 느껴지지 않게.
 * 배경은 그냥 격자에 적들은 좀 그냥 네모네모 … 아니면 오히려 그런 느낌이 좀 더 잡다하게 섞인 그거에서 전투느낌이 살라나?").
 * 무기는 Blender 렌더 그대로 두고, 판 · 적 · 방어선 · 받침 칸만 넷으로: 지금 · 바닥만 · 중간 (다듬은 도형) · 전부 (생물).
 * 그림 docs/design/concept-art/c9/stage/, 렌더러 자리 ThemeSet.stage (src/render/themeSprites.ts).
 */

const WEAPONS = sprites('color', C9_BLENDER, 'c9bl');

function img(p: StagePic | undefined): HTMLImageElement | null {
  if (!p) return null;
  const i = new Image();
  i.src = p.src;
  return i;
}

/** 종류별 그림 + 흰 실루엣 (맞을 때) */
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

const BG_MID = img(C9_STAGE.bg.mid);
const BG_FULL = img(C9_STAGE.bg.full);
const TOK = enemySet(C9_STAGE.tok);
const BEAST = enemySet(C9_STAGE.beast);

const LOOKS: [string, string, StageArt | undefined][] = [
  ['now', '지금 (격자 · 도형)', undefined],
  ['floor', '바닥만 (도형 그대로)', { key: 'floor', bg: BG_MID }],
  ['mid', '중간 (다듬은 도형)', { key: 'mid', bg: BG_MID, enemies: TOK, scale: 1.12 }],
  ['full', '전부 (생물)', { key: 'full', bg: BG_FULL, enemies: BEAST, scale: 1.3, sway: true }],
];

const MIX: [EnemyKind, number][] = [
  ['normal', 40], ['armored', 12], ['rusher', 12], ['explosive', 12], ['shielded', 10], ['splitter', 8], ['splitling', 6],
];

const set = (stage: StageArt | undefined): ThemeSet => ({ sprites: WEAPONS, mount: 1.5, unit: 1.2, stage });
/** 위 단추로 바꾸는 판 (갈래별 카드) */
const SHARED = set(LOOKS[3][2]);

function controls(host: HTMLElement): void {
  const box = document.createElement('div');
  box.className = 'stylebar';
  box.innerHTML = '<span>갈래별 판</span>';
  for (const [key, label, stage] of LOOKS) {
    const b = document.createElement('button');
    b.textContent = label;
    b.setAttribute('aria-pressed', String(key === 'full'));
    b.onclick = () => {
      SHARED.stage = stage;
      for (const x of box.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    box.append(b);
  }
  const st = document.createElement('style');
  st.textContent = `.stylebar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 0;font-size:14px}
.stylebar button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:3px 10px;font:inherit;cursor:pointer}
.stylebar button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:600}
.roster{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,150px),1fr));gap:8px;margin-top:10px}
.roster figure{margin:0;border-radius:10px;padding:8px;background:#1a1d25 center/cover;display:flex;flex-direction:column;align-items:center;gap:6px;min-width:0}
.roster .row{display:flex;gap:10px;align-items:center;justify-content:center;min-height:64px}
.roster img{object-fit:contain}
.roster figcaption{font-size:11px;color:#c9c4b4;text-align:center}`;
  host.append(st, box);
}

const KINDS: [string, string, number][] = [
  ['normal', '일반 · 빨강 네모', 11], ['explosive', '폭발형 · 주황 팔각 · 점', 12], ['rusher', '돌격형 · 노랑 세모', 9],
  ['armored', '장갑 · 파랑 네모 · 두꺼운 테', 13], ['shielded', '보호막 · 청록 마름모 · 고리', 12], ['splitter', '분열 · 보라 육각', 14],
  ['splitling', '분열체 · 연보라 작은 세모', 7], ['boss', '보스', 30],
];

/** 적 도감: 토큰 · 생물을 128 과 실제 크기 (반지름 × 2 × 배율) 로, 그 결 바닥 위에 */
function roster(host: HTMLElement): void {
  const box = document.createElement('div');
  box.className = 'roster';
  for (const [kind, name, r] of KINDS) {
    const f = document.createElement('figure');
    if (C9_STAGE.bg.full) f.style.backgroundImage = `url(${C9_STAGE.bg.full.src})`;
    let row = '';
    for (const [pics, k] of [[C9_STAGE.tok, 1.12], [C9_STAGE.beast, 1.3]] as const) {
      const p = pics[kind];
      if (!p) continue;
      const big = kind === 'boss' ? 64 : 48;
      const real = Math.round(r * 2 * k);
      row += `<img src="${p.src}" alt="" style="width:${big}px;height:${big}px"><img src="${p.src}" alt="" style="width:${real}px;height:${real}px">`;
    }
    f.innerHTML = `<div class="row">${row || '<span style="font-size:11px;color:#8a8576">아직 없음</span>'}</div><figcaption>${name}<br>토큰 · 실제 크기 | 생물 · 실제 크기</figcaption>`;
    box.append(f);
  }
  host.append(box);
}

const pick = (cat: string): string[] => C9_WEAPONS.filter(([, c]) => c === cat).map(([id]) => id).filter((id) => ARMS[id]);
const MIXED = ['arm_shotgun', 'arm_minigun', 'arm_satellite', 'arm_c_bikers', 'arm_su_wolf', 'arm_su_kangaroo'].filter((id) => ARMS[id]);

const CATS: [string, string][] = [['gun', '총'], ['air', '공중'], ['charge', '돌격'], ['summon', '소환수']];

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 보나',
    list: [
      '무기 그림은 Blender 렌더 그대로. 판 · 적 · 방어선 · 받침 칸만 네 가지로 바꿔 같은 판을 나란히 돌린다.',
      '지금: 옅은 격자 + 색 도형. 바닥만: 판 그림만 바꾸고 적은 도형 그대로 (무기만 그림이고 적은 기호 — 섞인 느낌). 중간: 적도 같은 그림체로 만든 도형 (모양 · 색 · 표식 그대로). 전부: 적이 작은 생물 · 기계 (모양을 따라 만든 몸, 종류 색 그대로).',
      '적 색 · 모양 · 표식은 색맹 대응 규칙이라 어느 결에서도 지킨다 (빨강 네모 · 주황 팔각 · 노랑 세모 · 파랑 두꺼운 네모 · 청록 마름모 · 보라 육각). 바닥은 어둡고 대비 낮게, 위 HUD 칸은 더 조용히.',
    ],
    render: controls,
    scenes: [],
  },
  {
    id: 'side',
    title: '넷 나란히',
    lead: '같은 무기 여섯 · 같은 적 섞임. 누르면 처음부터',
    scenes: LOOKS.map(([, label, stage]): Scene => ({
      title: label,
      tag: '실제 판',
      weapons: MIXED,
      keep: 22,
      seconds: 20,
      desc: '총 둘 · 위성 · 폭주족 · 늑대 · 골렘. 적은 일곱 종류가 섞여 나온다.',
      theme: set(stage),
      colors: true,
      mix: MIX,
    })),
  },
  { id: 'roster', title: '적 도감', lead: '토큰 (중간) 과 생물 (전부) 을 크게 · 실제 크기로', render: roster, scenes: [] },
  ...CATS.map(([cat, title]): Section => ({
    id: cat,
    title: `${title} 판`,
    lead: '맨 위 단추로 판 결을 바꾼다',
    scenes: [
      {
        title: `${title} 다섯`,
        tag: '실제 판',
        weapons: pick(cat),
        keep: 18,
        seconds: 20,
        desc: `${title} 갈래 다섯을 같은 판 결 위에.`,
        theme: SHARED,
        colors: true,
        mix: MIX,
      } satisfies Scene,
    ],
  })),
];

const page: Page = {
  name: '무대 비교',
  title: '판 · 적 · 방어선을 무기 그림체에 맞추기',
  lead: '무기는 이미 그림인데 판은 격자, 적은 네모. 판 결을 넷으로 나눠 같은 싸움을 나란히 돌린다.',
  sections,
};

mount(page);
