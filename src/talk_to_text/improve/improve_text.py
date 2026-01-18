import base64
import hashlib
import os
import time
from io import BytesIO
from pathlib import Path
from typing import Optional

from diskcache import Cache
from langchain_core.messages import HumanMessage, SystemMessage
from PIL import Image

from talk_to_text.utils.config import get_settings
from talk_to_text.utils.llm import get_chat_model, get_image_model
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)

# Lazy cache initialization
_text_cache: Optional[Cache] = None


def _get_text_cache() -> Cache:
    """Get or create the text cache (lazy initialization)."""
    global _text_cache
    if _text_cache is None:
        settings = get_settings()
        _text_cache = Cache(os.path.join(settings.data_path.path, "text_cache"))
    return _text_cache

_chat_model_name, chat_model = get_chat_model()
_image_model_name, image_model = get_image_model()

_IMPROVE_PROMPT = """
ROLE: Text-Cleanup Assistant

INPUT: Raw transcript of a spoken presentation.

TASKS — execute ALL steps, in order:
1. Keep every fact, example, and explanation. **Do not delete or add content.**
2. Fix spelling, grammar, punctuation, and capitalization.
3. Remove filler words ("um", "uh", "you know", "like", etc.) and informal slang; replace with formal wording when needed.
4. Split overly long sentences; merge fragmented ones; arrange clear paragraphs.
5. If a word is clearly mistranscribed, replace it with the correct word that fits the context.
6. Do **not** change the sequence of ideas or alter their meaning.

CONSTRAINTS:
- Keep the original language of the transcript.

OUTPUT: Only the cleaned text, plain text, no headings, no comments, no extra lines.
"""

_SUMMARIZE_PROMPT = """
ROLE: Summarization Assistant

INPUT: A block of text.

TASKS — execute ALL steps, in order:
1. Read the entire text.
2. Extract every essential point, argument, fact, figure, name, date, and conclusion.
3. Remove all redundancy and peripheral chat.
4. Rewrite the extracted information as a concise, logically ordered summary that can stand alone.

CONSTRAINTS:
- Keep the original language of the transcript.
- Preserve all critical information; omit nothing essential.
- Do not add new material or personal opinions.
- Use complete sentences in a neutral, academic tone.
- Bullet points are allowed if they improve clarity, but keep the summary compact.

OUTPUT: Only the summary, plain text, no headings, no meta-comments, no "This text talks about..." or "This text is about...".
"""


_SLIDE_DESCRIPTION_PROMPT = """
ROLE: Image Description Assistant for lecture slides. Your goal is to describe slide content for visually impaired users.

INPUT: An image of a single slide from a presentation.

TASKS:
1.  First, determine if the image contains substantive educational content. Substantive content includes text, diagrams, charts, code, or mathematical formulas that are part of the lecture's topic.
2.  If the image is purely decorative, a title slide with only a logo/course title, a blank slide, or otherwise lacks educational content, output the single word: None
3.  If the image *does* contain substantive content, describe it in detail.
4.  Write for a visually impaired audience; be clear and descriptive.
5.  Answer in English, unless the text in the image is predominantly German, in which case, answer in German.

OUTPUT:
- For non-substantive slides: The single word `None`.
- For substantive slides: Only the detailed description. No headings, no meta-comments (e.g., "This image shows...").
"""


def _cache_response(text: str, response: str) -> None:
    """
    Cache the response for a given text.

    :param text: The input text.
    :param response: The response to cache.
    """
    logger.debug(f"Caching response for text hash: {text[:20]}...")
    _get_text_cache().add(text, response)


def _get_cached_response(text: str) -> str | None:
    """
    Retrieve the cached response for a given text.

    :param text: The input text.
    :returns: The cached response string, or None if not found.
    """
    cached_text = _get_text_cache().get(text, None)
    logger.debug(
        f"Cache lookup for text hash {text[:20]}...: {'hit' if cached_text else 'miss'}"
    )
    if isinstance(cached_text, str):
        return cached_text
    return None


