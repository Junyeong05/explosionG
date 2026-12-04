import { TENSION } from '../../../src/data/fix-tension';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 tension (12-02 4라운드, 유저: "전장 자체가 루즈해서 도파민 맛이 안 난다"): 방어선 앞 긴장 · 아슬아슬함.
 * 위험은 그대로 두고 (적 · 웨이브 · 조준 그대로) 위험이 보이게 · 들리게 + 넘기면 보상. 실제 판 (봇) 을 전 (olds: ['tension']) / 지금 나란히.
 * 장면은 선에 적이 몰리게 웨이브를 높게 시작하고 무기를 적게 (tools/showcase/runtime.ts Scene.run). 진단 · 숫자는 docs/design/tension.md
 */
const W10 = ['arm_tr_spikes:1', 'arm_f_jelly:1', 'arm_m_charm:1', 'arm_gatling:3', 'arm_minigun:1', 'arm_a_sunray:1', 'arm_zap:3', 'arm_su_gorilla:1', 'arm_r_moonbeam:1', 'arm_area:2', 'arm_th_pan:1', 'arm_power:1'];
const SIX = ['arm_gatling:3', 'arm_zap:3', 'arm_area:2', 'arm_minigun:1', 'arm_a_sunray:1', 'arm_su_gorilla:1'];
const TWO = ['arm_gatling:3', 'arm_zap:3'];
const load = (xs: string[]) => ({ weapons: xs.map((x) => x.split(':')[0]), levels: Object.fromEntries(xs.map((x) => [x.split(':')[0], Number(x.split(':')[1])])) });

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['tension'], colors: true },
  { ...base, title: `${title} · 지금`, tag: '긴장', desc: descNow, colors: true },
];

