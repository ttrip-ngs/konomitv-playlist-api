# KonomiTV Playlist API

KonomiTVの録画データをVLC(Android TV等)で再生するためのM3Uプレイリスト生成プロキシAPIサーバ

## 概要

KonomiTVはブラウザベースのインターフェースを提供していますが、Android TVなどのVLCアプリでは直接利用できません。このプロキシAPIは、KonomiTVの録画を録画タイトル一覧から選択して再生できるM3Uプレイリストを生成します。

## 機能

- 録画一覧のM3Uプレイリスト生成
- チャンネル別・ジャンル別のプレイリスト生成
- VLC/Kodi互換の録画タイトル一覧表示
- ディレクトリ階層での整理表示
- HLSストリームのプロキシ配信
- 新しい順での録画ソート
- 証明書検証無効化(自宅NW内運用向け)

## 技術スタック

- Python 3.11+
- FastAPI
- httpx (証明書検証無効化対応)
- m3u8
- Docker + Docker Compose

## セットアップ

### 前提条件

- Docker & Docker Compose
- KonomiTVサーバが稼働していること

### 環境変数設定

`.env`ファイルを編集して、KonomiTVサーバのURLを設定します。

```bash
KONOMITV_BASE_URL=https://tv.ttripnw.com:7000
PORT=8080
DEFAULT_QUALITY=1080p
LOG_LEVEL=INFO
```

### 起動

開発環境(hot reload有効):
```bash
docker compose up -d dev
```

本番環境:
```bash
docker compose up -d api
```

ログ確認:
```bash
docker compose logs -f dev
# または
docker compose logs -f api
```

停止:
```bash
docker compose down
```

## 使い方

### VLCで録画を視聴

1. VLCを開く
2. `Open Network Stream` を選択
3. URL入力: `http://tv.ttripnw.com:8080/playlist.m3u`
4. 録画タイトル一覧が表示されるので、見たい録画を選択
5. 再生開始

### Kodiで録画を視聴

1. KodiにPVR IPTV Simple Clientアドオンをインストール
2. アドオン設定で以下を設定
   - General Location: Remote Path (Internet address)
   - M3U Play List URL: `http://tv.ttripnw.com:8080/playlist.m3u`
3. 設定を保存してKodiを再起動
4. TV → Channelsから録画一覧が表示される
5. 見たい録画を選択して再生開始

### チャンネル別・ジャンル別表示

以下のURLで絞り込み表示が可能です:

- 全録画: `http://tv.ttripnw.com:8080/playlist.m3u`
- チャンネル別: `http://tv.ttripnw.com:8080/playlists/channels/{チャンネル名}.m3u`
- ジャンル別: `http://tv.ttripnw.com:8080/playlists/genres/{ジャンル名}.m3u`

利用可能なチャンネル・ジャンル一覧の取得:
- チャンネル一覧: `GET /playlists/channels/`
- ジャンル一覧: `GET /playlists/genres/`

### APIエンドポイント

#### 基本エンドポイント
- `GET /health` - ヘルスチェック
- `GET /playlist.m3u?quality=1080p` - 全録画のM3Uプレイリスト
- `GET /play/{video_id}/{quality}/playlist.m3u8` - 個別録画のHLSプレイリスト
- `GET /proxy/{path}` - KonomiTVへのストリームプロキシ
- `GET /api/recordings` - 録画一覧JSON(デバッグ用)

#### チャンネル別・ジャンル別エンドポイント
- `GET /playlists/channels/` - チャンネル一覧を取得
- `GET /playlists/channels/{channel_name}.m3u` - チャンネル別プレイリスト
- `GET /playlists/genres/` - ジャンル一覧を取得
- `GET /playlists/genres/{genre_name}.m3u` - ジャンル別プレイリスト

### テスト

```bash
# ヘルスチェック
curl http://localhost:8080/health

# M3Uプレイリスト取得
curl http://localhost:8080/playlist.m3u

# 録画一覧JSON取得
curl http://localhost:8080/api/recordings

# チャンネル一覧取得
curl http://localhost:8080/playlists/channels/

# ジャンル一覧取得
curl http://localhost:8080/playlists/genres/

# チャンネル別プレイリスト取得
curl "http://localhost:8080/playlists/channels/BS日テレ.m3u"

# ジャンル別プレイリスト取得
curl "http://localhost:8080/playlists/genres/アニメ・特撮.m3u"
```

## 開発

### 開発環境での作業

すべての開発作業はDockerコンテナ内で実行します。

```bash
# 開発コンテナ起動
docker compose up -d dev

# コンテナ内でシェル起動
docker compose exec dev bash

# lint チェック
docker compose exec dev ruff check src

# フォーマット
docker compose exec dev ruff format src

# 型チェック
docker compose exec dev mypy src

# テスト
docker compose exec dev pytest tests
```

### ディレクトリ構成

```
konomitv-playlist-api/
├── .claude/
│   └── CLAUDE.md              # プロジェクト仕様書
├── src/
│   ├── main.py                # FastAPIアプリケーション
│   ├── config.py              # 環境変数設定
│   ├── services/
│   │   ├── konomitv_client.py # KonomiTV APIクライアント
│   │   └── playlist_generator.py # M3U/M3U8生成
│   └── models/
│       └── recording.py       # データモデル
├── tests/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── .env
├── .gitignore
└── README.md
```

## トラブルシューティング

### プレイリストが空になる
- KonomiTV APIが正常に動作しているか確認
- `curl -k https://tv.ttripnw.com:7000/api/videos` で録画一覧取得を確認

### VLCで再生できない
- プロキシサーバが起動しているか確認: `docker compose ps`
- ポート8080がファイアウォールで許可されているか確認
- VLCのログでエラーメッセージを確認

### Docker起動エラー
- ポート8080が他のプロセスで使用されていないか確認: `lsof -i :8080`
- Dockerログを確認: `docker compose logs`

## セキュリティ注意事項

- 自宅ネットワーク内での運用を前提とした設計です
- 証明書検証を無効化しているため、外部公開しないでください
- 認証機能はありません(必要に応じて追加してください)

## ライセンス

MIT License
