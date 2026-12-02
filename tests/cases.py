# 테스트 표 — 이 파일은 수정하지 않는다.
# rag.py 와 analysis.py 가 docs/rag_rules.md 대로 동작하는지 확인하는 12건.
# 'stage' 는 그 줄이 통과하게 되는 단계이다 (SPEC.md 의 1 ~ 5단계. 9 ~ 12번은 제공된 analysis.py 를 확인하므로 처음부터 통과한다).
# 문구(2번 · 4번)는 띄어쓰기를 빼고 비교한다 — PDF 에서 추출한 글의 띄어쓰기는 pypdf 버전에 따라 조금 다르다.
CASES = [
    {'no': 1,  'stage': '1단계', 'what': 'load_pdfs — PDF 4개, 17쪽, 첫 쪽은 세대별_도감_요약.pdf p.1', 'call': 'pages'},
    {'no': 2,  'stage': '1단계', 'what': 'load_pdfs — 포켓몬_타입_안내서.pdf p.6 에 「드래곤 타입 포켓몬은 70종이다」, 줄바꿈 · 연속 공백 없음', 'call': 'pagetext',
     'file': '포켓몬_타입_안내서.pdf', 'page': 6, 'phrase': '드래곤 타입 포켓몬은 70종이다'},
    {'no': 3,  'stage': '2단계', 'what': 'make_chunks — 청크 50개, 가장 긴 청크 300글자', 'call': 'chunks', 'expect': [50, 300]},
    {'no': 4,  'stage': '2단계', 'what': 'make_chunks — 포켓몬_능력치_해설-p1-2 는 p.1 이고 「메가뮤츠Y」를 담음, 다음 청크와 50글자 겹침', 'call': 'chunkid',
     'id': '포켓몬_능력치_해설-p1-2', 'next': '포켓몬_능력치_해설-p1-3', 'page': 1, 'phrase': '메가뮤츠Y'},
    {'no': 5,  'stage': '4단계', 'what': "search('드래곤 타입 포켓몬은 몇 종이고 평균 공격은 얼마야?') — 1위 포켓몬_타입_안내서-p6-1", 'call': 'search',
     'q': '드래곤 타입 포켓몬은 몇 종이고 평균 공격은 얼마야?', 'top1': '포켓몬_타입_안내서-p6-1'},
    {'no': 6,  'stage': '4단계', 'what': "search('메가뮤츠Y의 스피드는 얼마야?') — 1위 포켓몬_능력치_해설-p1-2", 'call': 'search', 'q': '메가뮤츠Y의 스피드는 얼마야?', 'top1': '포켓몬_능력치_해설-p1-2'},
    {'no': 7,  'stage': '4단계', 'what': "search('공격과 방어의 상관계수는?') — 1위 포켓몬_능력치_해설-p2-2, 3개, 점수 내림차순", 'call': 'search', 'q': '공격과 방어의 상관계수는?', 'top1': '포켓몬_능력치_해설-p2-2'},
    {'no': 8,  'stage': '5단계', 'what': 'build_prompt — 규칙 네 줄, [1] (포켓몬_타입_안내서.pdf p.6) …, 마지막 줄 [질문] …', 'call': 'prompt', 'q': '드래곤 타입 포켓몬은 몇 종이고 평균 공격은 얼마야?'},
    {'no': 9,  'stage': '제공', 'what': "find_pokemon('라이츄와 뮤츠 중 누가 더 빨라?') — ['라이츄', '뮤츠']", 'call': 'find', 'text': '라이츄와 뮤츠 중 누가 더 빨라?', 'expect': ['라이츄', '뮤츠']},
    {'no': 10, 'stage': '제공', 'what': "type_counts — 드래곤 70종, type_stat_mean(df, '공격') — 드래곤 94.0", 'call': 'type', 'expect': [70, 94.0]},
    {'no': 11, 'stage': '제공', 'what': "stat_rank(df, '피카츄', '스피드') — 220위, 상위 21.5%", 'call': 'rank', 'expect': [220, 21.5]},
    {'no': 12, 'stage': '제공', 'what': "stat_stats(df, '총합') — 평균 427.7, 표준편차 112.8 / stat_corr(df, '공격', '방어') — 0.466", 'call': 'stats', 'expect': [427.7, 112.8, 0.466]},
]
