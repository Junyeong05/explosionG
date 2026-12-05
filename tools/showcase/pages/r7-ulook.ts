import { ARMS } from '../../../src/data/chaos';
import { ULOOK, UNIT_SIZE } from '../../../src/data/unit-look';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 ulook (12-06, 유저: "소환수 플립되면서 가늘어지고 뒤집히는 게 보기 싫다 · 메카로봇 같은 건 커야 맛이 산다 · 네이팜이 뭔지 안 느껴진다").
 * 같은 장면을 전 (olds: ['ulook']) / 지금 나란히, 게임 그림 (c11) 그대로. 그림만 바꿈 (판정 · 피해 그대로).
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const E = (id: string) => ARMS[id]?.emoji ?? '';
const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['ulook'], colors: true, art: true },
  { ...base, title: `${title} · 지금`, tag: '고침', desc: descNow, colors: true, art: true },
];
const big = ['arm_robot', 'arm_su_kangaroo', 'arm_bear', 'arm_c_firetruck', 'arm_dino', 'arm_rhino'];
const swarm = ['arm_rats', 'arm_bees'];
const pct = (id: string) => `×${UNIT_SIZE[id]}`;

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것 (그림만)',
    list: [
      `돌아보기: 전 = 좌우로 갈 때마다 0.12초 납작해졌다 펴지며 뒤집힘 → 지금 = 납작해지지 않고 한 번에, 좌우로 확실히 갈 때만 (${ULOOK.turnAt}), 한 번 돌면 ${ULOOK.hold}초는 그대로 (왔다 갔다 안 함)`,
      `크기: 혼자 나가는 큰 것은 크게 (전투 로봇 ${pct('arm_robot')} · 파쇄 골렘 ${pct('arm_su_kangaroo')} · 방수 장갑차 ${pct('arm_c_firetruck')} · 공룡 ${pct('arm_dino')}), 떼는 조금 작게 (쥐떼 ${pct('arm_rats')} · 말벌 ${pct('arm_bees')}). 맞는 범위는 그대로`,
      '네이팜: 전 = 고추 그림이 비처럼 떨어져 작게 터짐 → 지금 = 폭격기가 위를 가로지르고, 기름통이 굴러떨어져, 닿은 자리마다 옆으로 퍼지는 불 웅덩이가 2초 넘실댄다 (그을린 바닥 · 불꽃 혀 · 검은 연기). 피해 · 불붙음은 전과 같음',
    ],
    scenes: [],
  },
  {
    id: 'turn',
    title: '돌아보기: 전 / 지금',
    lead: '좌우로 움직이는 소환수 · 돌격. 전엔 방향이 바뀔 때마다 가늘어졌다 뒤집혔다.',
    compact: true,
    scenes: [
      ...pair({ weapons: ['arm_dog', 'arm_su_wolf'], level: 4, keep: 14, hpMul: 6, seconds: 14 }, `${E('arm_dog')} 군견 · ${E('arm_su_wolf')} 늑대`, '방향이 바뀔 때마다 납작해졌다 펴짐.', '한 번에 돌아보고, 잠깐은 그대로.'),
      ...pair({ weapons: ['arm_su_crab', 'arm_su_zombie'], level: 4, keep: 14, hpMul: 6, seconds: 14 }, `${E('arm_su_crab')} 강철 게 · ${E('arm_su_zombie')} 좀비`, '왔다 갔다 뒤집힘.', '좌우로 확실히 갈 때만 돎.'),
    ],
  },
  {
    id: 'size',
    title: '크기: 큰 것은 크게',
    lead: 'Lv4, 적 14 · 체력 ×6.',
    compact: true,
    scenes: big.flatMap((id) => pair({ weapons: [id], level: 4, keep: 14, hpMul: 6, seconds: 14 }, `${E(id)} ${N(id)}`, '다른 유닛과 비슷한 크기.', `${pct(id)}, 묵직하게.`)),
  },
  {
    id: 'swarm',
    title: '떼는 조금 작게',
    compact: true,
    scenes: swarm.flatMap((id) => pair({ weapons: [id], level: 4, keep: 14, hpMul: 6, seconds: 14 }, `${E(id)} ${N(id)}`, '전 크기.', `${pct(id)}, 떼 느낌.`)),
  },
  {
    id: 'napalm',
    title: '네이팜: 전 / 지금',
    lead: '같은 피해 · 불붙음. 무엇이 일어나는지만 읽히게.',
    scenes: pair({ weapons: ['arm_a_chili'], level: 4, keep: 18, hpMul: 6, seconds: 16, wide: true }, `${E('arm_a_chili')} 네이팜`, '고추가 비처럼 떨어져 작게 터진다.', '폭격기 → 기름통 → 불 웅덩이 2초.'),
  },
];

const page: Page = {
  name: '유닛 · 네이팜',
  title: '7라운드 · 유닛 돌아보기 · 크기 · 네이팜',
  lead: '그림만 바꿨다 (판정 · 피해 그대로). 같은 장면을 전 / 지금 나란히, 게임 그림 그대로.',
  sections,
};
mount(page);
