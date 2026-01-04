"""Configuration management using Pydantic settings."""

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI Configuration
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o-mini", description="OpenAI model to use")

    # Capture Settings
    capture_interval_minutes: int = Field(
        default=5, ge=1, le=60, description="Minutes between captures"
    )

    # Paths
    data_dir: Path = Field(
        default=Path(__file__).parent.parent.parent / "data",
        description="Directory for storing session data",
    )

    # Privacy
    delete_images_after_analysis: bool = Field(
        default=True, description="Delete images immediately after analysis"
    )
    include_captures_in_email: bool = Field(
        default=False,
        description="Include screenshot/webcam captures in email (default: False to save space)",
    )

    # Email Configuration
    send_email_summary: bool = Field(
        default=False, description="Send email summary after session ends"
    )
    gmail_smtp_user: str | None = Field(
        default=None, description="Gmail address for sending summaries"
    )
    gmail_smtp_password: str | None = Field(default=None, description="Gmail app-specific password")
    gmail_recipient_email: str | None = Field(
        default=None, description="Email address to receive summaries"
    )

    # AI Analysis Detail
    openai_image_detail: str = Field(
        default="low", description="Image detail level: 'low' or 'high'"
    )

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")

    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="TRACKME_", case_sensitive=False, extra="ignore"
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure data directory exists
        self.data_dir = Path(self.data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Validate email config if enabled
        if self.send_email_summary:
            if not all(
                [self.gmail_smtp_user, self.gmail_smtp_password, self.gmail_recipient_email]
            ):
                raise ValueError(
                    "Email enabled but missing credentials. Set TRACKME_GMAIL_SMTP_USER, "
                    "TRACKME_GMAIL_SMTP_PASSWORD, and TRACKME_GMAIL_RECIPIENT_EMAIL in .env"
                )


# Global settings instance
_settings = None


def get_settings() -> Settings:
    """Get or create settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
