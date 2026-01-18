"""Tests for the logging system functionality."""

import os
import shutil
import tempfile
import unittest

from talk_to_text.utils.logging_utils import LogManager, get_logger


class TestLogging(unittest.TestCase):
    """Test cases for the logging functionality."""

    def setUp(self):
        """Set up test environment.

        Creates a temporary directory for log files.
        """
        self.test_dir = tempfile.mkdtemp()
        self.log_manager = LogManager()

    def tearDown(self):
        """Clean up after tests.

        Removes temporary directory and files.
        """
        shutil.rmtree(self.test_dir)

    def test_log_manager_singleton(self):
        """Test that LogManager is a singleton."""
        log_manager1 = LogManager()
        log_manager2 = LogManager()
        self.assertIs(log_manager1, log_manager2)

    def test_log_file_creation(self):
        """Test that log files are created correctly."""
        log_dir = os.path.join(self.test_dir, "logs")
        log_file = "test.log"
        log_path = os.path.join(log_dir, log_file)

        # Configure logging
        self.log_manager.configure(
            log_level="DEBUG",
            log_dir=log_dir,
            log_file=log_file,
            console_enabled=True,
            file_enabled=True,
        )

        # Get a logger and log a message
        logger = get_logger("test_logger")
        logger.info("Test log message")

        # Check if log file was created
        self.assertTrue(os.path.exists(log_path))

        # Check if log message was written to file
        with open(log_path, "r") as f:
            log_content = f.read()
            self.assertIn("Test log message", log_content)

    def test_log_levels(self):
        """Test that log levels are respected."""
        log_dir = os.path.join(self.test_dir, "logs_level")
        log_file = "test_level.log"
        log_path = os.path.join(log_dir, log_file)

        # Configure logging with WARNING level
        self.log_manager.configure(
            log_level="WARNING",
            log_dir=log_dir,
            log_file=log_file,
            console_enabled=False,
            file_enabled=True,
        )

        # Get a logger and log messages at different levels
        logger = get_logger("test_logger_levels")
        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")

        # Check log content
        with open(log_path, "r") as f:
            log_content = f.read()
            self.assertNotIn("Debug message", log_content)
            self.assertNotIn("Info message", log_content)
            self.assertIn("Warning message", log_content)
            self.assertIn("Error message", log_content)


if __name__ == "__main__":
    unittest.main()
