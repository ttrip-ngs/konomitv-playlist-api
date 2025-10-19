# KonomiTV Playlist API - 技術仕様書

## 技術スタック

- 言語: Python 3.11+
- Webフレームワーク: FastAPI
- HTTPクライアント: httpx (証明書検証無効化対応)
- M3U8処理: m3u8
- 環境変数管理: python-dotenv + pydantic-settings
- コンテナ: Docker + Docker Compose
- 品質管理: ruff, mypy, pytest

## API設計

### エンドポイント一覧

#### 基本エンドポイント

##### GET /health
ヘルスチェックエンドポイント

レスポンス:
```json
{
  "status": "healthy"
}
```

##### GET /playlist.m3u
全録画のM3Uプレイリストを取得

パラメータ:
- `quality` (optional): 画質指定 (デフォルト: 1080p)

レスポンス: M3U形式のプレイリスト
```
#EXTM3U
#EXTINF:-1,【2025-07-24】番組タイトル
http://tv.ttripnw.com:8080/play/69/1080p/playlist.m3u8
...
```

##### GET /play/{video_id}/{quality}/playlist.m3u8
個別録画のHLSプレイリストを取得

パスパラメータ:
- `video_id`: 録画ビデオID
- `quality`: 画質 (例: 1080p, 720p)

レスポンス: M3U8形式のHLSプレイリスト

##### GET /proxy/{path:path}
KonomiTVへのストリームプロキシ

パスパラメータ:
- `path`: KonomiTV APIのパス

レスポンス: プロキシしたストリームデータ

##### GET /api/recordings
録画一覧をJSON形式で取得(デバッグ用)

レスポンス:
```json
{
  "total": 76,
  "recorded_programs": [...]
}
```

#### チャンネル別・ジャンル別エンドポイント

##### GET /playlists/channels/
チャンネル一覧を取得

レスポンス:
```json
{
  "channels": ["BS日テレ", "FBS福岡放送1", "KBCテレビ", ...]
}
```

##### GET /playlists/channels/{channel_name}.m3u
チャンネル別のM3Uプレイリストを取得

パスパラメータ:
- `channel_name`: チャンネル名 (例: BS日テレ)

クエリパラメータ:
- `quality` (optional): 画質指定 (デフォルト: 1080p)

レスポンス: M3U形式のプレイリスト

##### GET /playlists/genres/
ジャンル一覧を取得

レスポンス:
```json
{
  "genres": ["アニメ・特撮", "ドラマ", "バラエティ", ...]
}
```

##### GET /playlists/genres/{genre_name}.m3u
ジャンル別のM3Uプレイリストを取得

パスパラメータ:
- `genre_name`: ジャンル名 (例: アニメ・特撮)

クエリパラメータ:
- `quality` (optional): 画質指定 (デフォルト: 1080p)

レスポンス: M3U形式のプレイリスト

## KonomiTV API仕様

### 録画一覧取得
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

### HLSストリーミング
```
GET https://tv.ttripnw.com:7000/api/streams/video/{video_id}/{quality}/playlist?session_id={session_id}
```

パラメータ:
- `video_id`: 録画ビデオID
- `quality`: 画質 (1080p, 720p, 480p, original)
- `session_id`: セッションID (クライアント側で生成したUUID)

### セグメント取得
```
GET https://tv.ttripnw.com:7000/api/streams/video/{video_id}/{quality}/segment?session_id={session_id}&sequence={sequence}&cache_key={cache_key}
```

パラメータ:
- `session_id`: セッションID
- `sequence`: セグメント番号 (0スタート)
- `cache_key`: キャッシュキー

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
   - session_id自動生成

4. ディレクトリ階層表示
   - チャンネル一覧取得エンドポイント
   - チャンネル別プレイリスト
   - ジャンル一覧取得エンドポイント
   - ジャンル別プレイリスト

5. エラーハンドリング
   - KonomiTV APIエラー時の適切なレスポンス
   - タイムアウト処理
   - 証明書検証エラーの適切な処理

### 非機能要件

- ポート: 8080
- ホスト: 0.0.0.0 (Docker内)
- ログレベル: INFO (環境変数で変更可能)
- 証明書検証: 無効化(自宅NW内運用のため)

## データモデル

### RecordedProgram
```python
class RecordedProgram(BaseModel):
    id: int
    recorded_video: RecordedVideo
    channel: Channel
    title: str
    description: str | None
    start_time: datetime
    end_time: datetime
    duration: float
```

### RecordedVideo
```python
class RecordedVideo(BaseModel):
    id: int
    status: str
    file_path: str
    duration: float
    video_resolution_width: int
    video_resolution_height: int
```

### Channel
```python
class Channel(BaseModel):
    id: str
    name: str
    type: str
```

### Genre
```python
class Genre(BaseModel):
    major: str
    middle: str | None = None
```

## セキュリティ

### 注意事項
- 自宅NW内運用を前提とした設計
- 証明書検証を無効化しているため、外部公開しないこと
- 認証機能なし(必要に応じて追加)

## パフォーマンス

### 制限事項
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
