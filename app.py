import importlib
import os
import re
import sys
import tempfile
import unicodedata

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analysis
import rag

ROOT = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(ROOT, 'docs', 'pdf')
CSV_PATH = os.path.join(ROOT, 'data', 'pokemon.csv')

TESTS_DIR = os.path.join(ROOT, 'tests')
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)
from check import run_cases  # noqa: E402

SIX_STATS = ['HP', '공격', '방어', '특수공격', '특수방어', '스피드']
SHORT_TYPES = {'물', '풀', '독', '땅', '악'}

st.set_page_config(page_title='포켓몬 문서 RAG', layout='wide')
st.title('포켓몬 문서 RAG')


@st.cache_data
def get_pages(pdf_dir):
    if not hasattr(rag, 'load_pdfs'):
        return []
    return rag.load_pdfs(pdf_dir)


@st.cache_data
def get_uploaded_pages(file_payloads):
    if not file_payloads or not hasattr(rag, 'load_pdfs'):
        return []
    with tempfile.TemporaryDirectory() as tmpdir:
        for fname, content in file_payloads:
            safe_name = os.path.basename(unicodedata.normalize('NFC', fname))
            with open(os.path.join(tmpdir, safe_name), 'wb') as f:
                f.write(content)
        return rag.load_pdfs(tmpdir)


@st.cache_data
def get_chunks(pages):
    if not hasattr(rag, 'make_chunks'):
        return []
    return rag.make_chunks(pages)


@st.cache_resource
def get_index(chunks):
    if not chunks or not hasattr(rag, 'build_index'):
        return None
    return rag.build_index(chunks)


@st.cache_data
def get_pokemon_df(csv_path):
    return analysis.load_data(csv_path)


def detect_stat(question):
    q = str(question)
    q_lower = q.lower()
    if '특수공격' in q:
        return '특수공격'
    if '특수방어' in q:
        return '특수방어'
    if 'hp' in q_lower or '체력' in q:
        return 'HP'
    if '공격' in q:
        return '공격'
    if '방어' in q:
        return '방어'
    if any(k in q for k in ('스피드', '빠르', '빨라', '속도')):
        return '스피드'
    if '총합' in q:
        return '총합'
    return '총합'


def detect_type(question):
    q = str(question)
    matches = []
    for t in analysis.TYPES:
        if t in SHORT_TYPES:
            m = re.search(rf'{t}\s*타입', q)
            if m:
                matches.append((m.start(), t))
        else:
            pos = q.find(t)
            if pos != -1:
                matches.append((pos, t))
    if not matches:
        return None
    matches.sort(key=lambda item: item[0])
    return matches[0][1]


def make_radar_chart(series_list, title):
    theta = SIX_STATS + [SIX_STATS[0]]
    fig = go.Figure()
    for name, values in series_list:
        fig.add_trace(
            go.Scatterpolar(
                r=list(values) + [values[0]],
                theta=theta,
                fill='toself',
                name=name,
            )
        )
    fig.update_layout(
        title=title,
        polar=dict(radialaxis=dict(visible=True, rangemode='tozero')),
        showlegend=True,
        margin=dict(l=40, r=40, t=50, b=30),
    )
    return fig


# 옆 메뉴: PDF 올리기 및 검색 대상 현황
uploaded_files = st.sidebar.file_uploader(
    'PDF 올리기',
    type=['pdf'],
    accept_multiple_files=True,
)
base_pages = get_pages(PDF_DIR)
file_payloads = tuple(
    (unicodedata.normalize('NFC', uf.name), uf.getvalue())
    for uf in (uploaded_files or [])
)
uploaded_pages = get_uploaded_pages(file_payloads)
uploaded_names = {p['file'] for p in uploaded_pages}
pages = [p for p in base_pages if p['file'] not in uploaded_names] + uploaded_pages
chunks = get_chunks(pages)
index = get_index(chunks)
df = get_pokemon_df(CSV_PATH)

n_pdfs = len({p['file'] for p in pages})
st.sidebar.info(f'검색 대상: PDF {n_pdfs}개 · {len(pages)}쪽 · 청크 {len(chunks)}개')

tab_chat, tab_docs, tab_stats, tab_test = st.tabs(
    ['채팅 RAG', '문서와 청크', '전체 통계', '자체 테스트']
)

