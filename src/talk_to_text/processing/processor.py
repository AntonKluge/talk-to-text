"""Module defining abstract base class for preprocessing operations.

This module provides an abstract Processing class that serves as a template for frame and video preprocessing steps.
"""

from abc import ABC, abstractmethod

from talk_to_text.frames.frame_filter import Frame
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)


class Processor(ABC):
    """Abstract base class for video processing operations.

    :param video_path: Path to the video file to be processed.
    """

    def __init__(self):
        """Initialize preprocessing context.

        :param video_path: Path to the video file to process.
        """
        logger.debug(f"Initialized {self.__class__.__name__}")

    @abstractmethod
    def extract_context(self, video_path: str) -> None:
        """Extract the context from the video.

        :param video_path: Path to the video file to process.
        """
        pass

    @abstractmethod
    def apply_context(self, frame: Frame) -> Frame:
        """Apply the context to a frame.

        :param frame: The frame to process.
        :returns: The processed frame.
        """
        pass
