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

## 技術仕様

### 技術スタック
- 言語: Python 3.11+
- Webフレームワーク: FastAPI
- HTTPクライアント: httpx (証明書検証無効化対応)
- M3U8処理: m3u8
- 環境変数管理: python-dotenv + pydantic-settings
- コンテナ: Docker + Docker Compose
- 品質管理: ruff, mypy, pytest

### API設計

#### エンドポイント一覧

基本エンドポイント:
- `GET /playlist.m3u` - 全録画のM3Uプレイリスト(タイトル一覧)
- `GET /play/{video_id}/{quality}/playlist.m3u8` - 個別録画のHLSプレイリスト
- `GET /proxy/{path:path}` - KonomiTVへのストリームプロキシ
- `GET /api/recordings` - 録画一覧JSON(デバッグ用)
- `GET /health` - ヘルスチェック

チャンネル別・ジャンル別エンドポイント:
- `GET /playlists/channels/` - チャンネル一覧を取得
- `GET /playlists/channels/{channel_name}.m3u` - チャンネル別プレイリスト
- `GET /playlists/genres/` - ジャンル一覧を取得
- `GET /playlists/genres/{genre_name}.m3u` - ジャンル別プレイリスト

### KonomiTV API仕様

#### 録画一覧取得
```
GET https://tv.ttripnw.com:7000/api/videos
```

レスポンス構造:
```json
{
  "total": 76,
  "recorded_programs": [
    {
      "id": 69,
      "recorded_video": {
        "id": 69,
        "status": "Recorded",
        "file_path": "...",
        "duration": 1814.73
      },
      "title": "番組タイトル",
      "start_time": "2025-07-24T08:30:00+09:00",
      "channel": {
        "name": "BS日テレ"
      }
    }
  ]
}
```

#### HLSストリーミング
```
GET https://tv.ttripnw.com:7000/api/streams/video/{video_id}/{quality}/playlist
```

画質オプション: `1080p`, `720p`, `480p`, `original` 等

## 実装要件

### 機能要件
1. 録画一覧取得機能
   - KonomiTV APIから録画一覧を取得
   - 新しい順にソート

2. M3Uプレイリスト生成
   - VLC/Kodi互換のM3U形式
   - 録画タイトルに日付を含める形式: `【YYYY-MM-DD】タイトル`
   - チャンネル別・ジャンル別のフィルタリング機能

3. HLSプロキシ
   - KonomiTVのHLSプレイリストを取得
   - セグメントURLをプロキシ経由に書き換え
   - セグメントファイル(.ts)をKonomiTVから取得して転送
   - session_idの自動生成

4. ディレクトリ階層表示
   - チャンネル別プレイリスト
   - ジャンル別プレイリスト
   - 一覧取得エンドポイント

5. エラーハンドリング
   - KonomiTV APIエラー時の適切なレスポンス
   - タイムアウト処理
   - 証明書検証エラーの適切な処理

### 非機能要件
- ポート: 8080
- ホスト: 0.0.0.0 (Docker内)
- ログレベル: INFO (環境変数で変更可能)
- 証明書検証: 無効化(自宅NW内運用のため)

## 開発ルール

### 開発環境
すべての開発作業はDockerコンテナ内で実行する

ホストマシンでの直接実行は禁止
依存パッケージのインストール、テスト、lintなどすべてコンテナ経由で実行
開発用コンテナと本番用コンテナを分離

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

# すべてのチェックを一括実行
docker compose exec dev bash -c "ruff check src && ruff format src && mypy src && pytest tests"
```

### Docker運用
```bash
# 開発環境ビルド & 起動
docker compose up -d dev

# 本番環境ビルド & 起動
docker compose up -d api

# 開発コンテナでシェル起動
docker compose exec dev bash

# 開発コンテナで即座に反映(hot reload)
# uvicorn が --reload オプションで起動されているため、
# src/ 配下のコード変更は自動的にリロードされる

# ログ確認
docker compose logs -f dev
docker compose logs -f api

# 停止
docker compose down

# 完全クリーンアップ(ボリューム含む)
docker compose down -v
```

### 開発フロー
1. コンテナ起動
```bash
docker compose up -d dev
```

2. コード編集(ホストマシンのエディタ)
   - src/ 配下のファイルを編集
   - 変更は即座にコンテナに反映される(ボリュームマウント)

3. 品質チェック(コンテナ内で実行)
```bash
docker compose exec dev ruff check src
docker compose exec dev ruff format src
docker compose exec dev mypy src
docker compose exec dev pytest tests
```

4. 動作確認
```bash
# APIテスト
curl http://localhost:8080/health
curl http://localhost:8080/playlist.m3u

# VLCで再生テスト
# VLC → Open Network Stream → http://localhost:8080/playlist.m3u
```

5. コミット & プッシュ

## ディレクトリ構成

```
konomitv-playlist-api/
├── .claude/
│   └── CLAUDE.md              # このファイル
├── src/
│   ├── main.py                # FastAPIアプリケーション
│   ├── config.py              # 環境変数設定
│   ├── services/
│   │   ├── konomitv_client.py # KonomiTV APIクライアント
│   │   └── playlist_generator.py # M3U/M3U8生成
│   └── models/
│       └── recording.py       # データモデル
├── tests/
│   ├── test_api.py
│   └── test_playlist.py
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── docs/                      # 仕様書
├── .env                       # 環境変数
├── .gitignore
├── pyproject.toml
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

### Kodiでの使用方法
1. KodiにPVR IPTV Simple Clientアドオンをインストール
2. アドオン設定でM3U Play List URLに `http://tv.ttripnw.com:8080/playlist.m3u` を設定
3. TV → Channelsから録画一覧が表示される
4. 見たい録画を選択して再生

### チャンネル別・ジャンル別プレイリスト
- チャンネル一覧取得: `GET /playlists/channels/`
- チャンネル別: `GET /playlists/channels/{チャンネル名}.m3u`
- ジャンル一覧取得: `GET /playlists/genres/`
- ジャンル別: `GET /playlists/genres/{ジャンル名}.m3u`

## 注意事項

### セキュリティ
- 自宅NW内運用を前提とした設計
- 証明書検証を無効化しているため、外部公開しないこと
- 認証機能なし(必要に応じて追加)

### パフォーマンス
- プレイリスト生成は都度実行(キャッシュなし)
- 大量の録画がある場合は応答時間に注意

### 既知の制限
- KonomiTV APIが停止している場合は使用不可
- ネットワーク帯域により再生品質が変動する可能性あり

## トラブルシューティング

### プレイリストが空になる
- KonomiTV APIが正常に動作しているか確認
- `curl -k https://tv.ttripnw.com:7000/api/videos` で録画一覧取得を確認

### VLCで再生できない
- プロキシサーバが起動しているか確認
- ポート8080がファイアウォールで許可されているか確認
- VLCのログでエラーメッセージを確認

### Docker起動エラー
- ポート8080が他のプロセスで使用されていないか確認
- Dockerログを確認: `docker compose logs`
