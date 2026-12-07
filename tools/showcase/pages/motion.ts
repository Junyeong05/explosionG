import { mount, type Page, type Scene } from '../runtime';

/**
 * 움직임 다듬기 (12-07 유저: "부메랑이 날아갔다 돌아올 때 휙 돌아서 오고 속도가 바뀌는 게 이상하다,
 * 무기 컨셉이랑 안 맞는 이상한 움직임 더 있는지 체크해 봐" · "천사는 뭔 기술인지 모르겠다").
 * 부메랑 (회전체 공통): 꼬리표 sawback, 수치 src/data/fx-lines.ts SAW_BACK. 전/지금.
 */
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 12, hpMul: 6, seconds: 20, colors: true, art: true };
const one = (id: string, lv: number): Omit<Scene, 'title' | 'desc'> => ({ ...look, weapons: [id], levels: { [id]: lv } });
const pair = (b: Omit<Scene, 'title' | 'desc'>, old: string[], name: string, before: string, now: string): Scene[] => [
  { ...b, olds: old, title: `${name} · 전`, tag: '전', desc: before },
  { ...b, title: `${name} · 지금`, tag: '지금', desc: now },
];
const sections: Page['sections'] = [
  {
    id: 'boomerang',
    title: '부메랑: 빠르기 그대로 큰 호로 돌아온다',
    scenes: [
      ...pair(one('arm_sp_boomerang', 3), ['sawback'], '부메랑 Lv3', '끝 0.5초에 휙 돌아서고, 남은 시간에 닿으려 빨라진다 (최대 2.4배).', '끝 1초 전부터 같은 빠르기로 호를 그리며 돌아와 손에 닿는다.'),
      ...pair(one('arm_sp_disc', 3), ['sawback'], '원반 Lv3', '같은 코드: 휙 돌고 빨라짐.', '부드럽게 돌아온다.'),
    ],
  },
];
const page: Page = {
  name: '움직임 다듬기',
  title: '무기 움직임: 컨셉과 안 맞는 것 고치기',
  lead: '날아갔다 돌아오는 것 · 쏘는 것 · 떠 있는 것이 이름대로 보이게. 카드마다 전 / 지금.',
  sections,
};
mount(page);
