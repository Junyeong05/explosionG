import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { NUMS } from './r2-fusevis-nums';

/**
 * 개선 2라운드 fusevis (12-01): 합성 반응이 "몸이 실어 나른 것" 으로 보이게 (src/data/fix-fusevis.ts).
 * 11-28 유저: "테슬라에다가 총 산탄총 합쳐 봤거든. 공격한 위치에 포탑 생성… 약간 다르게 가져갈 수 없을라나".
 * 같은 짝을 전 (olds: ['fusevis']) · 지금으로 나란히. 숫자는 봇 tools/carry/fusevis.ts (새로 선 것) · balance-sweep (세기).
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const TAG = 'fusevis';

const pair = (a: string, b: string, descOld: string, descNow: string, more: Partial<Scene> = {}): Scene[] => {
  const base = { weapons: [a, b], fuse: [[a, b]] as [string, string][], fuse4: true, v5: true, level: 3, colors: true, code: `${a.slice(4)}>${b.slice(4)}`, ...more };
  return [
    { ...base, title: `${N(a)} + ${N(b)} · 전`, tag: '전', desc: descOld, olds: [TAG] },
    { ...base, title: `${N(a)} + ${N(b)} · 지금`, tag: '지금', desc: descNow },
  ];
};

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    lead: '원칙: 몸(메인) = 닿는 법, 재료(보조) = 터지는 것. 몸이 닿은 그 자리(적)에서 재료가 터진다. 새로 서서 따로 쏘는 것은 없다. 갈래마다 하나, 모든 짝 · 겹친 합성에 같다 (무기 id 로 짠 것 없음).',
    list: [
      '총: 닿은 적에서 재료의 탄이 사방으로 튄다 (둘레 적에게 한 발씩, 선에 가까운 적부터, 적이 모자라면 남은 발은 뒤로 부채꼴). 발 수 = 그 총의 발 수 · 점사 (빠른 총은 더), 부채꼴 = 그 총의 퍼짐, 관통 · 폭발 · 유도도 그 총 그대로 (전: 노린 적 곁에 총구가 서서 1.6초 난사)',
      '포격: 닿은 자리에 포탄이 위에서 바로 떨어진다, 짧은 예고 고리 (전: 닿은 자리에서 다른 적으로 포탄을 쏘아 올림)',
      '광선: 닿은 적에서 줄기가 이웃 적으로 이어진다 (적 → 적 사슬, 줄 끝이 적을 따라감) (전: 닿은 빈 자리에 줄기가 박힘)',
      '돌격: 닿은 자리에서 달려 나간다. 세로 줄이면 위로, 가로 줄이면 양옆으로 둘. 올가미 돌파도 닿은 적에서 (전: 노린 적 아래 · 화면 끝에서 들어옴)',
      '정령: 닿은 적에서 혼탄이 터져 노린 적에게 꽂힌다 (전: 그 자리에 혼불이 떠서 4~8초 쏨)',
      '놓는 갈래: 함정은 닿은 자리에서 던져져 꽂히고, 떼는 닿은 자리에서 일어나 무리로 날아간다 (놓이는 곳은 그대로). 소환수 · 회전체 · 장판은 그대로',
      '세기는 전과 같게 맞췄다 (아래 숫자)',
    ],
    scenes: [],
  },
  {
    id: 'user',
    title: '1. 유저가 해 본 짝',
    lead: '테슬라 코일(광선 몸)이 지진 적에서 산탄총이 터진다.',
    scenes: [
      ...pair('arm_tesla', 'arm_shotgun', '번개가 닿으면 그 곁에 산탄총 총구(🦌)가 서서 1.6초 난사한다.', '번개가 닿은 적에서 산탄 아홉 발이 둘레 적에게 사방으로 터진다 (적이 모자라면 뒤로 부채꼴). 서는 것 없음.'),
    ],
  },
  {
    id: 'cats',
    title: '2. 고친 갈래마다',
    scenes: [
      ...pair('arm_smg', 'arm_mortar', '기관단총이 맞힌 자리에서 박격포탄이 다른 적에게 쏘아 올려진다 (맞힌 자리가 포대).', '기관단총이 맞힌 자리에 박격포탄이 위에서 바로 떨어진다 (짧은 조준 고리).'),
      ...pair('arm_smg', 'arm_laser', '맞힌 자리(빈 곳)에 박힌 줄기가 노린 적에게 이어진다.', '맞힌 적에서 레이저가 이웃 적으로 사슬처럼 이어진다 (줄 끝이 적을 따라감).'),
      ...pair('arm_cannon', 'arm_r_prism', '포탄이 터진 자리에 박힌 프리즘 줄기.', '포탄이 맞힌 적에서 프리즘 줄기가 이웃으로.'),
      ...pair('arm_laser', 'arm_rhino', '레이저가 지진 적과 상관없이 노린 적 아래 · 화면 끝에서 코뿔소가 들어온다.', '레이저가 지진 적에서 코뿔소가 달려 나간다 (세로 줄이면 위로, 가로 줄이면 양옆으로).'),
      ...pair('arm_pistol', 'arm_sl_fairy', '권총이 맞힌 곳에 빛 정령이 떠서 몇 초 동안 쏜다.', '권총이 맞힌 적에서 혼탄이 터져 둘레 적에게 꽂힌다.'),
      ...pair('arm_cannon', 'arm_tr_mines', '포탄이 터지면 노린 적 발밑에 지뢰가 위에서 떨어진다.', '포탄이 터진 자리에서 지뢰가 던져져 노린 적 발밑에 꽂힌다.'),
      ...pair('arm_g_carbine', 'arm_sw_mosquito', '카빈이 맞히면 무리 위에 모기 떼가 바로 생긴다.', '카빈이 맞힌 적에서 모기 떼가 일어나 무리로 날아간다.'),
    ],
  },
  {
    id: 'two',
    title: '3. 2+1 (몸 하나에 재료 둘)',
    lead: '테슬라 코일 안에 산탄총 · 박격포. 번개가 닿은 적에서 산탄이 터지고, 그 자리에 포탄이 떨어진다.',
    scenes: [
      {
        title: `${N('arm_tesla')} + ${N('arm_shotgun')} + ${N('arm_mortar')} · 전`,
        tag: '전',
        weapons: ['arm_tesla', 'arm_shotgun', 'arm_mortar'],
        fuse: [['arm_tesla', 'arm_shotgun'], ['arm_tesla', 'arm_mortar']],
        fuse4: true,
        v5: true,
        level: 3,
        colors: true,
        olds: [TAG],
        code: 'tesla>shotgun+mortar',
        desc: '총구가 서서 난사하고, 번개가 닿은 자리에서 포탄이 쏘아 올려진다.',
      },
      {
        title: `${N('arm_tesla')} + ${N('arm_shotgun')} + ${N('arm_mortar')} · 지금`,
        tag: '지금',
        weapons: ['arm_tesla', 'arm_shotgun', 'arm_mortar'],
        fuse: [['arm_tesla', 'arm_shotgun'], ['arm_tesla', 'arm_mortar']],
        fuse4: true,
        v5: true,
        level: 3,
        colors: true,
        code: 'tesla>shotgun+mortar',
        desc: '번개가 닿은 적에서 산탄이 사방으로 터지고, 그 자리에 박격포탄이 떨어진다.',
      },
    ],
  },
  {
    id: 'nums',
    title: '숫자 (봇 전 → 지금)',
    lead: NUMS.lead,
    table: NUMS.table,
    list: NUMS.list,
    scenes: [],
  },
];

const page: Page = {
  name: '합성 반응 보이게',
  title: '합성 반응: 몸이 닿은 자리에서 재료가 터진다',
  lead: '왼쪽 전, 오른쪽 지금. 같은 짝 · 같은 난수. 공통 규칙만 바꿨다 (갈래마다 하나).',
  notes: ['수치 src/data/fix-fusevis.ts · 코드 src/sim/fusion.ts "개선 fusevis" · 측정 tools/carry/fusevis.ts (새로 선 것) · tools/meeting/balance-sweep.ts (OLDS=fusevis 가 전).'],
  sections,
};

if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
