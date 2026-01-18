"""Module for converting videos to PDFs, orchestrating frame extraction, transcription, and PDF generation."""

import os
import re
import shutil

from talk_to_text.frames.extract_frames import extract_frames
from talk_to_text.frames.filter import FRAME_FILTERS
from talk_to_text.frames.frame_filter import FrameFilter
from talk_to_text.improve.match_slide_text import match_slides_to_text
from talk_to_text.improve.slide import SlideSet
from talk_to_text.output import OUTPUT_MODES
from talk_to_text.output.output import Output
from talk_to_text.processing import PROCESSORS
from talk_to_text.processing.processor import Processor
from talk_to_text.transcribe import TRANSCRIBERS
from talk_to_text.transcribe.transcriber import Transcriber
from talk_to_text.utils.config import get_settings
from talk_to_text.utils.logging_utils import get_logger
from talk_to_text.utils.util import file_hash


class Conversion:
    """Conversion orchestrates frame extraction, audio transcription, and PDF creation from a video.

    :param user_id: Identifier of the user performing the conversion.
    :param video_path: Path to the input video file.
    :param transcriber: The slug of the transcriber to use.
    :param output_mode: The slug of the output mode to use.
    :param language: The target language for transcription (e.g., 'en', 'es'). If None, auto-detect.
    """

    def __init__(
        self,
        user_id: str,
        video_path: str,
        save_path: str,
        transcriber: str,
        output_mode: str,
        frame_filter: str,
        processor: str | None,
        language: str | None = None,
    ):
        """Initialize a Conversion instance.

        :param user_id: Identifier of the user performing the conversion.
        :param video_path: Path to the source video file.
        :param save_path: Path to the output directory.
        :param transcriber: The slug of the transcriber to use.
        :param output_mode: The slug of the output mode to use.
        :param language: The target language for transcription (e.g., 'en', 'es'). If None, auto-detect.
        """
        # Initialize logger for this instance
        self.logger = get_logger(f"{__name__}.{user_id}")

        self.logger.info(f"Initializing conversion for video: {video_path}")
        self._user_id: str = user_id
        self._video_hash: str = file_hash(video_path)
        self._video_name: str = self.normalized_video_name(os.path.basename(video_path))
        self._old_video_path: str = video_path
        self._old_video_folder: str = os.path.dirname(video_path).split("/")[-1]
        self.language: str | None = language
        self._save_path: str = save_path

        if output_mode not in OUTPUT_MODES:
            self.logger.error(f"Invalid output mode: {output_mode}")
            raise ValueError(f"Invalid output mode: {output_mode}")

        self._output: Output = OUTPUT_MODES[output_mode]
        self._transcriber: Transcriber = TRANSCRIBERS[transcriber]
        self._frame_filter: FrameFilter = FRAME_FILTERS[frame_filter](video_path)
        self._processors: list[Processor] = [PROCESSORS[processor]] if processor else []
        self.logger.debug(f"Using output mode: {output_mode}")
        self.logger.debug(f"Video hash: {self._video_hash}")

    @staticmethod
    def normalized_video_name(video_name: str) -> str:
        """Normalize a video file name into a filesystem-safe identifier.

        :param video_name: Original file name of the video.
        :returns: Normalized name truncated to 20 characters.
        """
        replaced = re.sub(r"\W+", "_", video_name).replace("_mp4", "")
        return replaced[:20]

    def get_number_of_frames(self) -> int:
        """Count the number of PNG frames extracted for the video.

        :returns: Number of frame files in the frames directory.
        """
        frames_dir = self.get_frames_dir()
        if not os.path.exists(frames_dir):
            self.logger.debug(f"Frames directory does not exist: {frames_dir}")
            return 0

        frames = [f for f in os.listdir(frames_dir) if f.endswith(".png")]
        self.logger.debug(f"Found {len(frames)} frames in {frames_dir}")
        return len(frames)

    def _frames_been_generated(self) -> bool:
        """Check whether keyframes have already been generated.

        :returns: True if enough frames exist to skip regeneration.
        """
        if os.path.exists(self.get_frames_dir()):
            frame_count = self.get_number_of_frames()
            self.logger.debug(f"Checking frames: {frame_count} exist")
            return frame_count > 5
        self.logger.debug("Frames directory does not exist")
        return False

    def _video_been_transcribed(self) -> bool:
        """Check if the video has already been transcribed to JSON segments.

        :returns: True if the transcription JSON file exists.
        """
        transcription_path = self.get_transcription_path()
        exists = os.path.exists(transcription_path)
        self.logger.debug(f"Transcription path {transcription_path} exists: {exists}")
        return exists

    def get_final_save_path(self) -> str:
        """Get the final output path for the conversion.

        :returns: Path to the output directory.
        """
        return self._save_path

    def _setup_folder(self) -> None:
        """Create necessary directory structure for video, frames, and transcription."""
        video_dir = os.path.dirname(self.get_video_path())
        frames_dir = os.path.dirname(self.get_frames_dir())
        transcription_dir = os.path.dirname(self.get_transcription_dir())

        self.logger.debug(
            f"Setting up directories: {video_dir}, {frames_dir}, {transcription_dir}"
        )

        os.makedirs(video_dir, exist_ok=True)
        os.makedirs(frames_dir, exist_ok=True)
        os.makedirs(transcription_dir, exist_ok=True)

        self.logger.debug("Directory setup complete")

    def save_output_to_original_video_path(self) -> None:
        """Copy the generated PDF back next to the original video file."""
        source_path = self.get_output_path()
        file_ending = self._output.get_file_ending()
        dest_path = self._old_video_path.replace(".mp4", "." + file_ending)

        self.logger.info(f"Saving {file_ending} from {source_path} to {dest_path}")
        try:
            shutil.copy(source_path, dest_path)
            self.logger.info(f"{file_ending.capitalize()} saved successfully")
        except Exception as e:
            self.logger.error(f"Failed to save {file_ending}: {str(e)}")
            raise

    def process_video(self, delete_old: bool) -> None:
        """Full pipeline for converting a video to a PDF.

        :param delete_old: If True, remove original video after copying to cache.
        :returns: None
        """
        self.logger.info(
            f"Processing video {self._old_video_path}, delete_old={delete_old}"
        )

        # Copy video to cache if needed
        if not os.path.exists(self.get_video_path()):
            self.logger.info("Video not in cache, copying to cache directory")
            self._setup_folder()
            try:
                shutil.copy(
                    get_settings().get_abs_path(self._old_video_path), self.get_video_path()
                )
                self.logger.info("Video copied to cache successfully")
            except Exception as e:
                self.logger.error(f"Failed to copy video to cache: {str(e)}")
                raise
        else:
            self.logger.info(f"Video already in cache at {self.get_video_path()}")

        # Generate frames if needed
        if not self._frames_been_generated():
            self.logger.info("Generating frames")
            self._generate_frames()
        else:
            self.logger.info(f"Using existing frames from {self.get_frames_dir()}")

        # Check if video has been transcribed
        if not self._video_been_transcribed():
            try:
                # Transcribe video
                self._transcriber.transcribe(self)
            except Exception as e:
                self.logger.error(f"Failed to transcribe: {str(e)}")
                raise
        else:
            self.logger.info(
                f"Using existing transcription from {self.get_transcription_path()}"
            )

        # Check if output has been generated
        if not self.output_been_generated():
            file_ending = self._output.get_file_ending()
            self.logger.info(f"Generating {file_ending} output")
            try:
                # Generate output
                self._output.output(self)
                self.logger.info("Output generation successful")
            except Exception as e:
                self.logger.error(f"Output generation failed: {str(e)}")
                raise
        else:
            self.logger.info(f"Using existing output from {self.get_output_path()}")

    def output_been_generated(self) -> bool:
        """Check if the output has already been generated.

        :returns: True if the output file exists.
        """
        output_path = self.get_output_path()
        exists = os.path.exists(output_path)
        self.logger.debug(f"Output path {output_path} exists: {exists}")
        return exists

    def get_slide_set(self) -> SlideSet:
        """Get slides with matched text.

        :returns: List of Slide objects with text matches
        """
        self.logger.info("Matching slides to transcription text")
        try:
            slide_set = match_slides_to_text(
                self.get_frames_dir(), self._transcriber.transcribe(self)
            )
            self.logger.info(
                f"Found {len(slide_set.get_slides())} slides with text matches"
            )
            return slide_set
        except Exception as e:
            self.logger.error(f"Failed to match slides to text: {str(e)}")
            raise

    def _generate_frames(self) -> None:
        """Extract frames from the video file.

        :returns: None
        """
        self.logger.info("Extracting frames from video")
        try:
            extract_frames(
                self.get_video_path(),
                self.get_frames_dir(),
                self._frame_filter,
                self._processors,
            )
            self.logger.info(f"Extracted {self.get_number_of_frames()} frames")
        except Exception as e:
            self.logger.error(f"Failed to extract frames: {str(e)}")
            raise

    def directory_path(self) -> str:
        """Get the base directory path for this conversion.

        :returns: Path to the conversion directory
        """
        return os.path.join(
            get_settings().data_path.path,
            self._user_id,
            self._old_video_folder,
            self._video_name + "_" + self._video_hash,
        )

    def get_video_path(self) -> str:
        """Get the path to the cached video file.

        :returns: Path to video file
        """
        return os.path.join(self.directory_path(), "video.mp4")

    def get_unique_words_path(self) -> str:
        """Get the path to the unique words file.

        :returns: Path to unique words file
        """
        return os.path.join(self.directory_path(), "unique_words.txt")

    def get_frames_dir(self) -> str:
        """Get the directory path for extracted frames.

        :returns: Path to frames directory
        """
        return os.path.join(self.directory_path(), "frames")

    def _get_output_path(self, file_ending: str) -> str:
        """Get the path to the generated output file with the specified extension.

        :param file_ending: File extension for the output
        :returns: Path to output file
        """
        clean_file_ending: str = file_ending.strip().replace(".", "")
        return os.path.join(self.directory_path(), "slides." + clean_file_ending)

    def get_output_path(self) -> str:
        """Get the path to the generated output file.

        :returns: Path to output file
        """
        return self._get_output_path(self._output.get_file_ending())

    def get_transcription_dir(self) -> str:
        """Get the directory path for transcription files.

        :returns: Path to transcription directory
        """
        return os.path.join(self.directory_path(), "transcription")

    def get_transcription_path(self) -> str:
        """Get the path to the JSON transcription file.

        :returns: Path to transcription JSON file
        """
        return os.path.join(
            self.get_transcription_dir(),
            f"{self._transcriber.SLUG}_transcript.json",
        )

    def get_audio_path(self) -> str:
        """Get the path to the audio file.

        :returns: Path to audio file
        """
        return os.path.join(self.get_transcription_dir(), "audio.wav")

    def get_user_id(self) -> str:
        """Get the user ID for this conversion.

        :returns: User ID
        """
        return self._user_id

    def get_video_hash(self) -> str:
        """Get the hash of the video file.

        :returns: Video file hash
        """
        return self._video_hash

    def get_video_name(self) -> str:
        """Get the normalized video name.

        :returns: Normalized video name
        """
        return self._video_name

    def copy_to_output_folder(self, output_path: str) -> None:
        """Copy the output to the output folder.

        :param output_path: Path to the output folder
        :returns: None
        """
        output_file_name = f"{self._video_name}.{self._output.get_file_ending()}"
        shutil.copy(self.get_output_path(), os.path.join(output_path, output_file_name))
        self.logger.info(f"Copied {output_file_name} to {output_path}")