with tab_chat:
    prompt_input = st.chat_input('포켓몬에 대해 질문해 보세요.')
    if prompt_input:
        st.session_state['last_question'] = prompt_input

    question = st.session_state.get('last_question')
    if question:
        with st.chat_message('user'):
            st.write(question)

        col_left, col_right = st.columns([3, 2])

        with col_left:
            if index is None or not hasattr(rag, 'search'):
                st.info('검색 색인이 준비되지 않았습니다.')
            else:
                results = rag.search(index, question, k=3)
                st.subheader('① 검색한 청크 3개')
                search_df = pd.DataFrame([
                    {
                        '순위': rank,
                        '출처(파일 · 쪽)': f"{r['chunk']['file']} · p.{r['chunk']['page']}",
                        '청크 id': r['chunk']['id'],
                        '점수': r['score'],
                        '내용': r['chunk']['text'],
                    }
                    for rank, r in enumerate(results, start=1)
                ])
                st.dataframe(search_df, hide_index=True)

                if hasattr(rag, 'build_prompt'):
                    st.subheader('② RAG 프롬프트')
                    rag_prompt = rag.build_prompt(question, results)
                    st.code(rag_prompt, language='text')

        with col_right:
            st.subheader('③ 정답 확인 (CSV)')
            stat = detect_stat(question)
            found_pokemon = analysis.find_pokemon(df, question)

            if found_pokemon:
                st.caption(f'기준 능력치: {stat}')
                radar_series = []
                for name in found_pokemon:
                    row = df[df['이름'] == name].iloc[0]
                    rank_info = analysis.stat_rank(df, name, stat)
                    st.markdown(f'**{name}**')
                    m1, m2, m3 = st.columns(3)
                    m1.metric(stat, f"{int(row[stat])}")
                    m2.metric('순위', f"{rank_info['순위']}위")
                    m3.metric('상위%', f"{rank_info['상위%']}%")
                    radar_series.append((name, [int(row[s]) for s in SIX_STATS]))

                fig_poke = make_radar_chart(radar_series, '여섯 능력치 레이더 차트')
                st.plotly_chart(fig_poke, key='chat_pokemon_radar')
            else:
                found_type = detect_type(question)
                if found_type:
                    st.caption(f'타입: {found_type} · 기준 능력치: {stat}')
                    t_count = int(analysis.type_counts(df)[found_type])
                    t_mean = analysis.type_stat_mean(df, stat)[found_type]
                    all_mean = analysis.stat_stats(df, stat)['평균']

                    m1, m2, m3 = st.columns(3)
                    m1.metric(f'{found_type} 타입 수', f'{t_count}종')
                    m2.metric(f'{found_type} {stat} 평균', f'{t_mean}')
                    m3.metric(f'전체 {stat} 평균', f'{all_mean}')

                    type_radar_vals = [analysis.type_stat_mean(df, s)[found_type] for s in SIX_STATS]
                    all_radar_vals = [analysis.stat_stats(df, s)['평균'] for s in SIX_STATS]
                    fig_type = make_radar_chart(
                        [(f'{found_type} 타입 평균', type_radar_vals), ('전체 평균', all_radar_vals)],
                        f'{found_type} 타입 평균 대 전체 평균',
                    )
                    st.plotly_chart(fig_type, key='chat_type_radar')

                    type_df = df[(df['타입1'] == found_type) | (df['타입2'] == found_type)]
                    top5 = type_df.sort_values(by=[stat, '번호'], ascending=[False, True]).head(5)
                    top5_df = pd.DataFrame({
                        '이름': top5['이름'],
                        '구분': top5['구분'],
                        '값': top5[stat],
                    })
                    st.markdown(f'**{found_type} 타입 {stat} 상위 5**')
                    st.dataframe(top5_df, hide_index=True)
                else:
                    st.info(
                        '질문에서 포켓몬 이름이나 타입을 찾지 못했습니다. '
                        '포켓몬 이름이나 타입(예: 드래곤 타입, 피카츄)을 포함해 질문하면 CSV 정답을 확인할 수 있습니다.'
                    )
    else:
        st.info('아래 입력창에 질문을 입력하면 관련 청크 검색, RAG 프롬프트, CSV 정답 확인을 함께 보여 줍니다.')

