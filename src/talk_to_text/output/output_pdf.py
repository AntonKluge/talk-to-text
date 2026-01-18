import os
from typing import TYPE_CHECKING

from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from talk_to_text.improve.slide import SlideSet
from talk_to_text.output.output import Output, minute_second_str

if TYPE_CHECKING:
    from talk_to_text.conversion import Conversion

"""Module for generating PDF documents from slide images and associated text."""


class OutputPDF(Output):
    def __init__(self):
        super().__init__("pdf")

    def output(self, conversion: "Conversion") -> None:
        _create_pdf(conversion.get_slide_set(), conversion.get_output_path())


def _wrap_text(text: str, width: float, font: str, size: float) -> list[str]:
    """Wrap text to fit within a given width in the PDF.

    :param text: Text to wrap.
    :param width: Maximum width in points.
    :param font: Font name to measure text.
    :param size: Font size in points.
    :returns: List of wrapped line strings.
    """
    words = text.split()
    wrapped_lines: list[str] = []
    line: list[str] = []
    for word in words:
        test_line = line + [word]
        test_line_width = stringWidth(" ".join(test_line), font, size)
        if test_line_width <= width:
            line.append(word)
        else:
            wrapped_lines.append(" ".join(line))
            line = [word]
    wrapped_lines.append(" ".join(line))
    return wrapped_lines


def _create_pdf(slide_set: SlideSet, output_pdf_path: str) -> None:
    """Create a PDF document of slides with images and associated text.

    :param slides: List of Slide instances with image paths and text.
    :param output_pdf_path: File path where the PDF will be created.
    :returns: None
    """
    c = canvas.Canvas(output_pdf_path, pagesize=letter)
    width, height = letter
    slides = slide_set.get_slides()
    margin = 40
    drawable_width = width - 2 * margin

    for slide in slides:
        if not os.path.exists(slide.frame_path) or not slide.transcribed_text:
            continue

        text = slide.cleaned_text()
        word_count = len(text.split())

        # Determine the number of pages needed
        max_words_per_page = 200
        if word_count > max_words_per_page:
            # Split the text into chunks of 200 words
            words = text.split()
            chunks = [
                " ".join(words[i : i + max_words_per_page])
                for i in range(0, word_count, max_words_per_page)
            ]
        else:
            chunks = [text]

        for _, chunk in enumerate(chunks):
            # Add image
            img = ImageReader(slide.frame_path)
            img_width, img_height = img.getSize()
            aspect_ratio = img_width / img_height
            max_image_width = width
            max_image_height = height * 0.4
            image_width = min(max_image_width, max_image_height * aspect_ratio)
            image_height = min(max_image_height, max_image_width / aspect_ratio)

            image_x = (width - image_width) / 2
            image_y = height - image_height - 25
            c.drawImage(
                img, x=image_x, y=image_y, width=image_width, height=image_height
            )

            # Draw a border around the image
            border_padding = 10
            c.rect(
                image_x - border_padding,
                image_y - border_padding,
                image_width + 2 * border_padding,
                image_height + 2 * border_padding,
                stroke=1,
                fill=0,
            )

            # Add a caption
            caption_text = f"Slide from {minute_second_str(slide.from_sec)} to {minute_second_str(slide.to_sec)}."
            c.setFont("Helvetica", 10)
            c.drawCentredString(width / 2, image_y - 30, caption_text)

            # Add text
            text_object = c.beginText(margin, image_y - 80)
            text_object.setLeading(22)
            text_object.setFont("Helvetica", 13)  # Regular font for other text

            wrapped_text = _wrap_text(
                slide.cleaned_text(), drawable_width, "Helvetica", 13
            )
            for line in wrapped_text:
                text_object.textLine(line)

            c.drawText(text_object)

            # Add smaller full text at the bottom
            wrapped_original_text = _wrap_text(chunk, drawable_width, "Helvetica", 8)

            smaller_text_object = c.beginText(
                margin, margin + (len(wrapped_original_text) * 6)
            )
            smaller_text_object.setFont("Helvetica", 8)
            smaller_text_object.setLeading(10)

            for line in wrapped_original_text:
                smaller_text_object.textLine(line)
            c.drawText(smaller_text_object)

            # Move to next page if there are more chunks
            c.showPage()

    c.save()
