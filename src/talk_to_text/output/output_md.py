"""Markdown output handler for Conversion results."""

import textwrap
import typing

import mdformat

if typing.TYPE_CHECKING:
    from talk_to_text.conversion import Conversion

from talk_to_text.improve.slide import Slide
from talk_to_text.output.output import Output


class OutputMarkdown(Output):
    """
    Output the slides as markdown.
    """

    def __init__(self):
        super().__init__("md")

    def output(self, conversion: "Conversion") -> None:
        """
        Output the slides as markdown.

        :param conversion: The Conversion object to generate output for
        :returns: None
        """
        slide_set = conversion.get_slide_set()
        slides = slide_set.get_slides()

        slide_text = slide_set.generate_slide_text(conversion)

        markdown = "\n\n---\n\n".join(
            self._markdown_slide(slide, slide_text[nr])
            for nr, slide in enumerate(slides)
        )

        with open(conversion.get_output_path(), "w") as f:
            f.write(mdformat.text(markdown))

    def _markdown_slide(self, slide: Slide, slide_text: str) -> str:
        """
        Convert a slide to markdown format.

        :param slide: The Slide object to convert
        :returns: Markdown string for the slide
        """
        return textwrap.dedent(
            f"""
            # Slide {slide.from_sec} - {slide.to_sec}

            {slide_text}

            # Commentary {slide.from_sec} - {slide.to_sec}

            {slide.cleaned_text()}

            <details>
            <summary>Summary</summary>

            {slide.summary()}

            </details>
            """
        ).strip()
