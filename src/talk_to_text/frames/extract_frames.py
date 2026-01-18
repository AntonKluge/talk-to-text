"""
Module for extracting frames from a video.
"""

import itertools
import os

import av
import imageio

from talk_to_text.frames.filter.change_filter import ChangeFilter
from talk_to_text.frames.frame_filter import FrameFilter
from talk_to_text.processing.processor import Processor
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)


def _get_timestamp(frame: av.VideoFrame, stream: av.VideoStream) -> float:
    """
    Get the timestamp of a frame in seconds.

    :param frame: The video frame.
    :param stream: The video stream.
    :return: The timestamp in seconds.
    """
    if hasattr(frame, "time") and frame.time:
        return float(frame.time)
    if (
        hasattr(frame, "pts")
        and frame.pts
        and hasattr(stream, "time_base")
        and stream.time_base
    ):
        return float(frame.pts * stream.time_base)
    return 0.0


def _process_and_save_frame(
    frame: av.VideoFrame,
    next_frame: av.VideoFrame | None,
    output_folder: str,
    keyframe_count: int,
    timestamp_str: str,
    frame_filter: FrameFilter,
    processors: list[Processor],
) -> bool:
    """
    Process a single frame and save it if it passes the filter.

    :param frame: The current frame to process.
    :param next_frame: The next frame for comparison.
    :param output_folder: Directory to save the frame.
    :param keyframe_count: The current count of saved keyframes.
    :param timestamp_str: The timestamp of the frame as a string.
    :param frame_filter: The filter to apply to the frame.
    :param processors: A list of processors to apply to the frame.
    :return: True if the frame was saved, False otherwise.
    """
    frame_rgb = frame.to_ndarray(format="rgb24")
    next_frame_rgb = next_frame.to_ndarray(format="rgb24") if next_frame else None

    if not frame_filter.keep_frame(frame_rgb, next_frame_rgb):
        logger.debug(f"Frame at {timestamp_str} filtered out (too similar to previous)")
        return False

    filename = ""
    try:
        logger.debug("Applying processors to frame.")
        for processor in processors:
            frame_rgb = processor.apply_context(frame_rgb)

        filename = os.path.join(
            output_folder, f"keyframe_{keyframe_count:05d}_{timestamp_str}.png"
        )

        imageio.imwrite(filename, frame_rgb)  # type: ignore
        logger.debug(f"Saved frame to {filename}")
        return True
    except Exception as e:
        logger.error(f"Failed to write frame to {filename}: {str(e)}")
        return False


def extract_frames(
    video_path: str,
    output_folder: str,
    frame_filter: FrameFilter,
    processors: list[Processor] | None = None,
) -> None:
    """
    Extract keyframes from a video and save them as PNG images with timestamps.

    :param video_path: Path to the input video file.
    :param output_folder: Directory where extracted frames will be saved.
    :param frame_filter: The filter to decide whether to keep a frame.
    :param processors: Optional list of processors applied to each frame.
    :raises OSError: If output directory cannot be created.
    :raises av.AVError: If the video file cannot be opened or processed.
    :returns: None
    """
    processors = processors or []
    for processor in processors:
        processor.extract_context(video_path)

    logger.info(f"Extracting frames from video: {video_path}")
    os.makedirs(output_folder, exist_ok=True)
    logger.debug(f"Output folder: {output_folder}")
    keyframe_count = 0

    logger.debug("Setting up frame filter")
    if not frame_filter.setup():
        logger.error("Failed to setup, falling back to change filter!")
        frame_filter = ChangeFilter(video_path)
        frame_filter.setup()

    try:
        with av.open(video_path) as container:
            stream = container.streams.video[0]
            logger.info("Beginning frame extraction")

            key_frames_iterator = (
                frame for frame in container.decode(stream) if frame and frame.key_frame
            )

            iter1, iter2 = itertools.tee(key_frames_iterator)
            next(iter2, None)
            frame_iterator = itertools.zip_longest(iter1, iter2)

            for keyframe_idx, (frame, next_frame) in enumerate(frame_iterator):
                if frame is None:
                    continue

                timestamp = _get_timestamp(frame, stream)
                timestamp_str = f"{timestamp:.6f}"
                logger.debug(f"Processing key frame at timestamp {timestamp_str}")

                if _process_and_save_frame(
                    frame,
                    next_frame,
                    output_folder,
                    keyframe_count,
                    timestamp_str,
                    frame_filter,
                    processors,
                ):
                    keyframe_count += 1

                if keyframe_idx > 0 and keyframe_idx % 100 == 0:
                    logger.info(
                        f"Processed {keyframe_idx} keyframes, "
                        f"extracted {keyframe_count} keyframes so far"
                    )

    except Exception as e:
        logger.error(
            f"An unexpected error occurred during frame extraction: {str(e)}",
            exc_info=True,
        )
        raise
    finally:
        logger.info(f"Total keyframes extracted and saved: {keyframe_count}")
