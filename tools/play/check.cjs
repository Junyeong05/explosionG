// 플레이 빌드 확인: node tools/play/check.cjs [html=docs/play/index.html] [출력 폴더=.]
// 폰 화면 (390×844, DPR 2) 으로 열어 도파민 모드를 시작하고, 레벨 업 카드는 c9 Blender 무기가 있으면 그것부터 고른다.
// 싸우는 중 몇 장 찍고 → 일시정지 그림 설정 칩 (적 중간 · 예전 그림) 을 눌러 한 장씩, 오류 · 가로 넘침 · 저장된 설정을 출력한다.
// MODE=lab 이면 합성 시험판 (무기 여섯 3레벨로 시작: 받침 그림을 한눈에).
// playwright 가 이 저장소에 없으면 NODE_PATH 로 다른 곳의 node_modules 를 가리킨다.
const { chromium } = require('playwright');
const path = require('path');

const BLENDER = ['산탄총', '저격총', '미니건', '로켓 런처', '석궁', '폭격기', '위성 레이저', '화산', '독수리', '닻 낙하',
  '기사단', '코뿔소', '폭주 기관차', '폭주족', '불도저', '전투 로봇', '전투 곰', '늑대 무리', '강철 게', '파쇄 골렘',
  // 12-04 시작 무기 24
  '권총', '기관단총', '테슬라 코일', '앰프', '하울링 증폭기', '분쇄 트랙터', '네이팜', '운석우', '자폭 병사', '숫양 돌격대', '화염 술사',
  '모기 떼', '까마귀 떼', '빛 정령', '유령', '지뢰 손', '지뢰밭', '가시 바닥', '부메랑', '원반', '용암 웅덩이', '성역', '쌍 수류탄', '집속 수류탄'];

(async () => {
  const [file = 'docs/play/index.html', out = '.'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: false });
  const errs = [];
  p.on('pageerror', (e) => errs.push(String(e)));
  p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
  await p.goto('file://' + path.resolve(file));
  await p.waitForTimeout(1500);
  const lab = process.env.MODE === 'lab';
  const shot = (n) => p.screenshot({ path: path.join(out, n) });
  await shot(`${lab ? 'lab-' : ''}00-title.png`);
  await p.getByRole('button', { name: lab ? /합성 시험판/ : /도파민 모드/ }).first().click();
  const picked = [];
  const pickCards = async () => {
    const cards = await p.$$('.card');
    if (!cards.length) return;
    let best = cards[0];
    for (const c of cards) {
      const t = (await c.innerText()).replace(/\s+/g, ' ');
      if (BLENDER.some((n) => t.includes(n))) { best = c; break; }
    }
    picked.push((await best.innerText()).split('\n')[0]);
    await best.click().catch(() => {});
    await p.waitForTimeout(200);
  };
  const t0 = Date.now();
  const marks = [15, 18, 21, 25, 30];
  let mi = 0;
  while (mi < marks.length) {
    await pickCards();
    // 가끔 판을 눌러 손공격도
    if (Math.random() < 0.3) await p.mouse.click(120 + Math.random() * 150, 300 + Math.random() * 200).catch(() => {});
    if ((Date.now() - t0) / 1000 >= marks[mi]) {
      await pickCards();
      await shot(`${lab ? 'lab-' : ''}0${mi + 1}-combat-${marks[mi]}s.png`);
      mi++;
    }
    await p.waitForTimeout(250);
  }
  // 일시정지 → 그림 설정
  await pickCards();
  await p.click('.hud .pause');
  await p.waitForTimeout(300);
  await shot(`${lab ? 'lab-' : ''}10-pause.png`);
  await p.getByRole('button', { name: '적 그림 바꾸기' }).click();
  await p.waitForTimeout(200);
  await p.getByRole('button', { name: '계속' }).click();
  await p.waitForTimeout(2500);
  await pickCards();
  await shot(`${lab ? 'lab-' : ''}11-enemies-mid.png`);
  await p.click('.hud .pause');
  await p.waitForTimeout(300);
  await p.getByRole('button', { name: '그림 결 바꾸기' }).click();
  await p.waitForTimeout(200);
  await shot(`${lab ? 'lab-' : ''}12-pause-old.png`);
  await p.getByRole('button', { name: '계속' }).click();
  await p.waitForTimeout(2500);
  await pickCards();
  await shot(`${lab ? 'lab-' : ''}13-old-look.png`);
  const saved = await p.evaluate(() => localStorage.getItem('explosion.look.v1'));
  const ov = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  // 다시 새 그림 · 전부로 되돌려 둔다
  await p.click('.hud .pause');
  await p.waitForTimeout(300);
  await p.getByRole('button', { name: '그림 결 바꾸기' }).click();
  await p.getByRole('button', { name: '적 그림 바꾸기' }).click();
  const back = await p.evaluate(() => localStorage.getItem('explosion.look.v1'));
  console.log(JSON.stringify({ picked, saved, back, overflow390: ov, errors: errs.slice(0, 10) }, null, 1));
  await b.close();
})();
