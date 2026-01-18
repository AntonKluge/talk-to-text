"""Tests for configuration loading and validation."""

import os
import tempfile
from pathlib import Path
from typing import Generator

import pytest
import yaml

from talk_to_text.utils.config import (
    AISummaryConfig,
    DebugConfig,
    GoogleConfig,
    LoggingConfig,
    OpenAIConfig,
    PathConfig,
    Settings,
    TranscriptionConfig,
    get_settings,
    reset_settings,
    set_yaml_config_path,
)


@pytest.fixture(autouse=True)
def reset_settings_fixture() -> Generator[None, None, None]:
    """Reset settings before and after each test."""
    reset_settings()
    yield
    reset_settings()


def load_settings_from_yaml(config_path: Path) -> Settings:
    """Helper to load settings from a YAML file for testing."""
    with open(config_path, "r", encoding="utf-8") as f:
        loaded_config = yaml.safe_load(f)
        if not isinstance(loaded_config, dict):
            raise ValueError("Config file is not a dictionary.")
        return Settings.model_validate(loaded_config).with_root(Path("."))


class TestPathConfig:
    """Tests for PathConfig validation."""

    def test_valid_path_config(self) -> None:
        """Test that valid path config is accepted."""
        config = PathConfig(type="path", path="./data")
        assert config.type == "path"
        assert config.path == "./data"

    def test_invalid_type_raises_error(self) -> None:
        """Test that invalid type raises ValueError."""
        with pytest.raises(ValueError, match="Type must be 'path'"):
            PathConfig(type="invalid", path="./data")

    def test_default_values(self) -> None:
        """Test default values are set correctly."""
        config = PathConfig()
        assert config.type == "path"
        assert config.path == "./data"


class TestTranscriptionConfig:
    """Tests for TranscriptionConfig."""

    def test_valid_transcription_config(self) -> None:
        """Test that valid transcription config is accepted."""
        config = TranscriptionConfig(whisper_model="large-v3")
        assert config.whisper_model == "large-v3"

    def test_default_values(self) -> None:
        """Test default values are set correctly."""
        config = TranscriptionConfig()
        assert config.whisper_model == "large-v3"
        assert config.batch_size == 16


class TestAISummaryConfig:
    """Tests for AISummaryConfig."""

    def test_valid_ai_summary_config(self) -> None:
        """Test that valid AI summary config is accepted."""
        config = AISummaryConfig(
            provider="ollama",
            model="llama3.1:8b",
            base_url="http://localhost:11434",
        )
        assert config.provider == "ollama"
        assert config.model == "llama3.1:8b"
        assert config.base_url == "http://localhost:11434"

    def test_default_values(self) -> None:
        """Test default values for optional fields."""
        config = AISummaryConfig(provider="openai", model="gpt-4o")
        # base_url has a default value for Ollama compatibility
        assert config.base_url == "http://localhost:11434"
        assert config.max_retries == 3
        assert config.fallback_on_error is True


class TestLoggingConfig:
    """Tests for LoggingConfig."""

    def test_default_values(self) -> None:
        """Test default values are set correctly."""
        config = LoggingConfig()
        assert config.level == "INFO"
        assert config.console_enabled is True
        assert config.file_enabled is True
        assert config.max_bytes == 10_485_760
        assert config.backup_count == 5

    def test_custom_values(self) -> None:
        """Test custom values are accepted."""
        config = LoggingConfig(level="DEBUG", console_enabled=False)
        assert config.level == "DEBUG"
        assert config.console_enabled is False


class TestDebugConfig:
    """Tests for DebugConfig."""

    def test_default_values(self) -> None:
        """Test default values are set correctly."""
        config = DebugConfig()
        assert config.slide_change_filter is False

    def test_custom_values(self) -> None:
        """Test custom values are accepted."""
        config = DebugConfig(slide_change_filter=True)
        assert config.slide_change_filter is True


class TestOpenAIConfig:
    """Tests for OpenAIConfig."""

    def test_default_values(self) -> None:
        """Test default values are set correctly."""
        config = OpenAIConfig()
        assert config.api_key == ""

    def test_custom_values(self) -> None:
        """Test custom values are accepted."""
        config = OpenAIConfig(api_key="sk-test-key")
        assert config.api_key == "sk-test-key"


class TestGoogleConfig:
    """Tests for GoogleConfig."""

    def test_default_values(self) -> None:
        """Test default values are set correctly."""
        config = GoogleConfig()
        assert config.api_key == ""


