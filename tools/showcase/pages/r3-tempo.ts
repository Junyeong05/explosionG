import { TEMPO } from '../../../src/data/fix-tempo';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 tempo (12-02 3라운드): 판이 루즈하지 않게. 웨이브가 도는 실제 판 (봇이 탭 · 카드 고르기) 을 전 (olds: ['tempo']) / 지금 나란히.
 * 웨이브 10 · 25 장면은 그 앞을 건너뛰고 그때 봇 판 (씨앗 4) 의 무기 · 레벨 · 합성 · 보스 배율을 그대로 넣었다 (tools/showcase/runtime.ts Scene.run).
 */
const W10 = ['arm_tr_spikes:1', 'arm_f_jelly:1', 'arm_m_charm:1', 'arm_gatling:3', 'arm_minigun:1', 'arm_a_sunray:1', 'arm_zap:3', 'arm_su_gorilla:1', 'arm_r_moonbeam:1', 'arm_area:2', 'arm_th_pan:1', 'arm_power:1'];
const W25 = ['arm_tr_spikes:1', 'arm_f_jelly:1', 'arm_m_charm:1', 'arm_gatling:5', 'arm_minigun:1', 'arm_a_sunray:1', 'arm_zap:5', 'arm_su_gorilla:1', 'arm_r_moonbeam:1', 'arm_area:5', 'arm_th_pan:1', 'arm_power:5', 'arm_multi:1', 'arm_crit:5', 'arm_bomb:1', 'arm_tr_cheese:1', 'arm_a_bomber:1', 'arm_slash:1', 'arm_snipe:1', 'arm_mine:1'];
const load = (xs: string[]) => ({ weapons: xs.map((x) => x.split(':')[0]), levels: Object.fromEntries(xs.map((x) => [x.split(':')[0], Number(x.split(':')[1])])) });

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: ['tempo'], colors: true },
  { ...base, title: `${title} · 지금`, tag: '템포', desc: descNow, colors: true },
];

