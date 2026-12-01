import { ARMS } from '../../../src/data/chaos';
import { PACE } from '../../../src/data/fx-pace';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 무기 빠르기 낮추기 (12-01 유저: "지나가는 애들은 2배속이면 뭐가 지나갔나? 할 정도로 빠르다. 테슬라 코일 같은 건 너무 번쩍번쩍.
 * 총 같은 건 상관없는데, 무기 속도들 전반적으로 낮춰 보자"). 같은 장면을 전 (paceOld) · 지금으로 나란히.
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const pct = (k: number) => `${Math.round(k * 100)}%`;

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전 빠르기', desc: descOld, paceOld: true, colors: true },
  { ...base, title: `${title} · 지금`, tag: '느리게', desc: descNow, colors: true },
];

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `지나가는 무기는 그 물체의 시간만 느리게 흐른다: 돌격 · 쓸기 ${pct(PACE.kinds.stamp)}, 이벤트 (기관차 · 공룡 · 소 · 당나귀) ${pct(PACE.kinds.train)}, 비행기 · UFO · 용 ${pct(PACE.kinds.ufo)}, 토네이도 ${pct(PACE.kinds.tornado)}, 회전체 ${pct(PACE.kinds.saw)}, 떼 ${pct(PACE.kinds.swarm)}`,
      '같은 길을 지나고 같은 적을 같은 만큼 친다. 보이는 시간만 길어진다',
      `번개 (테슬라 코일 · 뇌전 술사 · 축전탑): 방전 간격 0.4초 → ${PACE.zapTick}초, 한 무기의 줄기는 같은 박자에 한꺼번에 (줄기마다 어긋나 있었다). 번쩍이는 순간 테슬라 초당 9.4 → 1.5번, 불똥 6 → 3. 한 번에 모으는 피해가 커서 초당 피해는 같다`,
      '총알 · 던진 것 · 떨어지는 것 · 소환수 · 광선 줄기는 그대로',
      '봇 (무기 342 혼자 Lv3, 씨앗 여섯): 전체 피해 가운데 ×1.00. 느려진 만큼 덜 맞는 돌격 · 떼 · 쓸기 · 이벤트는 피해 +4~7% 로 되돌림',
      '게임이 2배속일 때 어떻게 보이는지는 위 속도에서 2× 로',
    ],
    scenes: [],
  },
  {
    id: 'charge',
    title: '돌격',
    lead: '달리는 무리. 전에는 2배속에서 한 번 깜빡하고 지나갔다.',
    scenes: [
      ...pair({ weapons: ['arm_c_bikers', 'arm_su_shark'], keep: 14 }, `${N('arm_c_bikers')} · ${N('arm_su_shark')}`, '빠르게 화면을 가로지른다.', `${pct(PACE.kinds.stamp)} 빠르기로 달려 누가 누구를 들이받는지 보인다.`),
      ...pair({ weapons: ['arm_c_mammoth'], keep: 14 }, N('arm_c_mammoth'), '큰 몸이 휙 지나간다.', '묵직하게 밀고 지나간다.'),
    ],
  },
  {
    id: 'sweep',
    title: '쓸기 · 이벤트',
    lead: '화면 전체를 쓸고 가는 것들.',
    scenes: [
      ...pair({ weapons: ['arm_tsunami', 'arm_bowling'], keep: 14 }, `${N('arm_tsunami')} · ${N('arm_bowling')}`, '띠와 공이 빠르게 올라간다.', '차오르는 띠와 굴러가는 공이 끝까지 보인다.'),
      ...pair({ weapons: ['arm_train', 'arm_tornado'], keep: 14, seconds: 20 }, `${N('arm_train')} · ${N('arm_tornado')}`, '기차가 순식간에 지나간다.', '기차가 줄을 밀고 지나가는 게 보인다.'),
    ],
  },
  {
    id: 'saw',
    title: '회전체 · 떼',
    lead: '날아다니는 날과 떼 구름.',
    scenes: [
      ...pair({ weapons: ['arm_sp_disc', 'arm_sp_donut'], keep: 14 }, `${N('arm_sp_disc')} · ${N('arm_sp_donut')}`, '날이 빠르게 튄다.', `${pct(PACE.kinds.saw)} 빠르기로 쫓고 돌아온다.`),
      ...pair({ weapons: ['arm_sw_mosquito', 'arm_sw_doves'], keep: 14 }, `${N('arm_sw_mosquito')} · ${N('arm_sw_doves')}`, '떼가 빠르게 몰려간다.', '떼가 몰려가 구름이 되는 게 보인다.'),
    ],
  },
  {
    id: 'zap',
    title: '번개',
    lead: '테슬라 코일처럼 붙어서 방전하는 무기. 전에는 0.4초마다 번쩍였다.',
    scenes: [
      ...pair({ weapons: ['arm_tesla', 'arm_wizard', 'arm_t_battery'], keep: 14 }, `${N('arm_tesla')} · ${N('arm_wizard')} · ${N('arm_t_battery')}`, '줄기마다 0.4초씩 어긋나 초당 9번 번쩍.', `${PACE.zapTick}초마다 줄기 전부 한 번에, 대신 더 세게.`),
    ],
  },
  {
    id: 'mix',
    title: '섞어서',
    lead: '총 · 포격은 그대로, 지나가는 것만 느려진다.',
    scenes: pair(
      { weapons: ['arm_smg', 'arm_mortar', 'arm_c_bikers', 'arm_bowling', 'arm_sp_disc', 'arm_sw_mosquito', 'arm_tesla', 'arm_train'], keep: 20, seconds: 24, wide: true },
      '무기 여덟',
      '기관단총 · 박격포 · 폭주족 · 철구 · 원반 · 모기 떼 · 테슬라 · 기관차.',
      '같은 여덟. 총알과 포탄은 그대로, 나머지는 눈으로 따라갈 만큼.',
    ),
  },
];

const page: Page = {
  name: '무기 빠르기',
  title: '무기 빠르기: 지나가는 것 느리게 · 번개 덜 번쩍',
  lead: '왼쪽 전, 오른쪽 지금. 같은 장면 · 같은 난수. 게임 2배속으로 보려면 위 속도 2×.',
  notes: ['12-01 플레이 빌드에 넣음. 더 느리게 · 덜 느리게는 갈래마다 숫자 하나 (src/data/fx-pace.ts).'],
  sections,
};

mount(page);
