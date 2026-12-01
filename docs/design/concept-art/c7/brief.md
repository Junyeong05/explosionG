# 브리프: 화풍별 무기 스프라이트 (게임에 바로 끼울 그림)

세로 모바일 로그라이트 "연쇄 폭발". 무기 333종을 화풍 34가지에 나눠 배정했고, 이제 화풍마다 무기 5개쯤을 **그 화풍으로 그려서 실제 게임에 끼워** 보려 한다.
너는 맡은 화풍의 무기 그림(스프라이트)을 SVG 파일로 그린다. 그린 그림은 내가 PNG 로 떼어 게임 화면에 넣는다.

## 게임에서 어떻게 보이나 (그리는 기준)

- 바탕은 거의 검정 `#07080d`. 적은 빨강 · 파랑 네모. 화면 폭 390px.
- 무기는 방어선 아래 **받침 위에 28px 안팎**으로 선다. 소환수 · 돌격은 그 그림이 판 위를 걸어가거나 달려간다(25~35px). 던지는 것 · 회전체는 돌면서 날아간다. 도감 · 카드에서는 96~128px 로 크게도 본다.
- 그래서: **실루엣이 또렷**해야 하고, 그 화풍의 표시(먹선, 해칭, 셀 그림자, 픽셀 칸, 붓자국 …)가 **40px 에서도 남게** 굵직하게. 어두운 그림체라도 검정 바탕에 묻히지 않게(밝은 면 · 종이 배경 조각 · 밝은 테두리를 그 화풍 안에서).
- 장면 · 배경 · 글자 · 숫자 · 이모지 · 실존 상표 · 국가 표지 금지. 무기(물건 · 생물) 하나만. 귀엽거나 유아틱한 비례 금지 (어른 비례).

## 파일 형식

- 한 무기 = SVG 파일 하나: `docs/design/concept-art/c7/<화풍 slug>/<무기 id>.svg` (그릴 때는 임시 폴더)
- `<svg xmlns="http://www.w3.org/2000/svg" viewBox="…" width="…" height="…">` — 바탕 없음(투명), viewBox 는 그림에 꼭 맞게(여백 4% 안팎), 긴 변 200~256 단위.
- 옆모습 생물 · 탈것은 **오른쪽을 본다**. 총은 **총구가 오른쪽**. 위에서 본 원반 · 톱날 · 표창은 방향 상관없음.
- 그라데이션 · 필터(feTurbulence 등) · 패턴 · mask 써도 된다 (파일 안에서 끝나게, 외부 참조 없이). 글꼴 쓰지 않는다.
- 요소 수는 그림당 20~120개 정도. 원 · 네모 몇 개짜리 클립아트는 실패. 반대로 40px 에서 뭉개지는 머리카락 같은 세부에 공들이지 않는다.

## 스스로 확인 (꼭)

화풍 하나를 다 그리면 Playwright 로 **검정 바탕(#07080d) 위에 40px · 128px 두 크기로** 다섯 개를 나란히 찍어 직접 보고 고친다 (화풍당 고치는 회차 두 번까지):
```js
const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 900, height: 360 } });
  const files = fs.readdirSync(DIR).filter(f => f.endsWith('.svg'));
  const img = (f, h) => `<img src="data:image/svg+xml;base64,${fs.readFileSync(DIR + '/' + f).toString('base64')}" style="height:${h}px;margin:8px">`;
  await p.setContent(`<body style="margin:0;background:#07080d">${files.map(f => img(f, 40)).join('')}<br>${files.map(f => img(f, 128)).join('')}</body>`);
  await p.screenshot({ path: DIR + '/_check.png' }); await b.close(); })();
```
`_check.png` 는 그 화풍 폴더에 둔다. 다른 파일 · git · 퍼블리시는 건드리지 않는다.

## 끝나면 보고 (짧게)

화풍마다: 그린 파일 수, 한 줄 소감 (40px 에서 그림체가 남았나), 아쉬운 점.
