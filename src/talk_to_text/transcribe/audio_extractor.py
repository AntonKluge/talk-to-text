"""Module for extracting audio tracks from video files using ffmpeg."""

import os

import ffmpeg


def extract_audio(video_path: str, audio_path: str) -> None:
    """
    Extract the audio track from a video file and save it as WAV.

    :param video_path: Path to the input video file (must end with .mp4).
    :param audio_path: Path to the output audio file (must end with .wav).
    :raises ValueError: If input or output file extensions are not supported.
    :raises OSError: If audio extraction fails.
    :returns: None
    """
    if not video_path.endswith(".mp4"):
        raise ValueError("Only MP4 videos are supported as input.")
    if not audio_path.endswith(".wav"):
        raise ValueError("Only WAV audio files are supported as output.")

    if os.path.exists(audio_path):
        return

    os.makedirs(os.path.dirname(audio_path), exist_ok=True)

    ffmpeg.input(video_path).output(
        audio_path, format="wav", acodec="pcm_s16le", ac=1, ar="16k"
    ).run()


def extract_audio_snippet(
    video_path: str, audio_path: str, start_time: float, end_time: float
) -> None:
    """
    Extract a snippet of audio from a video file and save it as WAV.

    :param video_path: Path to the input video file (must end with .mp4).
    :param audio_path: Path to the output audio file (must end with .wav).
    :param start_time: Start time in seconds.
    :param end_time: End time in seconds.
    :raises ValueError: If input or output file extensions are not supported.
    :raises OSError: If audio extraction fails.
    :returns: None
    """
    if not video_path.endswith(".mp4"):
        raise ValueError("Only MP4 videos are supported as input.")
    if not audio_path.endswith(".wav"):
        raise ValueError("Only WAV audio files are supported as output.")

    if end_time <= start_time:
        raise ValueError("End time must be greater than start time.")

    os.makedirs(os.path.dirname(audio_path), exist_ok=True)

    ffmpeg.input(video_path, ss=start_time, t=end_time - start_time).output(
        audio_path, format="wav", acodec="pcm_s16le", ac=1, ar="16k"
    ).run()
