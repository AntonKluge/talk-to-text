"""Markdown output handler for Conversion results."""

import json
import typing
from typing import Any

if typing.TYPE_CHECKING:
    from talk_to_text.conversion import Conversion
from talk_to_text.improve.slide import Slide
from talk_to_text.output.output import Output


class OutputJson(Output):
    """
    Output the slides as JSON.
    """

    def __init__(self):
        super().__init__("json")

    def output(self, conversion: "Conversion") -> None:
        """
        Output the slides as JSON.

        :param conversion: The Conversion object to generate output for
        :returns: None
        """
        slide_set = conversion.get_slide_set()
        slides = slide_set.get_slides()

        slide_text = slide_set.generate_slide_text(conversion)

        json_data = [
            self._json_slide(slide, slide_text[nr] if nr in slide_text else "", nr)
            for nr, slide in enumerate(slides)
        ]
        deck = {
            "title": conversion.get_video_name(),
            "slides": json_data,
        }
        with open(conversion.get_output_path(), "w") as f:
            json.dump(deck, f, indent=4)

    def _json_slide(
        self, slide: Slide, slide_text: str, slide_nr: int
    ) -> dict[str, Any]:
        """
        Convert a slide to JSON format.

        :param slide: The Slide object to convert
        :returns: Markdown string for the slide
        """
        return {
            "slide_number": slide_nr,
            "from_sec": slide.from_sec,
            "to_sec": slide.to_sec,
            "slide_path": slide.frame_path,
            "slide_markdown": slide_text,
            "commentary": slide.cleaned_text(),
            "commentary_summary": slide.summary(),
        }
