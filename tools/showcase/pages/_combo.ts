// 묶음 페이지: 이 파일을 먼저 불러 두면 각 페이지 파일이 따로 mount 하지 않는다
(globalThis as { __combo?: boolean }).__combo = true;
export {};
