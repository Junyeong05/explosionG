import { ARMS, ATTACK_CATEGORIES, effective } from '../../src/data/chaos';
import { BEAM } from '../../src/data/fx-lines';
const dt = 1 / 60;
// 실제 쏘는 간격: 매 프레임 dt 를 빼고 0 이하면 쏘고 cd 로 되돌림 (남은 값 버림)
const period = (cd: number) => { let t = cd, n = 0; while (t > 0) { t -= dt; n++; } return n * dt; };
const rows: string[] = [];
let n10 = 0;
for (const w of Object.values(ARMS)) {
  if (!(ATTACK_CATEGORIES as readonly string[]).includes(w.cat) || w.cd <= 0) continue;
  if (w.kind === 'beam' || w.kind === 'zap' || w.kind === 'drone') continue;
  const cds = [1, 2, 3, 4, 5].map((L) => w.cd * effective(w, L).cd);
  const loss = cds.map((c) => 1 - c / period(c));
  const eaten = [];
  for (let i = 0; i < 4; i++) if (cds[i + 1] < cds[i] - 1e-9 && Math.abs(period(cds[i + 1]) - period(cds[i])) < 1e-9) eaten.push(`L${i + 1}→${i + 2}`);
  if (Math.max(...loss) > 0.1) n10++;
  if (Math.max(...loss) > 0.1 || eaten.length) rows.push(`${w.name}${w.fusion ? '*' : ''} cd ${cds.map((c) => c.toFixed(3)).join('/')} 손실 ${loss.map((x) => Math.round(x * 100)).join('/')}% 먹힘 ${eaten.join(',')}`);
}
console.log('10% 넘게 느린 무기', n10); console.log(rows.join('\n'));
console.log('== 줄기 광선 (쿨 <', BEAM.chargeCd, ')');
for (const w of Object.values(ARMS)) {
  if (w.kind !== 'beam' || w.cd >= BEAM.chargeCd) continue;
  const st = w.up.map((s, i) => (('pierce' in s.d) || ('width' in s.d) ? `L${i + 1}→${i + 2} ${s.label}` : '')).filter(Boolean);
  console.log(w.name + (w.fusion ? '*' : ''), w.cd, w.cat, st.join(' · '));
}
