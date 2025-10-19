# 開発履歴 001 - ディレクトリ階層によるチャンネル別・ジャンル別プレイリスト実装

## 実施日
2025-10-19

## 実装内容

### 新規追加機能
1. チャンネル別プレイリスト生成機能
2. ジャンル別プレイリスト生成機能
3. チャンネル一覧取得エンドポイント
4. ジャンル一覧取得エンドポイント

### 変更ファイル

#### src/models/recording.py
- `Genre` モデル追加
  - `major`: ジャンル大分類
  - `middle`: ジャンル中分類 (optional)
- `RecordedProgram` に `genres: list[Genre] | None` フィールド追加

#### src/services/playlist_generator.py
新規staticメソッド追加:
- `get_channels(recordings)`: チャンネル一覧取得
- `get_genres(recordings)`: ジャンル一覧取得（genre.majorを使用）
- `filter_by_channel(recordings, channel)`: チャンネルでフィルタリング
- `filter_by_genre(recordings, genre)`: ジャンルでフィルタリング

#### src/main.py
新規エンドポイント追加:
- `GET /playlists/channels/` - チャンネル一覧取得
- `GET /playlists/channels/{channel_name}.m3u` - チャンネル別プレイリスト
- `GET /playlists/genres/` - ジャンル一覧取得
- `GET /playlists/genres/{genre_name}.m3u` - ジャンル別プレイリスト

#### ドキュメント更新
- README.md: Kodi使用方法、チャンネル・ジャンル別表示説明、新エンドポイント追加
- .claude/CLAUDE.md: 機能要件更新、エンドポイント一覧更新
- docs/specification.md: API仕様詳細追加、データモデル更新

## 動作確認結果

### チャンネル一覧取得
```bash
curl http://localhost:8080/playlists/channels/
# 結果: ["BS日テレ", "FBS福岡放送1", "KBCテレビ", "TVQ九州放送1", "テレビ西日本1"]
```

### ジャンル一覧取得
```bash
curl http://localhost:8080/playlists/genres/
# 結果: ["アニメ・特撮", "ドラマ", "バラエティ", "福祉", "趣味・教育"]
```

### チャンネル別プレイリスト
```bash
curl "http://localhost:8080/playlists/channels/BS日テレ.m3u"
# 正常にM3Uプレイリスト生成確認
```

### ジャンル別プレイリスト
```bash
curl "http://localhost:8080/playlists/genres/アニメ・特撮.m3u"
# 正常にM3Uプレイリスト生成確認
```

## 技術的注意点

### URL エンコーディング
- 日本語チャンネル名・ジャンル名は自動的にURLエンコードされる
- 例: `BS日テレ` → `BS%E6%97%A5%E3%83%86%E3%83%AC`

### ジャンルフィルタリング実装
- KonomiTV APIから取得する `genres` フィールドの `major` を使用
- `middle` は使用せず、大分類のみでフィルタリング
- `genres` が存在しない録画はジャンル別プレイリストに含まれない

### 動的URL生成
- 全エンドポイントで `Request.headers.get("host")` から動的にproxy_base_urlを構築
- VLCやKodiからのアクセス時に適切なプロキシURLが生成される

## Kodi互換性

### 動作確認
- Kodi PVR IPTV Simple Clientで再生確認済み
- ディレクトリ階層表示には対応していないが、プレイリスト単位での登録は可能
- 今後の改善: M3UにExtinfタグでgroup-titleを追加すればKodiでグループ表示可能

## 今後の拡張可能性

### オプション機能（未実装）
1. M3U ExtinfタグのURL TVGパラメータ追加
2. group-title属性による自動グループ化
3. tvg-logo属性によるチャンネルロゴ表示
4. EPG (Electronic Program Guide) 情報の追加

### パフォーマンス改善案
1. チャンネル・ジャンル一覧のキャッシュ機構
2. プレイリスト生成のキャッシュ（録画一覧更新検知と連動）
3. 非同期処理の最適化