const T = TEMPO;
const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      `나오는 자리: 화면 위 바깥 (y −68 ~ −186) 에서 걸어 들어오던 무리가, 위 끝 바로 위에서 나와 초당 ${T.entry.speed}px 로 쑥 들어온다 (무리 가운데 y ${T.entry.y} 까지). 후반 "화면 적 150" 의 60~70% 가 화면 밖에 줄 서 있던 게 없어짐`,
      `빠르기: 일반 적 초당 18px (위에서 선까지 31초) → 웨이브 1 ×${T.walkStart} 에서 웨이브마다 +${T.walkPerWave}, ×${T.walkMul} 까지 (선까지 약 19초). 첫 무기 하나로 버티는 처음 몇 웨이브는 예전 빠르기 근처`,
      `흐름: 2.9초마다 7마리 덩어리 → 초당 ${T.rateBase}마리부터 (웨이브마다 +${T.ratePerWave}, 최대 ${T.rateMax}) 작은 무리 (${T.sizeBase}마리부터) 가 자주. 한 마리 체력은 웨이브 1 에서 ×${(T.hpAll * T.hpEarly).toFixed(2)} (금방 죽음), 웨이브 ${T.hpEarlyUntil} 부터 ×${T.hpAll}`,
      `박자: 웨이브가 바뀌면 큰 파도 (화면 가로를 채운 줄 무리, 최대 ${T.bigCountMax}마리) → ${T.surgeSec}초 몰아침 (흐름 ×${T.surgeMul}, 그 무리는 ×${T.surgeWalk} 빨리) → 숨 돌림 (×${T.restMul}). 몰아침에 적이 선 위 ${560 - T.pushY}px 까지 밀려 오면 바로 숨 돌림, 들어오자마자 다 죽는 센 판은 몰아침 ×${T.pushBoost}`,
      `화면 적 상한 ${T.capBase} + 웨이브마다 ${T.capPerWave} (최대 ${T.capMax}, 몰아침 중 ×${T.surgeCap}): 약한 시작에 쏟아지지 않게 · 후반 화면이 덜 빽빽. 화면이 거의 비면 흐름 ×${T.fillMul} 로 메움`,
      `목숨이 깎이면 ${T.leakRest}초 새 무리 없음. 웨이브 ${T.xpFrom} 부터 처치 경험치 ×${T.xpMul} (적이 많아진 만큼, 6분 레벨이 예전과 같게)`,
      '미리보기 sandbox 판 (무기 카드들) 은 그대로. 벽 판도 같이 바뀜 (붙은 적이 친다고 숨 돌리지는 않음)',
    ],
    scenes: [],
  },
  {
    id: 'nums',
    title: '숫자 (봇)',
    lead: '엔드리스 봇 (tools/meeting/pacing.ts 씨앗 12 · meta-power.ts 64판). 전 = OLDS=tempo',
    table: [
      ['', '전', '지금'],
      ['첫 1분 처치/초', '2.2', '6.5'],
      ['첫 3분 처치 0 인 초 (평균 · 가운데)', '32% · 25%', '13% · 9%'],
      ['└ 그중 화면 빔 · 사거리 밖', '3.4% · 7.9%', '0% · 2.1%'],
      ['└ 적이 있는데 안 죽음 (쿨 긴 무기 · 탭 박자)', '10.0%', '6.7%'],
      ['첫 처치까지', '10.3초', '3.1초'],
      ['웨이브 25~30 화면 안 적 · 살아 있는 적', '124 · 217', '81 · 86'],
      ['웨이브 25~30 처치/초', '18.5', '14.3'],
      ['처치 y (평균, 클수록 화면 아래)', '93', '136'],
      ['선 근처 (150px) 적이 있는 초: 첫 3분 · 판 전체', '12% · 18%', '9% · 15%'],
      ['64판 웨이브 평균 · 가운데 · 판 길이', '24.6 · 27 · 7.3분', '24.2 · 26 · 7.1분'],
      ['32판 웨이브 평균 · 판 길이', '23.5 · 6.9분', '23.7 · 7.0분'],
      ['웨이브 10 전에 끝난 판 (64판) · 웨이브 표준편차', '5 · 8.1', '3 · 7.6'],
      ['레벨 1 · 3 · 6분', '4.9 · 12.4 · 29.1', '7.7 · 16.4 · 29.2'],
      ['무기 수 3 · 6분 · 판 끝', '9.6 · 16.4 · 17.5', '10.6 · 15.9 · 17.5'],
      ['벽 판 (32판) 웨이브 · 길이 · 10 전에 끝남', '22.2 · 6.5분 · 6', '22.8 · 6.7분 · 0'],
    ],
    scenes: [],
  },
  {
    id: 'start',
    title: '판 처음 60초',
    lead: '같은 씨앗 (봇이 권총부터). 전: 화면 밖에서 걸어 들어와 10초 넘게 아무것도 안 죽음, 무리가 덩어리로 와서 쓸리고 빔. 지금: 바로 보이고 작은 무리가 계속.',
    scenes: [
      ...pair({ weapons: [], run: { wave: 1, seed: 3 }, seconds: 60 }, '처음 60초', '무리 7마리가 2.9초마다 화면 위 바깥에서 천천히 걸어 들어온다. 첫 처치까지 10초 남짓.', '작은 무리가 위 끝에서 쑥 들어와 곧장 사거리로 걸어온다. 18초에 큰 파도.'),
    ],
  },
  {
    id: 'w10',
    title: '웨이브 10 언저리',
    lead: '웨이브 10 으로 건너뛰고 그때 봇 판 (씨앗 4, 레벨 15 · 무기 12 · 합성 하나) 을 그대로. 지금은 시작하자마자 큰 파도 → 몰아침 → 숨 돌림이 18초마다.',
    scenes: [
      ...pair({ ...load(W10), run: { wave: 10, seed: 4, level: 15, runMult: 1.331, fuse: [['arm_gatling', 'arm_zap']] }, seconds: 40 }, '웨이브 10', '들어오자마자 위쪽에서 다 죽고 아래 3/4 는 비어 있다.', '큰 파도가 화면을 가로질러 내려오고, 몰아침이 화면 가운데까지 밀고 온다.'),
    ],
  },
  {
    id: 'late',
    title: '후반 (웨이브 25)',
    lead: '웨이브 25 로 건너뛰고 그때 봇 판 (레벨 34 · 무기 20) 을 그대로. 전은 화면 밖 줄까지 200 넘게 살아 있다.',
    scenes: [
      ...pair({ ...load(W25), run: { wave: 25, seed: 4, level: 34, runMult: 2.594, fuse: [['arm_gatling', 'arm_zap']] }, seconds: 40 }, '웨이브 25', '화면 위쪽이 적으로 꽉 차고 화면 밖에도 줄이 서 있다.', '화면 적이 상한 (몰아침 156) 안에서 오가고, 숨 돌릴 때 비었다 다시 찬다.'),
    ],
  },
];

const page: Page = {
  name: '판 템포',
  title: '판 템포: 루즈하지 않게',
  lead: '12-02 "게임이 좀 루즈해지는 느낌, 무대 전장 자체가 루즈해서 도파민 맛이 약하다". 적이 바로 보이게 나오고, 더 빨리 다가오고, 작은 무리가 끊기지 않게 오고, 웨이브마다 큰 파도 → 몰아침 → 숨 돌림. 실제 판 (봇) 을 전 / 지금 나란히.',
  notes: ['카드를 누르면 처음부터. 위 칸 숫자: 웨이브 · 화면 안 적 · 처치 · 놓침 (목숨은 늘 가득으로 되돌림).'],
  sections,
};

mount(page);
