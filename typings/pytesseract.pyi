"""Type stubs for pytesseract."""

from typing import Any, Dict, Optional, Union

class TesseractNotFoundError(Exception):
    """Exception raised when Tesseract executable is not found."""

    pass

class Output:
    """Output format constants."""

    BYTES: str
    DATAFRAME: str
    DICT: str
    STRING: str

def image_to_string(
    image: Any,
    lang: Optional[str] = None,
    config: str = "",
    nice: int = 0,
    output_type: str = Output.STRING,
    timeout: int = 0,
) -> Union[str, bytes, Dict[str, Union[str, bytes]]]:
    """
    Returns the result of a Tesseract OCR run on the provided image.

    :param image: PIL.Image or numpy.ndarray object to OCR
    :param lang: Language(s) to use during OCR. If not specified, uses default
    :param config: Any additional configurations as a string
    :param nice: Modifies the processor priority for the Tesseract run
    :param output_type: Format in which the output will be returned
    :param timeout: Time to wait before raise timeout exception
    :returns: OCR result in the specified format
    """
    ...

def image_to_boxes(
    image: Any,
    lang: Optional[str] = None,
    config: str = "",
    nice: int = 0,
    output_type: str = Output.STRING,
    timeout: int = 0,
) -> Union[str, bytes, Dict[str, Union[str, bytes]]]:
    """
    Returns result containing recognized characters and their box boundaries.

    :param image: PIL.Image or numpy.ndarray object to OCR
    :param lang: Language(s) to use during OCR. If not specified, uses default
    :param config: Any additional configurations as a string
    :param nice: Modifies the processor priority for the Tesseract run
    :param output_type: Format in which the output will be returned
    :param timeout: Time to wait before raise timeout exception
    :returns: Box data in the specified format
    """
    ...
