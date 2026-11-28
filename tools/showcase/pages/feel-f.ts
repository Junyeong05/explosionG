import { ARMS } from '../../../src/data/chaos';
import { fuseName, reactName } from '../../../src/data/combineV4';
import type { SimEvent } from '../../../src/sim/events';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 체감 회의 F: 합성 순간 · 글 한 줄 (11-28, docs/design/feel-meeting.md "종합", 수치 src/data/feel-f.ts).
 * 유저: "합성을 해. 근데 내가 얼마나 세졌나 이게 데미지도 있지만 시각적으로도 확확 느껴져야 하는데 그게 덜하다."
 * 왼쪽 전(RunConfig.fxOld) · 오른쪽 지금. 둘 다 무기 고유 색 켬. 카드마다 2초에 합성 카드를 고른 것처럼 (Chaos.applyFuse).
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const AT = 2;

function pair(base: Omit<Scene, 'title' | 'desc' | 'old'>, title: string, before: string, after: string): Scene[] {
  return [
    { ...base, colors: true, old: true, title: `${title} · 전`, tag: '전', desc: before },
    { ...base, colors: true, title: `${title} · 지금`, tag: '지금', desc: after },
  ];
}

/** A 와 B 를 따로 들고 있다가 2초에 합성 카드 (pre = 그 전에 A 에 합쳐 둔 것) */
function pick(A: string, B: string, note: string, pre: string[] = []): Scene[] {
  const name = fuseName(A, B);
  const body = pre.length ? `${N(A)}(+${pre.map(N).join('+')})` : N(A);
  return pair(
    { weapons: [A, ...pre, B], fuse: pre.map((p) => [A, p] as [string, string]), fuse4: true, v5: true, pick: [{ at: AT, a: A, b: B }], seconds: 9 },
    `${body} + ${N(B)}`,
    `2초에 합성: 가운데 "새 합성 · ${name}" 배너만, ${N(B)} 받침은 그냥 사라지고 몸은 다음 쿨까지 기다린다. "${reactName(B)}" 은 몸이 우연히 그 상태의 적을 맞힐 때.`,
    `2초에 합성: ${N(B)} 받침이 호를 그리며 ${N(A)} 로 날아들고 (0.35초) 눌렸다 튀며 몸 색 고리. 몸이 바로 쏘고 가까운 적 3~5 에 ${N(B)} 가 노리는 상태 → "${reactName(B)}!" 이 위 칸에 크게 (몸 색). ${note}`,
  );
}

