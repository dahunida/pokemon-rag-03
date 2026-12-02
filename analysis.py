# 포켓몬 데이터 분석 (답 검증용, 제공됨 — 수정하지 않는다). docs/rag_rules.md 의 analysis.py 규칙 그대로이다.
import numpy as np
import pandas as pd

STATS = ['HP', '공격', '방어', '특수공격', '특수방어', '스피드', '총합']
TYPES = ['노말', '격투', '비행', '독', '땅', '바위', '벌레', '고스트', '강철',
         '불꽃', '물', '풀', '전기', '에스퍼', '얼음', '드래곤', '악', '페어리']


def load_data(path):
    return pd.read_csv(path, encoding='utf-8-sig')          # 타입2 빈칸(단일 타입)도 그대로 둔다


def find_pokemon(df, text):
    names = set(df['이름']); longest = max(map(len, names))
    found, i, text = [], 0, str(text)
    while i < len(text):
        for L in range(min(longest, len(text) - i), 0, -1):   # 그 자리에서 가장 긴 이름부터
            if text[i:i + L] in names:
                if text[i:i + L] not in found:
                    found.append(text[i:i + L])
                i += L
                break
        else:
            i += 1
    return found


def _has_type(df, t):
    return df[(df['타입1'] == t) | (df['타입2'] == t)]


def type_counts(df):
    return pd.Series({t: len(_has_type(df, t)) for t in TYPES})


def type_stat_mean(df, stat):
    return pd.Series({t: round(float(_has_type(df, t)[stat].mean()), 1) for t in TYPES})


def stat_rank(df, name, stat):
    r = df[stat].rank(method='min', ascending=False)
    rank = int(r[df['이름'] == name].iloc[0])
    return {'순위': rank, '상위%': round(rank / len(df) * 100, 1)}


def generation_summary(df):
    g = df.groupby('세대')
    return pd.DataFrame({'종 수': g.size(), '총합 평균': g['총합'].mean().round(1)})


def stat_stats(df, stat):
    x = df[stat].to_numpy()
    return {'평균': round(float(np.mean(x)), 1), '표준편차': round(float(np.std(x, ddof=1)), 1),
            '중앙값': round(float(np.median(x)), 1), '상위10%': round(float(np.percentile(x, 90)), 1)}


def stat_corr(df, a, b):
    return round(float(np.corrcoef(df[a], df[b])[0, 1]), 3)
