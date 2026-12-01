import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 1라운드 lvfix: 레벨 업 카드가 적힌 대로 먹게 (docs/design/balance-sweep.md "레벨 업 카드 점검", src/data/fix-lvfix.ts).
 * 같은 장면을 전 (olds: ['lvfix']) · 지금으로 나란히, 바뀐 카드는 Lv1 · Lv5 도.
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const OLD = ['lvfix'];

/** 전 · 지금 (같은 무기 · 같은 레벨) */
const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string, extra?: [string[], string[]]): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: OLD, colors: true, extra: extra?.[0] },
  { ...base, title: `${title} · 지금`, tag: '지금', desc: descNow, colors: true, extra: extra?.[1] },
];
/** 지금 Lv1 · Lv5 */
const lv15 = (id: string, base: Omit<Scene, 'title' | 'desc' | 'weapons'>, d1: string, d5: string, old = false): Scene[] => [
  { ...base, weapons: [id], level: 1, title: `${N(id)} Lv1${old ? ' · 전' : ''}`, tag: old ? '전' : 'Lv1', desc: d1, colors: true, olds: old ? OLD : [] },
  { ...base, weapons: [id], level: 5, title: `${N(id)} Lv5${old ? ' · 전' : ''}`, tag: old ? '전' : 'Lv5', desc: d5, colors: true, olds: old ? OLD : [] },
];

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '줄기 광선 (쿨 2초 아래 11종 + 레일 테슬라): 표적 하나만 맞았다 → 무기에서 표적을 지나 사거리 끝까지 줄 위 적을 관통 수만큼 (피해 60%), 굵기 = 맞는 폭. 꿰뚫은 적까지 줄기가 이어지고 고리가 뜬다',
      '빠른 총 7종: 쿨다운이 끝나고 넘친 시간을 버려 1/60초씩 올림 → 적힌 연사보다 10~32% 느렸다. 넘친 시간을 다음으로 넘긴다 (한 프레임에 4발까지)',
      '도탄총: 탄이 적에 맞으면 끝이라 벽 튕김을 거의 안 썼다 (혼자 판에서 튕김 0번). 튕김이 남은 탄은 맞힌 뒤 150 안 다음 적에게 튕겨 간다 (튕긴 피해 25%), 수명도 튕김 수만큼',
      '헛카드: 끌어모으기 "폭발 범위 +" → 모으는 시간 · 쿨다운, 화면 전체 쓸기 "폭 +" → 쿨다운, 충전 광선 "관통 +1" → 연사, 초신성 "사거리 +" → 쿨다운',
      '철구 "공 +1": 쓸기가 수를 안 써서 공이 늘 하나였다 → 공마다 0.25초 늦게 다른 줄로',
      '떼 크기 +1: 구름 반지름 +3 뿐이라 +4% → 한 마리마다 무는 힘 +20%',
      '쿨 긴 무기 (핵 · 초신성 · 기관차 · 토네이도 · 블랙홀 · 웜홀 · 공중 부양 · 해일 · 위성 추락): 피해 업 → 쿨다운 위주 (후반용 피해 업은 남김). 90초 판 (적 체력이 웨이브처럼 오름) 에서 단계마다 오른다',
    ],
    scenes: [],
  },
  {
    id: 'ray',
    title: '줄기 광선: 관통 · 굵기',
    lead: '전에는 무기마다 "두 마리 뚫음" 이라 적혀 있어도 표적 하나만 맞았다. 지금은 줄 위 적이 같이 맞고, 꿰뚫은 적에 고리가 뜬다.',
    scenes: [
      ...pair({ weapons: ['arm_laser'], level: 5, keep: 18 }, `${N('arm_laser')} Lv5`, '관통 5 라고 적혀 있지만 표적 하나만 지진다.', '줄 위 적 다섯까지 꿰뚫는다. 뒤 적까지 줄기가 이어진다.'),
      ...pair({ weapons: ['arm_r_flashlight'], level: 3, keep: 18 }, `${N('arm_r_flashlight')} Lv3`, '굵기 8 인 줄기가 그림만 굵다.', '굵은 만큼 넓게 맞는다 (굵기 × 1.6 + 적 몸).'),
      ...lv15('arm_r_prism', { keep: 18 }, '관통 3 · 굵기 4.', '관통 4 · 굵기 6 · 피해 ×1.82. 한 줄에 더 많이 걸린다.'),
    ],
  },
  {
    id: 'gun',
    title: '빠른 총: 적힌 연사대로',
    lead: '총알이 쏟아지는 무기. 눈으로는 조금 촘촘해진 정도지만 18초에 쏘는 수가 적힌 만큼으로.',
    scenes: [
      ...pair({ weapons: ['arm_minigun'], level: 2, keep: 16 }, `${N('arm_minigun')} Lv2`, '쿨 0.052초를 0.067초로 쏜다 (적힌 연사의 77%). Lv1→2 연사 +15% 가 통째로 먹혔다.', '0.052초마다 (99%).', [['18초 두 판 532발'], ['18초 두 판 680발']]),
      ...pair({ weapons: ['arm_flamer'], level: 1, keep: 16 }, `${N('arm_flamer')} Lv1`, '쿨 0.05초를 0.067초로 (63%).', '0.05초마다 (사거리 안에 적이 없을 때만 쉰다).', [['18초 두 판 451발'], ['18초 두 판 584발']]),
    ],
  },
  {
    id: 'bounce',
    title: '도탄총: 튕김',
    lead: '탄이 적에 맞으면 끝이라 "벽에 세 번 튕긴다" 가 거의 일어나지 않았다.',
    scenes: [
      ...pair({ weapons: ['arm_bouncer'], level: 1, keep: 16 }, `${N('arm_bouncer')} Lv1`, '맞으면 끝. 튕김 3 은 빗나간 탄만 쓴다.', '맞힌 뒤 가까운 적에게 튕겨 간다 (세 번, 튕긴 피해 25%).'),
      ...lv15('arm_bouncer', { keep: 16 }, '튕김 3.', '튕김 6 · 한 번에 두 발. 한 발이 일곱 마리까지.'),
    ],
  },
  {
    id: 'cards',
    title: '헛카드 → 먹는 카드',
    lead: '적힌 효과가 판에 아무것도 안 바꾸던 카드. Lv5 를 전 표 · 지금 표로.',
    scenes: [
      ...pair({ weapons: ['arm_bowling'], level: 4, keep: 16, seconds: 14 }, `${N('arm_bowling')} Lv4`, '"공 +1" 두 장을 골랐는데 공은 하나.', '공 셋이 0.25초씩 늦게 다른 줄로.'),
      ...pair({ weapons: ['arm_f_gravity'], level: 5, keep: 16 }, `${N('arm_f_gravity')} Lv5`, '"폭발 범위 +12": 다 모아서 터뜨리니 넓어져도 같다.', '"모으는 시간 +0.4초": 더 오래 붙잡아 더 모은다.'),
      ...pair({ weapons: ['arm_sw_mosquito'], level: 5, keep: 16 }, `${N('arm_sw_mosquito')} Lv5`, '"떼 크기 +1" 두 장: 구름만 조금 커진다.', '한 마리마다 무는 힘 +20% (Lv5 ×1.4).'),
    ],
  },
];

const page: Page = {
  name: '레벨 업 카드 고침',
  title: '레벨 업 카드가 적힌 대로',
  lead: '왼쪽 전, 오른쪽 지금 (같은 장면 · 같은 난수). Lv1 · Lv5 카드는 지금 규칙.',
  notes: ['수치 src/data/fix-lvfix.ts, 바뀐 카드 src/data/chaosUp.ts. 고치기 전은 꼬리표 lvfix (봇 OLDS=lvfix).'],
  sections,
};

// 묶음 페이지(r1.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