const ev = (e: SimEvent) => e;
/** 글이 몰리는 순간: 합성 고름 + 웨이브 + 마법 + 보스 + 피버 + 이미 합친 몸 둘의 반응 */
const busy = (): Omit<Scene, 'title' | 'desc' | 'old'> => ({
  weapons: ['arm_smg', 'arm_sheep', 'arm_cannon', 'arm_sl_ghost', 'arm_mlrs', 'arm_su_tiger'],
  fuse: [
    ['arm_smg', 'arm_sheep'],
    ['arm_cannon', 'arm_sl_ghost'],
  ],
  fuse4: true,
  v5: true,
  fever: true,
  keep: 22,
  pick: [{ at: 3, a: 'arm_mlrs', b: 'arm_su_tiger' }],
  cue: [
    { at: 3.3, ev: ev({ type: 'wave', wave: 12 }) },
    { at: 3.5, ev: ev({ type: 'magic', id: 'arm_blackhole', x: 180, y: 200 }) },
    { at: 6.2, ev: ev({ type: 'bossSpawn', id: 'proliferator', final: false }) },
    { at: 6.4, ev: ev({ type: 'magic', id: 'arm_icestorm', x: 180, y: 200 }) },
    { at: 8.6, ev: ev({ type: 'wave', wave: 13 }) },
  ],
  seconds: 11,
});

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '합성 시연: 합성 카드를 고른 순간 몸 쿨다운 0 (바로 쏜다), 몸 둘레 가까운 적 3~5 에 안에 든 무기가 노리는 상태를 2초 (반응을 고르는 표시만, 실제 묶임 · 약화 없음). 0.9초 안에 그 짝 반응이 안 났으면 (함정 · 손처럼 늦게 작용하는 몸, 넓게 치는 B) 몸이 가장 가까운 · 가장 몰린 적에 한 번 작용 (B 한 번 몫). 첫 반응 이름은 위 칸에 크게, 몸 색',
      '변신 장면 1.2초 (가운데 "새 합성" 배너 대신): B 받침이 호를 그리며 A 로 날아든다 (0.35초, 점점 빨라지며 몸 색으로 물듦) → A 가 바닥에 눌렸다 (0.12초) 튀고 (0.18초) 출렁이며 멈춤, 몸 색 고리 둘 · 파편 → 합친 받침 (안에 든 무기가 위에 뜬다). 자리는 합치기 전 프레임의 것. B 색 테는 안 쓴다 (합치면 메인 색만)',
      '조용한 창: 합성 뒤 5초는 다음 카드 창을 미룬다 (줄은 그대로, 5초 뒤 차례로), 3초는 다른 몸 반응 이름을 숨긴다 (sim 은 w.time 만 → 결정론 그대로)',
      '글 한 줄: 가운데 배너는 판 위 12% (41~77px) 한 칸, 합성 > 보스 > 웨이브 > 마법 · 난입 · 피버 · 보급. 낮은 보스 · 웨이브는 1.5초까지 기다렸다 뜨고, 마법 · 난입은 버린다',
      '반응 이름: 동시에 셋까지, 같은 이름이 떠 있거나 1.6초 안에 떴으면 새 자리 대신 그 자리에 "×N" 으로 다시 튐, 몸마다 0.35초 간격 (못 뜬 이름은 1초까지 기다림), 공명은 가장 오래된 이름을 밀어냄. 위 칸 · FEVER · 버프 줄 · 무기 줄 아래로 내리고, 떠 있는 이름과 겹치면 아래위로 비킨다',
    ],
    table: [
      ['봇 96판 (엔드리스, 세이브 기본)', '전', '지금'],
      ['합성 뒤 그 짝 반응 이름까지 (가운데 · p90)', '1.55초 · 22.8초', '0.47초 · 0.90초'],
      ['그 시간이 2초 넘는 합성', '45%', '4% (적이 없거나 몰린 곳이 없음)'],
      ['합성 뒤 5초 안에 다음 카드 창', '24% (2초 안 11%)', '0%'],
      ['판 길이 (웨이브 평균 · 분 평균, tools/meeting/fuse-policy.ts)', '20.59 · 6.05분', '20.47 · 6.01분 (같은 씨앗 차 평균 −0.13 웨이브)'],
      ['합성 뒤 12초 그 몸 반응 이름 수 (가운데)', '3', '4'],
      ['가운데 배너', '셋까지 쌓임 (y 200 · 246 · 292) + WAVE · BOSS 따로 (y 250)', '위 칸 하나 (y 41~77)'],
      ['반응 이름 (봇 24판, 첫 합성 뒤 분당)', '반응마다 새 자리 44 · 동시에 5 까지 (16 상한)', '새 자리 21 + ×N 으로 묶임 23 · 동시에 3 까지'],
      ['짝 하나 피해 (pair.ts 넷: 다연장+호랑이 · 지뢰밭+유령 · 기관단총+숫양 · 대포+레이저)', '', '전과 한 자리도 같다 (시연은 카드를 고른 순간에만)'],
    ],
    scenes: [],
  },
  {
    id: 'moment',
    title: '합성 순간',
    lead: '같은 씨앗 · 같은 적. 2초에 합성 카드를 고른다. 0.25× 로 보면 B 받침이 날아드는 길과 눌렸다 튀는 모양이 보인다.',
    scenes: [
      ...pick('arm_mlrs', 'arm_su_tiger', '유저 예 (다연장 로켓 + 호랑이: "뭐가 달라졌는지 모르겠다").'),
      ...pick('arm_su_tiger', 'arm_cannon', '대포는 넓게 치는 B 라 몰린 곳부터 고른다 → 상태도 그 둘레에.'),
      ...pick('arm_tr_mines', 'arm_sl_ghost', '함정 몸은 적이 밟아야 작용한다 → 0.9초에 몸이 한 번 작용.'),
      ...pick('arm_rifle', 'arm_zap', '번개 손은 받침이 없어 날아들지 않고 소총만 튄다. 무리를 노리는 B 는 몰린 곳이 생길 때까지 한 번 더 본다.'),
      ...pick('arm_smg', 'arm_sp_disc', '이미 숫양을 합친 몸에 더함 (2+1): 처음부터 합친 모습 그대로 눌렸다 튄다.', ['arm_sheep']),
    ],
  },
  {
    id: 'text',
    title: '글 한 줄',
    lead: '글이 몰리는 순간: 합친 몸 둘이 반응을 내는 판에서 3초에 합성, 3.3초 WAVE, 3.5초 마법, 6.2초 BOSS, 6.4초 마법, 8.6초 WAVE, 내내 FEVER.',
    scenes: pair(
      busy(),
      '합성 + 웨이브 + 마법 + 보스 + 피버',
      '가운데 배너가 셋까지 쌓이고 (합성 · 마법 · 피버) WAVE · BOSS 는 따로 그 사이에 겹친다. 반응 이름이 적마다 겹쳐 뜬다.',
      '위 칸 하나: 합성 (반응 이름 크게) 이 떠 있는 동안 WAVE 는 기다렸다 뜨거나 버려지고, 마법은 버린다. 합성 뒤 3초는 합친 다연장 로켓 몸의 반응 이름만. 반응 이름은 셋까지 · 같은 이름은 ×N · FEVER 아래.',
    ),
  },
  {
    id: 'react',
    title: '반응 이름 셋까지',
    lead: '합친 몸 넷이 쉬지 않고 반응을 낸다 (A 가 남기는 상태를 B 가 노리는 짝이라 전에도 잘 뜬다, 합성 카드 없이 미리 합침). 같은 이름은 ×N 으로 묶인다.',
    scenes: pair(
      {
        weapons: ['arm_smg', 'arm_cat', 'arm_tr_mines', 'arm_cannon', 'arm_sheep', 'arm_eagle', 'arm_sw_mosquito', 'arm_sl_ghost'],
        fuse: [
          ['arm_smg', 'arm_cat'],
          ['arm_tr_mines', 'arm_cannon'],
          ['arm_sheep', 'arm_eagle'],
          ['arm_sw_mosquito', 'arm_sl_ghost'],
        ],
        fuse4: true,
        v5: true,
        keep: 26,
        seconds: 14,
      },
      '합친 몸 넷',
      '반응 이름이 적마다 떠서 겹친다 (한 화면에 열 개 넘게).',
      '셋까지 · 같은 이름은 ×N · 몸마다 0.35초 간격 · 겹치면 비킨다.',
    ),
  },
];

const page: Page = {
  name: '합성 순간',
  title: '합성 순간 · 글 한 줄 (체감 회의 F)',
  lead: '왼쪽 전, 오른쪽 지금. 합성 카드를 고른 순간 몸이 바로 보여 주고 (시연 · 변신 장면), 다음 카드가 덮지 않고, 글은 위 칸 한 줄 · 반응 이름 셋까지.',
  notes: ['어색한 카드는 제목으로 알려 주면 그 규칙을 고친다 (모든 합성에 같이). 숫자는 봇 엔드리스 96판 같은 씨앗 (세이브 기본, 봇 카드 고르기 그대로).'],
  sections,
};

// 묶음 페이지(feel.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
