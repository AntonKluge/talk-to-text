"""
Module defining a frame filter that only saves frames with significant visual changes.
"""

import os
from typing import Optional, Tuple

import cv2
import pytesseract
from cv2.typing import MatLike

from talk_to_text.frames.frame_filter import Frame, FrameFilter
from talk_to_text.frames.util.extract_slide_nr import find_page_number_location
from talk_to_text.utils.config import get_settings
from talk_to_text.utils.logging_utils import get_logger

# Type alias for location
Location = Tuple[int, int, int, int]

# Sentinel for lazy initialization
_SENTINEL = object()


# Create logger for this module
logger = get_logger(__name__)


def _extract_number_from_location(frame: MatLike, location: Location) -> Optional[int]:
    """
    Extracts a number from a given location in a frame using OCR.

    This function preprocesses a portion of a frame defined by `location` and
    uses Tesseract OCR to extract a number. Preprocessing involves upscaling,
    converting to grayscale, and applying CLAHE, similar to the process in
    `find_page_number_location`.

    :param frame: The input frame (as a NumPy array).
    :param location: A tuple (x1, y1, x2, y2) defining the bounding box of the number.
    :returns: The extracted number as an integer, or None if no number is found.
    """
    try:
        # The frame is RGB, convert to BGR for OpenCV
        bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # Preprocess frame: upscale, grayscale, CLAHE
        h_orig, w_orig = bgr_frame.shape[:2]
        up = cv2.resize(
            bgr_frame, (w_orig * 2, h_orig * 2), interpolation=cv2.INTER_CUBIC
        )
        gray = cv2.cvtColor(up, cv2.COLOR_BGR2GRAY)
        proc = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)

        # Crop the processed frame using the location. The location is for the upscaled image.
        x1, y1, x2, y2 = location
        # Add some padding to the crop to not cut off parts of the number
        padding = 10
        y1, y2 = max(0, y1 - padding), min(proc.shape[0], y2 + padding)
        x1, x2 = max(0, x1 - padding), min(proc.shape[1], x2 + padding)
        cropped_frame = proc[y1:y2, x1:x2]

        if cropped_frame.size == 0:
            logger.warning("Cropped frame is empty. Check location coordinates.")
            return None

        # OCR configuration
        tess_config = "-c tessedit_char_whitelist=0123456789/ --psm 7"

        text_raw = pytesseract.image_to_string(cropped_frame, config=tess_config)
        text = str(text_raw).strip()
        cleaned_text = "".join(filter(str.isdigit, text))

        if cleaned_text:
            return int(cleaned_text)
        else:
            logger.debug(f"OCR did not return a valid number. Raw text: '{text}'")
            return -1
    except cv2.error as e:
        logger.error(f"OpenCV error during number extraction: {e}", exc_info=True)
        return -1
    except Exception as e:
        logger.error(f"Unexpected error during number extraction: {e}", exc_info=True)
        return -1


class SlideChangeFilter(FrameFilter):
    """Filter that keeps the last frame before a slide number changes."""

    def __init__(self, video_path: str) -> None:
        """
        Initialize the slide change filter.

        This involves running an analysis on the video to find the location
        of the slide number.

        :param video_path: Path to the video file.
        """
        super().__init__(video_path=video_path)
        logger.debug("Initializing SlideChangeFilter...")

        settings = get_settings()
        self.debug = settings.debug.slide_change_filter
        self.debug_dir = "debug_slide_changes"
        if self.debug:
            os.makedirs(self.debug_dir, exist_ok=True)
            logger.info(f"Debug mode is on. Saving frame changes to '{self.debug_dir}'")

        self._slide_number_location: Location | None = None
        self._current_slide_nr: Optional[int] = None

    def setup(self) -> bool:
        """Lazily find and set the slide number location."""
        if self._slide_number_location is None:
            self._slide_number_location = find_page_number_location(self.video_path)
            if self._slide_number_location:
                logger.info(
                    f"Found slide number area at: {self._slide_number_location}"
                )
                return True
            else:
                logger.error(
                    "Could not determine slide number location. "
                    "SlideChangeFilter will not be active."
                )
                return False
        return True

    def keep_frame(self, frame: Frame, next_frame: Optional[Frame] = None) -> bool:
        """
        Decide whether to keep a frame based on if the slide number changes in the next frame.

        A frame is kept if it's the last frame before the slide number changes.

        :param frame: The frame to evaluate.
        :param next_frame: The next frame, used for comparison.
        :returns: True if the frame should be kept, False otherwise.
        """
        # Last frame is always kept
        if next_frame is None:
            return True

        if self._slide_number_location is None:
            raise ValueError("Slide number location not set. Call setup() first.")

        if self._current_slide_nr is None:
            self._current_slide_nr = _extract_number_from_location(
                next_frame, self._slide_number_location
            )
            return False

        next_slide_nr = _extract_number_from_location(
            next_frame, self._slide_number_location
        )

        logger.debug(
            f"Extracted slide numbers: current={self._current_slide_nr}, next={next_slide_nr}"
        )

        # Keep frame if a number is found and it's different from the next frame's number.
        if self._current_slide_nr != next_slide_nr:
            logger.info(
                f"Slide number change detected: {self._current_slide_nr} -> {next_slide_nr}. Keeping frame."
            )
            self._current_slide_nr = next_slide_nr
            return True

        return False
