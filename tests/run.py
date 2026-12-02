# python tests/run.py — 테스트 표 12건을 실행한다. 모두 통과하면 종료 코드 0, 아니면 1. 이 파일은 수정하지 않는다.
# 아직 만들지 않은 단계의 줄은 실패로 나온다(정상). 줄 앞의 단계(1단계 ~ 5단계)를 보고 지금까지 만든 단계의 줄이 통과인지 확인한다.
import os, sys, types
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'tests'))
from check import run_cases

os.chdir(ROOT)
try:
    import rag
except ModuleNotFoundError as e:
    if e.name != 'rag':
        raise
    print('rag.py 가 아직 없습니다. 1 ~ 8번은 실패로 나옵니다.')
    rag = types.ModuleType('rag')
import analysis
rows = run_cases(rag, analysis, ROOT)
for r in rows:
    print(f"{'통과' if r['ok'] else '실패'}  {r['no']}번 ({r['stage']})  {r['what']}  → {r['got']}")
p = sum(r['ok'] for r in rows)
print(f'{p}/{len(rows)} 통과')
sys.exit(0 if p == len(rows) else 1)
