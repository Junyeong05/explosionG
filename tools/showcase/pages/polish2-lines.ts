import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 무기 다듬기 2차 · 광선 · 회전체 · 떼 · 번개 · 주문 (11-28 유저: "기본 무기들 기본 퀄리티 향상을 좀 해 놔 보자").
 * 점검표 docs/design/weapon-polish-audit.md #6 #7 #8 #11 #16(번개). 규칙은 src/data/fx-lines.ts.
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
      '광선 (쿨 2초 이상: 레일건 · 죽음의 광선 · 분광 광선 · 하이퍼 빔): 0.5초 동안 무기 끝에 빛이 모이고 쏠 줄이 점점 빨리 깜박인 뒤, 0.15초 동안 화면 끝까지 꿰뚫는 한 방. 줄 위 적마다 큰 숫자 하나 (꿰뚫을수록 ×0.8), 맞은 적은 뒤로 밀린다',
      '광선 (나머지 열둘): 표적을 바꿀 때 끝점이 0.12초에 걸쳐 쓸고 간다 (오래 쉬었으면 무기 자리에서 뻗어 나간다). 끝점에서 불똥이 튄다',
      '번개 (테슬라 코일 · 뇌전 술사 · 축전탑): 늘 붙은 촉수 대신 0.4초마다 한 번 방전, 방전마다 새 모양 · 곁가지 · 불똥. 줄기마다 박자가 조금씩 어긋난다. 그 사이엔 코일 끝에 빛이 다시 찬다',
      '회전체 (열다섯): 0.1초 간격 · ±20° 로 흩어 던지고, 0.4초 뒤 아직 안 벤 가장 가까운 적으로 휘어 쫓는다 (같은 무기의 날끼리는 다른 적을). 벤 적은 2.2초 동안 다시 안 벤다. 수명 끝 0.5초는 무기 자리로 돌아온다',
      '떼 (열넷): k 마리가 시차 · 부채꼴(데이터 spread)로 흩어져 각자 쫓고(데이터 homing), 날며 닿은 적을 갉다가 다 닿으면 적 위에서 구름이 된다',
      '주문 (열): 마법진에서 걸린 적마다 휘어진 빛줄기 (분신 · 가속은 무기 자리로). 시간 정지는 멈춘 동안 구역이 옅게 푸르고, 마법진 자리에 거꾸로 도는 시계 · 멈춘 적마다 남은 시간 고리',
    ],
    table: [
      ['무기 하나 30초 피해 (레벨 3, 씨앗 둘 평균, tools/meeting/pair.ts)', '전', '지금'],
      ['광선 충전 넷 (레일건 · 죽음 · 분광 · 하이퍼)', '1098', '1168 (+6%)'],
      ['광선 나머지 열둘', '—', '그대로 (피해는 같고 그림만)'],
      ['번개 셋', '1973', '2122 (+8%)'],
      ['회전체 열다섯', '2174', '2214 (+2%)'],
      ['떼 열넷', '2604', '2622 (+1%)'],
      ['주문 열', '피해 없음', '그대로 (그림만)'],
    ],
    scenes: [],
  },
  {
    id: 'beam',
    title: '광선',
    lead: '전: 늘 붙은 줄 하나, 센 광선도 굵기만 다르고 표적을 바꿀 때 순간이동. 지금: 센 광선은 모았다가 한 방, 나머지는 끝점이 쓸고 간다.',
    scenes: [
      ...pair({ weapons: ['arm_railgun'] }, N('arm_railgun'), '줄 하나가 가장 단단한 적에 붙어 있다.', '빛이 모이고 조준선이 깜박이다 화면 끝까지 한 방. 줄 위 적이 모두 맞고 밀린다.'),
      ...pair({ weapons: ['arm_r_hyper'] }, N('arm_r_hyper'), '굵은 줄 하나.', '아주 굵은 한 방이 한 줄을 통째로 쓸어 간다.'),
      ...pair({ weapons: ['arm_laser'] }, N('arm_laser'), '표적이 죽으면 다음 적으로 순간이동.', '끝점이 다음 적으로 쓸고 가고, 끝에서 불똥이 튄다.'),
    ],
  },
  {
    id: 'zap',
    title: '번개',
    scenes: [
      ...pair({ weapons: ['arm_tesla'] }, N('arm_tesla'), '촉수 셋이 늘 붙어 있다.', '0.4초마다 번쩍 방전, 줄기마다 박자가 어긋나 지지직거린다.'),
    ],
  },
  {
    id: 'saw',
    title: '회전체',
    lead: '전: 고정 부채꼴로 동시에 나가 벽만 튕기며 빈 곳을 떠돈다. 지금: 흩어 던져 안 벤 적을 쫓고, 끝나면 돌아온다.',
    scenes: [
      ...pair({ weapons: ['arm_saw'] }, N('arm_saw'), '톱날 하나가 벽을 튕기며 떠돈다.', '휘어 날아 가까운 적을 차례로 베고, 끝에 자리로 돌아온다.'),
      ...pair({ weapons: ['arm_sp_yoyo'] }, N('arm_sp_yoyo'), '둘이 같은 순간 정해진 각도로.', '둘이 0.1초 차로 흩어져 각자 다른 적을 쫓는다.'),
    ],
  },
  {
    id: 'swarm',
    title: '떼',
    lead: '전: 둥근 덩어리 하나가 직선으로 미끄러진다. 지금: 한 마리씩 흩어져 날아가 적 위에서 구름이 된다.',
    scenes: [
      ...pair({ weapons: ['arm_sw_bats'] }, N('arm_sw_bats'), '구름 하나가 천천히 미끄러진다.', '넷이 부채꼴로 흩어져 각자 꺾어 들어가 적 위에서 모인다.'),
      ...pair({ weapons: ['arm_sw_ants'] }, N('arm_sw_ants'), '구름 하나.', '여덟 마리가 줄줄이 기어 나가 적에게 모여든다.'),
    ],
  },
  {
    id: 'spell',
    title: '주문',
    lead: '전: 마법진이 차면 적이 그냥 멈추거나 바뀐다. 지금: 마법진에서 걸린 적마다 빛줄기가 뻗고, 시간 정지는 멈춘 게 보인다.',
    scenes: [
      ...pair({ weapons: ['arm_m_timestop'], seconds: 8 }, N('arm_m_timestop'), '적이 그냥 멈춘다.', '빛줄기가 닿은 적이 멈추고, 구역이 푸르게 · 시계가 거꾸로 돈다.'),
      ...pair({ weapons: ['arm_m_charm'], seconds: 8 }, N('arm_m_charm'), '분홍 테두리만.', '마법진에서 세 마리에게 분홍 빛줄기.'),
    ],
  },
];

const page: Page = {
  name: '무기 다듬기 2차 줄',
  title: '무기 다듬기 2차: 광선 · 번개 · 회전체 · 떼 · 주문',
  lead: '왼쪽 전, 오른쪽 지금. 같은 씨앗 · 같은 적이고 바뀐 규칙만 다르다. 규칙은 무기 하나가 아니라 그 모양 전체에 같이.',
  notes: ['어색한 카드는 제목으로 알려 주면 그 모양 규칙을 고친다 (모든 무기에 같이).'],
  sections,
};

// 묶음 페이지(polish2.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
