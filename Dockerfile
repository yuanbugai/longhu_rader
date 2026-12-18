FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LHB_RADAR_HOST=0.0.0.0 \
    LHB_RADAR_DATA_DIR=/data \
    LHB_TRUST_LOOPBACK=0 \
    LHB_COOKIE_SECURE=0

WORKDIR /app
COPY . /app
RUN mkdir -p /data
VOLUME ["/data"]
EXPOSE 8765

# 公网部署建议在反向代理层启用 HTTPS；设置 LHB_COOKIE_SECURE=1 后可让 Cookie 仅在 HTTPS 下发送。
CMD ["python", "app.py", "--lan", "--no-browser"]