with tab_docs:
    if not pages:
        st.info('불러온 PDF 문서가 없습니다.')
    else:
        file_counts = {}
        for item in pages:
            fname = item['file']
            file_counts[fname] = file_counts.get(fname, 0) + 1

        chunk_counts = {}
        for c in chunks:
            fname = c['file']
            chunk_counts[fname] = chunk_counts.get(fname, 0) + 1

        summary_rows = [
            {'파일': fname, '쪽 수': cnt, '청크 수': chunk_counts.get(fname, 0)}
            for fname, cnt in file_counts.items()
        ]
        summary_rows.append({'파일': '전체', '쪽 수': len(pages), '청크 수': len(chunks)})
        summary_df = pd.DataFrame(summary_rows)

        st.subheader('PDF 별 쪽 수 · 청크 수')
        st.dataframe(summary_df, hide_index=True)

        st.subheader('쪽별 추출 글 보기')
        files = list(file_counts.keys())
        col1, col2 = st.columns([2, 1])
        with col1:
            selected_file = st.selectbox('문서 선택', files)
        file_pages = [p for p in pages if p['file'] == selected_file]
        with col2:
            selected_page = st.selectbox('쪽 선택', [p['page'] for p in file_pages])

        selected_item = next(p for p in file_pages if p['page'] == selected_page)
        st.caption(f"{selected_file} · p.{selected_page} ({len(selected_item['text'])}글자)")
        with st.container(border=True):
            st.write(selected_item['text'])

        page_chunks = [c for c in chunks if c['file'] == selected_file and c['page'] == selected_page]
        st.subheader(f'선택한 쪽의 청크 ({len(page_chunks)}개)')
        chunk_df = pd.DataFrame([
            {
                '청크 id': c['id'],
                '글자 수': len(c['text']),
                '내용': c['text'],
            }
            for c in page_chunks
        ])
        st.dataframe(chunk_df, hide_index=True)

        if index is not None:
            n_chunks, n_terms = index['matrix'].shape
            st.info(f'색인: 청크 {n_chunks}개 × 글자 조각 {n_terms}종')

with tab_stats:
    single_type_cnt = int((df['타입2'].isna() | (df['타입2'].astype(str).str.strip() == '')).sum())
    total_mean = analysis.stat_stats(df, '총합')['평균']
    atk_def_corr = analysis.stat_corr(df, '공격', '방어')

    k1, k2, k3, k4 = st.columns(4)
    k1.metric('포켓몬 수', f'{len(df):,}종')
    k2.metric('타입이 하나인 포켓몬 수', f'{single_type_cnt:,}종')
    k3.metric('총합 평균', f'{total_mean}')
    k4.metric('공격과 방어의 상관계수', f'{atk_def_corr}')

    r1_c1, r1_c2 = st.columns(2)
    with r1_c1:
        cat_counts = df['구분'].value_counts().reset_index()
        cat_counts.columns = ['구분', '포켓몬 수']
        fig_donut = px.pie(
            cat_counts,
            names='구분',
            values='포켓몬 수',
            hole=0.45,
            title='구분 비율',
        )
        st.plotly_chart(fig_donut, key='stats_category_donut')

    with r1_c2:
        tc = analysis.type_counts(df)
        tc_df = pd.DataFrame({'타입': tc.index, '포켓몬 수': tc.values})
        fig_treemap = px.treemap(
            tc_df,
            path=['타입'],
            values='포켓몬 수',
            title='타입별 포켓몬 수',
        )
        st.plotly_chart(fig_treemap, key='stats_type_treemap')

    r2_c1, r2_c2 = st.columns(2)
    with r2_c1:
        compare_type = st.selectbox(
            '비교할 타입 선택',
            analysis.TYPES,
            index=analysis.TYPES.index('드래곤'),
        )
        type_means = [analysis.type_stat_mean(df, s)[compare_type] for s in SIX_STATS]
        overall_means = [analysis.stat_stats(df, s)['평균'] for s in SIX_STATS]
        fig_stats_radar = make_radar_chart(
            [(f'{compare_type} 타입 평균', type_means), ('전체 평균', overall_means)],
            f'{compare_type} 타입 평균 대 전체 평균',
        )
        st.plotly_chart(fig_stats_radar, key='stats_type_radar')

    with r2_c2:
        fig_scatter = px.scatter(
            df,
            x='공격',
            y='방어',
            color='구분',
            hover_name='이름',
            hover_data=['타입1', '타입2', '총합'],
            title='공격 · 방어 산점도',
        )
        st.plotly_chart(fig_scatter, key='stats_atk_def_scatter')

with tab_test:
    if st.button('자체 테스트 실행'):
        importlib.reload(rag)
        rows = run_cases(rag, analysis, ROOT)
        passed = sum(1 for r in rows if r['ok'])
        st.subheader(f'{passed}/{len(rows)} 통과')

        result_df = pd.DataFrame([
            {
                '번호': r['no'],
                '단계': r['stage'],
                '확인하는 것': r['what'],
                '실제 결과': r['got'],
                '판정': '통과' if r['ok'] else '실패',
            }
            for r in rows
        ])
        st.dataframe(result_df, hide_index=True)

st.divider()
st.caption('3조')
