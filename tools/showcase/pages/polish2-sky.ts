import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 무기 다듬기 2차 · 하늘 (11-28 유저: "개별 무기들 퀄리티 … 기본 무기들 기본 퀄리티 향상을 좀 해 놔 보자")
 * 비 · 낙하 · 기둥 · 벼락 · 폭풍 · 운석 사건. 왼쪽 전(RunConfig.fxOld) · 오른쪽 지금. 둘 다 무기 고유 색 켬.
 */
const N = (id: string) => ARMS[id]?.name ?? id;

function pair(base: Omit<Scene, 'title' | 'desc' | 'old'>, title: string, before: string, after: string): Scene[] {
  return [
    { ...base, colors: true, old: true, title: `${title} · 전`, tag: '전', desc: before },
    { ...base, colors: true, title: `${title} · 지금`, tag: '지금', desc: after },
  ];
}

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '비 (17): 0~0.9초에 흩어 출발 · 한 번 쏟을 때 같은 바람에 5~15° 기울어 (시작 x ±40~120) · 천천히 나와 가속. 적 하나에 둘까지 (둘째 알은 0.2~0.4초 뒤 같은 적을 이어 침), 같은 때 닿는 것끼리 28px 띄움. 맡은 적을 따라가다 0.6초 전 자리를 굳히고 0.35초 전 그림자 예고. 닿으면 섬광 · 먼지. 떨어지는 방식 셋: 빗발(16알 이상, 빠르고 가늘게 기울어) · 낙하(돌며 흔들리다 곧게) · 덩이(폭발 38 이상, 천천히 나와 세게 가속)',
      '낙하 (10): 천천히 나와 가속, 0.5초 그림자 예고, 닿으면 납작했다 퍼짐. 둘 이상이면 다른 적에 0.12~0.3초씩 늦게 · 옆에서 비스듬히. 크기 없는 것(독수리 · 맹금)은 옆 화면 밖에서 들어와 곡선으로 급강하하고 박은 뒤 날아오름',
      '기둥 (궤도 폭격 4 · 위성 레이저 3): 0.3초 조준선(점선이 흘러내리고 바닥 표시가 조여 듦) → 내리꽂히는 순간 맞음, 하얗게 번쩍 · 바닥 섬광. 줄끼리 x 28px 띄우되 그 안에서 많이 꿰는 줄로, 한 줄씩 흔들린 시차',
      '벼락 (4): 한꺼번에 → 다른 적에 한 줄기씩 0.08~0.18초 시차, 맡은 적 발밑에 0.3초 예고점(조여 드는 고리 · 하늘에서 가는 선) 뒤 내리침 + 섬광',
      '폭풍 (3): 0.15초 메트로놈 → 가끔 연달아 두세 번, 보통 0.1~0.27초 (평균 그대로)',
      '운석 사건: 비 규칙 그대로 (흩어 출발 · 기울기 · 가속 · 적 하나에 둘 · 28px · 그림자 예고 · 섬광)',
    ],
    table: [
      ['무기 하나 3레벨 30초 · 씨앗 둘 (pair.ts)', '전 피해 합', '지금 피해 합', '무기별 평균'],
      ['비 17', '38,860', '38,668', '+7.3%'],
      ['낙하 10', '21,415', '22,442', '+8.7%'],
      ['기둥 7', '14,491', '14,965', '+3.4%'],
      ['벼락 4', '7,982', '7,421', '-6.3%'],
      ['폭풍 3', '17,315', '18,194', '+6.7%'],
      ['운석 사건 1', '1,601', '1,627', '+1.6%'],
    ],
    scenes: [],
  },
  {
    id: 'rain',
    title: '비',
    lead: '전: 위에서 한 줄로 줄 서서 같은 빠르기로, 같은 적에 겹쳐 터짐. 지금: 흩어 출발해 바람에 기울어 가속하고, 그림자가 먼저 깔린다.',
    scenes: [
      ...pair({ weapons: ['arm_stars'], seconds: 5 }, `${N('arm_stars')} (빗발)`, '열여섯 알이 기차처럼 한 줄로, 같은 빠르기.', '열여섯 알이 같은 바람에 기울어 빠르게 쏟아진다. 적 하나에 둘까지, 닿기 직전 작은 그림자.'),
      ...pair({ weapons: ['arm_pizza'], seconds: 5 }, `${N('arm_pizza')} (낙하)`, '열 개가 한 줄로 내려와 몇 적에 몰려 터짐.', '돌며 좌우로 흔들리다 닿을 때쯤 곧게, 그림자 예고 뒤 섬광 · 먼지.'),
      ...pair({ weapons: ['arm_m_rockfall'], seconds: 5 }, `${N('arm_m_rockfall')} (덩이)`, '바위 여덟이 같은 빠르기로 줄지어.', '천천히 나와 세게 가속해 쿵, 큰 그림자와 먼지.'),
    ],
  },
  {
    id: 'drop',
    title: '낙하',
    scenes: [
      ...pair({ weapons: ['arm_hammer'], seconds: 4 }, N('arm_hammer'), '같은 빠르기로 곧게 내려와 사라짐.', '천천히 나와 가속, 0.5초 그림자 예고 뒤 쿵 하고 납작했다 퍼짐.'),
      ...pair({ weapons: ['arm_eagle'], seconds: 4 }, N('arm_eagle'), '독수리도 망치처럼 위에서 곧게.', '옆 화면 밖에서 들어와 단단한 적 위에서 꺾여 급강하, 박고 날아오른다.'),
      ...pair({ weapons: ['arm_a_gifts'], seconds: 4 }, N('arm_a_gifts'), '둘째가 첫째 바로 위에 줄 섬.', '둘이 다른 적에 시차를 두고 비스듬히.'),
    ],
  },
  {
    id: 'column',
    title: '기둥',
    scenes: [
      ...pair({ weapons: ['arm_orbital'], seconds: 3.5 }, N('arm_orbital'), '예고 없이 기둥, 같은 x 에 겹침.', '조준선 0.3초 → 내리꽂힘 · 바닥 섬광. 줄끼리 28px 띄우고 흔들린 시차.'),
      ...pair({ weapons: ['arm_satellite'], seconds: 3 }, N('arm_satellite'), '예고 없이 기둥 하나.', '몰린 줄에 조준선 → 번쩍.'),
    ],
  },
  {
    id: 'bolt',
    title: '벼락 · 폭풍',
    scenes: [
      ...pair({ weapons: ['arm_a_thundercloud'], seconds: 6 }, N('arm_a_thundercloud'), '세 줄기가 같은 순간에.', '다른 적 셋에 한 줄기씩, 발밑 예고점이 조여 들고 하늘에서 가는 선이 내려온 뒤 쾅.'),
      ...pair({ weapons: ['arm_storm'], seconds: 6 }, N('arm_storm'), '0.15초마다 똑같이 (메트로놈).', '가끔 연달아 두세 번, 쉬었다가 다시 (평균은 그대로).'),
    ],
  },
  {
    id: 'meteor',
    title: '운석 사건',
    scenes: [...pair({ weapons: ['arm_meteor'], seconds: 5 }, N('arm_meteor'), '운석 다섯이 한 줄로 같은 빠르기.', '비 규칙: 흩어 출발해 기울어 가속, 그림자 예고 뒤 불꽃 · 먼지.')],
  },
];

const page: Page = {
  name: '하늘 무기 다듬기',
  title: '무기 다듬기 2차: 비 · 낙하 · 기둥 · 벼락 · 폭풍 · 운석',
  lead: '왼쪽 전, 오른쪽 지금. 같은 씨앗 · 같은 적이고 바뀐 규칙만 다르다. 규칙은 모양(갈래) 단위라 같은 모양 무기 모두 같이 바뀐다.',
  notes: ['어색한 카드는 제목으로 알려 주면 그 모양 규칙을 고친다.'],
  sections,
};

// 묶음 페이지(polish2.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
