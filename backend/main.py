"""FastAPI 服务：建库触发 + 流式问答。"""
import os
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from openai import OpenAI
from dotenv import load_dotenv
from db import get_conn

# 读取 .env，确保 api_key 在任何终端启动都能拿到。
load_dotenv()

client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
LLM_MODEL = os.getenv("LLM_MODEL", "qwen-plus")

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/ingest")
def api_ingest():
    from ingest import ingest
    ingest()
    return {"ok": True}


def retrieve(question: str, top_k: int = 4):
    """把问题转向量，去库里按余弦距离找最像的 4 个切片。"""
    resp = client.embeddings.create(
        model="text-embedding-v4", input=[question]
    )
    qvec = "[" + ",".join(str(x) for x in resp.data[0].embedding) + "]"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT source, page, content,
                       1 - (embedding <=> %s::vector) AS similarity
                FROM documents
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (qvec, qvec, top_k),
            )
            return cur.fetchall()


@app.post("/api/ask")
async def ask(payload: dict):
    question = payload["question"]
    refs = retrieve(question)
    context = "\n\n".join(
        f"[来源：{s}，第 {p} 页]\n{c}" for s, p, c, _ in refs
    )
    prompt = (
        "只根据下面的资料回答问题。资料里没有的内容，就说资料中没有。\n\n"
        f"{context}\n\n问题：{question}"
    )

    def generate():
        ref_data = [
            {"source": s, "page": p, "similarity": round(float(sim), 3)}
            for s, p, _, sim in refs
        ]
        yield json.dumps({"type": "refs", "data": ref_data}, ensure_ascii=False) + "\n"

        stream = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            stream=True,
        )
        for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield json.dumps(
                        {"type": "delta", "content": delta}, ensure_ascii=False
                    ) + "\n"
        yield json.dumps({"type": "done"}, ensure_ascii=False) + "\n"

    return StreamingResponse(generate(), media_type="text/plain; charset=utf-8")
