"""Base class definition for output handlers."""

import math
import typing
from abc import ABC, abstractmethod

# Import specific output classes -> Removed as they are now registered in __init__
# from talk_to_text.output.output_pdf import OutputPDF -> Removed
# from talk_to_text.output.output_html import OutputHTML -> Removed

if typing.TYPE_CHECKING:
    from talk_to_text.conversion import Conversion


class Output(ABC):
    """Abstract base class for different output modes."""

    def __init__(self, file_ending: str):
        self._file_ending: str = file_ending

    @abstractmethod
    def output(self, conversion: "Conversion") -> None:
        """Generate the output for the given conversion.

        :param conversion: The Conversion object containing processing results.
        :returns: None
        """
        pass

    def get_file_ending(self) -> str:
        """Get the file ending for this output mode.

        :returns: File ending string (e.g., ".pdf", ".html").
        """
        return self._file_ending


def minute_second_str(seconds: float) -> str:
    """Convert time in seconds to a MM:SS formatted string.

    :param seconds: Time in seconds.
    :returns: Formatted time "MM:SS" or "Unknown" for invalid values.
    """
    if math.isnan(seconds) or seconds < 0 or math.isinf(seconds):
        return "Unknown"
    minutes = int(seconds // 60)
    seconds = int(seconds % 60)
    return f"{minutes:02}:{seconds:02}"
