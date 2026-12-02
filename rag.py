import os
import unicodedata
import numpy as np
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer


def load_pdfs(folder):
    """폴더의 PDF를 파일 이름(NFC) 순서로 읽어 쪽별 글 목록을 반환한다."""
    entries = []
    for raw_name in os.listdir(folder):
        full_path = os.path.join(folder, raw_name)
        if not os.path.isfile(full_path):
            continue
        nfc_name = unicodedata.normalize('NFC', raw_name)
        if not nfc_name.lower().endswith('.pdf'):
            continue
        entries.append((nfc_name, full_path))

    entries.sort(key=lambda item: item[0])

    pages = []
    for nfc_name, full_path in entries:
        reader = PdfReader(full_path)
        for page_num, page in enumerate(reader.pages, start=1):
            raw_text = page.extract_text() or ''
            clean_text = ' '.join(raw_text.split())
            pages.append({
                'file': nfc_name,
                'page': page_num,
                'text': clean_text,
            })
    return pages


def make_chunks(pages, size=300, overlap=50):
    """쪽마다 글을 size 글자씩, overlap 글자 겹치게 쪽 안에서만 잘라 청크 목록을 반환한다."""
    step = size - overlap
    chunks = []
    for item in pages:
        text = item['text']
        if not text:
            continue
        stem = os.path.splitext(item['file'])[0]
        start = 0
        seq = 1
        while start < len(text):
            end = start + size
            chunks.append({
                'id': f"{stem}-p{item['page']}-{seq}",
                'file': item['file'],
                'page': item['page'],
                'text': text[start:end],
            })
            if end >= len(text):
                break
            start += step
            seq += 1
    return chunks


def build_index(chunks):
    """청크 글 목록으로 문자 2-gram TF-IDF 색인을 만든다."""
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 2))
    matrix = vectorizer.fit_transform([c['text'] for c in chunks])
    return {
        'vectorizer': vectorizer,
        'matrix': matrix,
        'chunks': chunks,
    }


def search(index, question, k=3):
    """질문과 코사인 유사도가 가장 높은 청크 k개를 점수 내림차순으로 반환한다."""
    q_vec = index['vectorizer'].transform([question])
    scores = (index['matrix'] @ q_vec.T).toarray().ravel()
    order = np.argsort(-scores, kind='stable')[:k]
    return [
        {
            'chunk': index['chunks'][i],
            'score': round(float(scores[i]), 4),
        }
        for i in order
    ]


def build_prompt(question, results):
    """검색 결과와 질문으로 챗 AI용 RAG 프롬프트를 만든다."""
    lines = [
        '[시스템] 너는 포켓몬 정보 도우미다.',
        '아래 <자료>에 있는 내용만 근거로 답하라.',
        '자료에 답이 없으면 "제공된 자료에서 찾을 수 없습니다"라고 말하라.',
        '각 문장 끝에 근거 자료 번호를 [1]처럼 붙여라.',
        '',
        '<자료>',
    ]
    for idx, item in enumerate(results, start=1):
        chunk = item['chunk']
        lines.append(f"[{idx}] ({chunk['file']} p.{chunk['page']}) {chunk['text']}")
    lines.extend([
        '</자료>',
        '',
        f'[질문] {question}',
    ])
    return '\n'.join(lines)