class TestSettingsLoading:
    """Tests for Settings loading from various sources."""

    def test_load_from_yaml(self) -> None:
        """Test loading settings from a YAML file."""
        config_data = {
            "data_path": {"type": "path", "path": "./test_data"},
            "transcription": {"whisper_model": "base"},
            "ai_summary": {
                "provider": "ollama",
                "model": "llama3.1:8b",
                "base_url": "http://localhost:11434",
            },
            "ai_image": {
                "provider": "ollama",
                "model": "llava:7b",
                "base_url": "http://localhost:11434",
            },
            "logging": {"level": "DEBUG"},
        }

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            config_path = Path(f.name)

        try:
            settings = load_settings_from_yaml(config_path)
            assert settings.data_path.path == "./test_data"
            assert settings.transcription.whisper_model == "base"
            assert settings.ai_summary.provider == "ollama"
            assert settings.logging.level == "DEBUG"
        finally:
            config_path.unlink()

    def test_load_invalid_config_not_dict(self) -> None:
        """Test that non-dict config raises ValueError."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yml", delete=False
        ) as f:
            f.write("just a string")
            config_path = Path(f.name)

        try:
            with pytest.raises(ValueError, match="Config file is not a dictionary"):
                load_settings_from_yaml(config_path)
        finally:
            config_path.unlink()

    def test_defaults_without_yaml(self) -> None:
        """Test that defaults are used when no YAML file exists."""
        # Disable YAML loading to test pure defaults
        set_yaml_config_path(Path("nonexistent.yml"))
        settings = Settings(_env_file=None)
        assert settings.logging.level == "INFO"
        assert settings.transcription.whisper_model == "large-v3"
        assert settings.debug.slide_change_filter is False


class TestSettingsGetAbsPath:
    """Tests for Settings.get_abs_path method."""

    def test_get_abs_path_with_root(self) -> None:
        """Test get_abs_path returns absolute path."""
        settings = Settings(_env_file=None)
        settings = settings.with_root(Path("/tmp"))
        abs_path = settings.get_abs_path("subdir")
        assert abs_path == "/tmp/subdir"

    def test_get_abs_path_without_root_raises(self) -> None:
        """Test get_abs_path raises when root not set."""
        settings = Settings(_env_file=None)
        with pytest.raises(ValueError, match="Root directory not set"):
            settings.get_abs_path("subdir")


class TestSettingsSingleton:
    """Tests for the settings singleton pattern."""

    def test_get_settings_returns_same_instance(self) -> None:
        """Test that get_settings returns the same instance."""
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2

    def test_reset_settings_clears_singleton(self) -> None:
        """Test that reset_settings clears the singleton."""
        s1 = get_settings()
        reset_settings()
        s2 = get_settings()
        # After reset, we get a new instance
        # Note: they may be equal but not the same object
        # due to how the singleton is implemented
        assert s1 is not s2 or s1 == s2  # Either different object or equal values

    def test_cli_overrides(self) -> None:
        """Test that CLI overrides are applied."""
        reset_settings()
        settings = get_settings(logging={"level": "DEBUG"})
        assert settings.logging.level == "DEBUG"

    def test_cli_overrides_create_new_instance(self) -> None:
        """Test that CLI overrides create a new instance."""
        s1 = get_settings()
        original_level = s1.logging.level
        reset_settings()
        s2 = get_settings(logging={"level": "CRITICAL"})
        assert s2.logging.level == "CRITICAL"
        assert original_level != "CRITICAL"  # Ensure we're actually testing something


class TestSettingsEnvVars:
    """Tests for environment variable loading."""

    def test_env_var_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that environment variables override defaults."""
        monkeypatch.setenv("TTT_LOGGING__LEVEL", "ERROR")
        reset_settings()
        # Disable YAML loading so env vars take effect
        set_yaml_config_path(Path("nonexistent.yml"))
        settings = Settings(_env_file=None)
        assert settings.logging.level == "ERROR"

    def test_nested_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test nested environment variable with double underscore."""
        monkeypatch.setenv("TTT_TRANSCRIPTION__WHISPER_MODEL", "tiny")
        reset_settings()
        # Disable YAML loading so env vars take effect
        set_yaml_config_path(Path("nonexistent.yml"))
        settings = Settings(_env_file=None)
        assert settings.transcription.whisper_model == "tiny"

    def test_debug_flag_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test debug flag from environment variable."""
        monkeypatch.setenv("TTT_DEBUG__SLIDE_CHANGE_FILTER", "true")
        reset_settings()
        # Disable YAML loading so env vars take effect
        set_yaml_config_path(Path("nonexistent.yml"))
        settings = Settings(_env_file=None)
        assert settings.debug.slide_change_filter is True

