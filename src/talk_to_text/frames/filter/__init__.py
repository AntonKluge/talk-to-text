from typing import Callable, Dict, Union

from talk_to_text.frames.filter.change_filter import ChangeFilter
from talk_to_text.frames.filter.slide_change_filter import SlideChangeFilter
from talk_to_text.utils.logging_utils import get_logger

# Get logger for this module
logger = get_logger(__name__)

FilterType = Union[ChangeFilter, SlideChangeFilter]
FRAME_FILTERS: Dict[str, Callable[[str], FilterType]] = {
    "slide_change_filter": lambda video_path: SlideChangeFilter(video_path=video_path),
    "change_filter": lambda video_path: ChangeFilter(video_path=video_path),
}

logger.debug(f"Registered frame filters: {', '.join(FRAME_FILTERS.keys())}")
