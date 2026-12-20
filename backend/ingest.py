"""建库脚本：读 PDF -> 切块 -> 调 embedding -> 写库。"""
import os
import pypdf
from openai import OpenAI
from db import get_conn
from psycopg2.extras import execute_values

PDF_PATH = os.getenv("PDF_PATH", r"D:\BaiduNetdiskDownload\开窍开悟开智1.pdf")
MAX_PAGES = int(os.getenv("MAX_PAGES", "20"))
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


def read_pdf(path, max_pages):
    """读出前 max_pages 页的文字，返回 [(页码, 文字), ...]。"""
    reader = pypdf.PdfReader(path)
    result = []
    for i, page in enumerate(reader.pages[:max_pages]):
        text = page.extract_text() or ""
        if text.strip():
            result.append((i + 1, text))
            print(f"  第 {i + 1} 页：{len(text)} 字")
    return result


def split_text(text, size, overlap):
    """按字符数切块，块之间保留 overlap 字重叠，避免切断语义。"""
    chunks = []
    start = 0
    while start < len(text):
        chunk = text[start:start + size]
        if chunk.strip():
            chunks.append(chunk)
        start += size - overlap
    return chunks


def embed(texts):
    """调百炼把文字转成向量。一次最多 10 条，分批调用。"""
    vectors = []
    for i in range(0, len(texts), 10):
        batch = texts[i:i + 10]
        resp = client.embeddings.create(model="text-embedding-v4", input=batch)
        vectors.extend(item.embedding for item in resp.data)
    return vectors


def ingest():
    print(f"读取 {PDF_PATH} 前 {MAX_PAGES} 页...")
    pages = read_pdf(PDF_PATH, MAX_PAGES)

    rows = []
    for page_no, text in pages:
        chunks = split_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
        vectors = embed(chunks)
        for idx, (chunk, vec) in enumerate(zip(chunks, vectors)):
            vec_str = "[" + ",".join(str(x) for x in vec) + "]"
            rows.append((PDF_PATH, page_no, idx, chunk, vec_str))
        print(f"  第 {page_no} 页切出 {len(chunks)} 块")

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE documents")
            execute_values(
                cur,
                "INSERT INTO documents (source, page, chunk_index, content, embedding) VALUES %s",
                rows,
                template="(%s, %s, %s, %s, %s::vector)",
            )
    print(f"完成：写入 {len(rows)} 条切片")


if __name__ == "__main__":
    ingest()
