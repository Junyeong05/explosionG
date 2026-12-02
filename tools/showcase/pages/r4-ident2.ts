import { ARMS } from '../../../src/data/chaos';
import { IDENT2 } from '../../../src/data/fix-ident2';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 ident2 (12-02 4라운드, 유저: "무기가 많다는 게 과해서 뭐가 뭔지 잘 모르겠다"). 무기 자리 제한은 하지 않음 (유저 결정 대기).
 * 그림만 (판 규칙 · 피해 · 난수 그대로). 같은 장면을 전 (olds: ['ident2']) · 지금으로 나란히. 정리 docs/design/ident.md 4라운드
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const F = IDENT2.focus;

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, colors: true, fuse4: true, v5: true, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['ident2'] },
  { ...base, colors: true, fuse4: true, v5: true, title: `${title} · 지금`, tag: '지금', desc: descNow },
];

/** 봇 엔드리스 판 (씨앗 3) 무기 열둘 · 열여섯 그대로 (6분 · 8분). 달 폭격 안에 권총 */
const B12 = ['arm_a_moon', 'arm_pistol', 'arm_g_spread', 'arm_flamer', 'arm_c_ambulance', 'arm_archer', 'arm_glauncher', 'arm_sw_ladybug', 'arm_tornado', 'arm_whale', 'arm_bomb', 'arm_mine'];
const B16 = [...B12, 'arm_zap', 'arm_flame', 'arm_snipe', 'arm_slash'];
/** 씨앗 47 · 8분: 무기 열여섯 (같은 색 넷) */
const B16B = ['arm_th_pinata', 'arm_coins', 'arm_c_rocketcart', 'arm_c_sled', 'arm_satellite', 'arm_glauncher', 'arm_su_zombie', 'arm_mlrs', 'arm_g_dmr', 'arm_rocket', 'arm_sl_alien', 'arm_bomb', 'arm_r_freeze', 'arm_slash', 'arm_zap', 'arm_snipe'];
const brawl = (ws: string[], fuse: [string, string][], lv: Record<string, number>) => ({ weapons: ws, level: 3, levels: lv, fuse, taps: true, keep: 22, hpMul: 8 });
const S12 = brawl(B12, [['arm_a_moon', 'arm_pistol']], { arm_a_moon: 5 });
const S16 = brawl(B16, [['arm_a_moon', 'arm_pistol']], { arm_a_moon: 5 });
const S16B = brawl(B16B, [['arm_th_pinata', 'arm_coins']], { arm_th_pinata: 5 });
const AT = 3.5;