const T = TENSION;
const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `선 눈금: 선 위 ${T.zone}px 안에 들어온 적 아래, 선 위에 단단한 막대가 솟는다. 가까울수록 높고 (${T.tick.h0} → ${T.tick.h1}px) 빨강 → 주황, 아주 가까우면 깜빡. 적이 죽거나 넘어도 천천히 내려감. 판 위로는 ${T.tick.h1}px 까지만`,
      `적 표시: 선 ${T.close}px 안 가장 가까운 ${T.mark.max}마리 아래에 주황 꺾쇠 ⌄ (선 쪽, 아주 가까우면 두 겹). 가까울수록 크고 빨리 깜빡. 돌격형 ▼ 몸과 헷갈리지 않게 속이 빈 꺾쇠, 적 색 · 무기 색은 그대로`,
      `아슬: 선 ${T.clutch.zone}px 안에서 잡으면 그 자리에 "아슬!" (이어 잡으면 ×N), 경험치 점이 경험치 막대로 날아가 막대가 ${Math.round(T.clutch.xpFrac * 100)}% 더 찬다 (판 시간 1초에 ${T.clutch.perSec}번까지), 짧게 오르는 두 음. ${T.clutch.stopZone}px 안이면 ${Math.round(T.clutch.stop * 1000)}ms 멈칫`,
      `마지막 목숨: 심장 박동 소리 (${T.heart.period}초, 선 ${T.close}px 안에 적이 있으면 ${T.heart.fast}초) + 화면 가장자리 ${T.heart.frame}px 테두리가 박동에 맞춰 진해지고, 남은 목숨 칸이 뛴다. 판 안은 물들이지 않음`,
      `목숨 깎일 때: ${Math.round(T.leak.stop * 1000)}ms 멈칫 · 흔들림 더 (0.35 → 0.65) · 선에 금 · 그 자리 "−1" · 위 목숨 칸이 하얗게 번쩍하고 조각으로 깨짐 · 테두리 한 번 번쩍 · 낮은 쿵 · 진동`,
      '그대로: 적 · 웨이브 · 무기 조준 (선 쪽 적부터 쏘는 무기는 원래 그렇다). 네온 없음 (빛 번짐 · 더해 밝히기 없이 단단한 색 + 어두운 테두리), 벽 판 · 다듬기 전 미리보기는 그대로',
    ],
    scenes: [],
  },
  {
    id: 'nums',
    title: '진단 → 지금 (봇 판)',
    lead: '봇 엔드리스 도파민 판 (tools/meeting/tension.ts 씨앗 16, 판 길이 meta-power.ts 64판). 전 = OLDS=tension. 그림 숫자는 이 페이지 장면을 아슬 경험치만 끄고 같은 판 흐름으로 30초 (밝은 화소 = 밝기 0.55+).',
    table: [
      ['무엇', '전', '지금'],
      ['선 140px 안에 적이 있는 초', '판의 13% (마지막 1분 빼면 5%, 마지막 1분 50%)', '그대로 (위험은 안 늘림)'],
      ['└ 그중 알아챌 신호가 있는 초', '9% (목숨 깎인 그 초에 선 번쩍뿐)', '100% (선 눈금 · 70 안이면 꺾쇠 ⌄)'],
      ['새는 적이 선 140 · 70 안에 머문 시간', '4.0초 · 2.0초 동안 아무 표시 없음', '같은 시간 동안 눈금 · 꺾쇠로 보임'],
      ['선 70 안에서 잡은 처치 (판마다)', '20 (마지막 1분 밖은 1.6), 표시 없음', '같은 수 → "아슬!" · 경험치 · 소리'],
      ['마지막 목숨으로 버틴 시간 (판마다)', '1.7초 (아무 표시 없음)', '심장 박동 · 테두리'],
      ['목숨 깎일 때', '선 0.4초 굵어짐 · 흔들림 0.86px · 붕', '+ 멈칫 · 흔들림 3px · 금 · −1 · 칸 깨짐 · 쿵 · 진동'],
      ['아슬 (판마다)', '표시 없음', '처치 19 · 글 11 · 경험치 막대 +0.57 레벨'],
      ['64판 웨이브 · 판 길이', '24.28 · 7.12분', '24.14 · 7.09분 (같은 씨앗 −0.14 ± 0.44)'],
      ['웨이브 10 전에 끝난 판 · 레벨', '2 · 30.1', '3 · 30.5'],
      ['밝은 화소 (같은 판 흐름): 선 앞 · 무너질 때', '3.93% · 1.94%', '3.95% · 2.01%'],
      ['한 프레임 그리기: 무기 열둘 · 선 앞 · 무너질 때', '9.34 · 6.33 · 4.89ms', '9.28 · 6.49 · 5.18ms'],
    ],
    scenes: [],
  },
  {
    id: 'front',
    title: '선 앞 공방',
    lead: '웨이브 12 로 건너뛰고 무기 여섯 (레벨 15). 몰아침이 선 가까이까지 밀려 오고, 가끔 하나씩 샌다.',
    scenes: [
      ...pair({ ...load(SIX), run: { wave: 12, seed: 4, level: 15, runMult: 1.331 }, seconds: 40 }, '선 앞 공방', '적이 선 바로 앞까지 와도 화면은 똑같다. 새면 선이 잠깐 굵어진다.', '선 위에 눈금이 솟고 가까운 적 아래 꺾쇠 ⌄ 가 깜빡인다. 선 앞에서 잡으면 "아슬!" 과 경험치 점, 새면 금 · −1 · 쿵.'),
    ],
  },
  {
    id: 'last',
    title: '마지막 목숨 · 무너질 때',
    lead: '웨이브 10 · 무기 둘 (레벨 15) 로 선이 계속 밀린다. 목숨은 늘 하나로 보여 준다 (판은 안 끝남).',
    scenes: [
      ...pair({ ...load(TWO), run: { wave: 10, seed: 4, level: 15, runMult: 1.331 }, seconds: 30, tensionLife: 1 }, '마지막 목숨', '목숨 칸 하나만 남아도 화면 · 소리는 평소와 같다.', '가장자리 테두리가 심장 박동에 맞춰 진해지고 남은 칸이 뛴다 (가까운 적이 있으면 빨리). 새면 칸이 깨진다.'),
    ],
  },
  {
    id: 'surge',
    title: '무기 열둘 몰아침',
    lead: '웨이브 14 · 봇 판 무기 열둘 (레벨 15). 무기 공격이 많은 화면에서도 신호가 판을 덮지 않는지.',
    scenes: [
      ...pair({ ...load(W10), run: { wave: 14, seed: 4, level: 15, runMult: 1.331 }, seconds: 40 }, '몰아침', '큰 파도가 선 근처까지 내려와도 아무 신호가 없다.', '선 근처까지 내려온 줄 아래에만 눈금, 가장 가까운 몇 마리에만 꺾쇠 ⌄. 무기 색 · 적 색 그대로.'),
    ],
  },
  {
    id: 'calm',
    title: '평소 (판 처음)',
    lead: '같은 씨앗 판 처음 30초. 적이 위쪽에서 죽는 동안은 아무것도 더 안 보인다.',
    scenes: [
      ...pair({ weapons: [], run: { wave: 1, seed: 3 }, seconds: 30 }, '판 처음', '판 처음 30초.', '같은 30초: 선 가까이 오는 적이 없으면 신호도 없다.'),
    ],
  },
];

const page: Page = {
  name: '방어선 긴장',
  title: '방어선 앞 긴장: 아슬아슬하게',
  lead: '12-02 "전장 자체가 루즈해서 도파민 맛이 안 난다". 위험은 그대로 두고 (일찍 끝나는 판이 늘지 않게) 적이 선에 다가오면 보이고, 마지막 목숨이면 들리고, 선 앞에서 잡으면 보상. 실제 판 (봇) 을 전 / 지금 나란히.',
  notes: ['카드를 누르면 처음부터. 위 칸 숫자: 웨이브 · 화면 안 적 · 처치 · 놓침 · 아슬 · 멈칫. 위 "소리" 를 켜면 화면 가운데 카드 하나만 소리 (심장 · 아슬 · 쿵).'],
  sections,
};

mount(page);
