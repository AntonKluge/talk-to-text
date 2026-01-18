"""Module for extracting and recognizing text from slide images.

Provides OCR, language detection, and uncommon word filtering utilities.
"""

import os

import pytesseract
import spacy
from langdetect import detect
from PIL import Image
from pytesseract import TesseractNotFoundError

from talk_to_text.utils.logging_utils import get_logger

# Create a logger for this module
logger = get_logger(__name__)

# Load spacy models for English and German
nlp_en = spacy.load("en_core_web_sm")
nlp_de = spacy.load("de_core_news_sm")


def load_word_list(filename: str) -> set[str]:
    """
    Load a word list from a text file.

    :param filename: Path to a file containing one word per line.
    :returns: Set of lowercase words loaded from the file.
    """
    with open(filename, "r", encoding="utf-8") as f:
        words = {line.strip().lower() for line in f}
    return words


english_words = load_word_list("./words/english_top_5000.txt")
german_words = load_word_list("./words/german_top_5000.txt")


def get_pdf_text(slide_dir: str) -> list[tuple[int, str]]:
    """
    Get recognized text from slide images in a directory.

    :param slide_dir: Directory containing slide PNG images.
    :returns: List of tuples (slide_index, text) for each slide.
    """
    slides: list[tuple[int, str]] = []
    for file in os.listdir(slide_dir):
        if file.lower().endswith(".png"):
            image_path = os.path.join(slide_dir, file)
            slides_number = int(os.path.basename(file).split("_")[1])
            text = get_text_from_image(image_path)
            slides.append((slides_number, text))
    return slides


def get_text_from_image(image_path: str) -> str:
    """
    Extract text from an image file using OCR.

    :param image_path: Path to the image file.
    :returns: Extracted text as a string.
    :raises FileNotFoundError: If the image file does not exist.
    :raises pytesseract.TesseractNotFoundError: If Tesseract executable is not found.
    """
    try:
        img = Image.open(image_path)
        result = pytesseract.image_to_string(img)

        # Handle different return types from pytesseract
        if isinstance(result, str):
            return result
        elif isinstance(result, bytes):
            return result.decode("utf-8")
        elif isinstance(result, dict):  # pyright: ignore [reportUnnecessaryIsInstance]
            return str(result.get("text", ""))
        else:
            return str(result)
    except FileNotFoundError:
        logger.error(f"Image file not found: {image_path}")
        return ""
    except TesseractNotFoundError:
        logger.error(
            "Tesseract OCR not found. Please install it and make sure it's in your PATH."
        )
        return ""
    except Exception as e:
        logger.error(f"Error processing image: {e}")
        return ""


def detect_language(text: str) -> str | None:
    """
    Detect the language of the given text.

    :param text: Input string to detect language for.
    :returns: "english", "german", or None if detection fails.
    """
    try:
        lang = detect(text)
        if lang == "en":
            return "english"
        if lang == "de":
            return "german"
        return None
    except Exception as e:
        logger.error(f"Error: {e}")
        return None


def find_uncommon_words(text: str) -> list[str]:
    """
    Find words in text that are uncommon based on loaded dictionaries.

    :param text: Text to analyze for uncommon words.
    :returns: List of uncommon words found in the text.
    """
    lang = detect_language(text)
    if lang == "english":
        nlp = nlp_en
        word_set = english_words
    elif lang == "german":
        nlp = nlp_de
        word_set = german_words
    else:
        return []

    doc = nlp(text)
    uncommon_words: list[str] = []
    for token in doc:
        if token.is_alpha:
            lemma = token.lemma_.lower()
            if lemma not in word_set:
                uncommon_words.append(token.text)
    return uncommon_words


def get_unique_words(slide_dir: str) -> list[str]:
    """
    Get sorted unique uncommon words from all slide texts.

    :param slide_dir: Directory of slide images.
    :returns: Sorted list of unique uncommon words.
    """
    slides = get_pdf_text(slide_dir)
    combined_text = " ".join(text for _, text in slides)
    return _sorted_unique_lower(find_uncommon_words(combined_text))


def _sorted_unique_lower(words: list[str]) -> list[str]:
    """
    Return a sorted list of unique lowercase words.

    :param words: List of words to process.
    :returns: Sorted unique lowercase word list.
    """
    return sorted(set(word.lower() for word in words))
