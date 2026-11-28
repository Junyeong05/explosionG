import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 무기 다듬기 2차 · 달리고 걷고 떠다니는 것 (11-28 유저: "다연발 미사일처럼 기본 무기들 기본 퀄리티 향상").
 * 점검 docs/design/weapon-polish-audit.md #2 돌격 · #3 소환수 · #13 쓸기 · #18 정령. 규칙은 src/data/fx-units.ts.
 * 왼쪽 전(RunConfig.fxOld) · 오른쪽 지금. 둘 다 무기 고유 색 켬.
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
      '돌격 (23): 한 마리씩 0.14초쯤 늦게 나와 0.25초 발을 구르고, 느리게 출발해 가속. 앞쪽 가까운 적으로 꺾어 들이받는다 (제 줄에서 조금만). 밟힌 적은 잠깐 굳었다 옆으로 밀려나고 돌격도 멈칫 (히트스톱). 뒤로 먼지 꼬리',
      '소환수 (18): 하나씩 늦게 ±30° 로 튀어나가 꺾어 들어간다. 빠르기 저마다 ±15%, 옆으로 흔들리며 걷고, 가까우면 돌진. 근접은 들이받고 물러났다 다시, 자폭은 붙어서 부풀었다 터진다',
      '쓸기 (8): 쐐기 울타리 대신 띠 하나가 방어선 아래에서 차오르다 가속, 앞머리가 물결친다. 맞은 적은 밀려 올라갔다 옆으로 튕긴다. 볼링 · 롤러는 공이 굴러 올라가며 핀처럼 양옆으로',
      '정령 (13): 도는 자리가 가장 가까운 적 아래로 옮겨 가고, 정령마다 도는 빠르기 · 쏘는 리듬이 조금씩 다르다. 쏠 때 뒤로 밀리고 총구가 빛난다',
    ],
    table: [
      ['한 무기 피해 (레벨 3 · 30초, 모양 안 무기 모두 평균)', '씨앗 2', '씨앗 8'],
      ['돌격 23', '+11%', '+3%'],
      ['소환수 18', '−2%', '+1%'],
      ['쓸기 8', '−1%', '−2%'],
      ['정령 13', '−4%', '+1%'],
    ],
    scenes: [],
  },
  {
    id: 'stamp',
    title: '돌격',
    lead: '전: 같은 간격 대열이 같은 빠르기로 지나가고, 밟아도 안 밀린다. 지금: 한 마리씩 발 구르고 가속, 가까운 적으로 꺾어 밀쳐 낸다.',
    scenes: [
      ...pair({ weapons: ['arm_knight'] }, N('arm_knight'), '넷이 34px 간격 한 줄로 같은 빠르기로 위로.', '넷이 조금씩 늦게 나와 발을 구르고, 가속하며 앞 적으로 살짝 꺾어 들이받는다. 밟힌 적은 옆으로 튕겨 나간다.'),
      ...pair({ weapons: ['arm_c_bikers'] }, N('arm_c_bikers'), '셋이 화면 밖에서 같은 빠르기로 가로지른다.', '셋이 화면 끝에서 하나씩 발 구르고 출발, 가속하며 앞 적으로 조금씩 꺾는다.'),
    ],
  },
  {
    id: 'walker',
    title: '소환수',
    lead: '전: 같은 순간 같은 빠르기로 나란히 행진, 때리는 모션이 없다. 지금: 튀어나가 흔들리며 가다 돌진, 들이받거나 부풀었다 터진다.',
    scenes: [
      ...pair({ weapons: ['arm_su_wolf'] }, N('arm_su_wolf'), '셋이 한꺼번에 나와 같은 빠르기로 곧장.', '셋이 시차를 두고 ±30° 로 튀어나가 꺾어 들어가고, 물 때마다 들이받았다 물러난다.'),
      ...pair({ weapons: ['arm_chicken'] }, N('arm_chicken'), '셋이 곧장 가서 닿자마자 터진다.', '흩어져 튀어나가 가까우면 돌진, 붙어서 부풀었다 터진다.'),
    ],
  },
  {
    id: 'sweep',
    title: '쓸기',
    lead: '전: 쐐기 열한 개 울타리가 일정한 빠르기로. 지금: 띠 하나가 차오르다 가속하며 물결치고, 맞은 적은 밀려 올라갔다 튕긴다.',
    scenes: [
      ...pair({ weapons: ['arm_tsunami'] }, N('arm_tsunami'), '쐐기 울타리가 같은 빠르기로 올라간다.', '방어선 아래에서 물이 차오르다 가속, 앞머리가 출렁이고 맞은 적은 밀려 올라갔다 옆으로 튕긴다.'),
      ...pair({ weapons: ['arm_bowling'] }, N('arm_bowling'), '공이 같은 빠르기로 한 줄을 올라간다.', '공이 천천히 굴러 나와 가속, 맞은 적은 핀처럼 양옆으로 튄다.'),
    ],
  },
  {
    id: 'drone',
    title: '정령',
    lead: '전: 화면 가운데 같은 궤도를 적과 상관없이 돈다. 지금: 도는 자리가 가까운 적 쪽으로 옮겨 가고, 쏠 때 반동.',
    scenes: [
      ...pair({ weapons: ['arm_drone', 'arm_sl_crystal'] }, `${N('arm_drone')} + ${N('arm_sl_crystal')}`, '둘이 같은 큰 궤도를 돈다.', '둘이 가까운 적 아래로 옮겨 가며 저마다의 빠르기로 돌고, 쏠 때마다 뒤로 밀린다.'),
    ],
  },
];

const page: Page = {
  name: '무기 다듬기 2차',
  title: '무기 다듬기 2차: 돌격 · 소환수 · 쓸기 · 정령',
  lead: '왼쪽 전, 오른쪽 지금. 같은 씨앗 · 같은 적이고 바뀐 규칙만 다르다. 무기마다가 아니라 모양마다 한 규칙.',
  notes: ['어색한 카드는 제목으로 알려 주면 그 모양 규칙을 고친다 (모든 무기에 같이).'],
  sections,
};

// 묶음 페이지(polish2.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
