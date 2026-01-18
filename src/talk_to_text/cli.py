"""
Command-line interface for the talk-to-text conversion tool.
"""

import os
import shutil
from typing import Any

import click

from talk_to_text.conversion import Conversion
from talk_to_text.frames.filter import FRAME_FILTERS
from talk_to_text.output import OUTPUT_MODES
from talk_to_text.processing import PROCESSORS
from talk_to_text.transcribe import TRANSCRIBERS
from talk_to_text.utils.config import get_settings, reset_settings
from talk_to_text.utils.logging_utils import get_logger, log_manager

# Create a logger for this module
logger = get_logger(__name__)


def _build_cli_overrides(
    log_level: str | None,
    log_file: str | None,
    disable_console_log: bool,
    disable_file_log: bool,
    data_path: str | None,
    whisper_model: str | None,
    ai_provider: str | None,
    ai_model: str | None,
    ai_base_url: str | None,
) -> dict[str, Any]:
    """Build CLI overrides dict for Settings initialization.

    :param log_level: Logging level override
    :param log_file: Log file path override
    :param disable_console_log: Whether to disable console logging
    :param disable_file_log: Whether to disable file logging
    :param data_path: Data storage path override
    :param whisper_model: Whisper model override
    :param ai_provider: AI provider override
    :param ai_model: AI model override
    :param ai_base_url: AI base URL override
    :returns: Dictionary of CLI overrides for Settings
    """
    overrides: dict[str, Any] = {}

    # Logging overrides
    logging_overrides: dict[str, Any] = {}
    if log_level:
        logging_overrides["level"] = log_level
    if log_file:
        if os.path.dirname(log_file):
            logging_overrides["log_dir"] = os.path.dirname(log_file)
            logging_overrides["log_file"] = os.path.basename(log_file)
        else:
            logging_overrides["log_file"] = log_file
    if disable_console_log:
        logging_overrides["console_enabled"] = False
    if disable_file_log:
        logging_overrides["file_enabled"] = False
    if logging_overrides:
        overrides["logging"] = logging_overrides

    # Data path override
    if data_path:
        overrides["data_path"] = {"path": data_path}

    # Transcription overrides
    if whisper_model:
        overrides["transcription"] = {"whisper_model": whisper_model}

    # AI summary overrides
    ai_summary_overrides: dict[str, Any] = {}
    if ai_provider:
        ai_summary_overrides["provider"] = ai_provider
    if ai_model:
        ai_summary_overrides["model"] = ai_model
    if ai_base_url:
        ai_summary_overrides["base_url"] = ai_base_url
    if ai_summary_overrides:
        overrides["ai_summary"] = ai_summary_overrides

    return overrides


