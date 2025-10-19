# CLAUDE.md - KonomiTV Playlist API

このプロジェクトは、KonomiTVの録画データをVLC(Android TV等)で再生するためのM3Uプレイリスト生成プロキシAPIサーバです。

## プロジェクト概要

### 目的
- KonomiTVの録画を、ブラウザベースではなくVLCプレイヤーで視聴可能にする
- Android TVなどのVLCアプリで録画タイトル一覧から選択して再生できるようにする

### アーキテクチャ
```
VLCプレイヤー (Android TV等)
    ↓ HTTP GET /playlist.m3u
プロキシAPIサーバ (FastAPI)
    ↓ HTTPS (証明書検証無効)
KonomiTV Server (tv.ttripnw.com:7000)
```

## 開発ルール

### 開発環境
すべての開発作業はDockerコンテナ内で実行する

- ホストマシンでの直接実行は禁止
- 依存パッケージのインストール、テスト、lintなどすべてコンテナ経由で実行
- 開発用コンテナと本番用コンテナを分離

### コーディング規約
- ruffによるlintとformat
- mypyによる型チェック
- pytest カバレッジ80%以上

### Git運用
- ブランチ: `main` のみ (個人開発のため簡略化)
- コミットメッセージ: 日本語、具体的に記述

### 品質チェック(Dockerコンテナ内で実行)
```bash
# lint チェック
docker compose exec dev ruff check src

# フォーマット
docker compose exec dev ruff format src

# 型チェック
docker compose exec dev mypy src

# テスト
docker compose exec dev pytest tests
```

### Docker運用
```bash
# 開発環境ビルド & 起動
docker compose up -d dev

# 本番環境ビルド & 起動
docker compose up -d api

# ログ確認
docker compose logs -f dev

# 停止
docker compose down
```

## ディレクトリ構成

```
konomitv-playlist-api/
├── CLAUDE.md                  # このファイル
├── src/
│   ├── main.py                # FastAPIアプリケーション
│   ├── config.py              # 環境変数設定
│   ├── services/
│   │   ├── konomitv_client.py # KonomiTV APIクライアント
│   │   └── playlist_generator.py # M3U/M3U8生成
│   └── models/
│       └── recording.py       # データモデル
├── tests/
├── docs/                      # 仕様書
│   └── specification.md       # プロジェクト詳細仕様
├── Dockerfile
├── docker-compose.yml
├── .env                       # 環境変数
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
└── README.md
```

## 環境変数

```.env
KONOMITV_BASE_URL=https://tv.ttripnw.com:7000
PORT=8080
HOST=0.0.0.0
DEFAULT_QUALITY=1080p
LOG_LEVEL=INFO
```

## 使い方

### VLCでの使用方法
1. VLCで `http://tv.ttripnw.com:8080/playlist.m3u` を開く
2. 録画タイトル一覧が表示される
3. 見たい録画を選択して再生

詳細は[docs/specification.md](docs/specification.md)を参照してください。
