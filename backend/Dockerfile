FROM python:3.12-slim

WORKDIR /app

# 必须先 COPY 依赖文件再安装：RUN 执行时 COPY 还没发生，
# 若把 RUN 写在前面，容器里根本没有 requirements.txt。
# 用阿里云 PyPI 源：之前 fde-demo 踩过清华源 403/SSL 的坑
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

COPY . .

EXPOSE 8000
