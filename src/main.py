"""KonomiTV Playlist API - メインアプリケーション"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from src.config import settings
from src.services.konomitv_client import KonomiTVClient
from src.services.playlist_generator import PlaylistGenerator

# ロギング設定
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# グローバルクライアント
konomitv_client: KonomiTVClient | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """アプリケーションライフサイクル管理"""
    global konomitv_client

    # 起動時
    logger.info("Starting KonomiTV Playlist API...")
    konomitv_client = KonomiTVClient()

    logger.info(f"KonomiTV Base URL: {settings.konomitv_base_url}")
    logger.info(f"Server listening on {settings.host}:{settings.port}")

    yield

    # 終了時
    logger.info("Shutting down KonomiTV Playlist API...")
    if konomitv_client:
        await konomitv_client.close()


# FastAPIアプリケーション
app = FastAPI(
    title="KonomiTV Playlist API",
    description="KonomiTVの録画をVLCで再生するためのM3Uプレイリスト生成プロキシAPI",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> str:
    """プレイリスト一覧ページ"""
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        # 環境変数からAPIベースURLを取得
        base_url = settings.api_base_url

        # 録画一覧を取得
        response = await konomitv_client.get_recordings()
        recordings = response.recorded_programs

        # チャンネル・ジャンル一覧を取得
        channels = PlaylistGenerator.get_channels(recordings)
        genres = PlaylistGenerator.get_genres(recordings)

        # HTML生成
        html = f"""
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>KonomiTV Playlist API</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #4CAF50;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #555;
            margin-top: 30px;
            border-left: 5px solid #4CAF50;
            padding-left: 10px;
        }}
        .info {{
            background-color: #e3f2fd;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 20px;
        }}
        .playlist-section {{
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .url-box {{
            background-color: #f5f5f5;
            padding: 10px 15px;
            border-radius: 4px;
            border-left: 4px solid #4CAF50;
            margin: 10px 0;
            font-family: 'Courier New', monospace;
            word-break: break-all;
        }}
        .url-box a {{
            color: #1976D2;
            text-decoration: none;
        }}
        .url-box a:hover {{
            text-decoration: underline;
        }}
        .description {{
            color: #666;
            font-size: 14px;
            margin-top: 5px;
        }}
        .stats {{
            display: flex;
            gap: 20px;
            margin: 20px 0;
        }}
        .stat-box {{
            background-color: #fff;
            padding: 15px;
            border-radius: 5px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            flex: 1;
        }}
        .stat-number {{
            font-size: 24px;
            font-weight: bold;
            color: #4CAF50;
        }}
        .stat-label {{
            color: #666;
            font-size: 14px;
        }}
        ul {{
            list-style-type: none;
            padding: 0;
        }}
        li {{
            margin: 8px 0;
        }}
        code {{
            background-color: #f5f5f5;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
        }}
    </style>
</head>
<body>
    <h1>📺 KonomiTV Playlist API</h1>

    <div class="info">
        <p><strong>このAPIは、KonomiTVの録画をVLC/Kodi/TiviMateなどのプレイヤーで視聴するためのM3Uプレイリストを提供します。</strong></p>
        <p>以下のURLをお好みのプレイヤーに登録してください。</p>
    </div>

    <div class="stats">
        <div class="stat-box">
            <div class="stat-number">{len(recordings)}</div>
            <div class="stat-label">録画数</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{len(channels)}</div>
            <div class="stat-label">チャンネル数</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{len(genres)}</div>
            <div class="stat-label">ジャンル数</div>
        </div>
    </div>

    <div class="playlist-section">
        <h2>🎬 全録画プレイリスト</h2>
        <div class="url-box">
            <a href="{base_url}/playlist.m3u">{base_url}/playlist.m3u</a>
        </div>
        <p class="description">すべての録画番組を新しい順に表示します（推奨）</p>
    </div>

    <div class="playlist-section">
        <h2>📡 チャンネル別プレイリスト</h2>
        <p class="description">特定のチャンネルの録画のみを表示します</p>
        <ul>
"""
        for channel in channels:
            html += f'            <li><div class="url-box"><a href="{base_url}/playlists/channels/{channel}.m3u">{base_url}/playlists/channels/{channel}.m3u</a></div></li>\n'

        html += """
        </ul>
    </div>

    <div class="playlist-section">
        <h2>🎭 ジャンル別プレイリスト</h2>
        <p class="description">特定のジャンルの録画のみを表示します</p>
        <ul>
"""
        for genre in genres:
            html += f'            <li><div class="url-box"><a href="{base_url}/playlists/genres/{genre}.m3u">{base_url}/playlists/genres/{genre}.m3u</a></div></li>\n'

        html += f"""
        </ul>
    </div>

    <div class="playlist-section">
        <h2>📋 API エンドポイント</h2>
        <ul>
            <li><code>GET /health</code> - ヘルスチェック</li>
            <li><code>GET /api/recordings</code> - 録画一覧（JSON形式）</li>
            <li><code>GET /playlists/channels/</code> - チャンネル一覧（JSON形式）</li>
            <li><code>GET /playlists/genres/</code> - ジャンル一覧（JSON形式）</li>
            <li><code>GET /docs</code> - Swagger UI（APIドキュメント）</li>
        </ul>
    </div>

    <footer style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; text-align: center;">
        <p>KonomiTV Playlist API v0.1.0 | <a href="{base_url}/docs" style="color: #1976D2;">API Documentation</a></p>
    </footer>
</body>
</html>
"""
        return html

    except Exception as e:
        logger.error(f"Failed to generate index page: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check() -> dict[str, str]:
    """ヘルスチェックエンドポイント"""
    return {"status": "healthy"}


@app.get("/playlist.m3u", response_class=PlainTextResponse)
async def get_playlist(
    request: Request, quality: str = settings.default_quality
) -> str:
    """全録画のM3Uプレイリストを取得

    Args:
        request: リクエストオブジェクト
        quality: 画質 (デフォルト: 1080p)

    Returns:
        M3U形式のプレイリスト
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        # リクエストのHostヘッダーからプロキシベースURLを構築
        host = request.headers.get("host", "localhost:8080")
        scheme = "https" if request.url.scheme == "https" else "http"
        proxy_base_url = f"{scheme}://{host}"

        # プレイリスト生成用のジェネレータを一時作成
        temp_generator = PlaylistGenerator(konomitv_client, proxy_base_url)

        # KonomiTVから録画一覧を取得
        recordings_response = await konomitv_client.get_recordings()

        # M3Uプレイリスト生成
        playlist_text = temp_generator.generate_m3u_playlist(
            recordings_response.recorded_programs, quality
        )

        logger.info(
            f"Generated M3U playlist with {len(recordings_response.recorded_programs)} recordings"
        )
        return playlist_text

    except Exception as e:
        logger.error(f"Failed to generate M3U playlist: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to generate playlist: {str(e)}"
        )


@app.get("/play/{video_id}/{quality}/playlist.m3u8")
async def get_video_playlist(video_id: int, quality: str, request: Request) -> Response:
    """個別録画のHLSプレイリストを取得

    Args:
        video_id: 録画ビデオID
        quality: 画質 (例: 1080p)
        request: リクエストオブジェクト

    Returns:
        M3U8形式のHLSプレイリスト
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        # リクエストのHostヘッダーからプロキシベースURLを構築
        host = request.headers.get("host", "localhost:8080")
        scheme = "https" if request.url.scheme == "https" else "http"
        proxy_base_url = f"{scheme}://{host}"

        # プレイリスト生成用のジェネレータを一時作成
        temp_generator = PlaylistGenerator(konomitv_client, proxy_base_url)

        # HLSプレイリスト生成(URLをプロキシ経由に書き換え)
        playlist_text = await temp_generator.generate_hls_playlist(video_id, quality)

        logger.debug(
            f"Generated HLS playlist for video_id={video_id}, quality={quality}"
        )
        return Response(
            content=playlist_text,
            media_type="application/vnd.apple.mpegurl",
            headers={"Cache-Control": "no-cache"},
        )

    except Exception as e:
        logger.error(f"Failed to generate HLS playlist for video_id={video_id}: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to generate HLS playlist: {str(e)}"
        )


@app.get("/proxy/{path:path}")
async def proxy_stream(path: str, request: Request) -> Response:
    """KonomiTVへのストリームプロキシ

    Args:
        path: KonomiTV APIのパス
        request: リクエストオブジェクト

    Returns:
        プロキシしたレスポンス
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        # クエリパラメータを含めたフルパスを構築
        query_string = str(request.query_params)
        full_path = f"{path}?{query_string}" if query_string else path

        # KonomiTVからストリームを取得
        response = await konomitv_client.proxy_stream(full_path)

        logger.debug(f"Proxied stream: {full_path}")
        return Response(
            content=response.content,
            media_type=response.headers.get("content-type", "application/octet-stream"),
            headers={"Cache-Control": "no-cache"},
        )

    except Exception as e:
        logger.error(f"Failed to proxy stream: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to proxy stream: {str(e)}")


@app.get("/api/recordings")
async def get_recordings_json() -> dict:
    """録画一覧をJSON形式で取得(デバッグ用)

    Returns:
        録画一覧JSON
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        recordings_response = await konomitv_client.get_recordings()
        return recordings_response.model_dump()

    except Exception as e:
        logger.error(f"Failed to get recordings: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get recordings: {str(e)}"
        )


@app.get("/playlists/channels/{channel_name}.m3u", response_class=PlainTextResponse)
async def get_channel_playlist(
    channel_name: str, request: Request, quality: str = settings.default_quality
) -> str:
    """チャンネル別のM3Uプレイリストを取得

    Args:
        channel_name: チャンネル名
        request: リクエストオブジェクト
        quality: 画質 (デフォルト: 1080p)

    Returns:
        M3U形式のプレイリスト
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        # リクエストのHostヘッダーからプロキシベースURLを構築
        host = request.headers.get("host", "localhost:8080")
        scheme = "https" if request.url.scheme == "https" else "http"
        proxy_base_url = f"{scheme}://{host}"

        temp_generator = PlaylistGenerator(konomitv_client, proxy_base_url)

        # KonomiTVから録画一覧を取得
        recordings_response = await konomitv_client.get_recordings()

        # チャンネルで絞り込み
        filtered = temp_generator.filter_by_channel(
            recordings_response.recorded_programs, channel_name
        )

        # M3Uプレイリスト生成
        playlist_text = temp_generator.generate_m3u_playlist(filtered, quality)

        logger.info(
            f"Generated M3U playlist for channel '{channel_name}' with {len(filtered)} recordings"
        )
        return playlist_text

    except Exception as e:
        logger.error(f"Failed to generate channel playlist: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to generate channel playlist: {str(e)}"
        )


@app.get("/playlists/genres/{genre_name}.m3u", response_class=PlainTextResponse)
async def get_genre_playlist(
    genre_name: str, request: Request, quality: str = settings.default_quality
) -> str:
    """ジャンル別のM3Uプレイリストを取得

    Args:
        genre_name: ジャンル名
        request: リクエストオブジェクト
        quality: 画質 (デフォルト: 1080p)

    Returns:
        M3U形式のプレイリスト
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        # リクエストのHostヘッダーからプロキシベースURLを構築
        host = request.headers.get("host", "localhost:8080")
        scheme = "https" if request.url.scheme == "https" else "http"
        proxy_base_url = f"{scheme}://{host}"

        temp_generator = PlaylistGenerator(konomitv_client, proxy_base_url)

        # KonomiTVから録画一覧を取得
        recordings_response = await konomitv_client.get_recordings()

        # ジャンルで絞り込み
        filtered = temp_generator.filter_by_genre(
            recordings_response.recorded_programs, genre_name
        )

        # M3Uプレイリスト生成
        playlist_text = temp_generator.generate_m3u_playlist(filtered, quality)

        logger.info(
            f"Generated M3U playlist for genre '{genre_name}' with {len(filtered)} recordings"
        )
        return playlist_text

    except Exception as e:
        logger.error(f"Failed to generate genre playlist: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to generate genre playlist: {str(e)}"
        )


@app.get("/playlists/channels/")
async def list_channels() -> dict[str, list[str]]:
    """チャンネル一覧を取得

    Returns:
        チャンネル名のリスト
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        recordings_response = await konomitv_client.get_recordings()
        channels = PlaylistGenerator.get_channels(recordings_response.recorded_programs)
        return {"channels": channels}

    except Exception as e:
        logger.error(f"Failed to get channels: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get channels: {str(e)}")


@app.get("/playlists/genres/")
async def list_genres() -> dict[str, list[str]]:
    """ジャンル一覧を取得

    Returns:
        ジャンル名のリスト
    """
    if not konomitv_client:
        raise HTTPException(status_code=500, detail="Service not initialized")

    try:
        recordings_response = await konomitv_client.get_recordings()
        genres = PlaylistGenerator.get_genres(recordings_response.recorded_programs)
        return {"genres": genres}

    except Exception as e:
        logger.error(f"Failed to get genres: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get genres: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level=settings.log_level.lower(),
    )