def improve_text(text: str) -> str:
    """
    Improves the readability and clarity of the input text using an AI model.
    Uses caching to avoid redundant API calls.

    :param text: The text to improve.
    :returns: The improved text.
    """
    logger.info("Improving text clarity and readability")
    logger.debug(f"Input text length: {len(text)} characters")

    settings = get_settings()
    return _query_improved_text(
        text,
        _IMPROVE_PROMPT,
        max_retries=settings.ai_summary.max_retries,
        fallback_to_original=settings.ai_summary.fallback_on_error,
    )


def summarize_text(text: str) -> str:
    """
    Summarizes the text using an AI model.

    :param text: The text to summarize.
    :returns: The summarized text.
    """
    logger.info("Generating text summary")
    logger.debug(f"Input text length for summary: {len(text)} characters")

    settings = get_settings()
    return _query_improved_text(
        text,
        _SUMMARIZE_PROMPT,
        max_retries=settings.ai_summary.max_retries,
        fallback_to_original=settings.ai_summary.fallback_on_error,
    )


def generate_image_description(image: Path | Image.Image) -> Optional[str]:
    """
    Generates a description of the slide using an AI model.
    """
    logger.info("Generating slide description")
    settings = get_settings()
    description = _query_image_description(
        image,
        _SLIDE_DESCRIPTION_PROMPT,
        max_retries=settings.ai_image.max_retries,
        fallback_to_none=settings.ai_image.fallback_on_error,
    )
    if description and description.strip().lower() == "none":
        logger.info(
            "Image determined to be irrelevant (logo, etc.), no description generated."
        )
        return None
    return description


def _encode_image(image_path: Path) -> str:
    """
    Encode an image file to base64 string.

    :param image_path: Path to the image file.
    :returns: Base64 encoded image string.
    """
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def _query_image_description(
    image: Path | Image.Image,
    prompt: str,
    max_retries: int = 3,
    fallback_to_none: bool = True,
) -> str:
    """
    Query the LLM API to describe an image with retry logic and graceful degradation.

    :param image: The path to the image file or the image object
    :param prompt: The prompt to use for the AI.
    :param max_retries: Maximum number of retry attempts (default: 3).
    :param fallback_to_none: If True, return "None" on failure instead of raising (default: True).
    :returns: The image description from the API response, or "None" if fallback is enabled.
    :raises Exception: If the API request fails and fallback_to_none is False.
    """
    image_bytes = None
    # Create a deterministic cache key
    if isinstance(image, Image.Image):
        buffered = BytesIO()
        image.save(buffered, format=image.format.upper() if image.format else "JPEG")
        image_bytes = buffered.getvalue()
        key_hash = hashlib.sha256(
            _image_model_name.encode() + image_bytes + prompt.encode()
        ).hexdigest()
    else:
        # For Path objects, use the path string for the key
        key_hash = hashlib.sha256(
            (_image_model_name + str(image) + prompt).encode()
        ).hexdigest()

    cached_response = _get_cached_response(key_hash)
    if cached_response:
        logger.info("Using cached response for image description")
        return cached_response

    last_exception = None

    for attempt in range(max_retries):
        try:
            if attempt > 0:
                # Exponential backoff: wait 1s, 2s, 4s, etc.
                wait_time = 2 ** (attempt - 1)
                logger.info(
                    f"Retrying LLM API call for image (attempt {attempt + 1}/{max_retries}) after {wait_time}s delay"
                )
                time.sleep(wait_time)

            logger.info(
                f"Querying LLM API for image description using model: {_image_model_name} (attempt {attempt + 1}/{max_retries})"
            )

            # Encode the image
            if isinstance(image, Path):
                base64_image = _encode_image(image)
            else:
                if image_bytes is None:
                    raise ValueError(
                        "image_bytes should not be None when image is not a Path"
                    )
                base64_image = base64.b64encode(image_bytes).decode("utf-8")

            # Use LangChain messages with vision
            messages = [
                SystemMessage(content=prompt),
                HumanMessage(
                    content=[
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            },
                        }
                    ]
                ),
            ]

            response = image_model.invoke(messages)
            # Handle response content which can be str or list
            content = response.content  # type: ignore[reportUnknownMemberType]
            output_text = content if isinstance(content, str) else ""

            if not output_text:
                raise ValueError("LLM API returned empty response")

            logger.info("Successfully received image description from LLM API")
            logger.debug(f"Output text length: {len(output_text)} characters")

            _cache_response(key_hash, output_text)
            return output_text

        except Exception as e:
            last_exception = e
            logger.warning(
                f"LLM API call for image failed (attempt {attempt + 1}/{max_retries}): {str(e)}"
            )

            # If this is the last attempt, log the full exception
            if attempt == max_retries - 1:
                logger.error(f"All {max_retries} LLM API attempts for image failed")
                logger.exception("Final API call failed with exception")

    # All retries exhausted
    if fallback_to_none:
        logger.warning(
            f"LLM API for image description failed after {max_retries} attempts. "
            f"Returning 'None' to skip image"
        )
        return "None"
    else:
        logger.error(
            f"LLM API for image description failed after {max_retries} attempts and fallback is disabled"
        )
        raise (
            last_exception
            if last_exception
            else ValueError("LLM API call for image failed")
        )


