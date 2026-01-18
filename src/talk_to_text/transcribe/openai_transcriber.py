"""Module for transcribing audio files using OpenAI's Whisper API."""

import os
import tempfile
import wave

from openai import OpenAI

from talk_to_text.transcribe.transcriber import Transcriber, Transcript
from talk_to_text.utils.config import get_settings
from talk_to_text.utils.logging_utils import get_logger

logger = get_logger(__name__)

# Maximum chunk duration in seconds (5 minutes per chunk for ~20MB WAV files)
MAX_CHUNK_DURATION = 300


class OpenAITranscriber(Transcriber):
    """Transcriber using OpenAI's Whisper API for transcription."""

    SLUG = "openai"

    def __init__(self):
        """Initializes the OpenAI client."""
        settings = get_settings()
        base_url = settings.transcription.openai_base_url
        self.model = settings.transcription.openai_model
        self.client = OpenAI(
            api_key=settings.openai.api_key or "not-needed",
            base_url=base_url,
        )

    def _split_audio(self, audio_path: str) -> list[tuple[str, float]]:
        """
        Split audio file into chunks if it's too large.

        :param audio_path: Path to the audio file.
        :returns: List of (chunk_path, start_time) tuples.
        """
        with wave.open(audio_path, "rb") as wav:
            n_channels = wav.getnchannels()
            sampwidth = wav.getsampwidth()
            framerate = wav.getframerate()
            n_frames = wav.getnframes()
            duration = n_frames / framerate

            # If audio is short enough, return as-is
            if duration <= MAX_CHUNK_DURATION:
                return [(audio_path, 0.0)]

            logger.info(
                f"Audio duration is {duration:.1f}s, splitting into "
                f"{int(duration / MAX_CHUNK_DURATION) + 1} chunks"
            )

            chunks = []
            frames_per_chunk = int(MAX_CHUNK_DURATION * framerate)
            chunk_idx = 0
            start_time = 0.0

            while True:
                # Read chunk frames
                frames = wav.readframes(frames_per_chunk)
                if not frames:
                    break

                # Create temporary file for chunk
                chunk_file = tempfile.NamedTemporaryFile(
                    suffix=".wav", delete=False, prefix=f"chunk_{chunk_idx:04d}_"
                )
                chunk_path = chunk_file.name
                chunk_file.close()

                # Write chunk to file
                with wave.open(chunk_path, "wb") as chunk_wav:
                    chunk_wav.setnchannels(n_channels)
                    chunk_wav.setsampwidth(sampwidth)
                    chunk_wav.setframerate(framerate)
                    chunk_wav.writeframes(frames)

                chunks.append((chunk_path, start_time))
                start_time += MAX_CHUNK_DURATION
                chunk_idx += 1

            return chunks

    def _transcribe(
        self, audio_path: str, unique_words: list[str], language: str | None = None
    ) -> Transcript:
        """
        Transcribe audio file using OpenAI's Whisper API.

        :param audio_path: Path to the audio file to transcribe.
        :param unique_words: List of unique words to guide transcription.
        :param language: Language code for transcription.
        :returns: List of (start, end, text) tuples representing the transcript.
        """
        chunks = self._split_audio(audio_path)
        transcripts: Transcript = []

        try:
            for i, (chunk_path, start_time) in enumerate(chunks):
                logger.info(f"Transcribing chunk {i + 1}/{len(chunks)} (start: {start_time:.1f}s)")

                with open(chunk_path, "rb") as audio_file:
                    response = self.client.audio.transcriptions.create(
                        model=self.model,
                        file=audio_file,
                        response_format="text",
                    )

                # Add chunk transcript with adjusted start time
                if response.strip():
                    end_time = start_time + MAX_CHUNK_DURATION
                    transcripts.append((start_time, end_time, response.strip()))

        finally:
            # Clean up temporary chunk files
            for chunk_path, _ in chunks:
                if chunk_path != audio_path and os.path.exists(chunk_path):
                    os.unlink(chunk_path)

        # Return combined transcripts or single empty segment
        if not transcripts:
            return [(0.0, 0.0, "")]

        return transcripts
