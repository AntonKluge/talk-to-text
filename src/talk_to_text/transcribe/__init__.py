"""Transcribe module initialization and registry."""

from talk_to_text.utils.logging_utils import get_logger

from .openai_transcriber import OpenAITranscriber
from .whisper_transcriber import WhisperTranscriber

# Get logger for this module
logger = get_logger(__name__)

# Dictionary mapping transcriber keys to their handler class instances
# We instantiate them here to avoid needing the class definitions elsewhere directly
TRANSCRIBERS = {
    "whisper": WhisperTranscriber(),
    "openai": OpenAITranscriber(),
}

logger.debug(f"Registered transcribers: {', '.join(TRANSCRIBERS.keys())}")
