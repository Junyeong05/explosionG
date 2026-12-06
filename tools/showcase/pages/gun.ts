import { mount, type Page, type Scene } from '../runtime';

/**
 * 개선 gun · flock (12-06 유저: "총들도 속도 확 줄여. 나가는 투사체 속도도 여전히 너무 빠르다" ·
 * "떼는 처음부터 떼 모양으로 나가, 나가서 갈라지지 말고").
 * 총: 발사 간격 ×1.5 · 한 번에 나가는 수 · 연발 ×0.7 · 한 발 세게 (딜 그대로) · 탄 빠르기 ×0.75 (src/data/fix-gun.ts, 꼬리표 gun).
 * 떼: 한 구름으로 날아가 덮는다 (꼬리표 flock). 전/지금.
 */
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 18, hpMul: 6, seconds: 24, colors: true, art: true };
const guns = ['arm_pistol', 'arm_smg', 'arm_rifle', 'arm_shotgun', 'arm_minigun', 'arm_sniper'];
const gunB: Omit<Scene, 'title' | 'desc'> = { ...look, wide: true, weapons: guns, levels: Object.fromEntries(guns.map((g) => [g, 3])) };
const one = (id: string, lv: number): Omit<Scene, 'title' | 'desc'> => ({ ...look, weapons: [id], levels: { [id]: lv } });
const old = ['gun', 'flock'];
const pair = (b: Omit<Scene, 'title' | 'desc'>, name: string, now: string): Scene[] => [
  { ...b, olds: old, title: `${name} · 전`, tag: '기준', desc: '고치기 전.' },
  { ...b, title: `${name} · 지금`, tag: '느리게', desc: now },
];
const page: Page = {
  name: '총 느리게 · 떼 한 덩어리',
  title: '총은 덜 자주 · 덜 많이 · 느린 탄, 떼는 처음부터 떼로',
  lead: '총 갈래는 레벨 · 합성과 상관없이 발사 간격 1.5배 · 탄 수 · 연발 0.7배 · 탄 빠르기 0.75배, 한 발을 세게 해 딜은 그대로. 떼는 갈라져 날아가지 않고 한 구름으로 나간다.',
  sections: [
    { id: 'guns', title: '총 여섯 (Lv3)', scenes: pair(gunB, '총 여섯', '권총 · 기관단총 · 소총 · 산탄총 · 미니건 · 저격총. 덜 쏘고 탄이 느리다.') },
    {
      id: 'one',
      title: '하나씩',
      scenes: [
        ...pair(one('arm_smg', 5), '기관단총 Lv5', '0.12초 → 0.18초 간격, 한 발 1.5배.'),
        ...pair(one('arm_shotgun', 3), '산탄총 Lv3', '산탄 수 0.7배, 한 알 세게.'),
        ...pair(one('arm_minigun', 5), '미니건 Lv5', '덜 뿜고 탄이 느리다.'),
      ],
    },
    {
      id: 'swarm',
      title: '떼: 처음부터 한 덩어리',
      scenes: [...pair(one('arm_sw_mosquito', 3), '모기 떼', '갈라지지 않고 구름째 날아가 덮는다.'), ...pair(one('arm_sw_bats', 3), '박쥐 떼', '구름째 날아간다.')],
    },
  ],
};
mount(page);
