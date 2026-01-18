"""Local Whisper transcriber using faster-whisper."""

from __future__ import annotations

import gc
import torch
from faster_whisper import WhisperModel

from talk_to_text.transcribe.transcriber import Transcriber, Transcript
from talk_to_text.utils.config import get_settings
from talk_to_text.utils.logging_utils import get_logger

logger = get_logger(__name__)

# Enable TF32 for potential performance gains on compatible hardware
if torch.cuda.is_available():
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True

_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
_COMPUTE = "float16" if _DEVICE == "cuda" else "int8"


class WhisperTranscriber(Transcriber):
    """Local transcription using faster-whisper (CTranslate2-based Whisper)."""

    SLUG = "whisper"

    def __init__(self) -> None:
        self._model: WhisperModel | None = None

    @property
    def _model_name(self) -> str:
        """Get the whisper model name from settings."""
        return get_settings().transcription.whisper_model

    @property
    def _batch_size(self) -> int:
        """Get the batch size from settings."""
        return get_settings().transcription.batch_size

    def _get_model(self) -> WhisperModel:
        """Load or return cached WhisperModel."""
        if self._model is None:
            logger.info(f"Loading Whisper model: {self._model_name}")
            self._model = WhisperModel(
                self._model_name,
                device=_DEVICE,
                compute_type=_COMPUTE,
            )
        return self._model

    def _transcribe(
        self,
        audio_path: str,
        unique_words: list[str],
        language: str | None = None,
    ) -> Transcript:
        prompt = (
            f"Use punctuation like .,!? where natural and form short sentences. "
            f"Unique words in the speech are: {', '.join(unique_words)}"
            if unique_words
            else None
        )

        model = self._get_model()

        logger.info(f"Transcribing {audio_path} with faster-whisper")
        segments_iter, info = model.transcribe(
            audio_path,
            language=language,
            initial_prompt=prompt,
            condition_on_previous_text=False,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )

        logger.info(f"Detected language: {info.language} (probability: {info.language_probability:.2f})")

        transcript: Transcript = []
        for segment in segments_iter:
            transcript.append((segment.start, segment.end, segment.text.strip()))

        logger.info(f"Transcription complete: {len(transcript)} segments")

        # Clean up GPU memory
        gc.collect()
        if _DEVICE == "cuda":
            torch.cuda.empty_cache()

        return transcript
