"""
Module defining a frame filter that only saves frames with significant visual changes.
"""

from typing import Optional, cast

from cv2.typing import MatLike
from skimage.color import rgb2gray
from skimage.metrics import structural_similarity as ssim
from skimage.transform import rescale
from skimage.util import img_as_ubyte

from talk_to_text.frames.frame_filter import Frame, FrameFilter
from talk_to_text.frames.util.extract_mask import Mask, apply_mask, get_mask
from talk_to_text.utils.logging_utils import get_logger

# Create logger for this module
logger = get_logger(__name__)

SIMILARITY_THRESHOLD = 0.96


def _make_near_white_to_white(image: MatLike, threshold: int = 245) -> MatLike:
    """
    Convert near-white pixels in an image to pure white.

    :param image: Input image array.
    :param threshold: Threshold for near-white detection (0-255).
    :returns: Image with near-white pixels converted to white.
    """
    logger.debug(f"Converting near-white pixels to white with threshold: {threshold}")
    image = cast(MatLike, img_as_ubyte(image))  # Convert to uint8 format
    near_white = (image > threshold).all(axis=-1)
    image[near_white] = [255, 255, 255]
    return image


def _downscale_image(image: MatLike, scale_factor: float = 0.1) -> MatLike:
    """
    Downscale an image by a scale factor with anti-aliasing.

    :param image: Input image array.
    :param scale_factor: Scale ratio between 0 and 1.
    :returns: Downscaled image array.
    """
    logger.debug(f"Downscaling image by factor: {scale_factor}")
    return rescale(image, scale=scale_factor, channel_axis=-1, anti_aliasing=True)


def _apply_filtering(
    image: MatLike, scale_factor: float = 0.5, white_threshold: int = 245
) -> MatLike:
    """
    Preprocess image for similarity comparison: whiten, downscale, grayscale.

    :param image: Input RGB image array.
    :param scale_factor: Factor for downscaling before SSIM.
    :param white_threshold: Threshold for near-white pixel conversion.
    :returns: Grayscale downscaled image.
    """
    logger.debug("Applying filtering for similarity comparison")
    image = _make_near_white_to_white(image, white_threshold)
    image = _downscale_image(image, scale_factor)
    image = rgb2gray(image)
    return image


def _compare_images(
    image1: MatLike,
    image2: MatLike,
    scale_factor: float = 0.5,
    white_threshold: int = 245,
) -> float:
    """
    Compute SSIM similarity between two images after preprocessing.

    :param image1: First input image array.
    :param image2: Second input image array.
    :param scale_factor: Downscaling factor for SSIM preprocessing.
    :param white_threshold: Threshold for near-white to white.
    :returns: SSIM similarity value in [0, 1].
    """
    logger.debug("Comparing images for similarity")

    # Apply mask to images
    image1 = _apply_filtering(image1, scale_factor, white_threshold)
    image2 = _apply_filtering(image2, scale_factor, white_threshold)

    # Determine appropriate window size for SSIM based on image dimensions
    min_dim = min(image1.shape)
    # win_size must be odd and smaller than image dimensions, default is 7
    win_size = min(7, min_dim)
    if win_size % 2 == 0:
        win_size -= 1

    logger.debug(f"Using SSIM window size: {win_size}")

    # Calculate SSIM between two images
    data_range = image2.max() - image2.min()  # Define the range of data values

    # ssim returns a float when full=False (default)
    ssim_index = ssim(image1, image2, data_range=data_range, win_size=win_size)

    logger.debug(f"SSIM similarity index: {ssim_index:.4f}")
    return cast(float, ssim_index)


class ChangeFilter(FrameFilter):
    """Filter that keeps frames with significant visual changes from previous frame."""

    def __init__(self, video_path: str) -> None:
        """Initialize the change filter."""
        super().__init__(video_path=video_path)
        self._mask: Mask | None = None
        logger.debug("Initialized ChangeFilter")

    def setup(self) -> bool:
        """Lazily get the mask for the video."""
        if self._mask is None:
            self._mask = get_mask(self.video_path)
        return True

    def keep_frame(self, frame: Frame, next_frame: Optional[Frame] = None) -> bool:
        """
        Decide whether to keep a frame based on similarity to the previous one.

        :param frame: The frame to evaluate
        :param next_frame: The next frame, which is not used in this filter.
        :returns: True if the frame should be kept, False otherwise
        """
        if next_frame is None:
            return True

        frame = apply_mask(frame, self._mask)
        next_frame = apply_mask(next_frame, self._mask)

        ssim_index = _compare_images(frame, next_frame)

        if ssim_index > SIMILARITY_THRESHOLD:
            logger.debug(
                f"Frame filtered out: similarity {ssim_index:.4f} > {SIMILARITY_THRESHOLD}"
            )
            return False

        logger.debug(
            f"Frame kept: similarity {ssim_index:.4f} <= {SIMILARITY_THRESHOLD}"
        )
        return True
