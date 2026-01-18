"""Tests for CLI argument parsing and validation."""

import pytest
from click.testing import CliRunner

# Skip module if dependencies are missing
pytest.importorskip("talk_to_text.__main__", reason="Dependencies not installed")

from talk_to_text.__main__ import main


@pytest.fixture
def cli_runner() -> CliRunner:
    """Create a Click CLI runner for testing."""
    return CliRunner()


class TestCLIHelp:
    """Tests for CLI help and basic functionality."""

    def test_help_flag(self, cli_runner: CliRunner) -> None:
        """Test that --help flag works."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "Usage:" in result.output
        assert "--input" in result.output
        assert "--user" in result.output

    def test_missing_required_args(self, cli_runner: CliRunner) -> None:
        """Test that missing required arguments cause error."""
        result = cli_runner.invoke(main, [])
        assert result.exit_code != 0
        assert "Missing option" in result.output or "required" in result.output.lower()


class TestCLIOptions:
    """Tests for CLI option parsing."""

    def test_output_mode_choices_in_help(self, cli_runner: CliRunner) -> None:
        """Test that output mode choices are shown in help."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        # Check that output modes are listed
        assert "html" in result.output
        assert "pdf" in result.output
        assert "md" in result.output
        assert "json" in result.output

    def test_transcriber_choices_in_help(self, cli_runner: CliRunner) -> None:
        """Test that transcriber choices are shown in help."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "whisper" in result.output
        assert "openai" in result.output

    def test_frame_filter_choices_in_help(self, cli_runner: CliRunner) -> None:
        """Test that frame filter choices are shown in help."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "slide_change_filter" in result.output
        assert "change_filter" in result.output

    def test_log_level_choices_in_help(self, cli_runner: CliRunner) -> None:
        """Test that log level choices are shown in help."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "DEBUG" in result.output
        assert "INFO" in result.output
        assert "WARNING" in result.output
        assert "ERROR" in result.output
        assert "CRITICAL" in result.output

    def test_flag_options_in_help(self, cli_runner: CliRunner) -> None:
        """Test that flag options are shown in help."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "--ignore-cache" in result.output
        assert "--disable-console-log" in result.output
        assert "--disable-file-log" in result.output

    def test_optional_params_in_help(self, cli_runner: CliRunner) -> None:
        """Test that optional parameters are shown in help."""
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "--output" in result.output
        assert "--log-file" in result.output
        assert "--language" in result.output
        assert "--processors" in result.output


class TestCLIValidation:
    """Tests for CLI input validation."""

    def test_invalid_output_mode(self, cli_runner: CliRunner) -> None:
        """Test that invalid output mode is rejected."""
        result = cli_runner.invoke(
            main,
            [
                "--input",
                "/tmp",
                "--user",
                "test",
                "--output-mode",
                "invalid_mode",
            ],
        )
        assert result.exit_code != 0
        assert "Invalid value" in result.output or "invalid" in result.output.lower()

    def test_invalid_log_level(self, cli_runner: CliRunner) -> None:
        """Test that invalid log level is rejected."""
        result = cli_runner.invoke(
            main,
            [
                "--input",
                "/tmp",
                "--user",
                "test",
                "--log-level",
                "INVALID",
            ],
        )
        assert result.exit_code != 0
