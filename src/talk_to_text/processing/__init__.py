from talk_to_text.processing.processors.crop_frame import CropFrame
from talk_to_text.utils.logging_utils import get_logger

# Get logger for this module
logger = get_logger(__name__)

PROCESSORS = {
    "crop_frame": CropFrame(),
}

logger.debug(f"Registered processors: {', '.join(PROCESSORS.keys())}")
