"""Unified configuration management using pydantic-settings.

Supports configuration from (highest to lowest priority):
1. CLI arguments (passed via get_settings())
2. config.yml file
3. .env file
4. Environment variables (TTT_ prefix)
5. Default values
"""

from pathlib import Path
from typing import Any, Optional, Tuple, Type, cast

import yaml
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)


class PathConfig(BaseModel):
    """Configuration for data storage paths."""

    type: str = "path"
    path: str = "./data"

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v != "path":
            raise ValueError("Type must be 'path'")
        return v

    model_config = {"frozen": True}


class TranscriptionConfig(BaseModel):
    """Configuration for audio transcription."""

    whisper_model: str = "large-v3"
    batch_size: int = 16
    openai_base_url: Optional[str] = None
    openai_model: str = "whisper-1"


class AISummaryConfig(BaseModel):
    """Configuration for AI text summary models."""

    provider: str = "ollama"
    model: str = "llama3.1:8b"
    base_url: Optional[str] = "http://localhost:11434"
    max_retries: int = 3
    fallback_on_error: bool = True


class AIImageConfig(BaseModel):
    """Configuration for AI image/vision models.

    Supports providers like OpenAI (gpt-4o, gpt-4-vision),
    Google (gemini-pro-vision), and Ollama (llava, bakllava).
    """

    provider: str = "ollama"
    model: str = "llava:7b"
    base_url: Optional[str] = "http://localhost:11434"
    max_retries: int = 3
    fallback_on_error: bool = True


class OpenAIConfig(BaseModel):
    """OpenAI API configuration."""

    api_key: str = ""


class GoogleConfig(BaseModel):
    """Google API configuration."""

    api_key: str = ""


class LoggingConfig(BaseModel):
    """Configuration for application logging.

    Fields include log level, format, file paths, and output options.
    """

    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format: str = "%Y-%m-%d %H:%M:%S"
    log_dir: str = "logs"
    log_file: str = "talk_to_text.log"
    console_enabled: bool = True
    file_enabled: bool = True
    max_bytes: int = 10_485_760  # 10MB
    backup_count: int = 5


class DebugConfig(BaseModel):
    """Debug flags configuration."""

    slide_change_filter: bool = False


class YamlConfigSource(PydanticBaseSettingsSource):
    """Custom settings source that loads from a YAML config file."""

    yaml_file_override: Optional[Path] = None

    def __init__(
        self,
        settings_cls: Type[BaseSettings],
        yaml_file: Optional[Path] = None,
    ):
        super().__init__(settings_cls)
        # Use class-level override if set, otherwise use parameter or default
        if YamlConfigSource.yaml_file_override is not None:
            self.yaml_file = YamlConfigSource.yaml_file_override
        else:
            self.yaml_file = yaml_file or Path("config.yml")

    def get_field_value(
        self, field: Any, field_name: str
    ) -> Tuple[Any, str, bool]:
        """Get value for a specific field from YAML config."""
        # This method is called for each field
        # Return (value, field_name, is_complex)
        return None, field_name, False

    def __call__(self) -> dict[str, Any]:
        """Load and return all values from the YAML file."""
        if not self.yaml_file.exists():
            return {}

        try:
            with open(self.yaml_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if not isinstance(data, dict):
                    return {}
                return cast(dict[str, Any], data)
        except Exception:
            return {}


class Settings(BaseSettings):
    """Main application settings with multi-source support.

    Priority order (highest to lowest):
    1. CLI arguments (passed via init)
    2. config.yml file
    3. .env file
    4. Environment variables (TTT_ prefix)
    5. Defaults
    """

    model_config = SettingsConfigDict(
        env_prefix="TTT_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Nested configurations - use Field with default_factory as lambda
    data_path: PathConfig = Field(default_factory=lambda: PathConfig())
    transcription: TranscriptionConfig = Field(
        default_factory=lambda: TranscriptionConfig()
    )
    ai_summary: AISummaryConfig = Field(default_factory=lambda: AISummaryConfig())
    ai_image: AIImageConfig = Field(default_factory=lambda: AIImageConfig())
    logging: LoggingConfig = Field(default_factory=lambda: LoggingConfig())
    openai: OpenAIConfig = Field(default_factory=lambda: OpenAIConfig())
    google: GoogleConfig = Field(default_factory=lambda: GoogleConfig())
    debug: DebugConfig = Field(default_factory=lambda: DebugConfig())

    # Private attribute for runtime state
    _root_dir: Optional[Path] = None

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: Type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> Tuple[PydanticBaseSettingsSource, ...]:
        """Define settings source priority.

        Order: init (CLI) > yaml > dotenv > env > defaults
        """
        return (
            init_settings,  # CLI arguments (highest)
            YamlConfigSource(settings_cls),  # config.yml
            dotenv_settings,  # .env file
            env_settings,  # Environment variables (lowest)
        )

    def get_abs_path(self, path: str) -> str:
        """Convert a relative path to absolute using the root directory.

        :param path: The relative path to convert
        :returns: The absolute path as a string
        :raises ValueError: If root directory is not set
        """
        if self._root_dir is None:
            raise ValueError("Root directory not set")
        return str((self._root_dir / path).resolve())

    def with_root(self, root_dir: Path) -> "Settings":
        """Create a new settings instance with the specified root directory.

        :param root_dir: The root directory to use
        :returns: A new Settings instance with the root directory set
        """
        copy = self.model_copy()
        object.__setattr__(copy, "_root_dir", root_dir)
        return copy


# Singleton instance with lazy initialization
_settings: Optional[Settings] = None
_ROOT_DIR = Path(".")


def get_settings(**cli_overrides: Any) -> Settings:
    """Get or create the settings singleton.

    Args:
        **cli_overrides: CLI argument overrides (passed to Settings init).
            These should be nested dicts matching the config structure.
            Example: get_settings(logging={"level": "DEBUG"})

    Returns:
        Configured Settings instance
    """
    global _settings

    if _settings is None or cli_overrides:
        _settings = Settings(**cli_overrides).with_root(_ROOT_DIR)

    return _settings


def reset_settings() -> None:
    """Reset the settings singleton (for testing)."""
    global _settings
    _settings = None
    YamlConfigSource.yaml_file_override = None


def set_yaml_config_path(path: Optional[Path]) -> None:
    """Set the YAML config file path (for testing).

    Args:
        path: Path to the YAML config file, or None to disable YAML loading.
              Pass Path("nonexistent.yml") to effectively disable YAML.
    """
    YamlConfigSource.yaml_file_override = path
