"""Output module initialization and registry."""

from talk_to_text.utils.logging_utils import get_logger

from .output_html import OutputHTML
from .output_json import OutputJson
from .output_md import OutputMarkdown
from .output_pdf import OutputPDF

# Get logger for this module
logger = get_logger(__name__)

# Dictionary mapping output mode keys to their handler class instances
# We instantiate them here to avoid needing the class definitions elsewhere directly
OUTPUT_MODES = {
    "html": OutputHTML(),
    "pdf": OutputPDF(),
    "md": OutputMarkdown(),
    "json": OutputJson(),
}

logger.debug(f"Registered output modes: {', '.join(OUTPUT_MODES.keys())}")
