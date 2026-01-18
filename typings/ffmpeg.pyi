"""Type stubs for ffmpeg-python."""

from typing import Any

class _FFmpegInput:
    """Internal class to handle input-related operations."""

    def __call__(self, filename: str, **kwargs: Any) -> Any:
        """Input file handler.

        :param filename: Input file path
        :param kwargs: Additional input options
        :returns: Command instance
        """
        ...

class _FFmpegOutput:
    """Internal class to handle output-related operations."""

    def __call__(self, filename: str, **kwargs: Any) -> Any:
        """Output file handler.

        :param filename: Output file path
        :param kwargs: Additional output options
        :returns: Command instance
        """
        ...

class _FFmpegRun:
    """Internal class to handle run operations."""

    def __call__(
        self, overwrite_output: bool = False, quiet: bool = False, **kwargs: Any
    ) -> None:
        """Run ffmpeg command.

        :param overwrite_output: Whether to overwrite output files if they exist
        :param quiet: Whether to suppress ffmpeg output
        :param kwargs: Additional options
        :returns: None
        """
        ...

# Global exports
input: _FFmpegInput
output: _FFmpegOutput
run: _FFmpegRun
