import { ARMS } from '../../../src/data/chaos';
import { PUNCH } from '../../../src/data/fix-punch';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 punch (12-02 유저: "해 보면서 느낀 건 타격감이 좀 덜하다", "아이디어는 막 도파민 이런 거였는데 루즈하다").
 * 그림 · 소리 · 진동 · 화면 멈칫만 (판 규칙 · 피해 · 난수 그대로). 같은 장면을 전 (olds: ['punch']) · 지금으로 나란히.
 * 진단 · 숫자는 docs/design/punch.md, 봇 측정 tools/meeting/punch.ts
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const ms = (s: number) => `${Math.round(s * 1000)}ms`;

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string, chaos = true): Scene[] => {
  const fx = chaos ? { colors: true, fuse4: true, v5: true } : {};
  return [
    { ...base, ...fx, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['punch'] },
    { ...base, ...fx, title: `${title} · 지금`, tag: '지금', desc: descNow },
  ];
};

/** 봇 엔드리스 판 (씨앗 8, 6분) 무기 열둘 그대로 (r2-ident 와 같음) */
const BRAWL = ['arm_t_battery', 'arm_bomb', 'arm_su_fox', 'arm_a_boltrain', 'arm_g_candy', 'arm_sp_wheel', 'arm_tr_lego', 'arm_r_hyper', 'arm_sl_crystal', 'arm_c_sled', 'arm_sp_firewheel', 'arm_t_frostshell'];
const BRAWL_LV = { arm_t_battery: 2, arm_bomb: 3, arm_su_fox: 5, arm_a_boltrain: 5, arm_sl_crystal: 3 };
/** 씨앗 3, 7분: 무기 열다섯 (프레임 시간 잰 장면) */
const BRAWL15 = ['arm_volcano', 'arm_pistol', 'arm_tr_cheese', 'arm_f_flowers', 'arm_sw_butterfly', 'arm_water', 'arm_c_bumper', 'arm_flametower', 'arm_su_zombie', 'arm_th_curling', 'arm_bomb', 'arm_zap', 'arm_mine', 'arm_flame', 'arm_slash'];

