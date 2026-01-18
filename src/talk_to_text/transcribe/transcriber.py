import json
import logging
import os
from abc import ABC, abstractmethod
from typing import (
    TYPE_CHECKING,
    Any,
    List,
    Tuple,
    TypeAlias,
    TypeGuard,
    Union,
    cast,
)

from talk_to_text.output.utils.get_pdf_text import get_unique_words
from talk_to_text.transcribe.audio_extractor import extract_audio

if TYPE_CHECKING:
    from talk_to_text.conversion import Conversion

Transcript: TypeAlias = list[tuple[float, float, str]]

logger = logging.getLogger(__name__)


def is_list_or_tuple(val: Any) -> TypeGuard[Union[List[Any], Tuple[Any, ...]]]:
    """Check if a value is a list or a tuple."""
    return isinstance(val, (list, tuple))


class Transcriber(ABC):
    """Abstract base class for audio transcription services."""

    SLUG = ""

    def transcribe(self, conversion: "Conversion") -> Transcript:
        """
        Transcribe an audio file and return a list of segments.

        :param conversion: Conversion object containing paths and metadata
        :returns: List of (start, end, text) tuples representing the transcript
        """

        audio_path = conversion.get_audio_path()
        transcript_path = conversion.get_transcription_path()

        # Check if transcript exists
        if os.path.exists(transcript_path):
            transcript = Transcriber._load_transcript(transcript_path)
            if transcript:
                return transcript

        # Extract audio if not already done
        if not os.path.exists(audio_path):
            extract_audio(conversion.get_video_path(), audio_path)

        if not os.path.exists(conversion.get_unique_words_path()):
            # Extract unique words from conversion
            unique_words = get_unique_words(conversion.get_frames_dir())
            with open(conversion.get_unique_words_path(), "w") as f:
                f.write("\n".join(unique_words))
        else:
            with open(conversion.get_unique_words_path(), "r") as f:
                unique_words = f.read().splitlines()

        # Perform actual transcription
        transcript = self._transcribe(
            audio_path, unique_words or [], conversion.language
        )
        transcript = self._process_transcript(transcript)

        # Store transcript
        Transcriber._store_transcript(transcript_path, transcript)

        logger.info(f"Transcribed {audio_path} in {transcript_path}")
        logger.info(f"Transcript: {transcript}")

        return transcript

    @abstractmethod
    def _transcribe(
        self, audio_path: str, unique_words: list[str], language: str | None = None
    ) -> Transcript:
        """
        Internal method to perform the actual transcription.
        To be implemented by subclasses.

        :param audio_path: Path to the audio file to transcribe.
        :param unique_words: List of unique words to guide transcription.
        :param language: The target language for transcription (e.g., 'en', 'es'). If None, auto-detect.
        :returns: List of (start, end, text) tuples representing the transcript.
        """
        pass

    @staticmethod
    def _load_transcript(path: str) -> Transcript | None:
        """
        Load cached transcript JSON if available and valid.

        :param path: Path to the transcript JSON file.
        :returns: Transcript list or None if file missing or invalid.
        """
        if not os.path.exists(path):
            return None

        with open(path, "r", encoding="utf-8") as f:
            try:
                loaded_data: Any = json.load(f)
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON in transcript file: {path}")
                return None

            if not isinstance(loaded_data, list):
                logger.warning(f"Transcript file {path} does not contain a list.")
                return None

            # Validate the structure of the loaded data
            transcript: Transcript = []
            loaded_list = cast(list[Any], loaded_data)
            for item in loaded_list:
                if not is_list_or_tuple(item):
                    logger.warning(
                        f"Invalid item format in transcript file {path}: {item}"
                    )
                    return None

                if len(item) != 3:
                    logger.warning(
                        f"Invalid item length in transcript file {path}: {item}"
                    )
                    return None

                if (
                    isinstance(item[0], (int, float))
                    and isinstance(item[1], (int, float))
                    and isinstance(item[2], str)
                ):
                    transcript.append((float(item[0]), float(item[1]), str(item[2])))
                else:
                    logger.warning(
                        f"Invalid item types in transcript file {path}: {item}"
                    )
                    return None
            return transcript

    @staticmethod
    def _store_transcript(store_path: str, transcript: Transcript) -> None:
        """
        Store transcript list to a JSON file, creating directories as needed.

        :param store_path: Path where to write the JSON transcript.
        :param transcript: List of (start, end, text) tuples to store.
        :returns: None
        """
        os.makedirs(os.path.dirname(store_path), exist_ok=True)
        with open(store_path, "w", encoding="utf-8") as f:
            json.dump(transcript, f)

    @staticmethod
    def _split_sentences(transcript: Transcript) -> Transcript:
        """
        Split transcript segments into sentence-level segments with adjusted timing.

        :param transcript: List of (start, end, text) tuples.
        :returns: List of sentence-level (start, end, text) tuples.
        """
        result: Transcript = []
        for start, end, text in transcript:
            if not text:
                continue

            # Identify sentence boundaries by punctuation
            sentences: list[str] = []
            sentence_start_idx = 0
            for i, ch in enumerate(text):
                if ch in ".!?":  # found sentence end
                    sentence_text = text[sentence_start_idx : i + 1]
                    if sentence_text:
                        sentences.append(sentence_text)
                    sentence_start_idx = i + 1

            # If leftover text doesn't end in punctuation, still treat as final sentence
            if sentence_start_idx < len(text):
                leftover = text[sentence_start_idx:]
                if leftover:
                    sentences.append(leftover)

            # Compute proportional times based on character length
            total_length = len(text)
            total_duration = end - start
            current_start = start

            for sentence in sentences:
                sentence_len = len(sentence)
                # Proportion of total time for this sentence
                proportion = sentence_len / total_length
                sentence_end = current_start + proportion * total_duration
                result.append((current_start, sentence_end, sentence))
                current_start = sentence_end

        return result

    @staticmethod
    def _combine_sentences(transcript: Transcript) -> Transcript:
        """
        Combine sequential transcript segments into complete sentences.

        :param transcript: List of partial sentence segments.
        :returns: List of combined (start, end, text) tuples.
        """
        new_transcript: Transcript = []
        current_text: str = ""
        current_start: float = 0.0
        current_end: float = 0.0

        for start, end, content in transcript:
            if not current_text:  # start of a new sentence
                current_start = start

            current_text += content
            current_end = end

            # Check if the last character ends the sentence
            if current_text.strip() and current_text.strip()[-1] in ".!?":
                # Sentence completed
                new_transcript.append(
                    (current_start, current_end, current_text.strip())
                )
                current_text = ""
                current_start = 0.0
                current_end = 0.0

        # If there's leftover text not ending in punctuation, still append it
        if current_text:
            new_transcript.append((current_start, current_end, current_text.strip()))

        return new_transcript

    @staticmethod
    def _process_transcript(transcript: Transcript) -> Transcript:
        """
        Process a transcript by splitting and then combining sentences.

        :param transcript: Raw transcript from transcription engine.
        :returns: Processed transcript with proper sentence boundaries.
        """
        transcript = Transcriber._split_sentences(transcript)
        return Transcriber._combine_sentences(transcript)
