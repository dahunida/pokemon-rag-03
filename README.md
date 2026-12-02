# 포켓몬 문서 RAG — 프로젝트 폴더

Antigravity 의 Projects 옆 폴더(＋) 아이콘으로 이 폴더(README.md 가 들어 있는 폴더)를 프로젝트로 추가하고, 과제 1 · 2를 이 폴더 안에서 진행한다.

| 파일 | 내용 | |
|---|---|---|
| docs/pdf | 포켓몬 PDF 문서 4개 — RAG 가 검색하는 자료 | 제공 |
| data/pokemon.csv · analysis.py | 답을 검증할 정답 데이터(1,025종)와 계산 함수 | 제공 |
| SPEC.md · AGENTS.md · docs/rag_rules.md | 에이전트가 읽는 문서 — 단계별로 만들 것 · 작업 규칙 · 계산 규칙. 학생은 고치지 않는다 | 제공 |
| tests | 단계마다 결과를 확인하는 테스트 12건 | 제공 |
| 질문과_프롬프트.txt | 입력할 프롬프트와 질문. 복사해서 붙여 넣는다 | 제공 |
| extra/동아리방_이용안내.pdf | 6단계에서 올려 볼 문서 | 제공 |
| rag.py · app.py | RAG 함수 5개와 대시보드 — 과제 1에서 에이전트가 한 단계씩 만든다 | 만든다 |
| requirements.txt | 필요한 라이브러리 (streamlit, pandas, numpy, pypdf, scikit-learn, plotly). pypdf 는 버전을 고정하였다 | 제공 |

과제 1에서는 질문과_프롬프트.txt 의 프롬프트 6개를 Antigravity 에 차례로 넣는다. 에이전트가 SPEC.md 의 1 ~ 6단계를 한 단계씩 만든다.
단계별 결과 확인: 대시보드의 [자체 테스트] 탭, 또는 `python tests/run.py`.
제공된 파일(docs · data · tests 폴더, analysis.py, SPEC.md, AGENTS.md)은 수정하지 않는다. data/pokemon.csv 를 Excel 로 열었으면 저장하지 않고 닫는다.

API 키나 비밀번호는 어느 파일에도 적지 않는다. 대시보드는 챗 AI를 직접 호출하지 않는다. 대시보드가 만든 RAG 프롬프트를 사람이 복사하여 챗 AI에 붙여 넣는다.
포켓몬 그림은 대시보드에 넣지 않는다. GitHub 에 올린 파일은 누구나 볼 수 있으므로 학번 · 연락처를 어느 파일에도 적지 않는다. 가상환경 폴더(.venv)와 __pycache__ 폴더는 GitHub 에 올리지 않는다.
