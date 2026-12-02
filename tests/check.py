# 테스트 표를 실행하는 함수 — 이 파일은 수정하지 않는다.
# python tests/run.py 와 대시보드의 [자체 테스트] 탭이 이 함수를 함께 쓴다.
import os, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cases import CASES


def _nfc(s):
    # 한글 파일 이름의 자모가 분리되어 저장된 경우(Mac)에도 같은 이름으로 본다
    return unicodedata.normalize('NFC', str(s))


def _sq(s):
    # 공백을 뺀 글 — pypdf 버전에 따라 띄어쓰기 위치가 달라도 같은 문구로 본다
    return ''.join(_nfc(s).split())


def _close(a, b, tol):
    try:
        return abs(float(a) - float(b)) <= tol
    except Exception:
        return False


def run_cases(R, A, root):
    """R = rag 모듈, A = analysis 모듈, root = 프로젝트 폴더"""
    rows, cache = [], {}

    def pages():
        if 'pages' not in cache:
            cache['pages'] = R.load_pdfs(os.path.join(root, 'docs', 'pdf'))
        return cache['pages']

    def chunks():
        if 'chunks' not in cache:
            cache['chunks'] = R.make_chunks(pages())
        return cache['chunks']

    def index():
        if 'index' not in cache:
            cache['index'] = R.build_index(chunks())
        return cache['index']

    def df():
        if 'df' not in cache:
            cache['df'] = A.load_data(os.path.join(root, 'data', 'pokemon.csv'))
        return cache['df']

    for c in CASES:
        ok, got = False, ''
        try:
            k = c['call']
            if k == 'pages':
                p = pages(); files = sorted({_nfc(x['file']) for x in p})
                got = f"PDF {len(files)}개, {len(p)}쪽, 첫 쪽 {p[0]['file']} p.{p[0]['page']}"
                ok = len(files) == 4 and len(p) == 17 and _nfc(p[0]['file']) == '세대별_도감_요약.pdf' and p[0]['page'] == 1
            elif k == 'pagetext':
                hit = [x for x in pages() if _nfc(x['file']) == c['file'] and x['page'] == c['page']]
                t = hit[0]['text'] if hit else ''
                has = _sq(c['phrase']) in _sq(t)
                got = f"p.{c['page']} 글 {len(t)}글자, 문구 {'있음' if has else '없음'}"
                ok = bool(hit) and has and '\n' not in t and '  ' not in t
            elif k == 'chunks':
                ch = chunks(); mx = max(len(x['text']) for x in ch)
                got = f'청크 {len(ch)}개, 가장 긴 청크 {mx}글자'
                ok = [len(ch), mx] == c['expect']
            elif k == 'chunkid':
                d = {_nfc(x['id']): x for x in chunks()}
                a, b = d.get(c['id']), d.get(c['next'])
                has = a is not None and _sq(c['phrase']) in _sq(a['text'])
                got = '청크 없음' if a is None else f"{_nfc(a['id'])} p.{a['page']}, 문구 {'있음' if has else '없음'}"
                ok = a is not None and b is not None and a['page'] == c['page'] and has and a['text'][-50:] == b['text'][:50]
            elif k == 'search':
                r = R.search(index(), c['q'], 3)
                ids = [_nfc(x['chunk']['id']) for x in r]; sc = [x['score'] for x in r]
                got = ', '.join(f'{i} ({s})' for i, s in zip(ids, sc))
                ok = len(r) == 3 and ids[0] == c['top1'] and sc == sorted(sc, reverse=True)
            elif k == 'prompt':
                r = R.search(index(), c['q'], 3); p = R.build_prompt(c['q'], r); L = p.split('\n')
                got = L[6][:60] if len(L) > 6 else p[:60]
                ok = (L[0] == '[시스템] 너는 포켓몬 정보 도우미다.' and '"제공된 자료에서 찾을 수 없습니다"' in L[2] and L[5] == '<자료>'
                      and L[6].startswith(f"[1] ({r[0]['chunk']['file']} p.{r[0]['chunk']['page']}) ") and L[6].endswith(r[0]['chunk']['text'])
                      and L[-1] == f"[질문] {c['q']}" and L[-3] == '</자료>')
            elif k == 'find':
                v = list(A.find_pokemon(df(), c['text'])); got = str(v); ok = v == c['expect']
            elif k == 'type':
                n = A.type_counts(df())['드래곤']; m = A.type_stat_mean(df(), '공격')['드래곤']
                got = f'드래곤 {n}종, 공격 평균 {m}'; ok = int(n) == c['expect'][0] and _close(m, c['expect'][1], 0.05)
            elif k == 'rank':
                r = A.stat_rank(df(), '피카츄', '스피드'); got = f"{r['순위']}위, 상위 {r['상위%']}%"
                ok = int(r['순위']) == c['expect'][0] and _close(r['상위%'], c['expect'][1], 0.05)
            elif k == 'stats':
                s = A.stat_stats(df(), '총합'); cr = A.stat_corr(df(), '공격', '방어')
                got = f"평균 {s['평균']}, 표준편차 {s['표준편차']}, 상관계수 {cr}"
                ok = _close(s['평균'], c['expect'][0], 0.05) and _close(s['표준편차'], c['expect'][1], 0.05) and _close(cr, c['expect'][2], 0.0005)
        except Exception as e:
            ok, got = False, f'오류: {type(e).__name__}: {e}'
        rows.append({'no': c['no'], 'stage': c.get('stage', ''), 'ok': bool(ok), 'what': c['what'], 'got': got})
    return rows
