"""設定管理モジュール"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """アプリケーション設定"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # KonomiTV設定
    konomitv_base_url: str = "https://tv.ttripnw.com:7000"

    # APIサーバ公開URL設定
    api_base_url: str = "http://localhost:8080"

    # サーバ設定
    port: int = 8080
    host: str = "0.0.0.0"

    # ストリーミング設定
    default_quality: str = "1080p"

    # ロギング設定
    log_level: str = "INFO"


# シングルトンインスタンス
settings = Settings()
