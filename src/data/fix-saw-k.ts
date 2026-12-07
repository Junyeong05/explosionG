// 만든 값: 회전체 혼자 든 판 딜 (weapon-audit ONLY=spinner, OLDS=sawmode 와 지금) 의 비로 맞춤 (12-07)
/** 개선 sawmode: 움직임을 바꾼 뒤 혼자 든 판 딜이 전과 같게 하는 피해 배율 [Lv1, Lv3, Lv5]. 없으면 1 */
export const SAW_K: Record<string, [number, number, number]> = {
  arm_saw: [0.919, 0.816, 0.962],
  arm_sp_basket: [0.5, 0.767, 0.928],
  arm_sp_boomerang: [0.702, 0.938, 1.0],
  arm_sp_compass: [0.883, 0.795, 1.011],
  arm_sp_disc: [0.862, 0.949, 0.91],
  arm_sp_donut: [0.935, 0.851, 0.958],
  arm_sp_firewheel: [0.975, 0.85, 0.981],
  arm_sp_frisbee: [0.91, 0.833, 0.903],
  arm_sp_goldcd: [0.747, 0.744, 0.91],
  arm_sp_icering: [0.786, 0.799, 0.989],
  arm_sp_saturn: [0.87, 1.306, 1.5],
  arm_sp_soccer: [0.508, 0.637, 0.851],
  arm_sp_star: [0.727, 0.655, 0.86],
  arm_sp_wheel: [0.907, 1.205, 2.103],
  arm_sp_yoyo: [0.563, 0.959, 1.0],
};

export const sawK = (id: string, L: number): number => lvK(SAW_K, id, L);

/** 잰 배율 표 [Lv1, Lv3, Lv5] 를 레벨 L 로 (사이는 기하 보간) */
export function lvK(table: Readonly<Record<string, [number, number, number]>>, id: string, L: number): number {
  const k = table[id];
  if (!k) return 1;
  const l = Math.min(5, Math.max(1, L));
  const [a, b] = l <= 3 ? [k[0], k[1]] : [k[1], k[2]];
  const t = l <= 3 ? (l - 1) / 2 : (l - 3) / 2;
  return a ** (1 - t) * b ** t;
}
