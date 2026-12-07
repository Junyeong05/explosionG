import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 적 계급 (12-07, 개선 ranks · src/data/fix-ranks.ts). 유저: "초반부터 유닛들이 다 섞여서 몰려온다.
 * wave 가 progress 됨에 따라 더 상위 유닛들 좀 나오게, 무작정 섞어서 나오게 하지 말고."
 * 같은 봇 판을 웨이브 3 · 6 · 9 · 12 · 15 · 18 에서 시작해 전 (olds: ['ranks']) / 지금 나란히. 시작하자마자 그 웨이브의 큰 파도가 온다.
 */

const SIX = ['arm_gatling:3', 'arm_zap:3', 'arm_area:2', 'arm_minigun:1', 'arm_a_sunray:1', 'arm_su_gorilla:1'];
const load = (xs: string[]) => ({ weapons: xs.map((x) => x.split(':')[0]), levels: Object.fromEntries(xs.map((x) => [x.split(':')[0], Number(x.split(':')[1])])) });

const STAGES: { wave: number; what: string }[] = [
  { wave: 3, what: '일반 무리만, 폭발형이 무리에 한두 마리 끼기 시작 (연쇄 재료)' },
  { wave: 6, what: '돌격형 첫 등장: 큰 파도가 돌격형 줄 (듬성듬성), 이 웨이브 무리 절반 가까이가 돌격형' },
  { wave: 9, what: '장갑 첫 등장: 큰 파도가 장갑 줄. 일반은 줄고 돌격형은 따로 무리로' },
  { wave: 12, what: '보호막 첫 등장. 일반 무리는 다섯 중 하나꼴' },
  { wave: 15, what: '분열 첫 등장. 무리마다 한 종류라 어느 무리가 뭔지 바로 보인다' },
  { wave: 18, what: '윗급 넷이 고루, 일반은 열 중 하나꼴' },
];

const scene = (wave: number, old: boolean, what: string): Scene => ({
  ...load(SIX),
  run: { wave, seed: 4, level: 6 + wave, runMult: 1.1 ** Math.max(0, wave / 3) },
  seconds: 22,
  art: true,
  colors: true,
  motif: true,
  phone: true,
  olds: old ? ['ranks'] : [],
  title: `웨이브 ${wave} · ${old ? '전' : '지금'}`,
  tag: old ? '전' : '지금',
  desc: old ? '무리 안 한 마리마다 따로 뽑아서, 풀린 종류가 무리마다 다 섞여 내려온다.' : what,
});

const sections: Section[] = [
  {
    id: 'waves',
    title: '웨이브 따라 전 / 지금',
    lead: '같은 봇 판 (무기 여섯, 씨앗 4) 을 웨이브마다 시작. 왼쪽 전, 오른쪽 지금.',
    scenes: STAGES.flatMap((s) => [scene(s.wave, true, s.what), scene(s.wave, false, s.what)]),
  },
  {
    id: 'rule',
    title: '규칙',
    list: [
      '무리는 한 종류: 대장 종류 하나를 뽑아 무리 전체가 그 종류. 폭발형만 연쇄 재료라 웨이브 3 부터 한 마리마다 18% 로 낀다',
      '계급: 일반 → 돌격 (웨이브 6) → 장갑 (9) → 보호막 (12) → 분열 (15). 나오는 웨이브는 전과 같다',
      '처음 나오는 웨이브는 그 적이 주인공: 웨이브 바뀔 때 오는 큰 파도가 전부 그 적, 그 웨이브 무리 몫 ×1.8',
      '나온 뒤로 몫이 웨이브마다 +8% (×1.5 까지), 일반은 웨이브마다 −5% (35% 바닥) → 뒤로 갈수록 윗급 무리',
      '윗급 무리는 마릿수가 적다 (돌격 ÷2.2 · 장갑 ÷1.6 · 보호막 ÷1.4 · 분열 ÷1.6), 적 체력 ×0.72 로 판 어려움은 전과 같게 (봇 64판 끝 웨이브 17.9 → 18.9, 차 +1.0 ± 1.2)',
      '판에서 잰 새로 나온 적 중 일반: 웨이브 1~5 60~100% (나머지 폭발형) · 6 39% · 10 21% · 13 22% · 16 11%',
      '챕터 모드는 제 명단대로 (그대로). 수치 src/data/fix-ranks.ts, 고치기 전 꼬리표 ranks',
    ],
    scenes: [],
  },
];

const page: Page = {
  name: '적 계급',
  title: '적 계급 — 웨이브 따라 윗급 적',
  lead: '초반엔 일반 무리, 웨이브가 오를수록 돌격 · 장갑 · 보호막 · 분열 무리가 차례로. 무리는 한 종류로 와서 섞여 몰려오지 않는다.',
  sections,
};
mount(page);