@click.command()
@click.option(
    "--input",
    "input_path",
    type=click.Path(exists=True, file_okay=True, dir_okay=True),
    required=True,
    help="Path to the video file to convert or the folder containing the video files.",
)
@click.option(
    "--output",
    "output_path",
    type=click.Path(exists=True, file_okay=True, dir_okay=True),
    help="Optional path for the output file or the folder to save the output files.",
)
@click.option(
    "--user",
    "user_id",
    type=str,
    required=True,
    help="Identifier of the user performing the conversion.",
)
@click.option(
    "--ignore-cache",
    "ignore_cache",
    is_flag=True,
    default=False,
    help="Ignore cache and force reconversion.",
)
@click.option(
    "--output-mode",
    "output_mode",
    type=click.Choice(list(OUTPUT_MODES.keys())),
    default=list(OUTPUT_MODES.keys())[0],
    help="Output mode for the conversion.",
)
@click.option(
    "--log-level",
    "log_level",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]),
    default=None,
    help="Set the logging level. Overrides config file setting.",
)
@click.option(
    "--log-file",
    "log_file",
    type=str,
    default=None,
    help="Path to the log file. Overrides config file setting.",
)
@click.option(
    "--disable-console-log",
    "disable_console_log",
    is_flag=True,
    default=False,
    help="Disable logging to console.",
)
@click.option(
    "--disable-file-log",
    "disable_file_log",
    is_flag=True,
    default=False,
    help="Disable logging to file.",
)
@click.option(
    "--transcriber",
    "transcriber",
    type=click.Choice(list(TRANSCRIBERS.keys())),
    default=list(TRANSCRIBERS.keys())[0],
    help="Transcriber to use for the conversion.",
)
@click.option(
    "--language",
    "language",
    type=str,
    default=None,
    help="Language code for transcription (e.g., 'en', 'es'). Defaults to auto-detect.",
)
@click.option(
    "--processors",
    "processors",
    type=click.Choice(list(PROCESSORS.keys())),
    default=None,
    help="Processors to use for the conversion.",
)
@click.option(
    "--frame-filter",
    "frame_filter",
    type=click.Choice(list(FRAME_FILTERS.keys())),
    default=list(FRAME_FILTERS.keys())[0],
    help="Frame filter to use for the conversion.",
)
# New CLI options for unified config
@click.option(
    "--data-path",
    "data_path",
    type=click.Path(),
    default=None,
    help="Override data storage path. Overrides config file setting.",
)
@click.option(
    "--whisper-model",
    "whisper_model",
    type=str,
    default=None,
    help="Whisper model to use for transcription. Overrides config file setting.",
)
@click.option(
    "--ai-provider",
    "ai_provider",
    type=click.Choice(["openai", "google", "ollama"]),
    default=None,
    help="AI provider for text improvement. Overrides config file setting.",
)
@click.option(
    "--ai-model",
    "ai_model",
    type=str,
    default=None,
    help="AI model name. Overrides config file setting.",
)
@click.option(
    "--ai-base-url",
    "ai_base_url",
    type=str,
    default=None,
    help="AI provider base URL (for Ollama). Overrides config file setting.",
)
def main(
    input_path: str,
    output_path: str,
    user_id: str,
    ignore_cache: bool,
    output_mode: str,
    log_level: str | None,
    log_file: str | None,
    disable_console_log: bool,
    disable_file_log: bool,
    transcriber: str,
    language: str | None,
    frame_filter: str,
    processors: str | None,
    data_path: str | None,
    whisper_model: str | None,
    ai_provider: str | None,
    ai_model: str | None,
    ai_base_url: str | None,
) -> None:
    """
    Command-line interface for converting a video to a PDF.

    :param input_path: Path to the video file to convert.
    :param output_path: Optional path for the output file.
    :param user_id: Identifier of the user performing the conversion.
    :param ignore_cache: If True, ignore cache and force reconversion.
    :param output_mode: The output format to use.
    :param log_level: Logging level to use, overrides config file.
    :param log_file: Path to log file, overrides config file.
    :param disable_console_log: Whether to disable console logging.
    :param disable_file_log: Whether to disable file logging.
    :param language: The target language for transcription. If None, auto-detect.
    :param data_path: Override data storage path.
    :param whisper_model: Override whisper model.
    :param ai_provider: Override AI provider.
    :param ai_model: Override AI model name.
    :param ai_base_url: Override AI base URL.
    :returns: None
    """
    # Build CLI overrides and reinitialize settings
    cli_overrides = _build_cli_overrides(
        log_level=log_level,
        log_file=log_file,
        disable_console_log=disable_console_log,
        disable_file_log=disable_file_log,
        data_path=data_path,
        whisper_model=whisper_model,
        ai_provider=ai_provider,
        ai_model=ai_model,
        ai_base_url=ai_base_url,
    )

    # Reset and get settings with CLI overrides
    if cli_overrides:
        reset_settings()
        get_settings(**cli_overrides)

    # Configure logging from settings
    _configure_logging()

    logger.info(f"Starting conversion for user {user_id}")
    logger.info(f"Converting {input_path} to {output_mode}")

    if os.path.isdir(input_path):
        _start_folder_conversion(
            input_path,
            output_path,
            user_id,
            ignore_cache,
            output_mode,
            transcriber,
            language,
            frame_filter,
            processors,
        )
    else:
        _start_file_conversion(
            input_path,
            output_path,
            user_id,
            ignore_cache,
            output_mode,
            transcriber,
            language,
            frame_filter,
            processors,
        )


def _start_folder_conversion(
    input_path: str,
    output_path: str,
    user_id: str,
    ignore_cache: bool,
    output_mode: str,
    transcriber: str,
    language: str | None,
    frame_filter: str,
    processors: str | None,
) -> None:
    for file in sorted(os.listdir(input_path)):
        if file.endswith(".mp4"):
            _start_file_conversion(
                os.path.join(input_path, file),
                output_path,
                user_id,
                ignore_cache,
                output_mode,
                transcriber,
                language,
                frame_filter,
                processors,
            )


def _start_file_conversion(
    input_path: str,
    output_path: str,
    user_id: str,
    ignore_cache: bool,
    output_mode: str,
    transcriber: str,
    language: str | None,
    frame_filter: str,
    processor: str | None,
) -> None:
    try:
        conversion = Conversion(
            user_id=user_id,
            video_path=input_path,
            save_path=output_path,
            output_mode=output_mode,
            transcriber=transcriber,
            language=language,
            frame_filter=frame_filter,
            processor=processor,
        )
        conversion.process_video(delete_old=ignore_cache)
        logger.info(f"Conversion done, now copying output to {output_path}")
        if output_path:
            logger.info(f"Copying output to: {output_path}")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            if os.path.isdir(output_path):
                conversion.copy_to_output_folder(output_path)
            else:
                shutil.copy(conversion.get_output_path(), output_path)
        else:
            logger.info("Saving output using default path")
            conversion.save_output_to_original_video_path()

        logger.info("Conversion completed successfully")
    except Exception as e:
        logger.error(f"Conversion failed: {str(e)}", exc_info=True)
        raise


def _configure_logging() -> None:
    """Configure the logging system from unified settings."""
    settings = get_settings()

    log_manager.configure(
        log_level=settings.logging.level,
        log_format=settings.logging.format,
        date_format=settings.logging.date_format,
        log_dir=settings.logging.log_dir,
        log_file=settings.logging.log_file,
        console_enabled=settings.logging.console_enabled,
        file_enabled=settings.logging.file_enabled,
        max_bytes=settings.logging.max_bytes,
        backup_count=settings.logging.backup_count,
    )
