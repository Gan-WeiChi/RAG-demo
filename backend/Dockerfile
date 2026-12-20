FROM python:3.12-slim

WORKDIR /app

# 用阿里云 PyPI 源：之前 fde-demo 踩过清华源 403/SSL 的坑
RUN pip install --no-cache-dir -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

COPY . .

EXPOSE 8000
