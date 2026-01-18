"""Module for automatic cropping of black borders from video frames."""

import cv2
import numpy as np
from cv2.typing import MatLike

from talk_to_text.frames.frame_filter import Frame
from talk_to_text.processing.processor import Processor
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)


Cropping = tuple[int, int, int, int]


def _find_bounding_box(frame: MatLike, threshold: int = 0) -> Cropping:
    """
    Find the bounding box of the non-black regions in a frame.

    :param frame: The input frame (grayscale).
    :param threshold: Pixel intensity threshold to consider as non-black.
    :return: A tuple (x, y, w, h) representing the bounding box.
    """
    logger.debug(f"Finding bounding box with threshold: {threshold}")
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
    mask = gray > threshold
    coords = np.argwhere(mask)
    if coords.size == 0:
        # Frame is entirely black or below threshold
        logger.warning("Frame is entirely black or below threshold")
        return (0, 0, frame.shape[1], frame.shape[0])

    y0, x0 = coords.min(axis=0)
    y1, x1 = coords.max(axis=0)

    # Add 1 because slicing is exclusive at the end
    h = y1 - y0 + 1
    w = x1 - x0 + 1

    result = (x0, y0, w, h)
    logger.debug(f"Found bounding box: {result}")
    return result


def _extract_cropping(video_path: str, sample_count: int = 5) -> Cropping:
    """
    Analyzes sample frames from a video to determine the cropping needed
    to remove black borders. It finds the smallest common bounding box
    across the sampled frames.

    :param video_path: Path to the video file.
    :param sample_count: Number of frames to sample.
    :returns: Cropping tuple (x, y, w, h) or None if video can't be opened.
    :raises IOError: If the video file cannot be opened.
    """
    logger.info(f"Extracting cropping from video: {video_path}")
    logger.debug(f"Using {sample_count} sample frames")

    try:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error(f"Could not open video file: {video_path}")
            raise IOError(f"Video file could not be opened: {video_path}")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        logger.debug(
            f"Video properties - frames: {total_frames}, size: {width}x{height}"
        )

        if total_frames < 1:
            logger.warning("Video has no frames")
            cap.release()
            return (0, 0, width, height)  # No frames to analyze

        # Determine frame indices to sample
        frame_indices: list[int]
        if total_frames <= sample_count:
            frame_indices = list(range(total_frames))
        else:
            # Sample approximately evenly, including first and last
            frame_indices_np = np.linspace(0, total_frames - 1, sample_count, dtype=int)
            frame_indices = list(map(int, frame_indices_np))

        logger.debug(f"Sampling frames at indices: {frame_indices}")

        min_x1, min_y1 = width, height
        max_x0, max_y0 = 0, 0

        initial_box_found = False
        for idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()
            if not ret:
                logger.warning(f"Failed to read frame at index {idx}")
                continue

            x, y, w, h = _find_bounding_box(frame)
            if w > 0 and h > 0:  # Ignore completely black frames if any
                max_x0 = max(max_x0, x)
                max_y0 = max(max_y0, y)
                min_x1 = min(min_x1, x + w)
                min_y1 = min(min_y1, y + h)
                initial_box_found = True

        cap.release()

        if not initial_box_found:
            # All sampled frames were black or video was empty
            logger.warning("No valid bounding box found in any sampled frame")
            return (0, 0, width, height)

        # Calculate the final cropping box
        final_x = max_x0
        final_y = max_y0
        final_w = min_x1 - max_x0
        final_h = min_y1 - max_y0

        # Ensure width and height are positive
        final_w = max(1, final_w)
        final_h = max(1, final_h)

        # Ensure box is within original dimensions
        if final_x + final_w > width:
            final_w = width - final_x
        if final_y + final_h > height:
            final_h = height - final_y

        # Ensure cropping is not too small, i.e. if the result is height or width < 60% of original dimensions
        if final_h < height * 0.6 or final_w < width * 0.6:
            logger.info(
                "Cropped area too small (< 60% of original), keeping original dimensions"
            )
            return (0, 0, width, height)

        result = (final_x, final_y, final_w, final_h)
        logger.info(f"Final cropping: {result}")
        return result

    except Exception as e:
        logger.error(f"Error extracting cropping: {str(e)}")
        logger.exception("Cropping extraction failed")
        raise


class CropFrame(Processor):
    """
    Pre process that crops the video.
    """

    def __init__(self):
        """Initialize the PreCrop processor.

        :param video_path: Path to the video file to process
        """
        self._cropping: Cropping | None = None

    def extract_context(self, video_path: str) -> None:
        """Extract cropping context from the video.

        :returns: Cropping coordinates
        """
        logger.info(f"Extracting cropping context for {video_path}")
        cropping = _extract_cropping(video_path)
        logger.info(f"Extracted cropping: {cropping}")
        self._cropping = cropping

    def apply_context(self, frame: Frame) -> Frame:
        """Apply cropping to a frame.

        :param frame: The frame to crop
        :param context: The cropping coordinates
        :returns: The cropped frame
        """
        if self._cropping is None:
            logger.warning("No cropping context available")
            return frame

        x, y, w, h = self._cropping

        logger.debug(f"Applying cropping {self._cropping} to frame")
        return frame[y : y + h, x : x + w]
