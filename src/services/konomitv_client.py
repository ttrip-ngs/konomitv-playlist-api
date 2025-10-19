"""KonomiTV APIクライアント"""

import logging

import httpx

from src.config import settings
from src.models.recording import RecordingsResponse

logger = logging.getLogger(__name__)


class KonomiTVClient:
    """KonomiTV APIクライアント

    証明書検証を無効化して自宅NW内のKonomiTVサーバと通信する
    """

    def __init__(self, base_url: str | None = None) -> None:
        """初期化

        Args:
            base_url: KonomiTVのベースURL (デフォルト: 設定ファイルから取得)
        """
        self.base_url = base_url or settings.konomitv_base_url
        self.client = httpx.AsyncClient(
            verify=False,  # 証明書検証を無効化
            timeout=30.0,
            follow_redirects=True,
        )
        logger.info(f"KonomiTVClient initialized with base_url: {self.base_url}")

    async def close(self) -> None:
        """HTTPクライアントをクローズ"""
        await self.client.aclose()

    async def get_recordings(self) -> RecordingsResponse:
        """録画一覧を取得

        Returns:
            RecordingsResponse: 録画一覧レスポンス

        Raises:
            httpx.HTTPError: API通信エラー
        """
        url = f"{self.base_url}/api/videos"
        logger.debug(f"Fetching recordings from: {url}")

        try:
            response = await self.client.get(url)
            response.raise_for_status()
            data = response.json()
            logger.info(f"Fetched {data.get('total', 0)} recordings")
            return RecordingsResponse(**data)
        except httpx.HTTPError as e:
            logger.error(f"Failed to fetch recordings: {e}")
            raise

    async def get_playlist(self, video_id: int, quality: str, session_id: str) -> str:
        """個別録画のHLSプレイリストを取得

        Args:
            video_id: 録画ビデオID
            quality: 画質 (例: 1080p, 720p)
            session_id: セッションID (クライアント側で生成したランダム値)

        Returns:
            str: HLSプレイリスト(M3U8形式)

        Raises:
            httpx.HTTPError: API通信エラー
        """
        url = f"{self.base_url}/api/streams/video/{video_id}/{quality}/playlist"
        params = {"session_id": session_id}
        logger.debug(f"Fetching HLS playlist from: {url} with session_id={session_id}")

        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            playlist_text = response.text
            logger.debug(
                f"Fetched HLS playlist for video_id={video_id}, quality={quality}"
            )
            return playlist_text
        except httpx.HTTPError as e:
            logger.error(f"Failed to fetch HLS playlist for video_id={video_id}: {e}")
            raise

    async def proxy_stream(self, path: str) -> httpx.Response:
        """ストリームをプロキシ

        Args:
            path: KonomiTV APIのパス

        Returns:
            httpx.Response: プロキシしたレスポンス

        Raises:
            httpx.HTTPError: API通信エラー
        """
        url = f"{self.base_url}/{path}"
        logger.debug(f"Proxying stream from: {url}")

        try:
            response = await self.client.get(url)
            response.raise_for_status()
            return response
        except httpx.HTTPError as e:
            logger.error(f"Failed to proxy stream: {e}")
            raise
