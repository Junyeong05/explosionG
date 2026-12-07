import { mount, type Page, type Scene } from '../runtime';

/**
 * 개선 gunrate (12-07 유저: "총 쪽에서 발사 간격 확 줄여봐, 아직도 제대로 안 되어 있다").
 * 앞서 gun 은 모든 총을 1.5배로만 늦춰서 빠른 총 (개틀링 Lv5 초당 25발 · 미니건 15 · 화염 13 · 경기관총 9) 은 그대로였다.
 * 지금: 모든 총 간격 ×1.35 더 + 한 번 쏘는 간격 0.5초 바닥 + 초당 탄 3발 상한, 늦춘 만큼 한 발 세게 (딜 그대로).
 * src/data/fix-gun.ts GUN_RATE, 재기 tools/meeting/gun-rate.ts, 꼬리표 gunrate. 전/지금.
 */
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 18, hpMul: 6, seconds: 24, colors: true, art: true };
const fast = ['arm_gatling', 'arm_minigun', 'arm_smg', 'arm_g_lmg', 'arm_nailgun', 'arm_water'];
const mixB: Omit<Scene, 'title' | 'desc'> = { ...look, wide: true, weapons: fast, levels: Object.fromEntries(fast.map((g) => [g, 3])) };
const one = (id: string, lv: number): Omit<Scene, 'title' | 'desc'> => ({ ...look, weapons: [id], levels: { [id]: lv } });
const pair = (b: Omit<Scene, 'title' | 'desc'>, name: string, before: string, now: string): Scene[] => [
  { ...b, olds: ['gunrate'], title: `${name} · 전`, tag: '전', desc: before },
  { ...b, title: `${name} · 지금`, tag: '덜 자주', desc: now },
];
const page: Page = {
  name: '총 발사 간격',
  title: '총 발사 간격 확 늘림: 0.5초 바닥 · 초당 3발 상한',
  lead: '모든 총 발사 간격 1.35배 더, 한 번 쏘는 간격은 0.5초 아래로 안 가고 초당 나가는 탄은 3발까지. 늦춘 만큼 한 발이 세져서 혼자 든 판 딜은 그대로 (중간값 0.97배). 총 48개 중간값 Lv5 초당 1.6발 → 1.2발.',
  sections: [
    { id: 'mix', title: '빠른 총 여섯 (Lv3)', scenes: pair(mixB, '빠른 총 여섯', '개틀링 · 미니건 · 기관단총 · 경기관총 · 네일건 · 고압 수포. 판을 탄이 덮는다.', '여섯 다 0.5초에 한 번, 한 발이 굵다.') },
    {
      id: 'one',
      title: '하나씩 (Lv5)',
      scenes: [
        ...pair(one('arm_gatling', 5), '개틀링 Lv5', '초당 25발.', '초당 3발 (1초에 한 번 세 발).'),
        ...pair(one('arm_minigun', 5), '미니건 Lv5', '초당 15발.', '초당 2발.'),
        ...pair(one('arm_flamer', 5), '화염방사기 Lv5', '초당 13번 불.', '초당 2번.'),
        ...pair(one('arm_shotgun', 5), '산탄총 Lv5', '초당 산탄 4.9알.', '초당 3알 (간격 1.65 → 2.7초).'),
        ...pair(one('arm_pistol', 5), '권총 Lv5', '0.72초 간격.', '0.97초 간격 (모든 총 1.35배).'),
      ],
    },
  ],
};
mount(page);
