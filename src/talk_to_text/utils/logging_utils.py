"""Logging configuration utilities for talk-to-text.

This module provides centralized logging configuration with options for
file and console output, different log levels, and formatting options.
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

# Default values
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
DEFAULT_LOG_DIR = "logs"
DEFAULT_LOG_FILE = "talk_to_text.log"
DEFAULT_MAX_BYTES = 10_485_760  # 10MB
DEFAULT_BACKUP_COUNT = 5


class LogManager:
    """Manager for configuring and retrieving loggers.

    This class handles the creation and configuration of loggers,
    ensuring consistent logging behavior across the application.
    """

    _instance: Optional["LogManager"] = None
    _initialized: bool = False
    _root_logger: Optional[logging.Logger] = None
    _log_dir: Optional[str] = None
    _log_file: Optional[str] = None
    _log_level: Optional[int] = None
    _log_format: Optional[str] = None
    _date_format: Optional[str] = None
    _console_enabled: Optional[bool] = None
    _file_enabled: Optional[bool] = None
    _max_bytes: Optional[int] = None
    _backup_count: Optional[int] = None

    def __new__(cls, *args: object, **kwargs: object) -> "LogManager":
        """Ensure singleton instance of LogManager.

        :returns: The singleton LogManager instance
        """
        if cls._instance is None:
            cls._instance = super(LogManager, cls).__new__(cls)
        return cls._instance

    def configure(
        self,
        log_level: str = DEFAULT_LOG_LEVEL,
        log_format: str = DEFAULT_LOG_FORMAT,
        date_format: str = DEFAULT_DATE_FORMAT,
        log_dir: str = DEFAULT_LOG_DIR,
        log_file: str = DEFAULT_LOG_FILE,
        console_enabled: bool = True,
        file_enabled: bool = True,
        max_bytes: int = DEFAULT_MAX_BYTES,
        backup_count: int = DEFAULT_BACKUP_COUNT,
    ) -> None:
        """Configure logging settings.

        :param log_level: The logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        :param log_format: Format string for log messages
        :param date_format: Format string for timestamps
        :param log_dir: Directory to store log files
        :param log_file: Name of the log file
        :param console_enabled: Whether to output logs to console
        :param file_enabled: Whether to output logs to file
        :param max_bytes: Maximum size of log file before rotation
        :param backup_count: Number of backup log files to keep
        :returns: None
        """
        # Store configuration
        self._log_level = self._parse_log_level(log_level)
        self._log_format = log_format
        self._date_format = date_format
        self._log_dir = log_dir
        self._log_file = log_file
        self._console_enabled = console_enabled
        self._file_enabled = file_enabled
        self._max_bytes = max_bytes
        self._backup_count = backup_count

        # Configure root logger
        self._root_logger = logging.getLogger()
        self._root_logger.setLevel(self._log_level)

        # Remove existing handlers
        for handler in self._root_logger.handlers[:]:
            self._root_logger.removeHandler(handler)

        # Create formatter
        formatter = logging.Formatter(self._log_format, self._date_format)

        # Add console handler if enabled
        if self._console_enabled:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            self._root_logger.addHandler(console_handler)

        # Add file handler if enabled
        if self._file_enabled:
            # Create log directory if it doesn't exist
            log_path = Path(self._log_dir)
            log_path.mkdir(parents=True, exist_ok=True)

            file_path = os.path.join(self._log_dir, self._log_file)
            file_handler = RotatingFileHandler(
                file_path,
                maxBytes=self._max_bytes,
                backupCount=self._backup_count,
            )
            file_handler.setFormatter(formatter)
            self._root_logger.addHandler(file_handler)

        self._initialized = True
        self.get_logger("LogManager").info(f"Logging initialized at level {log_level}")

    def get_logger(self, name: str) -> logging.Logger:
        """Get a logger with the specified name.

        If logging has not been initialized yet, it will be initialized
        with default values.

        :param name: Name for the logger, typically the module name
        :returns: Configured logger instance
        """
        if not self._initialized:
            # Auto-initialize with default values
            self.configure()

        return logging.getLogger(name)

    @staticmethod
    def _parse_log_level(level: str) -> int:
        """Convert string log level to logging module constant.

        :param level: String representation of log level
        :returns: Integer log level constant
        """
        level = level.upper()
        if level == "DEBUG":
            return logging.DEBUG
        elif level == "INFO":
            return logging.INFO
        elif level == "WARNING":
            return logging.WARNING
        elif level == "ERROR":
            return logging.ERROR
        elif level == "CRITICAL":
            return logging.CRITICAL
        else:
            return logging.INFO  # Default to INFO if invalid


# Singleton instance
log_manager = LogManager()


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name.

    This is a convenience function to access the LogManager's get_logger method.

    :param name: Name for the logger, typically the module name
    :returns: Configured logger instance
    """
    return log_manager.get_logger(name)
