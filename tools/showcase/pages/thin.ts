import { mount, type Page, type Scene } from '../runtime';

/**
 * 개선 thin (12-06 유저: "투사체 갯수 · 유닛 수 · 소환 갯수 · 소환 시간 · 발사 속도 · 갯수 전반적으로 확 줄여 보자").
 * 모든 무기: 한 번에 나가는 수 · 연발 ×0.5 · 발사 속도 ×0.71 · 남는 시간 ×0.6, 줄어든 만큼 한 발이 세다 (딜은 무기마다 전과 같게).
 * 수치 src/data/fix-thin.ts, 꼬리표 thin. 같은 봇 판 (무기 10, 합친 몸 둘). 전 · 지금 · 지금 + 물체 상한 4 · 지금 + 테두리.
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const levels = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const base: Omit<Scene, 'title' | 'desc'> = { weapons, levels, fuse, fuse4: true, v5: true, keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const page: Page = {
  name: '물체 줄이기',
  title: '투사체 · 유닛 · 소환 수를 확 줄이기',
  lead: '같은 봇 판 (무기 10, 합친 몸 둘: 도끼+압착 덫 · 모래늪+독나방 떼). 모든 무기의 수 · 발사 속도 · 남는 시간을 줄이고, 줄어든 만큼 한 발을 세게.',
  sections: [
    {
      id: 'board',
      title: '같은 판, 전 · 지금',
      table: [
        ['', '바꾼 것'],
        ['한 번에 나가는 수 (탄 · 소환수 · 낙하물 …)', '×0.5 (반올림, 1 아래로는 안 감)'],
        ['연발', '×0.5'],
        ['발사 속도 (쿨다운)', '×0.71 (쿨다운 ×1.4). 손 · 방벽은 그대로'],
        ['남는 시간 (소환수 · 떼 · 함정 · 회전체 · 장판)', '×0.6'],
        ['한 발 피해', '줄어든 만큼 올림 (무기마다 혼자 든 판 딜이 전과 같게)'],
      ],
      list: ['수치 src/data/fix-thin.ts, 고치기 전 꼬리표 thin', '물체 상한 · 테두리는 아직 게임에 없음 (같이 켜 본 것)'],
      scenes: [
        { ...base, olds: ['thin'], title: '전', tag: '기준', desc: '줄이기 전.' },
        { ...base, title: '지금', tag: '줄임', desc: '수 절반 · 발사 속도 0.71 · 남는 시간 0.6, 한 발은 세게.' },
        { ...base, actorCap: 4, title: '지금 + 물체 상한 4', tag: '더 적게', desc: '위에 무기마다 동시에 넷까지 (넘친 몫은 다음 한 발에).' },
        { ...base, readab: { outline: 1 }, title: '지금 + 테두리 1px', tag: '구분', desc: '위에 무기 색 얇은 테두리.' },
      ],
    },
    {
      id: 'num',
      title: '잰 값',
      table: [
        ['', '전', '지금'],
        ['이 판 물체 (평균 · 많을 때)', '37.5 · 67', '21.8 · 47'],
        ['이 판 초당 피해', '240', '269'],
        ['무기 하나만 든 판 물체 수 최대 (무기 342 평균)', '6.0', '3.8'],
        ['무기 하나만 든 판 딜 (전 = 1)', '1', '가운데 0.99 · 10% 0.68 · 90% 1.28'],
      ],
      list: ['판: tools/meeting/clutter-count.ts (30초 × 씨앗 넷), 무기 하나: weapon-audit (Lv1 · 3 · 5, 씨앗 둘)', '정령 부채꼴 · 떼 · 혼탄처럼 수치 밖에 박힌 수도 절반, 덫 · 소환수 · 떼 · 회전체는 생길 때 수명 0.6'],
      scenes: [],
    },
  ],
};
mount(page);
