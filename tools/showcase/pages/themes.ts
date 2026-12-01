import { ARMS } from '../../../src/data/chaos';
import type { ThemeSet, ThemeSprite } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { THEME_ART, THEME_NAMES } from './themes-data';

/**
 * 무기 테마 실전 (12-01 유저: "그리는 건 좋다. 근데 실제 게임에서 어떻게 보일지에 포커스를 해 주면 좋겠다").
 * 갈래별 테마 45 시안(캔버스 · docs/design/concept-art/c6)에서 떼어 낸 그림 135개를 실제 게임에 끼워 돌린다.
 * 바뀌는 건 그림뿐 (규칙 · 난수 · 적 · 폭발은 지금 게임 그대로): 받침 위 무기, 벽 총, 걸어가고 날아가는 것.
 */
type Outline = 'none' | 'light' | 'dark';

/** 돌려서 그리는 갈래 (위에서 본 날 · 던지는 것). 나머지는 옆모습이라 세운 채로 */
const ROTATE = new Set(['spinner', 'throw', 'trap']);

/** 그림 둘레에 한 색 테두리 (그림 128px 기준 6px → 게임에서 1.3px 안팎) */
function outlined(img: HTMLImageElement, col: string): HTMLCanvasElement {
  const R = 6;
  const c = document.createElement('canvas');
  c.width = img.width + R * 2;
  c.height = img.height + R * 2;
  const g = c.getContext('2d')!;
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    g.drawImage(img, R + Math.cos(a) * R, R + Math.sin(a) * R);
  }
  g.globalCompositeOperation = 'source-in';
  g.fillStyle = col;
  g.fillRect(0, 0, c.width, c.height);
  g.globalCompositeOperation = 'source-over';
  g.drawImage(img, R, R);
  return c;
}

const spriteCache = new Map<Outline, Map<string, ThemeSprite>>();
function sprites(outline: Outline): Map<string, ThemeSprite> {
  let m = spriteCache.get(outline);
  if (m) return m;
  m = new Map();
  for (const a of THEME_ART) {
    const img = new Image();
    const sp: ThemeSprite = { img, w: a.w, h: a.h, upright: !ROTATE.has(a.cat), face: a.face };
    if (outline !== 'none') {
      img.onload = () => {
        const c = outlined(img, outline === 'light' ? '#f4f1e8' : '#050608');
        sp.img = c;
        sp.w = c.width;
        sp.h = c.height;
      };
    }
    img.src = a.src;
    m.set(a.id, sp);
  }
  spriteCache.set(outline, m);
  return m;
}
const theme = (mountK: number, outline: Outline = 'none'): ThemeSet => ({ sprites: sprites(outline), mount: mountK, unit: 1.2 });

const byName = new Map(THEME_ART.map((a) => [a.name, a]));
function ids(names: string[]): string[] {
  return names.map((n) => {
    const a = byName.get(n);
    if (!a || !ARMS[a.id]) throw new Error(`테마 그림 없음: ${n}`);
    return a.id;
  });
}
/** "A 돌격소총" 처럼 테마 글자를 붙인 이름 */
const tagged = (list: string[]) => list.map((id) => {
  const a = THEME_ART.find((x) => x.id === id)!;
  return `${a.theme} ${a.name}`;
}).join(' · ');
const themeLine = (slug: string) => (['A', 'B', 'C'] as const).map((k) => `${k} ${THEME_NAMES[slug][k][0]} (${THEME_NAMES[slug][k][1]})`).join(' · ');

const MIX_A = ids(['돌격소총', '플라즈마건', '곡사포', '불여우', '전투 로봇', '회전톱', '법륜', '앰프', '성역', '클레이모어', '돌격 차량', '드론 편대']);
const MIX_B = ids(['리볼버', '전기포', '파쇄 골렘', '군견', '대형 표창', '독가스탑', '천둥 신', '드래곤', '테슬라 코일', '화염병', '까마귀 떼', '천사']);

const mixScene = (list: string[], title: string, tag: string, desc: string, th?: ThemeSet): Scene => ({
  title, tag, weapons: list, keep: 18, seconds: 24, desc, theme: th,
});

const CATS: [string, string][] = [
  ['gun', '총'], ['arty', '포격'], ['summon', '소환수'], ['spell', '주문'], ['trap', '함정'], ['air', '공중'], ['charge', '돌격'],
  ['sonic', '음파'], ['spin', '회전체'], ['zone', '장판'], ['beam', '광선'], ['throw', '투척'], ['swarm', '떼'], ['spirit', '정령'],
];

