"""
Module defining a frame filter that only saves frames with significant visual changes.
"""

from typing import Optional

from talk_to_text.frames.frame_filter import Frame, FrameFilter
from talk_to_text.utils.llm import get_chat_model
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)

_SLIDE_CHANGE_PROMPT = """
You are an expert editor who reviews frames extracted from a video presentation and decides which frames
will be added to the final script of the presentation. Your goal is to ensure that for each slide in the presentation,
only one frame is kept, specifically the last frame before the slide changes.

You will be provided with two frames: the current frame and the next frame.
Your task is to analyze both frames and determine if the slide changed between them.
Respond with "YES" if the slide changed, otherwise respond with "NO".

Important considerations:
- Identify the slide in the frame and focus only on it. It can happen that there is a video of the
presenter on the frame or other distracting elements. Ignore these and focus only on the slide.
- Slides can change in various ways, such as:
    - A completely new slide appears and the two slides are clearly different, then return "YES".
    - The slide content is updated, for example, a new bullet point is added or an image is inserted, then return "NO" as the slide did not change and we only want to keep the last frame before the true slide changes.
"""


class LlmChangeFilter(FrameFilter):
    """Filter that uses a language model to decide which frames to keep."""

    def __init__(self, video_path: str) -> None:
        """
        Initialize the LLM filter.

        This involves setting up the LLM and any necessary configurations.

        :param video_path: Path to the video file.
        """
        super().__init__(video_path=video_path)
        logger.debug("Initializing SlideChangeFilter...")

        _, self._llm_model = get_chat_model()

    def setup(self) -> bool:
        """Lazily find and set the slide number location."""
        return True

    def keep_frame(self, frame: Frame, next_frame: Optional[Frame] = None) -> bool:
        """
        Decide whether to keep a frame based on if the slide number changes in the next frame.

        A frame is kept if it's the last frame before the slide number changes.

        :param frame: The frame to evaluate.
        :param next_frame: The next frame, used for comparison.
        :returns: True if the frame should be kept, False otherwise.
        """
        if next_frame is None:
            return True

        return True
