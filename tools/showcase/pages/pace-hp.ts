import { ARMS } from '../../../src/data/chaos';
import type { EnemyKind } from '../../../src/data/enemies';
import { SHOTS, shotSpeed } from '../../../src/data/fx-shots';
import { HP_BAR } from '../../../src/render/hpBars';
import type { EnemySprite, StageArt, ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites } from './themes-art';
import { C9_BLENDER } from './c9-data';
import { C9_STAGE, type StagePic } from './c9-stage-data';

/**
 * 총알 빠르기 · 적 체력 바 (12-03 유저: "총알 속도가 좀 과하게 빠른 느낌들도 좀 있거든. 나중에 배속을 열어준다 했을때 너무 좀
 * 과해지는 느낌이 날것 같기도 해서 … 그리고 이게 또 데미지가 얼마나 세게 박히고 있냐 이게 좀 체감이 되려면은 적군들 머리 위에도
 * 약간 체력바 같은 표시가 좀 있어줘야할거 같거든").
 * 빠르기 src/data/fx-shots.ts (RunConfig.shotOld 면 전), 체력 바 src/render/hpBars.ts (Renderer.hpBars). 판 · 적 · 무기 그림은 stage-c9 의 '전부'.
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

const STAGE: StageArt = { key: 'full', bg: img(C9_STAGE.bg.full), enemies: enemySet(C9_STAGE.beast), scale: 1.3, sway: true };
const THEME: ThemeSet = { sprites: WEAPONS, mount: 1.5, unit: 1.2, stage: STAGE };

const MIX: [EnemyKind, number][] = [
  ['normal', 40], ['armored', 12], ['rusher', 12], ['explosive', 12], ['shielded', 10], ['splitter', 8], ['splitling', 6],
];

const N = (id: string) => ARMS[id]?.name ?? id;
const sp = (id: string) => {
  const p = ARMS[id].p;
  return `${p.speed ?? 800} → ${Math.round(shotSpeed(p, false))}`;
};

type Base = Omit<Scene, 'title' | 'desc' | 'tag'>;
const common = (base: Base): Base => {
  for (const id of base.weapons) if (!ARMS[id]) throw new Error(`무기 없음: ${id}`);
  return { level: 3, seconds: 12, keep: 16, colors: true, toon: true, theme: THEME, mix: MIX, ...base };
};

/** 전 빠르기 · 지금 한 쌍. 같은 씨앗 · 같은 적 */
function shotPair(base: Base, title: string, now: string): Scene[] {
  const c = common(base);
  const speeds = base.weapons.map((id) => `${N(id)} ${sp(id)}`).join(' · ');
  return [
    { ...c, shotOld: true, title: `${title} · 전`, tag: '전 빠르기', desc: '전 빠르기. 위에서 2× 로 놓고 보면 탄이 거의 안 보인다.' },
    { ...c, title: `${title} · 지금`, tag: '느리게', desc: now, extra: [`빠르기 (px/초): ${speeds}`] },
  ];
}

/** 체력 바 끔 · 켬 한 쌍 (빠르기는 둘 다 지금) */
function barPair(base: Base, title: string, off: string, on: string): Scene[] {
  const c = common(base);
  return [
    { ...c, title: `${title} · 바 없음`, tag: '지금', desc: off },
    { ...c, hpBars: true, title: `${title} · 체력 바`, tag: '체력 바', desc: on },
  ];
}

