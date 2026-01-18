"""
Module defining abstract frame filter interface.

This module defines the FrameFilter base class to evaluate whether frames should be retained during extraction.
"""

from abc import ABC, abstractmethod
from typing import Optional, TypeAlias

import numpy as np
from numpy.typing import NDArray

from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)

Frame: TypeAlias = NDArray[np.uint8] | NDArray[np.uint16] | NDArray[np.float32]
Mask: TypeAlias = Optional[tuple[int, int, int, int]]

logger.debug("Defined Frame and Mask type aliases")


class FrameFilter(ABC):
    """
    Abstract base class for frame filtering.
    Implementations of this class determine whether a frame should be written or not.
    """

    def __init__(self, video_path: str) -> None:
        """
        Initialize the frame filter.

        :param video_path: The path to the video file.
        """
        self.video_path = video_path
        logger.debug(
            f"Initializing {self.__class__.__name__} with video_path: {video_path}"
        )

    @abstractmethod
    def setup(self) -> bool:
        """
        Setup the frame filter.
        """
        pass

    @abstractmethod
    def keep_frame(self, frame: Frame, next_frame: Optional[Frame]) -> bool:
        """
        Determine if the given frame should be retained.

        :param frame: The frame to evaluate.
        :param next_frame: The next frame, if available.
        :returns: True if the frame should be kept, False otherwise.
        """
        pass
