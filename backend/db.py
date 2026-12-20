"""数据库连接与表初始化。"""
import os
import psycopg2
from dotenv import load_dotenv

# 自动读取 backend/.env，把里面的 KEY 注入环境变量。
# 这样不依赖"在哪个终端手动 export 过"，重启服务也不丢。
load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://raguser:ragpass@localhost:5432/ragdemo",
)


def get_conn():
    """返回一个数据库连接，调用方负责关闭。"""
    return psycopg2.connect(DATABASE_URL)


def init_db():
    """启用 vector 扩展并建表，可重复执行。"""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id          BIGSERIAL PRIMARY KEY,
                    source      TEXT NOT NULL,
                    page        INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content     TEXT NOT NULL,
                    embedding   vector(1024) NOT NULL
                )
            """)
