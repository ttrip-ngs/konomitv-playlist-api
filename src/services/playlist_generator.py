"""プレイリスト生成サービス"""

import logging
import uuid

import m3u8

from src.models.recording import RecordedProgram
from src.services.konomitv_client import KonomiTVClient

logger = logging.getLogger(__name__)


class PlaylistGenerator:
    """M3U/M3U8プレイリスト生成サービス"""

    def __init__(self, konomitv_client: KonomiTVClient, proxy_base_url: str) -> None:
        """初期化

        Args:
            konomitv_client: KonomiTV APIクライアント
            proxy_base_url: プロキシサーバのベースURL (例: http://tv.ttripnw.com:8080)
        """
        self.konomitv_client = konomitv_client
        self.proxy_base_url = proxy_base_url
        logger.info(
            f"PlaylistGenerator initialized with proxy_base_url: {proxy_base_url}"
        )

    def generate_m3u_playlist(
        self, recordings: list[RecordedProgram], quality: str
    ) -> str:
        """録画一覧からM3Uプレイリストを生成

        Args:
            recordings: 録画番組リスト
            quality: 画質 (例: 1080p)

        Returns:
            str: M3U形式のプレイリスト
        """
        lines = ["#EXTM3U"]

        # 新しい順にソート
        sorted_recordings = sorted(recordings, key=lambda r: r.start_time, reverse=True)

        for recording in sorted_recordings:
            # タイトル行
            lines.append(f"#EXTINF:-1,{recording.formatted_title}")

            # URL行 (プロキシ経由のHLSプレイリストURL)
            url = f"{self.proxy_base_url}/play/{recording.video_id}/{quality}/playlist.m3u8"
            lines.append(url)

        playlist_text = "\n".join(lines)
        logger.info(f"Generated M3U playlist with {len(sorted_recordings)} recordings")
        return playlist_text

    async def generate_hls_playlist(
        self, video_id: int, quality: str, session_id: str | None = None
    ) -> str:
        """個別録画のHLSプレイリストを生成(URLをプロキシ経由に書き換え)

        Args:
            video_id: 録画ビデオID
            quality: 画質 (例: 1080p)
            session_id: セッションID (省略時は自動生成)

        Returns:
            str: M3U8形式のHLSプレイリスト

        Raises:
            Exception: プレイリスト生成エラー
        """
        # セッションIDが指定されていない場合は生成
        if session_id is None:
            session_id = str(uuid.uuid4())
            logger.debug(f"Generated session_id: {session_id}")

        # KonomiTVから元のプレイリストを取得
        original_playlist_text = await self.konomitv_client.get_playlist(
            video_id, quality, session_id
        )

        # m3u8パース
        playlist = m3u8.loads(original_playlist_text)

        # セグメントURLをプロキシ経由に書き換え
        for segment in playlist.segments:
            original_uri = segment.uri
            # 相対パス (例: segment?session_id=...&sequence=0) を
            # 絶対パス (例: /api/streams/video/69/1080p/segment?session_id=...&sequence=0) に変換
            if not original_uri.startswith("/"):
                original_uri = f"/api/streams/video/{video_id}/{quality}/{original_uri}"
            # プロキシ経由のURLに変換
            segment.uri = f"{self.proxy_base_url}/proxy{original_uri}"

        # キーファイルURLも書き換え (存在する場合)
        if playlist.keys:
            for key in playlist.keys:
                if key and key.uri:
                    key.uri = f"{self.proxy_base_url}/proxy/{key.uri}"

        modified_playlist_text = playlist.dumps()
        logger.debug(
            f"Generated HLS playlist for video_id={video_id}, quality={quality}"
        )
        return modified_playlist_text

    @staticmethod
    def get_channels(recordings: list[RecordedProgram]) -> list[str]:
        """録画からチャンネル一覧を取得

        Args:
            recordings: 録画番組リスト

        Returns:
            list[str]: チャンネル名のリスト（重複なし、ソート済み）
        """
        channels = {rec.channel.name for rec in recordings}
        return sorted(channels)

    @staticmethod
    def get_genres(recordings: list[RecordedProgram]) -> list[str]:
        """録画からジャンル一覧を取得

        Args:
            recordings: 録画番組リスト

        Returns:
            list[str]: ジャンル名のリスト（重複なし、ソート済み）
        """
        genres = set()
        for rec in recordings:
            if hasattr(rec, "genres") and rec.genres:
                for genre in rec.genres:
                    if hasattr(genre, "major"):
                        genres.add(genre.major)
        return sorted(genres)

    def filter_by_channel(
        self, recordings: list[RecordedProgram], channel: str
    ) -> list[RecordedProgram]:
        """チャンネルで録画を絞り込み

        Args:
            recordings: 録画番組リスト
            channel: チャンネル名

        Returns:
            list[RecordedProgram]: 絞り込まれた録画リスト
        """
        return [rec for rec in recordings if rec.channel.name == channel]

    def filter_by_genre(
        self, recordings: list[RecordedProgram], genre: str
    ) -> list[RecordedProgram]:
        """ジャンルで録画を絞り込み

        Args:
            recordings: 録画番組リスト
            genre: ジャンル名

        Returns:
            list[RecordedProgram]: 絞り込まれた録画リスト
        """
        filtered = []
        for rec in recordings:
            if hasattr(rec, "genres") and rec.genres:
                for g in rec.genres:
                    if hasattr(g, "major") and g.major == genre:
                        filtered.append(rec)
                        break
        return filtered
