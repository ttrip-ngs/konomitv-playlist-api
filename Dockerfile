# Dockerfile - KonomiTV Playlist API

# ベースイメージ
FROM python:3.11-slim AS base

# 作業ディレクトリ
WORKDIR /app

# システムパッケージ更新
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 開発用ステージ
FROM base AS dev

# 開発用依存パッケージをインストール
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

# ソースコードをマウントするため、ここではCOPYしない
# docker-compose.ymlでボリュームマウントする

# ポート公開
EXPOSE 8080

# 開発サーバ起動(hot reload有効)
CMD ["uvicorn", "src.main:app", "--reload", "--host", "0.0.0.0", "--port", "8080"]

# 本番用ステージ
FROM base AS prod

# 本番用依存パッケージのみインストール
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# ソースコードをコピー
COPY src/ /app/src/

# ポート公開
EXPOSE 8080

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# 本番サーバ起動
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "2"]
