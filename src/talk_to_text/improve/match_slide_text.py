import os

from talk_to_text.improve.slide import Slide, SlideSet
from talk_to_text.utils.logging_utils import get_logger
from talk_to_text.utils.util import jpgs_in_folder

# Create logger for this module
logger = get_logger(__name__)


def end_sec(slide: str) -> float:
    """
    Extract the end time from a slide filename.

    :param slide: Path to slide image file
    :returns: End time in seconds
    """
    file_name = os.path.basename(slide)
    return float(file_name.split("_")[2].split(".")[0])


def _overlap(
    slide_start: float, slide_end: float, transcript: tuple[float, float, str]
) -> float:
    """
    Calculate the overlap between a slide and a transcript segment.

    :param slide_start: Start time of the slide
    :param slide_end: End time of the slide
    :param transcript: Transcript segment
    :returns: Overlap in seconds
    """
    return max(0, min(slide_end, transcript[1]) - max(slide_start, transcript[0]))


def match_slides_to_text(
    slides_path: str, transcript: list[tuple[float, float, str]]
) -> SlideSet:
    """
    Match slides to transcription text based on maximum overlap between slide and text timestamps.

    :param slides_path: Path to directory containing slide images
    :param transcript: List of transcript segments with timestamps
    :returns: List of Slide objects with matched text
    """
    logger.info(
        f"Matching slides in {slides_path} to transcript with {len(transcript)} segments"
    )
    frames = jpgs_in_folder(slides_path)
    logger.debug(f"Found {len(frames)} frames to match")

    # Initialize slides with their time ranges
    slides: list[Slide] = []
    slide_set = SlideSet()

    # First slide starts at 0 and ends at its extracted time
    if frames:
        first_slide = frames[0]
        first_end = end_sec(first_slide)
        slides.append(Slide(first_slide, 0.0, first_end, "", slide_set))

        # Subsequent slides start where previous ended and end at their extracted time
        for i in range(1, len(frames)):
            current_slide = frames[i]
            start_slide = slides[i - 1].to_sec  # Start where previous slide ended
            end_slide = end_sec(current_slide)
            slides.append(Slide(current_slide, start_slide, end_slide, "", slide_set))

    # For each transcript segment, find the slide with maximum overlap
    for seg_start, seg_end, text in transcript:
        max_overlap = 0
        best_slide_idx = None

        for i, slide in enumerate(slides):
            overlap = _overlap(slide.from_sec, slide.to_sec, (seg_start, seg_end, text))
            if overlap > max_overlap:
                max_overlap = overlap
                best_slide_idx = i

        if best_slide_idx is not None:
            # Append text to the best matching slide
            if slides[best_slide_idx].transcribed_text:
                slides[best_slide_idx].transcribed_text += " " + text
            else:
                slides[best_slide_idx].transcribed_text = text
            logger.debug(
                f"Matched text segment ({seg_start}-{seg_end}s) to slide {best_slide_idx} "
                f"with {max_overlap:.2f}s overlap"
            )
        else:
            logger.warning(
                f"No matching slide found for transcript segment at {seg_start}s"
            )

    # Filter out slides with no text
    slides = [slide for slide in slides if slide.transcribed_text]
    slide_set.add_slides(slides)
    logger.info(f"Created {len(slides)} slides with matched text")
    return slide_set
