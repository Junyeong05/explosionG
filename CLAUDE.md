# 연쇄 폭발 (explosionG) — 에이전트 메모

구조는 [`README.md`](README.md)·[`docs/architecture.md`](docs/architecture.md), 기획은 [`docs/design/`](docs/design/).

## 브랜치 · 로컬 (12-02)

- 게임은 `claude/adoring-sagan-qq9qvc`, 디자인(화풍 · 무기 그림)은 `claude/happy-rubin-9wl2lw`. `main` 은 11-08 에 멈춰 있다
- 로컬(유저 컴퓨터)에서: `node tools/setup-local.mjs [--design]` (설치 · 검사 · 디자인 브랜치를 옆 `<폴더>-design` 에). 유저 PC (Windows): `C:\Users\user\Desktop\projects\explosion`, 정리 [`docs/local-setup.md`](docs/local-setup.md). 포털은 `../portalShare` 에 클론. Artifact 로 못 올리면 `docs/showcase/*.html` · `docs/play/index.html` 을 그냥 연다

## 포털 보고 (portalShare)

이 프로젝트의 현황은 [Junyeong05/portalShare](https://github.com/Junyeong05/portalShare)에서 관리한다. 포털의 id는 `explosion-g`.

**언제 보고하나**
- 사용자가 "포털 업데이트해줘"라고 할 때
- 의미 있는 단위가 끝났을 때: 기능 완성, PR 머지, 출시/배포, 새 블로커 발생, 사용자 결정이 필요해졌을 때
- 사소한 수정(오타, 리팩터 일부)은 보고하지 않는다

**어떻게**
1. portalShare를 클론 (세션에 없으면 추가)
2. portalShare의 `CLAUDE.md` 규칙대로 `projects/explosion-g/status.json` 갱신 + `log.md` 맨 위에 항목 추가
   - 화면이 바뀌었으면 `screens/` 스크린샷 갱신, 설명할 거리가 있으면 `docs/`에 정리 문서 추가
3. `node scripts/build.mjs --check` 통과 확인 → `status(explosion-g): ...` 로 커밋 → push

## 플레이 빌드 (11-13 유저: "게임에 넣어 봐, 실제로 플레이해 볼 수 있게")

- `npm run play` → `docs/play/index.html` (그대로 여는 완전한 HTML) + `dist-play/game.html` (Artifact 판). 게임 전체가 한 파일
- 띄우기: Artifact 도구로 `dist-play/game.html` publish. 주소 유지: https://claude.ai/artifact/DXhsrtRVspEAYDX9Rttqui (클라우드 세션 조직). 유저 PC 세션은 다른 조직이라 그 주소를 못 읽어서 12-03 부터 따로: https://claude.ai/artifact/U3YSUb21j8CBrKAyxPt2H2
- 대화창 안에서는 파일 받기가 막혀서 "플레이 기록 내보내기" 는 기록을 띄워 복사하게 한다 (붙여 넣어 받으면 판마다 합성한 짝 `fusions` 가 들어 있다)
- 게임을 고치면 다시 빌드해 같은 주소로 올린다

## 연출 미리보기 HTML (11-09 유저 요청)

"앞으로는 뭔가 구현하면 어떤 식으로 연출되고 어떤 식으로 싸우는지 HTML로 정리해서 주면 된다."
"연출적인 걸 게임에 안 들어가고 여기(앱 대화창)서 작게라도 바로 체크할 수 있었으면 하는 것."
기능·무기·규칙·연출을 만들면 **실제로 도는 화면을 HTML 한 파일로** 만들어 **앱 대화창에 페이지로 띄운다** ("여기다가 뜨게": Artifact 로 올림. 파일 전송이 아니라).
새 연출은 게임에 넣기 전에 이 HTML로 먼저 보여 주고, 괜찮다고 하면 게임에 넣는다.

- 장면 정의: `tools/showcase/pages/<이름>.ts` — 카드마다 무기·레벨·설명 (`Scene`, `tools/showcase/runtime.ts`)
- 만들기: `npm run showcase -- <이름>` → `docs/showcase/<이름>.html` (그대로 여는 완전한 HTML, 저장소에 남김) + `dist-showcase/<이름>.html` (Artifact 로 올리는 판: doctype·head·body 없이 내용만)
- 띄우기: Artifact 도구로 `dist-showcase/<이름>.html` 을 publish (`npm run build` 가 dist/ 를 비우므로 dist 밖에 둔다). 같은 페이지를 고치면 아래 주소로 다시 올려 주소를 유지한다 (다른 세션에서는 `url` 로)
- 카드 = 캔버스(실제 게임 화면이 반복 재생) + 제목·꼬리표 + 무기 + "어떻게 싸우나" 한두 문장. 위에 목차와 속도(1×·0.5×·0.25×)
- 브라우저(Playwright)로 열어 오류 없이 도는지, 폰 너비(390px)에서 가로 스크롤이 없는지 보고 나서 파일을 보낸다
- 페이지 주소
  - `categories` (갈래 15개): https://claude.ai/artifact/HT8y53kpe6NNSaMiPXjcBM
  - `links` (실어 나르기 210, 처음 설계): https://claude.ai/artifact/1xUzTwMAgk5wDjt1B2Gnrb
  - `combine` (합성 210 v1 보관본: 실제로 도는 210가지 + 공통 규칙): https://claude.ai/artifact/AtSVCwsWaX3ELXV5LjcLe7
  - `combine2` (합성 210 v2: 합치면 새 무기, 210 카드 + 겹친 합성 + 손 입력 자동): https://claude.ai/artifact/VMhpAbmPPryyLMV5MV8XjU
  - `combine-live` (합성 실전: 무기 12개 판에서 합성 0·3·5 비교): https://claude.ai/artifact/Fx7y4R4tgo7vwktwW8vPz6
  - `combine3` (합성 210 v3 융합: 공통 규칙 하나, 210 카드 + v2·v3 비교 + 겹친 합성 + 도감): https://claude.ai/artifact/962LuJnT3FAXLZaNgU4nzV
  - `ceil` (합성 천장 후보 여섯: 짝마다 v3 와 새 동작 나란히): https://claude.ai/artifact/96ZCmgRZQVbverTXw4mPEW
  - `combine4` (합성 v4 상태 반응 샘플: 공통 규칙만, 손 vs 규칙 비교 + 2+2 + 밋밋한 짝 + 210): https://claude.ai/artifact/Y2nb9ZxaWCnZw4nnmK6G4f
  - `drama` (합성 극적 반응: 갈래마다 큰 한 방, 갈래별 15 + v4 vs 극적 + 2+2 + 210 + 웨이브): https://claude.ai/artifact/XJQNbqEqZE5t8yrT3Q3fJi
  - `fuse5` (합성 v5: 한 몸 · 무기 이름 · 무기 성질 · 공명, 같은 갈래 짝을 무기만 바꿔 넷씩 + v4 vs v5 + 공명 + 성질 13 + 측정): https://claude.ai/artifact/SVTq3LtTnutG6eQ5D4WC4p
  - `pull` (끌어모으기 너프 + 적끼리 가운데 충돌: 중력 무기 여덟): https://claude.ai/artifact/Ce9etzt3wfK4pmCi7CA8d3
  - `clarity` (합성 카드 정리 + 공격 구분: 피해 숫자 색 · 무기 누르면 집중 보기, 표): https://claude.ai/artifact/Fhx8pqe88fsUc8CLAd5MU8
  - `fusions` (합성 무기 샘플 52: 1+1 · 2+1 몸에 더함 · 2+1 사슬 · 1+2 · 3+1 · 2+2 · 사슬 넷 · 3+2, 지금 규칙 그대로): https://claude.ai/artifact/BfVwDajbCmw6XhBVpkdPqH
  - `colors` (무기 고유 색: 얻을 때 한 색 · 합치면 메인 색, 지금(갈래 색)과 나란히. 렌더 옵션 `Renderer.srcColors` · `src/render/weaponColors.ts`, 11-28 게임에 켬 `App.ts`): https://claude.ai/artifact/2jqYL1oguhoqu2FGfW65EB
  - `polish` (무기 다듬기 1차: 미사일 흩어 쏘고 유도 · 연사 흔들림 · 여러 발 시간차 · 합성 체감(상태 다리 · 안에 든 무기 표시), 전(`fxOld`)/지금): https://claude.ai/artifact/XgciV9qdmKr4Etwvp5pSNC
  - `polish2` (무기 다듬기 2차 묶음 82장: 하늘 · 돌격/소환수/쓸기/정령 · 음파/함정/장판/끌기/손 · 광선/회전체/떼/번개/주문, 전/지금. 각 묶음은 `polish2-sky|units|area|lines.ts`, 수치 `src/data/fx-*.ts`, 점검 `docs/design/weapon-polish-audit.md`): https://claude.ai/artifact/MZgztpiXsKJwo7YwjV6pVU
  - `clutter` (판 덮임 점검 + 네온 빼기: 봇 판 6분 그대로 네온 · 네온 뺌 · 집중. 그림 결은 `src/render/palette.ts` `LOOK.flat` (Renderer.flat, 미리보기 `neon: true` 로 예전), 점검 `docs/design/dominance.md`): https://claude.ai/artifact/RBJ3JYjC85Kfipc692UGHy
  - `feel` (세진 게 숫자 · 눈으로 49장: 보이게 `feel-v` · 합성 순간 `feel-f` · 성장 `feel-g`, 회의 전(fxOld)/지금. 회의 `docs/design/feel-meeting.md`, 수치 `src/data/feel-*.ts`, 몫 상한 `src/sim/feelG.ts`): https://claude.ai/artifact/BRMW43y4soKhZmFq5zW5Ks
  - `balance` (합성 밸런스 점검: 무기 327 · 4,851판, 구조별 상승 · 갈래 몸/재료 · 고칠 규칙 · 무기 표. 미리보기 틀이 아닌 표 페이지 `docs/design/balance-sweep/report.html` (틀 `report.tpl.html` + `page-data.json`), 정리 `docs/design/balance-sweep.md`): https://claude.ai/artifact/7NEJ5p6Gsdj3WcSmL3csdx
  - `dps-rank` (무기 딜 랭킹 · 편차 12-05: 기본 무기 319 혼자 Lv1 · 3 · 5 초당 딜, 평균 · 중간값 · 편차 · ±25% 안 · 갈래 순위 · 랭킹 표 (제어 무기 표시). 표 페이지 `docs/design/dps-rank/dps-rank.html` = `page.tpl.html` + `py -3 -I tools/meeting/dps-rank.py <audit 폴더> <meta> <result> <틀> <출력>`, 측정 `weapon-audit.ts`, 정리 `docs/design/dps-rank.md`. 12-05 게임에 넣음: 단위 ×0.25 `src/data/fix-unit.ts` (꼬리표 unit) · 무기 딜 고르기 `NORM` · 성장 `GROW` · 적 체력 `NORM_HP` `src/data/fix-norm.ts` (꼬리표 norm, 만들기 `tools/meeting/norm-gen.py`) · 웨이브마다 단위 0.925^(w−1) `src/data/fix-unitw.ts` (꼬리표 unitw, 확인 `tools/meeting/unit-check.ts` + `unit-check-an.py`), 페이지는 전 / 지금 단추). 12-06 합성 점프 · 초반 밸류 (정리 `docs/design/arm-count.md`): 합성 `src/data/fix-fusej.ts` (꼬리표 fusej, 같은 판 쪼개 보기 `tools/meeting/fuse-unit.ts`, 실제 판 `fuse-jump.ts` + `fuse-jump-an.py`) · 새 무기 Lv1·2 약하게 + 웨이브별 적 체력 `src/data/fix-early.ts` (꼬리표 early, 봇 `arm-count.ts` + `arm-count-an.py`), 자리 제한 실험 스위치 `RunConfig.armCap`: https://claude.ai/artifact/52r9nHPiNQqPWE28LuJmDP
  - `outgame` (판 밖 성장 기획: 남는 것 다섯 · 화면 시안 다섯 · 봇 강화 값 · 성장 곡선. 표 페이지 `docs/design/outgame/outgame.html` = `page.tpl.html` + `python3 tools/meeting/outgame-model.py <봇 폴더> <틀> <출력> <요약>`, 봇 `tools/meeting/meta-power.ts`, 정리 `docs/design/outgame.md`): https://claude.ai/artifact/M6fwVddpHRm1RZ3qojHLTQ
  - `pace` (무기 빠르기 낮추기: 지나가는 것 (돌격 · 쓸기 · 이벤트 · 회전체 · 떼) 제 시간만 느리게 · 번개 방전 0.4 → 0.8초, 전(`paceOld`)/지금. 수치 `src/data/fx-pace.ts`): https://claude.ai/artifact/LxGKtYb6KHys25QxfzDfKt
  - `wall` (벽 · 방벽: 목숨 대신 벽 체력 · 닿은 적이 벽에 붙어 침 · 방벽 갈래 여섯 · 벽 강화 넷 · 방벽 합성. 스위치 `RunConfig.wall` (미리보기 `wall: true`), 수치 `src/data/wall.ts`, 정리 `docs/design/wall.md`): https://claude.ai/artifact/QnmrxSi2jotLqKJ71oT2t2
  - `cross` (균열 크로스오버 연출: 세계 여섯 무기 셋씩 · 합성 9쌍 메인만 → 합친 뒤 · 섞어 보기 18개): https://claude.ai/artifact/DYPFqaXTbzRF9DahYrFLn2 — 이 페이지만 만드는 법이 다르다: `node tools/crossfx/build.mjs` (공통 틀 `tools/crossfx/runtime.js`, 세계마다 `tools/crossfx/worlds/<세계>.js`, 확인 `node tools/crossfx/check.cjs docs/showcase/cross.html <폴더>`), 올리는 파일은 `dist-showcase/cross.html`
  - `cross-run` (균열 크로스오버 실전 시뮬: 게임 한 판처럼 HUD · 웨이브 · 레벨 업 카드 · 합성 칸 · 목숨): https://claude.ai/artifact/MszdNXtVJhd1DkYz6TVh5L — `node tools/crossfx/build.mjs run` (`tools/crossfx/run.js`), 확인 `node tools/crossfx/check-run.cjs docs/showcase/cross-run.html <폴더> [빨리 돌릴 초]` (TUNE='{"hpA":..}' 로 난이도), 녹화본 `docs/design/concept-art/cross-run.mp4`. 11-24 틀을 테마로 분리: `tools/crossfx/themes/<테마>.js` (glass · city · anime · tactical · mono · orbit, 지금 틀 rift 는 runtime.js · run.js 안), 무기는 받침 위 총(`CX.drawGun`), 테마 비교 `node tools/crossfx/compare-themes.cjs docs/showcase/cross-run.html <폴더> [1=영상]` → `docs/design/concept-art/themes-*.webp` · `cross-run-themes.mp4`

  - `evaluation` (도파민 모드 평가 회의 12-04 3판: 판 안만 (타이틀 · 판 밖 · 수익 뺌, 유저 12-04) · 손맛/카드/템포/읽힘/처음 다섯 자리 · 9축 점수 · 판 모양 · 제안 22 투표 · 한 달. 2판 (게임 전체) 은 git d014c0e, 1판은 b461fec. 표 페이지 `docs/design/evaluation/evaluation.html`, 정리 `docs/design/evaluation.md`. 화려함 측정 `docs/design/flashy-audit.md` (도구 `tools/meeting/flashy/`)): https://claude.ai/artifact/AaPfBxNGyra3EVBehkojpT

  - `hero` (판의 주인공 12-04: 합성 하나가 다 먹나 · 지금 vs 주인공형 (자리 8 · 한 몸 둘 · 재료 카드 고침 · 따라잡기), 봇 48판 + 같은 판 6분 · 9분. 측정 `tools/meeting/protagonist.ts`, 정리 `docs/design/protagonist.md`, 스위치 `RunConfig.heroBody` · `heroSpread`. 12-05 자리 없는 안 (칸 뺌 · 재료 카드 · 한 몸 둘 · 합성 70% · 따라잡기) 게임에 넣음 `src/data/fix-hero.ts`, 고치기 전 꼬리표 'hero'): https://claude.ai/artifact/SJZZ5CQXfLWWderh1PYcpq

  - c9 그림체 (12-03, 디자인 브랜치 `a0e8d82`, 게임에 옮김 `8c7cafe`: 셀 연출 `LOOK.toon` · Blender 무기 44 (12-04 시작 무기 24 더함, 디자인 `fc612e7`, 묶음 `weapons_a|b|c.py`) · 무대 `ThemeSet.stage` · 체력 바 `hpBars.ts` · 총알 빠르기 `fx-shots.ts`, 설정 칩 "그림 · 적" `src/app/lookPrefs.ts`): 제작 수단 비교 `samples-c9` https://claude.ai/artifact/4sdudJXFEJdiUMmEeS623S · 무대 비교 `stage-c9` https://claude.ai/artifact/TAuTv7KozEJ6GcknduJabD · 셀 연출 `fx-c9` https://claude.ai/artifact/WWeHivpTJ5uGSZL84REHbo · 총알 빠르기 · 체력 바 `pace-hp` https://claude.ai/artifact/SePQaSQ6uWFbisaZHkwGxd. 그림 다시 굽기 `tools/art-refs/c9_blender/run.py` · `run_stage.py` (디자인 브랜치, Blender 4.2 포터블 필요)
  - c10 갈래별 그림체 (12-04, 디자인 `3bfb260`): 유저가 c9 를 "유아틱 · 다 같은 결" 이라 해서 방향 고르기 https://claude.ai/artifact/XsEj38iKV2pQKwjizgHZLH (좋음 9, 고른 값은 그 페이지 db `picks`) → 갈래마다 그림체 하나 `styles-c10` https://claude.ai/artifact/AhA5nkCLGj4wBzrG4f3pun. 표 `docs/design/weapon-styles.md` (디자인 브랜치), 키트 `tools/art-refs/c9_blender/style_<키>.py` (`rig.STYLE`), 굽기 `run.py --style <키>`. 아직 게임에는 안 넣음
  - c11 문화권 그림체 (12-04, 디자인 `7e94ae5`): 유저가 c10 을 "테두리 두꺼워 촌스럽고 확확 다른 맛이 덜함, 동양 용 vs 서양 드래곤처럼" 이라 해서 모양부터 문화권 식으로 일곱 (우키요에 · 수묵 · 단청 · 유화 · 펜 · 흑회식 · 스테인드글라스) × 드래곤 · 늑대 · 권총, 공통 테두리 뺌: https://claude.ai/artifact/GUeHbVksXViaUEoe9oYV1k (판정 db `picks`). 굽기 `run.py --style <키> --set c11`, 페이지 `tools/art-refs/c11_page/build.py`. 12-04 2차 (디자인 `8f8628d`): 유저 판정 좋음 수묵 · 펜 · 그리스 · 스테인드글라스, 애매 셋 (우키요에 · 단청 · 유화) 다시 만듦, 평면 아이콘 `flat` · 픽셀 더함. **갈래 단위가 아니라 무기마다 그림체** (유저): 배정표 `docs/design/weapon-style-map.md` + `style-map.json` (무기 307), 돌격 섞어 보기 8. 같은 주소에 올림 (판정 db `picks2`). 12-05 3차 (디자인 `14a45e5`): 그림체 여덟 더 (`gameicon` · `noir` · `poster` · `popart` · `blueprint` · `codex` · `egypt` · `nouveau`, 각 무기 셋), 페이지 17종. 12-05 4차 (디자인 `84407f7`): flat 뺌, 배정표 16종. 그림체마다 어울리는 무기 넷 (`c11_page/showcase.json`) 을 **카드 컷** (받침 매체, `c11/<키>/`: 레벨 업 카드 · 도감) + **판 컷** (대상만, `C11_CUT=board --set c11board`: 받침 28px · 유닛) 으로 구워 실제 판에 올림 `styles-c11` https://claude.ai/artifact/2KvpCPkWwuu2zA1iXBM7JP (데이터 `py -3 -I tools/art-refs/gen_c11_data.py` → `pages/c11-data.ts`). 아직 게임에는 안 넣음. 12-05 판 다듬기 (디자인 `288978b`, 게임 브랜치를 디자인에 합친 뒤): 유닛 안 비틀 · 돌 받침 · 박히는 낙하 · 그림체 이펙트 결 (`src/render/fx/artSkin.ts`, 셀 갈고리) · 나는 것 빠르기 (꼬리표 `artpace`, `fx-artpace.ts`), 스위치 `ThemeSet.art` (게임엔 꺼짐), 전/지금 `c11-pass` https://claude.ai/artifact/5B8zhQ6fNS7d6Rt91gMhKG (공통 `pages/c11-common.ts`)
  - `cd-chip` (쿨타임 보이는 법 시안 여섯 12-06: 지금 오른쪽 위 칩 · 작게 흐리게 · 받침 테두리 띠 · 받침 그늘 · 받침 아래 막대 · 표시 없이 번쩍, 같은 판. 스위치 `Renderer.cdLook` (`chaosDraw.ts` `CdLook`, 12-06 유저가 B 골라 게임에 rim `App.applyLook` (C pie 잠깐 넣었다 바꿈)), 미리보기 `cd` · 게임 그림 `art: true`): https://claude.ai/artifact/J8nFmSk8yGTUdj98Acb3pw
  - `readab` (읽힘 비교 12-06: 유저 "뭐가 뭔지 안 들어온다, 합성 공격이 안 보인다". 같은 봇 판 6분 (art). 2판: 지금 · 선 ×0.5 · 속도 ×0.85 · 둘 · +크기 ×0.6 · +합친 무기만 (막 없이, 유저 "어둡게 덮는 건 별로"). 그림만: `Renderer.setReadab` (`ChaosDraw.fxScale` · `focusFused` · 선 두께 `lineK`), 장면 `timeScale`. 게임은 그대로): https://claude.ai/artifact/1xAWW1dt3bXfYwBywXC2qB
  - `objcap` (물체 상한 12-06: 유저 "무기 하나가 만드는 투사체가 판에 너무 많아 맵을 뒤엎는다". 잰 값 `tools/meeting/clutter-count.ts` (CAP=…): 판 위 물체 평균 37.5 · 많을 때 67, 셋이 80%. 스위치 `RunConfig.actorCap` (무기 · 몸마다 동시 물체 상한, 넘친 몫은 다음 한 발에 `Actor.capK`, 그림 √배 크게), 상한 4 = 평균 15.5 · 초당 피해 240 → 245. 지금 · 상한 4 · 3 · 4 + 선 0.5 + 0.85. 게임은 꺼짐): https://claude.ai/artifact/QjXgpumYVSWsrCa2kNeoLC
  - `readab2` (읽힘 개선 2 12-06: 리서치 `docs/design/readability-research.md` 반영. 하나씩 ① 물체 상한 4 · ② 메인 · 보조 단계 (합친 몸 밖은 0.6 크기 + 채도 · 밝기 낮게, 막 없이) · ③ 안 진해지게 (선 0.5 · 고리 수명 0.6 · 더해 밝히기 끔) · ④ 숫자는 메인만, 그리고 전부 · 전부 + 0.85. 그림은 `Renderer.setReadab` + `ReadabMore` (`tierDim` · `ringLife` · `noAdd` · `mainNums`). 게임은 그대로): https://claude.ai/artifact/LTGJjkYK2m5YM5fXk6Ak1z
  - `outline` (무기 테두리 12-06: 유저 "무기 간 구분이 안 돼서 그런가, 나가 있는 무기들 테두리 두껍지 않게". 판 위 무기 물체에 그 무기 고유 색 테두리 (무기 · 몸마다 한 장에 모아 그린 뒤 실루엣을 여덟 방향으로, 옅은 빛은 알파 네제곱으로 빼서 덩어리 안 됨). `ChaosDraw.outline` · `flushBatch` (보조 흐리게 `tierDim` 도 같은 길), `ReadabMore.outline`. 전 · 1px · 1.5px · 1px + 읽힘 개선 2 전부. 12-06 1px 게임에 넣었다가 "무기 느낌이 너무 바뀐다" 로 뺌 `chaosDraw.ts` `OUTLINE_PX` 0): https://claude.ai/artifact/GF4YVKYTayiNM13ikrFaxz
  - `fuse-art` (합성 그림 규칙 12-06: 유저 "합성 무기도 그림이 있어야 하는데 경우의 수를 다 못 채운다". 짝마다 그리지 않고 메인 그림 + 재료 표식 (재료 카드 그림에서 뽑은 대표 색 · 실루엣 · 갈래 문양, 무기마다 하나라 327 로 다 덮음, 같은 짝 = 늘 같은 그림). 후보 지금 · ① 기운 · ② 그림자 · ③ 물들이기 · ④ 섞음 × 짝 여덟 (카드 · 판 48px) + 사슬 셋 · 넷 + 판에서 ④ (합친 몸 스프라이트를 바꿔 끼움). 카드 컷 `py -3 -I tools/showcase/gen-fuse-art.py` → `pages/fuse-art-data.ts`. 12-06 유저가 ④ 골라 게임에 넣음: `src/render/art/fuseArt.ts` (판 받침 `ChaosDraw.themed` · 레벨 업 카드 `App.cardPics` → `CardPic.canvas`, 대표 색은 판 그림에서), 꼬리표 fuseart, 시안에 전/지금 판 + 게임 카드 그림): https://claude.ai/artifact/6uw75E8BeeQ8itLRvs2zdZ
  - `thin` (물체 줄이기 12-06: 유저 "투사체 · 유닛 · 소환 수 · 발사 속도 확 줄이자" → "상한 말고 초반에 적게, 합성 · 업글하면 뿜어내게". 레벨이 낮을수록 한 번에 나가는 수 · 연발 (Lv1 ×0.55 … Lv5 그대로) · 남는 시간 (Lv1 ×0.5, 구역은 p.ttl, 덫 · 소환수 · 떼 · 회전체는 생길 때 `THIN_LIVE`) · 발사 속도 조금 (Lv1 ×0.87: 초반 적은 한 방이라 많이 줄이면 봇 웨이브 18.4 → 12.9), 합친 몸 · 그 재료 · Lv5 는 그대로 (`Chaos.thinLv`), 정령 부채꼴 · 떼 · 혼탄 `Chaos.thinN`. 한 발 피해 = 무기마다 잰 배율 [Lv1, 3, 5] `src/data/fix-thin-k.ts` (만들기: weapon-audit `OLDS=thin` · `THIN_COMP=0` → `py -3 -I tools/meeting/thin-gen.py`, `REFINE=1` 로 다듬기) × 레벨별 덤 `THIN.boost` (봇 `arm-count.ts` 의 `THIN_BOOST` · `THIN_CD` · `THIN_COUNT` 로 맞춤). 게임에 넣음 `src/data/fix-thin.ts` (꼬리표 thin). 초반 판 물체 28.2 → 15.8 (`clutter-count.ts` `EARLY=1`), 후반 37.5 → 30.9, 봇 웨이브 18.4 → 17.3): https://claude.ai/artifact/TgnpXrxr9rfSmt8Wkw82N1
  - `mark` (공격 자리 표시 원 얇게 12-06: 바닥 범위 원 · 갈매기 (그림체 판 포함) 를 그리는 동안만 선 두께 배율, `toon.ts` `MARK` + `Renderer` 선 갈고리 `markK`, `ReadabMore.markK`. 전 · ×0.7 · ×0.5 · ×0.35. 12-06 ×0.5 게임에 넣음 `toon.ts` `MARK_K`): https://claude.ai/artifact/531DLbipYAqkeBicsbYkZK
  - `gun` (총 느리게 · 떼 한 덩어리 12-06: 유저 "총들도 속도 확 줄여, 탄 속도도 여전히 너무 빠르다" · "떼는 처음부터 떼 모양으로, 나가서 갈라지지 말고". 총 갈래는 레벨 · 합성 상관없이 발사 간격 ×1.5 · 수 · 연발 ×0.7 · 탄 빠르기 ×0.75, 한 발 세게 + 무기마다 잰 배율 `src/data/fix-gun-k.ts` (`py -3 -I tools/meeting/gun-gen.py <전 audit> <지금 audit> <ts>`, audit `ONLY=gun OLDS=gun,flock`) 로 혼자 딜 그대로, 수치 `src/data/fix-gun.ts` (꼬리표 gun). 떼는 구름째 날아감 (꼬리표 flock). 봇 웨이브 17.3 → 17.9. 같은 날 그림 vs 공격 모양 점검 `docs/design/art-attack-mismatch.md` (어긋남 46 · 심함 10)): https://claude.ai/artifact/35kaCSRGiMTkKVzH3p8Vhk
  - `artfit` (그림 맞추기 12-06: 점검 `docs/design/art-attack-mismatch.md` 의 공통 원인 둘, 그림만 · 꼬리표 artfit. ① 모양: `glyphs.ts` `glyphFor` 가 EXTRA (🪨 바위 · 🔥 불덩이 · ✈️ 비행기 · ⛈️ 구름 · 🐉 용 · 💣 폭탄) 먼저, 이벤트 몸 (비행기 · 용) 은 낸 무기 그림 `ChaosDraw.srcE`, 회전체는 제 무기 그림, 총이 제 그림을 탄으로 쏘던 것 (파쇄 기관총) 은 예광탄 ② 색: 불 · 얼음 · 독 · 번개 · 물 · 성스러운 무기 (이름으로 판정 `src/render/elemColor.ts`) 는 원소 색 바탕 + 고유 색 0.15 (`ChaosDraw.tone`), 그림체 판 장판도 원소 색 (`artDecal` `ink`). 무기별 연출 (불고리 빈 고리 · 타르 · 전기장 · 성역 · 수레바퀴) 은 아직): https://claude.ai/artifact/FXiMrZwWXLZ4mi62qMAKWh
  - `motif` (그림체 무늬 표시 12-06: 유저 "공격 위치 마크 동그란 거 · 빨아들이는 이펙트가 색깔 정도로만 차이 나서 애매, 그림체에 맞는 이펙트로". 그림체 25 가지마다 제 무늬: 바닥 원 (떨어질 자리 · 포격 · 함정 · 끌림 범위) = 무늬 테 (수묵 원상 · 우키요에 청해파 · 단청 꽃잎 · 그리스 뇌문 · 유리 장미창 · 노르드 매듭 · 전지 …), 갈매기 = 무늬 조각, 끌어모으기 = 조각이 나선 따라 빨려 듦. 2차 (유저 "크기 줄어드는 건 어색, 끌어모으기는 끌려갈 때 생기는 것"): 공격 자리는 실제 범위 크기 그대로 무늬가 12시부터 차오름 `motifMark` (`ChaosDraw.motifSpot`: 포격 · 하늘 낙하 · 벼락 · 장판 탄), 끌려가는 적 뒤로 그림체 결 꼬리 + 조각 `motifDrag`. `src/render/fx/artMotif.ts` (`MOTIF_OF` · `motifRing` · `motifGlyph` · `motifVortex`, toon `decal` 이 원이면 `circleOf` 로 알아봄), c12 아홉 결 `ART_SKINS_C12` (전엔 결 없이 셀). 스위치 `Renderer.motif` (미리보기 `motif: true`, 그림체 고정 `styleAll`), 12-06 게임에 켬 `App.applyLook` (그림 c11 일 때)): https://claude.ai/artifact/F9XRMGCyd8aTx4Y43QWAhS
  - `artfx` (무기별 연출 12-06: 그림 vs 공격 점검의 "무기마다" 몫, 그림만 · 꼬리표 artfx. 불고리 빈 불 고리 · 전기장 번개 · 성역 빛기둥 · 독 포자밭 꽃잎 · 타르 / 빙판 / 눈밭 바닥 자국 (sim 'patch') · 운명의 수레바퀴 그림 바퀴. 수치 `src/data/fx-artfx.ts`, 그리기 `src/render/fx/weaponFx.ts` + `chaosDraw` `wheel`): https://claude.ai/artifact/E6a544ZvRVQDFKiM2R1Bsi
  - c12 새 그림체 9종 (12-05, 디자인 `3efcf51`): 유저가 16종이면 한 종류에 20개씩이라 25종 안팎으로 늘려 보자고 해서, 기존과 안 겹치는 9종 (스텐실 · 70년대 SF · 팔레흐 · 박물학 도판 · 노르드 목각 · 아르데코 · 페르시아 · 중국 전지 · 바이외 태피스트리) × 대표 무기 넷 + 옮길 무기 후보 98 `styles-c12` https://claude.ai/artifact/3kd2KAZqNvqw4g4JdRjHcU (명세 `tools/art-refs/c11_page/NEW_STYLES.md`, 데이터 `gen_c12_data.py`). 판 다듬기 2차 (조준 표시 그림체 결 · 망치 머리부터, `fx/artMarks.ts`) 는 c11-pass 같은 주소. 12-05 무기 307 전부 구움 (25종 배정 `style-map.json`, 9종이 98 받음, 디자인 `e138175`, `BAKE_ALL.md`): 전부 보기 `c11-all` https://claude.ai/artifact/WpkPwcwgUJGDHNrNZVNZVt (`gallery.py`, "다시" 짚은 건 db `redo`). 12-05 다시 배정 (110 옮김: 그림체가 잘 그리는 대상 · 무기 그대로 · 그림 보고 기대하는 공격, 디자인 `4902202`, `c11_page/remap/`) · 헷갈리는 이름 79 후보 (안 바꿈, 유저 고르기 기다림) `그림체 배정 · 이름` https://claude.ai/artifact/2uwBroQGuamb8PzMKNmVfq (db `pick`, 정리 `docs/design/names/`) · 다시 그린 13 전/후 https://claude.ai/artifact/3T79SLKRkt3jF6XuHHr547 (`redo_page.py`). 12-05 게임에 넣음: 판 컷 96px + 레벨 업 카드 그림 (카드 컷 128px, 합성은 B 를 귀퉁이에) `src/render/art/c11.ts` · `c11cards.ts` = `py -3 -I tools/art/gen-c11-game.py` (디자인 체크아웃에서), 그림 기본 c11 (`lookPrefs.ts`), 카드 그림 `App.cardPics`
  - 개선 라운드 (12-01~, 기록 `docs/design/devlog.md`, 장면 `tools/showcase/pages/r<N>-<꼬리표>.ts`, 고치기 전 `olds: ['<꼬리표>']`): 1라운드 https://claude.ai/artifact/Gh3zfDguo4bzvD8uhTMdYu · 2라운드 https://claude.ai/artifact/MhAhAxk6eN9jZ7S6rkkM9u · 3 템포 https://claude.ai/artifact/2RbFH77abqoHPizU4yWyzk · 3 타격감 https://claude.ai/artifact/Mvbfqu3pr8bBBip7MB3q4i · 4 방어선 긴장 https://claude.ai/artifact/L522obJJh5b5YiakxKipUT · 4 무기 구분 https://claude.ai/artifact/PAXphLxPhiEoWRk8Zn92Pt · 4 바닥 올리기 https://claude.ai/artifact/8BTs7YnftP1tCBhBCCpoLN · 6 정령 · 미사일 손 (`r6-spirit`, 꼬리표 spirit · mhand) https://claude.ai/artifact/FPaNF3Tnt4Vy3Ayy3r6TeU · 7 무기 맛 (`sig`, 333 무기마다 맛 하나 · 40가지, 표 `src/data/fix-sig.ts`, 판 `src/sim/sig.ts`, 그림 `src/render/fx/sigFx.ts`, 꼬리표 sig) https://claude.ai/artifact/7gDQAS11ssQhqexv5ZDMwE · 7 유닛 돌아보기 · 크기 · 네이팜 (`r7-ulook`, 꼬리표 ulook, 그림만: `src/data/unit-look.ts` · `src/render/fx/napalmFx.ts`) https://claude.ai/artifact/1DK6a98SFKVz8FKB1XoETU

## 디자인 캔버스 (정지 화면 시안, Design 타입)

- 컨셉 시안 여섯 방향 (11-21, 세계·적·무기 재질까지) + 7줄 균열 크로스오버 (11-23) + 쪽 "컨셉 12" (`c2/`) · "중립 무대" 여섯 (`c3/`) · "중립 무대 2" 가 보고 싶은 장소 열 (`c4/`, 11-25): https://claude.ai/artifact/Frf9eGGrFij1ctYsvknrDe — 원본·정리 `docs/design/concept-art/`. 고치면 같은 주소로 (`root` = artboard 들이 `project/` 아래 있는 폴더). 유저가 캔버스에서 직접 고치기도 하니(Page 2 등) `canvas.json` 은 올리기 전에 꼭 게시본을 읽어 합친다
- UI 틀 시안 다섯 방향 (11-13): https://claude.ai/artifact/NBjkwbx61kbbLB2oGmtyLz
