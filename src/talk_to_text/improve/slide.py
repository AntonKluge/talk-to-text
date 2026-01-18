import gc
import os
import re
import tempfile
import typing
from dataclasses import dataclass
from typing import Any, Optional

import torch
from marker.config.parser import ConfigParser
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

if typing.TYPE_CHECKING:
    from talk_to_text.conversion import Conversion

from talk_to_text.improve.improve_text import (
    generate_image_description,
    improve_text,
    summarize_text,
)
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)


@dataclass
class Slide:
    frame_path: str
    from_sec: float
    to_sec: float
    transcribed_text: str
    _slide_set: "SlideSet"
    _cleaned_text: str | None = None
    _summary: str | None = None
    _slide_text: str | None = None

    def cleaned_text(self) -> str:
        """Get the cleaned version of the transcribed text.

        Cleans the text if not already done.

        :returns: Cleaned text
        """
        if self._cleaned_text is None:
            logger.debug(
                f"Cleaning text for slide from {self.from_sec} to {self.to_sec}"
            )
            self._cleaned_text = improve_text(self.transcribed_text)
        return self._cleaned_text

    def summary(self) -> str:
        """Get the summary of the slide content.

        Generates a summary if not already done.

        :returns: Summary text
        """
        if self._summary is None:
            logger.debug(
                f"Generating summary for slide from {self.from_sec} to {self.to_sec}"
            )
            self._summary = summarize_text(self.transcribed_text)
        return self._summary


