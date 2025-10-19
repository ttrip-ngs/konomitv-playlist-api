"""録画データモデル"""

from datetime import datetime

from pydantic import BaseModel


class Channel(BaseModel):
    """チャンネル情報"""

    id: str
    name: str
    type: str


class RecordedVideo(BaseModel):
    """録画ビデオ情報"""

    id: int
    status: str
    file_path: str
    duration: float
    video_resolution_width: int
    video_resolution_height: int


class Genre(BaseModel):
    """ジャンル情報"""

    major: str
    middle: str | None = None


class RecordedProgram(BaseModel):
    """録画番組情報"""

    id: int
    recorded_video: RecordedVideo
    channel: Channel
    title: str
    description: str | None = None
    start_time: datetime
    end_time: datetime
    duration: float
    genres: list[Genre] | None = None

    @property
    def video_id(self) -> int:
        """録画ビデオIDを取得"""
        return self.recorded_video.id

    @property
    def formatted_title(self) -> str:
        """VLC表示用のフォーマット済みタイトル"""
        date_str = self.start_time.strftime("%Y-%m-%d")
        return f"【{date_str}】{self.title}"


class RecordingsResponse(BaseModel):
    """録画一覧APIレスポンス"""

    total: int
    recorded_programs: list[RecordedProgram]
