from typing import Dict

from PIL import Image

class Document:
    markdown: str
    images: Dict[str, Image.Image]

    def __init__(self, markdown: str, images: Dict[str, Image.Image]) -> None: ...
