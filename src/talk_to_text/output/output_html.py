"""Module for HTML output renderer for conversion results."""

import base64
import json
import os
import typing
from importlib.resources import files

if typing.TYPE_CHECKING:
    from talk_to_text.conversion import Conversion

from talk_to_text.output.output import Output


class OutputHTML(Output):
    """HTML output handler generating web-based report for a Conversion."""

    def __init__(self):
        super().__init__("html")
        # Path to the HTML template file using importlib.resources (PEP 302)
        self.template_path = files("talk_to_text.templates").joinpath(
            "report_template.html"
        )

    def output(self, conversion: "Conversion") -> None:
        """Generate a self-contained HTML file report for a given Conversion.

        The HTML file includes dynamic columns for slide images, transcribed text,
        cleaned text, and summaries. Columns can be added/removed dynamically
        and scroll synchronously.

        :param conversion: Conversion object with generated slides and transcript.
        :returns: None
        """
        slide_set = conversion.get_slide_set()
        slides = slide_set.get_slides()
        # Get video name using an accessor or attribute (avoiding protected member)
        video_name = getattr(conversion, "get_video_name", lambda: "Untitled")()

        def _get_image_base64(image_path: str) -> typing.Optional[str]:
            """Read an image file and return its Base64 encoded string."""
            try:
                with open(image_path, "rb") as f:
                    return base64.b64encode(f.read()).decode("utf-8")
            except FileNotFoundError:
                return None

        # Prepare data for embedding in HTML/JS
        slides_json: typing.List[typing.Dict[str, typing.Any]] = []
        for slide in slides:
            encoded_image = _get_image_base64(slide.frame_path)
            slides_json.append(
                {
                    "frame_path": (
                        f"data:image/png;base64,{encoded_image}"
                        if encoded_image
                        else ""
                    ),
                    "from_sec": slide.from_sec,
                    "to_sec": slide.to_sec,
                    "transcribed_text": slide.transcribed_text,
                    "cleaned_text": slide.cleaned_text(),
                    "summary": slide.summary(),
                }
            )

        slides_json_string = json.dumps(slides_json, indent=2)

        # Get output path before using it in error handling
        output_path = conversion.get_output_path()

        try:
            # Load the HTML template
            template = self.template_path.read_text(encoding="utf-8")

            # Replace placeholders with actual data
            html_content = template.replace("{{ video_name }}", video_name)
            html_content = html_content.replace("{{ slides_json }}", slides_json_string)

            # Ensure we write with UTF-8 encoding for broader compatibility
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html_content)

            # Print file URI for easy opening
            output_uri = f"file://{os.path.abspath(output_path).replace(os.sep, '/')}"
            print(f"HTML report generated successfully at: {output_uri}")

        except FileNotFoundError:
            print(f"Template file not found at: {self.template_path}")
        except IOError as e:
            # Provide more context in error message
            print(f"Error writing HTML file to '{output_path}': {e}")
        except Exception as e:
            # Catch potential errors during data processing or formatting
            print(f"An unexpected error occurred during HTML generation: {e}")