const sections: Section[] = [
  {
    id: 'how',
    title: '무엇을 보나',
    list: [
      '그림만 바꿨다. 규칙 · 난수 · 적 · 폭발 · 바탕은 지금 게임 그대로라, 지금 바탕(거의 검정) 위에 그림이 어떻게 앉는지가 그대로 보인다.',
      '바뀌는 자리 셋: 방어선 뒤 받침 위 무기 · 벽에 붙어 겨누는 총 · 걸어가고 달리고 날아가는 것 (소환수 · 차량 · 회전체 · 던지는 것 · 정령). 탄 · 불꽃 · 빛줄기는 지금 그대로.',
      '지금 받침 그림은 19px (×1). 이 페이지는 따로 적지 않으면 ×1.5 (28px). 칸은 한 줄 10칸, 칸 폭 39px.',
      '손공격은 받침이 없어 판 위에 그림이 나올 자리가 없다 (탭 효과만). 그래서 아래 갈래별 카드에서 뺐다.',
    ],
    scenes: [],
  },
  {
    id: 'mix',
    title: '같은 판, 그림만 바꿔서',
    lead: '한 판에 여러 갈래 · 여러 테마가 섞인 모습. 왼쪽이 지금 게임, 오른쪽이 테마 그림 (×1.5). 같은 씨앗이라 적과 폭발은 같다.',
    scenes: [
      mixScene(MIX_A, '섞인 판 1 · 지금', '지금 그림', '지금 게임의 갈래별 도형 그림.'),
      mixScene(MIX_A, '섞인 판 1 · 테마', '테마 ×1.5', tagged(MIX_A), theme(1.5)),
      mixScene(MIX_B, '섞인 판 2 · 지금', '지금 그림', '지금 게임의 갈래별 도형 그림.'),
      mixScene(MIX_B, '섞인 판 2 · 테마', '테마 ×1.5', tagged(MIX_B), theme(1.5)),
    ],
  },
  {
    id: 'size',
    title: '받침 그림 크기',
    lead: '섞인 판 1을 받침 그림 크기만 바꿔서. ×1 = 지금 크기(19px), ×2 = 38px (칸 폭 39px 에 꽉 참).',
    scenes: [
      mixScene(MIX_A, '×1 (19px)', '지금 크기', '지금 받침 크기 그대로 그림만 바꿈.', theme(1)),
      mixScene(MIX_A, '×1.5 (28px)', '이 페이지 기본', '칸 사이가 조금 남는다.', theme(1.5)),
      mixScene(MIX_A, '×2 (38px)', '칸에 꽉', '옆 칸과 거의 닿는다.', theme(2)),
    ],
  },
  {
    id: 'outline',
    title: '테두리',
    lead: '그림체가 제각각이라 어두운 바탕에서 묻히는 그림(먹 · 숯 · 흑칠 · 동판화)이 있다. 그림 둘레에 한 색 테두리를 두르면 어떤가. 섞인 판 2, ×1.5.',
    scenes: [
      mixScene(MIX_B, '테두리 없음', '그대로', tagged(MIX_B), theme(1.5)),
      mixScene(MIX_B, '밝은 테두리', '스티커처럼', '모든 그림 둘레에 같은 밝은 선 (그림체는 달라도 한 판처럼 묶는 공통 처리).', theme(1.5, 'light')),
      mixScene(MIX_B, '어두운 테두리', '그림자처럼', '모든 그림 둘레에 검은 선.', theme(1.5, 'dark')),
    ],
  },
  ...CATS.map(([slug, label]): Section => {
    const list = THEME_ART.filter((a) => a.slug === slug).sort((a, b) => a.theme.localeCompare(b.theme)).map((a) => a.id);
    return {
      id: `c-${slug}`,
      title: label,
      lead: `테마 A · B · C 를 한 판에: ${themeLine(slug)}`,
      scenes: [
        { title: `${label} · 테마`, tag: '×1.5', weapons: list, keep: 16, seconds: 20, desc: tagged(list), theme: theme(1.5) },
        { title: `${label} · 테마 + 밝은 테두리`, tag: '×1.5', weapons: list, keep: 16, seconds: 20, desc: '같은 판, 그림 둘레에 밝은 테두리.', theme: theme(1.5, 'light') },
        { title: `${label} · 지금`, tag: '지금 그림', weapons: list, keep: 16, seconds: 20, desc: '같은 무기, 지금 게임 그림.' },
      ],
    };
  }),
];

const page: Page = {
  name: '무기 테마 실전',
  title: '무기 테마 45 — 실제 게임 화면에서',
  lead: '갈래별 테마 시안에서 그린 무기 135개를 실제 게임에 끼워 돌린 것. 카드마다 진짜 게임이 돈다 (누르면 처음부터).',
  sections,
};

mount(page);