const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `카드를 고른 순간 (새 무기 · 레벨 업 · 합성): 그 무기가 처음 무언가 낸 때부터 ${F.sec}초 (합성 ${F.fuseSec}초), 판 위 다른 무기 공격은 어두운 막 아래로 (막 ${Math.round(F.veil * 100)}%, 받침 줄 ${Math.round(F.strip * 100)}%), 적과 그 무기의 탄 · 소환수 · 터짐 고리 · 불똥 · 피해 숫자 · 장판은 막 위에 그대로. 작은 탄 · 소환수는 둘레에 몸 색 고리 (새로 나온 것 ${F.tag.max}개까지). 그 받침만 막에 구멍이 나 몸 색 고리가 숨 쉬고 위에 작은 화살표`,
      '전에는 레벨 업 · 새 무기만 1.2초, 판 위 물체만 40% 옅게 (터짐 고리 · 불똥 · 숫자 · 장판은 다른 무기 것도 그대로 밝았다). 합성 카드는 없었다. 쿨이 길어 늦게 쏘면 집중이 먼저 끝났다',
      `아직 안 쐈으면 쏠 때까지 기다린다 (최대 ${F.wait}초, 손 무기는 누를 때). 고르자마자 다음 카드가 기다리면 마지막 카드만`,
      '같은 색 무기 (무기 12+ 면 팔레트 11색이 모자람): 나중에 그 색을 받은 무기의 터짐 고리 · 불똥 · 충격 고리 · 받침 고리가 점선. 봇 판에서 색을 나눈 짝은 모두 손 무기와 (손 무기가 나중에 받는다). 먼저 얻은 무기 모습은 그대로',
      '판 결과 그대로 (그리기만): 같은 장면 처치 · 피해 같음 (tests/ident2.test.ts), 봇 엔드리스 판 같은 씨앗 같은 결과',
    ],
    scenes: [],
  },
  {
    id: 'nums',
    title: '숫자',
    lead: '고른 직후 몫 = 그 무기가 처음 보인 뒤 1.3초, 판 위 공격 그림 (탄 · 소환수 · 터짐 · 불똥 · 숫자 · 장판) 의 화소 대비 중 그 무기 것 (같은 프레임을 그 무기 것만 뺀 그림 · 공격 그림을 다 뺀 그림과 비교, 0.1초마다, 씨앗 셋). 또렷한 화소 = 배경과 크게 다른 공격 화소 중 그 무기 것. 같은 색 짝 = 한 화면에 같은 모양 · 같은/비슷한 색 (ΔE2000 15 미만) 인 무기 짝 (2라운드 ident 도구).',
    table: [
      ['무엇', '전', '지금'],
      ['고른 직후 몫: 레벨 업 (중력 폭탄, 무기 12)', '25% (또렷한 화소 12%)', '35% (35%)'],
      ['새 무기 (로켓 런처, 13번째)', '1.6% (0.9%)', '5.7% (12%)'],
      ['합성 카드 (화염방사기 + 토네이도)', '6.9% (9.8%)', '20% (63%)'],
      ['레벨 업 (토네이도, 무기 16)', '9.5% (17%)', '18% (44%)'],
      ['합성 카드의 집중', '없음', `${F.fuseSec}초`],
      ['같은 색 몸 (봇 판 무기 12 · 16)', '0 · 3~4 짝 (모두 손 무기와)', '그대로 (색은 11 뿐), 나중에 받은 쪽에 점선'],
      ['한 화면 같은 모양 · 같은/비슷한 색 무기 짝 (무기 16 봇 판 셋 · 15)', '0.2 · 0.4 · 0.4 · 0.3', '0.0 · 0.0 · 0.0 · 0.0'],
      ['밝은 화소 (무기 16, 집중 없을 때)', '2.02% · 2.28%', '2.01% · 2.27%'],
      ['밝은 화소 (고른 뒤 1.5초)', '2.11% · 3.11%', '1.21% · 1.13% (다른 무기 공격이 어두워져서)'],
      ['한 프레임 그리기 (무기 16)', '7.8ms', '8.0ms (흔들림 ±10% 안, 집중 중 같은 상태 켬/끔 −0.3 ~ +1.2ms)'],
      ['봇 엔드리스 8판 (같은 씨앗)', '웨이브 · 분 · 피해 · 무기 수', '한 자리까지 같음'],
    ],
    scenes: [],
  },
  {
    id: 'pick',
    title: '카드를 고른 순간',
    lead: `봇 판 무기 열둘 그대로, ${AT}초에 카드를 고른다 (멈춤 · 0.25× 로 보면 잘 보인다). 카드를 누르면 처음부터.`,
    scenes: [
      ...pair({ ...S12, levelUps: [[AT, 'arm_whale']], seconds: 8 }, `무기 12 · 레벨 업: ${N('arm_whale')}`, '"Lv 3 → 4" 글과 받침 고리. 판 물체만 1.2초 옅어지고 (적도) 터짐 · 불똥 · 숫자는 다른 무기 것도 그대로.', '다른 무기 공격은 막 아래, 적과 중력 폭탄의 낙하 · 터짐 · 숫자만 밝다. 받침에 고리 · 화살표.'),
      ...pair({ ...S12, levelUps: [[AT, 'arm_rocket']], seconds: 8 }, `무기 12 → 13 · 새 무기: ${N('arm_rocket')}`, '새 받침과 "Lv 1 → 2" 글 (새 무기는 가진 무기 레벨 근처에서 시작). 첫 발이 나갈 때쯤 집중이 끝나 간다.', '첫 발을 쏜 때부터 집중: 날아가는 로켓 둘레에 고리, 터짐만 밝고, 새 받침에 고리 · 화살표.'),
      ...pair({ ...S12, pick: [{ at: AT, a: 'arm_flamer', b: 'arm_tornado' }], seconds: 8 }, `무기 12 · 합성 카드: ${N('arm_flamer')} + ${N('arm_tornado')}`, '변신 장면과 이름. 판에서는 합친 무기 공격이 다른 무기 것과 섞인다.', `변신 장면 뒤 ${F.fuseSec}초 합친 몸이 낸 것 (반응까지) 만 밝다.`),
      ...pair({ ...S16, levelUps: [[AT, 'arm_tornado']], seconds: 8 }, `무기 16 · 레벨 업: ${N('arm_tornado')}`, '손 무기 넷까지 더한 난전. 토네이도가 어디 있는지 찾아야 한다.', '토네이도만 밝고 다른 무기 공격은 막 아래.'),
    ],
  },
  {
    id: 'mark',
    title: '같은 색 무기 (무기 16)',
    lead: '봇 판 무기 열여섯 그대로. 색은 같고, 나중에 받은 손 무기의 터짐 · 불똥 · 충격 고리가 점선.',
    scenes: [
      ...pair({ ...S16, seconds: 20 }, `씨앗 3: ${N('arm_a_moon')} = ${N('arm_zap')} 외 셋`, '같은 색 터짐 고리가 어느 무기 것인지 모양으로는 알 수 없다.', '손 무기 (번개 · 화염 · 저격 · 베기) 터짐은 점선 고리 · 점 불똥.'),
      ...pair({ ...S16B, seconds: 20 }, `씨앗 47: ${N('arm_th_pinata')} = ${N('arm_slash')} 외 셋`, '집속 수류탄과 베기 손의 터짐 고리 · 불똥이 같은 모양 · 같은 색.', '나중에 받은 쪽 (베기 손 · 번개 손 · 저격 손 · 냉동 광선) 이 점선. 냉동 광선 받침 고리도 점선.'),
    ],
  },
  {
    id: 'run',
    title: '실제 판 (봇이 카드를 고른다)',
    lead: '웨이브 20 부터, 봇 엔드리스 판 (씨앗 3) 무기 열여섯. 봇이 레벨 업 카드를 고를 때마다 그 무기만 잠깐 밝다.',
    scenes: [
      ...pair({ ...S16, taps: false, run: { wave: 20, seed: 3, level: 1, runMult: 2.2, fuse: [] }, seconds: 40 }, '웨이브 20 · 무기 16', '고른 무기 물체만 잠깐 옅게 나머지를 덮는다 (터짐 · 숫자 그대로).', '고른 무기 것만 막 위에. 손 무기 터짐은 점선.'),
    ],
  },
];

const page: Page = {
  name: '무기 많아도 구분',
  title: '무기가 많아도 뭐가 뭔지: 고른 순간 집중 · 같은 색에 무늬',
  lead: '왼쪽 전, 오른쪽 지금. 같은 장면 · 같은 난수 · 같은 피해 (그리기만). 무기 자리 제한은 안 함.',
  sections,
};

if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