const S = PUNCH.stop;
const sections: Section[] = [
  {
    id: 'nums',
    title: '진단 → 지금 (봇 판)',
    lead: '봇 엔드리스 도파민 판 12 (초반 = 첫 60초) · 8분까지 산 6 판의 마지막 2분 (후반). 묵직한 순간 = 흔들림 · 멈칫 · 큰 터짐 · 연쇄 표시 중 하나라도 있는 0.1초 칸 (초당).',
    table: [
      ['무엇', '전 (초반 · 후반)', '지금 (초반 · 후반)'],
      ['묵직한 순간 /초', '0.15 · 2.47', '0.46 · 3.58'],
      ['화면 멈칫 /초', '없음 (30연쇄 슬로모션 0 · 0.02)', '0.30 · 1.05 (멈춘 시간 1% · 4%)'],
      ['흔들림 1px+ 시작 /초', '0.00 · 0.58 (흔들린 시간 0% · 23%)', '0.28 · 0.92 (2% · 29%)'],
      ['큰 터짐 /초', '0.10 · 8.76 (반경 60+ 고리 · 보스 처치)', '0.56 · 10.72 (+ 크게 넘친 처치)'],
      ['연쇄 표시 /초', '0.12 · 0.21 (위 가운데 숫자뿐)', '0.36 · 2.61 (그 자리 "연쇄 ×N")'],
      ['맞을 때', '색 0.06초 (같은 적 0.15초에 한 번)', '+ 1.6~6px 밀려 보임 · 찌그러짐 0.1초'],
      ['죽을 때', '가는 불똥 여섯 (크기 · 넘친 피해와 상관없이)', '적 색 조각 7~16 (넘친 만큼 많이 · 멀리) + 몸이 부풀며 사라짐'],
      ['소리', '터짐 사건에만 펑 (초반 처치 대부분 소리 없음)', '+ 처치 쿵 · 연쇄 음 한 칸씩 · 멈칫 붐 · 맞음 톡'],
      ['진동', '폭탄 탭 · 보스 처치 · 폭주', '+ 멈칫 순간만 짧게 (작은 순간 0.6초에 한 번)'],
      ['밝은 화소 (무기 12 · 15)', '3.54% · 2.68%', '3.53% · 2.71% (다른 장면 +0.02~0.11%p)'],
      ['한 프레임 그리기 (무기 15 · 12)', '10.58 · 9.84ms', '10.41 · 9.98ms (같은 꼴, 흔들림 ±2%)'],
    ],
    scenes: [],
  },
  {
    id: 'rule',
    title: '바뀐 것',
    lead: '판 규칙 · 피해 · 난수는 그대로, 그림 · 소리 · 진동 · 화면 시간만. 0.25× 로 보면 멈칫이 네 배 길게 보인다. 위 "소리" 를 켜면 화면 가운데 카드 하나만 소리를 낸다.',
    list: [
      `맞은 적: ${ms(PUNCH.hit.sec)} 동안 맞은 쪽 반대로 ${PUNCH.hit.knock}~${PUNCH.hit.knockMax}px 밀려 보이고 (그 프레임에 깎인 체력 몫만큼) 맞은 축으로 찌그러진다. 적 자리는 그대로`,
      '죽는 적: 예전 가는 불똥 여섯 대신 적 색 조각 (어두운 테두리) 이 맞은 쪽으로 튀고, 몸이 한 번 부풀며 사라진다. 크게 넘친 피해 (체력의 두 배) 면 조각이 두 배 가까이 · 멀리',
      `화면 멈칫 ${ms(S.min)}~${ms(S.max)}: ${S.window}초 안에 ${S.multi}마리 이상 잡을 때 · 연쇄 이정표 (${PUNCH.milestones.slice(0, 5).join(' · ')} …) · 큰 적 · 체력 ${S.over}배 넘게 넘친 처치 · 보스가 0.5초에 체력 ${Math.round(S.bossFrac * 100)}% 넘게 맞을 때, 보스 처치 ${ms(S.bossKill)}. 끝나고 ${S.gap}초는 다시 안 멈추고 멈춘 시간은 길게 봐 ${Math.round(S.share * 100)}% 까지`,
      `화면 흔들림: 위 순간에 세기 비례, 1초에 더하는 양 상한 · 최대 ${(PUNCH.shake.cap ** 2 * 7).toFixed(1)}px (보스 처치 · 놓침은 예전 그대로)`,
      `연쇄: 한 공격이 ${PUNCH.chain.min}마리 이상 잡으면 그 자리에 "연쇄 ×N" 이 커지며 뜬다. 이어 잡을 때마다 같은 글이 커졌다 돌아오고, N 이 클수록 글이 크고 연쇄 색 (주황 → 분홍 → 보라 → 파랑). 처치 고리도 단계마다 커진다`,
      '소리: 처치 쿵 · 연쇄마다 한 칸씩 오르는 음 · 멈칫과 같이 낮은 붐 · 맞음 톡. 종류마다 간격 아래는 건너뛰고 눌러 줘서 겹쳐도 시끄럽지 않게. 진동은 멈칫 순간만 짧게',
    ],
    scenes: [],
  },
  {
    id: 'early',
    title: '초반 웨이브 (무기 셋)',
    lead: '왼쪽 전, 오른쪽 지금. 같은 장면 · 같은 난수. 카드를 누르면 처음부터.',
    scenes: pair(
      { weapons: ['arm_pistol', 'arm_cannon', 'arm_chicken'], level: 2, keep: 12, hpMul: 1.2 },
      `초반: ${N('arm_pistol')} · ${N('arm_cannon')} · ${N('arm_chicken')}`,
      '맞으면 색만 잠깐 바뀌고, 죽으면 가는 불똥 여섯과 함께 사라진다. 흔들림 · 멈칫 없음.',
      '맞은 적이 밀려 보이고 찌그러진다. 죽으면 조각이 튀고 몸이 부풀며 터진다. 한꺼번에 셋 이상 잡으면 멈칫.',
    ),
  },
  {
    id: 'sweep',
    title: '무리를 한꺼번에 쓸어 낼 때',
    lead: '폭발 무기 셋, 적이 촘촘히.',
    scenes: pair(
      { weapons: ['arm_mortar', 'arm_rocket', 'arm_whale'], level: 3, keep: 30, hpMul: 2 },
      `쓸기: ${N('arm_mortar')} · ${N('arm_rocket')} · ${N('arm_whale')}`,
      '여럿이 한꺼번에 죽어도 한 마리씩 죽을 때와 같은 작은 불똥. 위 가운데 숫자만.',
      '한 번에 여럿 잡으면 멈칫 + 흔들림, 그 자리에 "연쇄 ×N" 과 커지는 고리.',
    ),
  },
  {
    id: 'chain',
    title: '긴 연쇄',
    lead: '도파민 모드는 한 공격이 잡은 수가 연쇄다 (적이 죽으며 터지지 않음). 챕터 모드는 폭발형이 죽으며 터져 이어진다.',
    scenes: [
      ...pair(
        { weapons: ['arm_whale', 'arm_mlrs', 'arm_tr_nuke'], level: 3, keep: 40, hpMul: 1.2 },
        `도파민: ${N('arm_whale')} · ${N('arm_mlrs')} · ${N('arm_tr_nuke')}`,
        '큰 한 방에 열 마리 넘게 죽어도 위 가운데 숫자뿐.',
        '"연쇄 ×N" 이 잡을 때마다 커지고 (6 · 10 · 15 · 20 에서 멈칫 · 흔들림 · 큰 고리), 소리는 한 칸씩 오른다.',
      ),
      ...pair(
        { weapons: [], classic: true, kinds: { explosive: 55, normal: 35, armored: 10 }, tapFull: true, augs: ['chain_depth', 'chain_depth', 'chain_radius', 'chain_radius'], keep: 34, hpMul: 1 },
        '챕터 모드: 폭발형 연쇄',
        '연쇄 폭발 고리 · 위 가운데 CHAIN 숫자. 30연쇄 슬로모션은 게임에만 (여기 없음).',
        '터질 때마다 "연쇄 ×N" 이 따라가며 커지고, 고리가 단계마다 커진다.',
        false,
      ),
    ],
  },
  {
    id: 'boss',
    title: '보스 맞을 때',
    lead: `보스 하나 (증식체). 0.5초에 체력 ${Math.round(S.bossFrac * 100)}% 넘게 맞으면 멈칫 (${S.bossGap}초에 한 번까지), 죽으면 ${ms(S.bossKill)}.`,
    scenes: pair(
      { weapons: ['arm_pistol', 'arm_mortar', 'arm_rocket'], level: 3, keep: 8, hpMul: 1.5, boss: { id: 'proliferator', hpMul: 0.25, every: 2 }, seconds: 20 },
      `보스: ${N('arm_pistol')} · ${N('arm_mortar')} · ${N('arm_rocket')}`,
      '보스는 색만 잠깐 바뀐다. 죽으면 흔들림 · 번쩍 · 불똥.',
      '큰 한 방에 보스가 밀려 보이고 찌그러지며 멈칫. 죽으면 길게 멈추고 조각이 크게 튄다.',
    ),
  },
  {
    id: 'brawl',
    title: '무기 열둘 · 열다섯 난전',
    lead: '봇 판 그대로. 멈칫은 간격 상한에 걸려 1초에 한 번 남짓.',
    scenes: [
      ...pair(
        { weapons: BRAWL, levels: BRAWL_LV, level: 1, fuse: [['arm_t_battery', 'arm_bomb'], ['arm_su_fox', 'arm_a_boltrain']], taps: true, keep: 22, hpMul: 8, seconds: 24, wide: true },
        '무기 열둘',
        '처치마다 같은 작은 불똥, 위 가운데 숫자.',
        '조각 · 연쇄 ×N · 멈칫 (간격 상한) · 흔들림 (상한).',
      ),
      ...pair(
        { weapons: BRAWL15, levels: { arm_volcano: 5, arm_pistol: 3 }, level: 1, fuse: [['arm_volcano', 'arm_pistol']], taps: true, keep: 22, hpMul: 8, seconds: 24, wide: true },
        '무기 열다섯',
        '처치마다 같은 작은 불똥.',
        '조각 · 연쇄 ×N · 멈칫 · 흔들림. 한 프레임 그리기 시간은 전과 같은 꼴 (docs/design/punch.md).',
      ),
    ],
  },
];

const page: Page = {
  name: '타격감',
  title: '타격감: 맞을 때 · 죽을 때 · 연쇄',
  lead: '왼쪽 전, 오른쪽 지금. 같은 장면 · 같은 난수 · 같은 피해 (그림 · 소리 · 화면 시간만). 카드 아래 "멈칫 N" 은 그 판에서 멈춘 수.',
  sections,
};

mount(page);
