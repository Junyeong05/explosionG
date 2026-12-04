# 로컬에서 작업하기

> 기준: 12-02 유저 "깃허브를 private 으로 바꾸고 로컬에 옮겨서 거기서도 그냥 접근해 작업할 수 있게". 저장소 상태는 12-02 확인.

## 중요한 브랜치 둘

| 브랜치 | 무엇 | 마지막 |
|---|---|---|
| `claude/adoring-sagan-qq9qvc` | **게임** (코드 · 미리보기 · 플레이 빌드 · 기획 문서 전부). 지금 작업 브랜치 | 12-02 |
| `claude/happy-rubin-9wl2lw` | **디자인** (화풍 · 무기 그림 · 컨셉 시안 `docs/design/concept-art/c6` · `c7`). 게임 브랜치의 12-01 지점에서 갈라짐 | 12-02 |

- `main` 은 11-08 에 멈춰 있다 (커밋 32, 전부 게임 브랜치 안에 있음). 클론하면 기본으로 `main` 이 열리니 **게임 브랜치로 바꿔야** 한다.
- 나머지 셋 (`claude/adoring-sagan-st0tpm` · `claude/intelligent-rubin-vc26tc` · `claude/dreamy-faraday-2om8j9`) 은 11-07~08 것이고 전부 게임 브랜치 안에 들어 있다. 지워도 잃는 것 없음.
- 디자인 브랜치는 게임 브랜치보다 커밋 33개 앞 (그림 작업), 26개 뒤 (그 뒤 게임 작업). 둘을 합칠 때 겹치는 곳은 `docs/design/concept-art/` 쪽뿐일 것.

## 처음 한 번

필요한 것: **Git**, **Node 20 이상** (CI 는 22, `.nvmrc`), 그리고 private 저장소에 들어갈 GitHub 로그인 (GitHub Desktop, 또는 `gh auth login`, 또는 Git 이 처음 묻는 창에서 로그인).

```bash
git clone https://github.com/Junyeong05/explosionG.git C:\Users\user\Desktop\projects\explosion
cd C:\Users\user\Desktop\projects\explosion
git switch claude/adoring-sagan-qq9qvc
node tools/setup-local.mjs --design
```

마지막 줄이 하는 일: `npm ci` → 타입 검사 → 테스트 238개 → 디자인 브랜치를 옆 폴더 `<이 폴더 이름>-design` 에 연다 (예: `projects\explosion` → `projects\explosion-design`) (git worktree, 두 브랜치를 동시에 열어 둠). 검사를 건너뛰려면 `--quick`.

## 자주 쓰는 것

| 하고 싶은 것 | 명령 | 결과 |
|---|---|---|
| 게임 띄우기 | `npm run dev` | http://localhost:5173 (폰은 같은 와이파이에서 터미널의 Network 주소) |
| 한 파일 플레이 빌드 | `npm run play` | `docs/play/index.html` 을 브라우저로 그냥 열기 |
| 미리보기 페이지 | `npm run showcase -- <이름>` | `docs/showcase/<이름>.html` (이름은 `tools/showcase/pages/`) |
| 테스트 | `npm test` | 238개 |
| 봇 판 | `npm run autoplay -- --runs 30` | 밸런스 대충 보기 |

- 분석 도구 일부는 Python 3 (표준 라이브러리만): `tools/meeting/*.py`
- 화면 점검 도구 (`tools/crossfx/check*.cjs`) 만 Playwright 가 필요하다. 쓸 때만: `npm i --no-save playwright && npx playwright install chromium`

## 로컬 Claude Code

- 이 폴더에서 `claude` 를 켜면 `CLAUDE.md` 를 읽고 같은 규칙으로 일한다.
- 포털 보고: portalShare 를 옆 폴더에 클론해 두면 된다 (`git clone https://github.com/Junyeong05/portalShare.git ../portalShare`).
- 미리보기를 대화창 페이지(Artifact)로 올리는 건 claude.ai 로그인된 Claude Code 에서만 된다. 안 되면 `docs/showcase/*.html` · `docs/play/index.html` 을 브라우저로 직접 열면 똑같이 돈다.

## private 으로 바꾼 뒤

- **클라우드 Claude 세션**: GitHub 앱 (Claude) 이 이 저장소에 권한이 있으면 그대로 된다. 안 되면 https://claude.ai/connect-github 에서 다시 연결 · 앱 설치.
- **이미 올린 페이지 (Artifact)**: 깃허브와 상관없어 그대로 열린다 (플레이 빌드 · 미리보기 전부).
- **포털의 깃허브 문서 링크**: 로그인한 사람만 열린다.
- **CI (GitHub Actions)**: private 은 무료 분이 정해져 있다 (개인 무료 계정 월 2,000분). 푸시마다 테스트 + 봇 30판이 돈다.

## 데스크톱 Claude Code 에게 맡길 때 (붙여 넣을 말)

```
explosionG 게임 프로젝트를 이 PC 에 옮겨서 여기서도 작업할 수 있게 세팅해 줘.

- 저장소: https://github.com/Junyeong05/explosionG (곧 private)
- 넣을 곳: C:\Users\user\Desktop\projects\explosion
- 브랜치: 게임 = claude/adoring-sagan-qq9qvc (작업은 여기), 디자인 = claude/happy-rubin-9wl2lw. main 은 11-08 에 멈춘 옛것.

할 일
1. Git · Node 20 이상(22 권장)이 있는지 보고, 없으면 설치 (winget install Git.Git / OpenJS.NodeJS.LTS)
2. 위 폴더에 클론 → 게임 브랜치로 switch
3. node tools/setup-local.mjs --design 실행 (설치 · 타입 검사 · 테스트 238 · 디자인 브랜치를 projects\explosion-design 에)
4. npm run dev 로 게임이 뜨는지, npm run play 로 docs/play/index.html 이 생기는지 확인
5. portalShare 를 C:\Users\user\Desktop\projects\portalShare 에 클론 (https://github.com/Junyeong05/portalShare)
6. CLAUDE.md · docs/local-setup.md · docs/design/devlog.md 를 읽고 지금 상태를 세 줄로 알려 줘

지킬 것
- main 에 push 하거나 브랜치를 지우지 마 (내가 정할 일)
- 클라우드 세션도 같은 브랜치에 올리니까, 고치기 전엔 늘 git pull
```
