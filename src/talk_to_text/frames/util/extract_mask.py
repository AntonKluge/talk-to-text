"""Module for generating a motion-based mask on presentation videos.

This module analyzes video motion to detect presenter areas and provides masking for preprocessing frames.
"""

import random
from typing import Sequence

import cv2
import numpy as np
from cv2.typing import MatLike

from talk_to_text.frames.frame_filter import Frame, Mask
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)


def _enlarge_rectangle(
    rect: Sequence[int], frame_width: int, frame_height: int
) -> Mask:
    """Enlarge a bounding rectangle to ensure minimal visual coverage.

    :param rect: Original rectangle (x, y, width, height).
    :param frame_width: Width of the video frame.
    :param frame_height: Height of the video frame.
    :returns: Enlarged rectangle tuple (x, y, width, height).
    """
    x, y, w, h = rect
    size_factor = 0.25

    logger.debug(
        f"Enlarging rectangle: original={rect}, frame size={frame_width}x{frame_height}"
    )

    # Calculate minimum dimensions (15% of screen)
    min_width = int(frame_width * size_factor)
    min_height = int(frame_height * size_factor)

    # Calculate center of original rectangle
    center_x = x + w // 2
    center_y = y + h // 2

    # New dimensions should be at least the minimum size
    new_width = max(w, min_width)
    new_height = max(h, min_height)

    # Calculate new position based on center
    new_x = center_x - new_width // 2
    new_y = center_y - new_height // 2

    # Ensure the rectangle stays within frame boundaries
    new_x = max(0, min(new_x, frame_width - new_width))
    new_y = max(0, min(new_y, frame_height - new_height))

    result = (new_x, new_y, new_width, new_height)
    logger.debug(f"Enlarged rectangle: {result}")

    return result


def _initialize_video(
    video_path: str,
) -> tuple[cv2.VideoCapture, int, int, int, int, int] | None:
    """Initialize video capture and retrieve video properties.

    :param video_path: Path to the input video file.
    :returns: Tuple (cap, total_frames, fps, frame_height, frame_width, window_frames) or None if too short.
    :raises IOError: If the video cannot be opened.
    :raises ValueError: If video is too short for analysis.
    """
    logger.debug(f"Initializing video: {video_path}")
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logger.error(f"Could not open video file: {video_path}")
        raise IOError("Video file could not be opened")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    window_frames = int(2 * fps)  # 2 seconds worth of frames

    logger.debug(
        f"Video properties - frames: {total_frames}, fps: {fps}, size: {frame_width}x{frame_height}"
    )

    if fps < 5:
        logger.warning(f"Video FPS too low: {fps} < 5, returning None")
        cap.release()
        return None

    if total_frames < window_frames:
        logger.error(f"Video too short: {total_frames} < {window_frames} frames")
        cap.release()
        raise ValueError("Video is too short for analysis.")

    return cap, total_frames, int(fps), frame_height, frame_width, window_frames


def _accumulate_motion(
    cap: cv2.VideoCapture, start_frames: list[int], window_frames: int
) -> MatLike:
    """Accumulate frame-to-frame motion over sample windows.

    :param cap: OpenCV VideoCapture object.
    :param start_frames: List of start frame indices for analysis.
    :param window_frames: Number of frames to analyze per window.
    :returns: Array of accumulated motion values.
    """
    logger.debug(
        f"Accumulating motion from {len(start_frames)} windows, each {window_frames} frames"
    )

    motion_accumulator = np.zeros(
        (
            int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        ),
        dtype=np.float32,
    )

    for i, start_frame in enumerate(start_frames):
        frame_accumulator = np.zeros_like(motion_accumulator)
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        prev_frame = None

        logger.debug(
            f"Processing window {i + 1}/{len(start_frames)} starting at frame {start_frame}"
        )

        for frame_idx in range(window_frames):
            ret, frame = cap.read()
            if not ret:
                logger.warning(
                    f"Failed to read frame at position {start_frame + frame_idx}"
                )
                break

            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            if prev_frame is not None:
                frame_diff = cv2.absdiff(prev_frame, gray_frame)
                frame_accumulator += frame_diff.astype(np.float32)

            prev_frame = gray_frame

        motion_accumulator += frame_accumulator / len(start_frames)

    logger.debug("Motion accumulation complete")
    return motion_accumulator


def get_mask(video_path: str, motion_threshold: int = 100) -> Mask:
    """Compute a binary mask identifying presenter region based on motion.

    :param video_path: Path to the input video file.
    :param motion_threshold: Minimum motion area to consider as presenter.
    :returns: Mask rectangle or None if no significant motion detected.
    """
    logger.info(f"Computing motion mask for video: {video_path}")

    # Initialize video and get properties
    init_result = _initialize_video(video_path)
    if init_result is None:
        logger.warning("Video initialization failed, returning None mask")
        return None

    cap, total_frames, _, frame_height, frame_width, window_frames = init_result

    # Select random start points for analysis
    start_frame = int(total_frames * 0.2)
    end_frame = min(int(total_frames * 0.9), total_frames - window_frames)
    start_frames = sorted(random.sample(range(start_frame, end_frame), 20))

    logger.debug(
        f"Selected 20 random frames between {start_frame}-{end_frame} for analysis"
    )

    # Accumulate motion data
    motion_accumulator = _accumulate_motion(cap, start_frames, window_frames)

    # Process motion data
    logger.debug("Processing motion data")
    motion_accumulator = motion_accumulator.astype(np.uint8)
    normalized_motion = np.zeros_like(motion_accumulator)
    normalized_motion = cv2.normalize(
        motion_accumulator, normalized_motion, 0, 255, cv2.NORM_MINMAX
    )
    _, thresh_mask = cv2.threshold(normalized_motion, 150, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(
        thresh_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    logger.debug(f"Found {len(contours)} contours in motion data")

    # Find largest contour
    if contours:
        largest_contour = max(contours, key=cv2.contourArea)
        contour_area = cv2.contourArea(largest_contour)
        logger.debug(f"Largest contour area: {contour_area}")

        if contour_area < motion_threshold:
            logger.info(
                f"Motion area {contour_area} below threshold {motion_threshold}, no mask created"
            )
            return None

        rectangle = cv2.boundingRect(largest_contour)
    else:
        logger.info("No contours found, no mask created")
        return None

    cap.release()

    mask = _enlarge_rectangle(rectangle, frame_width, frame_height)
    logger.info(f"Created mask: {mask}")
    return mask


def apply_mask(image: Frame, mask: Mask | None) -> Frame:
    """Apply a rectangular mask to cover presenter area in a frame.

    :param image: Input image frame array.
    :param mask: Rectangle (x, y, width, height) to mask, or None.
    :returns: Masked image frame.
    """
    if mask is not None:
        x, y, width, height = mask
        logger.debug(f"Applying mask {mask} to frame")
        mask_image = np.ones_like(image, dtype=np.uint8) * 255
        cv2.rectangle(mask_image, (x, y), (x + width, y + height), (0, 0, 0), -1)
        # Explicitly convert result to match Frame type requirements
        result = cv2.bitwise_and(image, mask_image)
        if image.dtype == np.uint8:
            return result.astype(np.uint8)
        elif image.dtype == np.uint16:
            return result.astype(np.uint16)
        else:
            return result.astype(np.float32)

    logger.debug("No mask to apply, returning original frame")
    return image
