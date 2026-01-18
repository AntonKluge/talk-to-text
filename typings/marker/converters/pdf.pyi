from typing import Any, Dict, List, Optional

from ..models.document import Document

class PdfConverter:
    def __init__(
        self,
        config: Dict[str, Any],
        artifact_dict: Dict[str, Any],
        processor_list: List[Any],
        renderer: Any,
        llm_service: Optional[Any],
    ) -> None: ...
    def __call__(self, pdf_path: str) -> Document: ...