const pct = (k: number) => `×${k.toFixed(2)}`;
const EVERY = ['arm_minigun', 'arm_shotgun', 'arm_sniper', 'arm_rocket', 'arm_crossbow', 'arm_satellite'];

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `총알 · 화살 · 구슬 · 표창 · 정령 탄이 날아가는 빠르기만 줄였다. 빠를수록 많이 줄고 순서는 그대로 (700 → 547 · 900 → 598 · 1000 → 619). ${SHOTS.floor} 보다 느린 탄은 그대로`,
      `저격 (저격총 · 대물 · 지정사수) 은 ${pct(SHOTS.snipe)} 로 보통 탄보다 한눈에 빠르게 남겼다 (1600 → 960 · 2200 → 1320)`,
      '쏘는 박자 · 한 발 피해 · 사거리는 그대로. 탄이 같은 데까지 날아가고, 날아가는 동안이 보인다',
      '그대로: 유도 로켓 · 미사일 (이미 천천히 나가 꺾는다), 화염, 블랙홀 구슬, 유탄 · 플라즈마처럼 원래 느린 탄, 던지는 것 · 떨어지는 것 · 소환수 · 손 저격',
      '봇 (총알 쏘는 무기 57 혼자 Lv3, 움직이는 적, 씨앗 여섯 → 벌어진 것은 마흔여덟): 피해 가운데 ×1.00. 빗맞혀 3% 넘게 빠진 개틀링 · 드론 편대만 피해 +4% · +3%, 더 꿰뚫게 된 대물저격총은 −13%',
      '게임이 2배속일 때를 보려면 위 속도 단추에서 2× 를 누른다. 이번 조정은 2× 에서 보는 게 목적이다',
      `체력 바: 맞은 적만, 마지막으로 깎인 뒤 ${HP_BAR.hold}초 보이고 사라진다. 깎인 몫은 크림색 조각으로 ${HP_BAR.delay}초 남았다가 줄어든다 (큰 한 방 = 큰 조각). 장갑은 테가 두껍고 왼쪽 쇠 눈금, 보호막이 남으면 위에 청록 줄. 보스는 위 HUD 바가 있어 뺐다`,
    ],
    scenes: [],
  },
  {
    id: 'auto',
    title: '연사',
    lead: '쉬지 않고 갈기는 총. 전에는 탄이 줄로만 보였다.',
    scenes: shotPair({ weapons: ['arm_minigun', 'arm_gatling'] }, `${N('arm_minigun')} · ${N('arm_gatling')}`, '탄 하나하나가 줄지어 날아가는 게 보인다.'),
  },
  {
    id: 'rifle',
    title: '소총 · 권총',
    lead: '한 발씩 · 점사.',
    scenes: shotPair({ weapons: ['arm_rifle', 'arm_revolver'] }, `${N('arm_rifle')} · ${N('arm_revolver')}`, '점사 세 발이 끊어져 날아가고, 리볼버 한 발이 어디 박히는지 보인다.'),
  },
  {
    id: 'shotgun',
    title: '산탄',
    lead: '가까이 온 적에게 부채꼴로.',
    scenes: shotPair({ weapons: ['arm_shotgun', 'arm_g_autoshot'] }, `${N('arm_shotgun')} · ${N('arm_g_autoshot')}`, '부채꼴이 퍼지며 날아가는 모양이 보인다.'),
  },
  {
    id: 'snipe',
    title: '저격',
    lead: '가장 단단한 적을 꿰뚫는다. 보통 탄보다 빠르게 남겼다.',
    scenes: shotPair({ weapons: ['arm_sniper', 'arm_amr'] }, `${N('arm_sniper')} · ${N('arm_amr')}`, '여전히 가장 빠른 탄. 줄에 선 적을 꿰는 길이 한순간 보인다.'),
  },
  {
    id: 'arrow',
    title: '화살 · 표창',
    lead: '꿰뚫는 화살, 부채꼴 표창.',
    scenes: shotPair({ weapons: ['arm_crossbow', 'arm_ninja'] }, `${N('arm_crossbow')} · ${N('arm_ninja')}`, '화살이 몇 마리를 꿰는지, 표창이 도는 게 보인다.'),
  },
  {
    id: 'orb',
    title: '구슬 탄',
    lead: '맞으면 번개 · 얼음이 붙는 구슬.',
    scenes: shotPair({ weapons: ['arm_teslagun', 'arm_freezegun'] }, `${N('arm_teslagun')} · ${N('arm_freezegun')}`, '구슬이 날아가 닿는 순간과 번개가 옮겨 가는 게 따로 보인다.'),
  },
  {
    id: 'spirit',
    title: '정령 · 드론',
    lead: '떠서 돌며 쏘는 것.',
    scenes: shotPair({ weapons: ['arm_drone', 'arm_sl_angel'] }, `${N('arm_drone')} · ${N('arm_sl_angel')}`, '떠 있는 자리에서 탄이 뻗어 나가는 게 보인다.'),
  },
  {
    id: 'bars',
    title: '체력 바',
    lead: '큰 한 방은 큰 크림 조각, 잔탄은 조금씩 깎인다. 바는 맞은 적에게만 잠깐.',
    scenes: [
      ...barPair({ weapons: ['arm_sniper', 'arm_rifle'], hpMul: 5 }, `${N('arm_sniper')} · ${N('arm_rifle')}`, '저격 한 방에 얼마나 깎였는지 알 수 없다.', '저격 한 방에 바가 크게 깎이고 조각이 남았다 줄어든다. 소총 점사는 조금씩 세 번.'),
      ...barPair({ weapons: ['arm_minigun'], hpMul: 5 }, N('arm_minigun'), '잔탄이 들어가는지 안 들어가는지.', '잔탄이 조금씩 깎는다. 맞는 동안만 바가 떠 있다.'),
      ...barPair({ weapons: ['arm_rocket', 'arm_satellite'], hpMul: 5 }, `${N('arm_rocket')} · ${N('arm_satellite')}`, '터지는 자리의 적이 얼마나 남았는지 모른다.', '폭발 한 번에 여러 마리 바가 한꺼번에 깎인다.'),
    ],
  },
  {
    id: 'all',
    title: '무기 여섯 · 적 스물넷',
    lead: '시끄러운 판에서 바가 덮지 않는지.',
    scenes: barPair(
      { weapons: EVERY, keep: 24, seconds: 16, hpMul: 8, wide: true },
      '여섯 · 스물넷',
      '총 넷 · 로켓 · 위성 레이저, 적 스물넷.',
      '같은 판에 체력 바. 맞은 적만 잠깐 뜨고 1.5초 뒤 사라진다.',
    ),
  },
];

const page: Page = {
  name: '총알 · 체력 바',
  title: '총알 빠르기 낮추기 · 적 체력 바',
  lead: '빠른 탄은 2배속에서 안 보인다. 날아가는 빠르기만 줄이고 (박자 · 피해는 그대로), 맞은 적 머리 위에 얇은 체력 바를 붙였다.',
  sections,
};

mount(page);