def _query_improved_text(
    text: str, prompt: str, max_retries: int = 3, fallback_to_original: bool = True
) -> str:
    """
    Query the LLM API to improve the text with retry logic and graceful degradation.

    :param text: The text to improve.
    :param prompt: The prompt to use for the AI.
    :param max_retries: Maximum number of retry attempts (default: 3).
    :param fallback_to_original: If True, return original text on failure instead of raising (default: True).
    :returns: The improved text from the API response, or original text if fallback is enabled.
    :raises Exception: If the API request fails and fallback_to_original is False.
    """
    key_hash = hashlib.sha256((_chat_model_name + text + prompt).encode()).hexdigest()
    cached_response = _get_cached_response(key_hash)
    if cached_response:
        logger.info("Using cached response")
        return cached_response

    last_exception = None

    for attempt in range(max_retries):
        try:
            if attempt > 0:
                # Exponential backoff: wait 1s, 2s, 4s, etc.
                wait_time = 2 ** (attempt - 1)
                logger.info(
                    f"Retrying LLM API call (attempt {attempt + 1}/{max_retries}) after {wait_time}s delay"
                )
                time.sleep(wait_time)

            logger.info(
                f"Querying LLM API using model: {_chat_model_name} (attempt {attempt + 1}/{max_retries})"
            )
            messages = [SystemMessage(content=prompt), HumanMessage(content=text)]

            response = chat_model.invoke(messages)
            # Handle response content which can be str or list
            content = response.content  # type: ignore[reportUnknownMemberType]
            output_text = content if isinstance(content, str) else ""

            if not output_text:
                raise ValueError("LLM API returned empty response")

            logger.info("Successfully received response from LLM API")
            logger.debug(f"Output text length: {len(output_text)} characters")

            _cache_response(key_hash, output_text)
            return output_text

        except Exception as e:
            last_exception = e
            logger.warning(
                f"LLM API call failed (attempt {attempt + 1}/{max_retries}): {str(e)}"
            )

            # If this is the last attempt, log the full exception
            if attempt == max_retries - 1:
                logger.error(f"All {max_retries} LLM API attempts failed")
                logger.exception("Final API call failed with exception")

    # All retries exhausted
    if fallback_to_original:
        logger.warning(
            f"LLM API failed after {max_retries} attempts. "
            f"Falling back to original text (length: {len(text)} characters)"
        )
        return text
    else:
        logger.error(
            f"LLM API failed after {max_retries} attempts and fallback is disabled"
        )
        raise last_exception if last_exception else ValueError("LLM API call failed")