class SlideSet:
    """Collection of slides with ordering and management functionality."""

    def __init__(self, slides: Optional[list[Slide]] = None):
        """Initialize a slide set.

        :param slides: Optional list of slides to add initially
        """
        self._counter: int = 0
        self._slides: dict[int, Slide] = {}
        logger.debug(
            f"Initializing SlideSet with {len(slides) if slides else 0} slides"
        )
        if slides:
            for slide in slides:
                self.add_slide(slide)

    def get_slide_set(self) -> "SlideSet":
        """Get all slides in order.

        :returns: Ordered list of slides
        """
        logger.debug(f"Retrieving {len(self._slides)} slides from SlideSet")
        return SlideSet(
            [slide[1] for slide in sorted(self._slides.items(), key=lambda x: x[0])]
        )

    def add_slide(self, slide: Slide) -> None:
        """Add a slide to the set.

        :param slide: The slide to add
        """
        logger.debug(f"Adding slide at time {slide.from_sec} to SlideSet")
        self._slides[self._counter] = slide
        self._counter += 1

    def add_slides(self, slides: list[Slide]) -> None:
        """Add multiple slides to the set.

        :param slides: List of slides to add
        """
        logger.debug(f"Adding {len(slides)} slides to SlideSet")
        for slide in slides:
            self.add_slide(slide)

    def get_slide(self, index: int) -> Slide:
        """Get a slide by index.

        :param index: The index of the slide to retrieve
        :returns: The requested slide
        :raises KeyError: If the index doesn't exist
        """
        logger.debug(f"Retrieving slide at index {index}")
        return self._slides[index]

    def get_slides(self) -> list[Slide]:
        """Get all slides in order.

        :returns: Ordered list of slides
        """
        logger.debug(f"Retrieving {len(self._slides)} slides from SlideSet")
        return [slide[1] for slide in sorted(self._slides.items(), key=lambda x: x[0])]

    def index_of(self, slide: Slide) -> int:
        """Get the index of a slide.

        :param slide: The slide to get the index of
        :returns: The index of the slide
        """
        index = -1
        for i, s in self._slides.items():
            if s == slide:
                index = i
                break
        return index

    def get_following_slides(self, slide: Slide, n: int) -> list[Slide]:
        """Get the next n slides after a given slide.

        :param slide: The slide to start from
        :param n: The number of following slides to retrieve
        :returns: List of following slides
        """
        slide_idx = self.index_of(slide)
        return list(self._slides.values())[slide_idx + 1 : slide_idx + n + 1]

    def get_previous_slides(self, slide: Slide, n: int) -> list[Slide]:
        """Get the previous n slides before a given slide.

        :param slide: The slide to start from
        :param n: The number of previous slides to retrieve
        :returns: List of previous slides
        """
        slide_idx = self.index_of(slide)
        return list(self._slides.values())[slide_idx - n : slide_idx]

    def generate_slide_text(self, conversion: "Conversion") -> dict[int, str]:
        """Generates slide text for all slides in the set using marker-pdf."""

        output_asset_path = os.path.join(
            conversion.get_final_save_path(), ".assets", conversion.get_video_name()
        )
        relative_asset_path = os.path.join(".assets", conversion.get_video_name())
        os.makedirs(output_asset_path, exist_ok=True)

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_pdf_path = os.path.join(temp_dir, "slides.pdf")
            self._generate_full_pdf(temp_pdf_path)

            config = {
                "output_format": "markdown",
                "output_dir": temp_dir,
                "paginate_output": True,
                "format_lines": True,
                "force_ocr": True,
                "redo_inline_math": True,
                # Reduce batch sizes to limit GPU memory usage
                "detection_batch_size": 4,
                "layout_batch_size": 4,
                "recognition_batch_size": 16,
                "table_rec_batch_size": 4,
                "ocr_error_batch_size": 4,
            }
            config_parser = ConfigParser(config)
            converter = PdfConverter(
                config=config_parser.generate_config_dict(),
                artifact_dict=create_model_dict(),
                processor_list=config_parser.get_processors(),
                renderer=config_parser.get_renderer(),
                llm_service=config_parser.get_llm_service(),
            )

            document = converter(temp_pdf_path)
            markdown: str = document.markdown

            # Split into pages
            # Each pages is prefixed with {\d+}------------------------------------------------\n\n
            pages = re.split(r"{\d+\}-+\n\n", markdown)
            pages = [
                self._process_page(
                    page, document.images, output_asset_path, relative_asset_path
                )
                for page in pages
                if page.strip()
            ]
            numbered_pages = {page: text for page, text in enumerate(pages)}

            # Clean up GPU memory after marker-pdf processing
            del converter
            del document
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.debug("GPU memory cache cleared after marker-pdf processing")

            return numbered_pages

    def _process_page(
        self,
        page: str,
        images: dict[str, Image.Image],
        output_asset_path: str,
        relative_asset_path: str,
    ) -> str:
        """Process a page of markdown."""
        # Match ![alt text](image_filename.ext) - ensures filename doesn't contain '/'
        pattern = re.compile(r"!\[(.*?)\]\(([^/)]+\.(?:png|jpe?g|gif|webp))\)")
        matches = list(pattern.finditer(page))

        for match in matches:
            _, fname = match.groups()
            image = images[fname]

            logger.info(f"Generating description for image: {fname}")
            description = generate_image_description(image)

            if description is None:
                logger.info(f"Removing irrelevant image: {fname}")
                page = page.replace(match.group(0), "")
            else:
                caption = (
                    description.replace("\\", "\\\\")
                    .replace('"', '\\"')
                    .replace("\n", " ")
                    .strip()
                )

                full_relative_image_path = os.path.join(relative_asset_path, fname)
                full_absolute_image_path = os.path.join(output_asset_path, fname)
                new_image_md = f"![{caption}]({full_relative_image_path})"
                image.save(full_absolute_image_path)

                page = page.replace(match.group(0), new_image_md)

        return page

    def _extract_text_from_block(self, block: Any, text_parts: list[str]) -> None:
        """Recursively extracts text from a marker-pdf block and appends to text_parts."""
        import re

        # Leaf nodes with text content have 'html' but no 'children'.
        if hasattr(block, "html") and not getattr(block, "children", []):
            html_text = block.html
            # simple regex to strip html tags.
            text = re.sub(r"<[^>]+>", "", html_text)
            if text.strip():
                text_parts.append(text.strip())

        if hasattr(block, "children") and block.children:
            for child in block.children:
                self._extract_text_from_block(child, text_parts)

    def _generate_full_pdf(self, output_path: str) -> None:
        """Generates a full PDF of the slide set by concatenating the frames to a single PDF."""
        slides = self.get_slides()
        if not slides:
            return

        # Use the dimensions of the first slide for the PDF page size
        first_frame_path = slides[0].frame_path
        try:
            img = ImageReader(first_frame_path)
            width, height = img.getSize()
        except Exception:
            logger.error(
                f"Could not read first slide image at {first_frame_path} to determine PDF size."
            )
            return

        c = canvas.Canvas(output_path, pagesize=(width, height))

        for slide in slides:
            try:
                c.drawImage(
                    ImageReader(slide.frame_path), 0, 0, width=width, height=height
                )
                c.showPage()
            except Exception:
                logger.warning(
                    f"Could not add slide image {slide.frame_path} to PDF. Skipping."
                )

        c.save()
