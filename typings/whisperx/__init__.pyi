from typing import Any, Dict, List, Optional, Union

import numpy as np

class WhisperModel:
    def transcribe(
        self, audio: np.ndarray[Any, Any], batch_size: int
    ) -> Dict[str, Union[List[Dict[str, Any]], str]]: ...

def load_audio(audio_path: str) -> np.ndarray[Any, Any]: ...
def load_model(
    whisper_arch: str,
    device: str,
    compute_type: str,
    language: Optional[str] = None,
    asr_options: Optional[Dict[str, Any]] = None,
) -> WhisperModel: ...
