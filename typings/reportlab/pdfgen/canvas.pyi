from typing import Any, Optional

from reportlab.lib.utils import ImageReader

class TextObject:
    def setFont(
        self, fontName: str, size: float, leading: Optional[int] = None
    ) -> None: ...
    def setLeading(self, leading: float) -> None: ...
    def textLine(self, text: str) -> None: ...
    def drawText(self, text: Any) -> None: ...

class Canvas:
    def __init__(
        self,
        filename: str,
        pagesize: Any,
        bottomup: int = 1,
        pageCompression: int = 0,
        Cencrypt: Any = None,
        verbosity: int = 0,
        invariant: Any = None,
    ) -> None: ...
    def drawImage(
        self,
        image: ImageReader,
        x: float,
        y: float,
        width: Optional[float] = None,
        height: Optional[float] = None,
        mask: Any = None,
        preserveAspectRatio: bool = False,
        anchor: str = "c",
        anchorAtXY: bool = False,
        showBoundary: bool = False,
    ) -> None: ...
    def rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        stroke: int = 1,
        fill: int = 0,
    ) -> None: ...
    def save(self) -> None: ...
    def showPage(self) -> None: ...
    def setFont(
        self, psfontname: str, size: float, leading: Optional[int] = None
    ) -> None: ...
    def drawCentredString(self, x: float, y: float, text: str) -> None: ...
    def beginText(self, x: float, y: float) -> TextObject: ...
    def drawText(self, text: Any) -> None: ...
