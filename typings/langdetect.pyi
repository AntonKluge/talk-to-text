"""Type stubs for langdetect."""

from typing import Any, List

class LangDetectException(Exception):
    """Base exception class for langdetect errors."""

    pass

def detect(text: str) -> str:
    """
    Detect language of the input text.

    :param text: The text for which to detect the language
    :returns: Language code (ISO 639-1) or 'unknown'
    """
    ...

def detect_langs(text: str) -> List[Any]:
    """
    Detect multiple languages from input text.

    :param text: The text for which to detect the language
    :returns: List of detected languages with probabilities
    """
    ...
