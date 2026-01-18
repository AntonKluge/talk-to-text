import math
from dataclasses import dataclass
from typing import Any, Optional, TypeAlias, cast

import cv2
import pytesseract
from cv2.typing import MatLike
from pytesseract import Output

from talk_to_text.utils.logging_utils import get_logger

logger = get_logger(__name__)

MIN_CLUSTER_LENGTH = 5

Location: TypeAlias = tuple[int, int, int, int]


@dataclass(frozen=True)
class Cluster:
    location: Location
    numbers: list[int]
    indices: list[int]


@dataclass(frozen=True)
class FinalCluster:
    location: Location
    numbers: list[int]
    spread: int


def _at_all_increasing(numbers: list[int], threshold: float = 0.5) -> bool:
    """
    A list of numbers is at all increasing if each number is greater than the previous number.
    """
    if len(numbers) < 2:
        return True

    increasing_count = 0
    for i in range(1, len(numbers)):
        if numbers[i] > numbers[i - 1]:
            increasing_count += 1

    ratio = increasing_count / (len(numbers) - 1)
    return ratio >= threshold


def _somewhat_monotinic_increasing(numbers: list[int], threshold: float = 0.8) -> bool:
    """
    A list of numbers is somewhat monotonic if at least threshold % of the numbers are
    increasing, i.e. >= then the previous number.
    """
    if len(numbers) < 2:
        return True

    increasing_count = 0
    for i in range(1, len(numbers)):
        if numbers[i] >= numbers[i - 1]:
            increasing_count += 1

    num_comparisons = len(numbers) - 1
    if num_comparisons == 0:
        return True

    ratio = increasing_count / num_comparisons
    return ratio >= threshold


def _cluster_numbers(
    numbers: list[tuple[int, Location]], cluster_tol: int = 30
) -> list[Cluster]:
    """
    Clusters the numbers by their locations, and returns the cluster middlepoints with their respecitve numbers,
    while keeping the original order of the numbers.

    :param numbers: List of numbers and their locations
    :param cluster_tol: Tolerance for clustering numbers. A number is added to a cluster if it is at most tol away from the averaged center of all numbers already in the cluster.
    :return: List of clusters, each containing the bounding box of the cluster, the numbers in it, and the original indices of the numbers.
    """
    if not numbers:
        return []

    def _get_center(location: Location) -> tuple[float, float]:
        x1, y1, x2, y2 = location
        return (x1 + x2) / 2, (y1 + y2) / 2

    # Intermediate cluster format: list of (number, location, original_index)
    clusters_in_progress: list[list[tuple[int, Location, int]]] = []

    for i, (num, loc) in enumerate(numbers):

        found_cluster = False
        for cluster in clusters_in_progress:
            # Calculate average center of the cluster
            center_x_sum = sum(_get_center(c_loc)[0] for _, c_loc, _ in cluster)
            center_y_sum = sum(_get_center(c_loc)[1] for _, c_loc, _ in cluster)
            avg_center_x = center_x_sum / len(cluster)
            avg_center_y = center_y_sum / len(cluster)

            # Calculate distance to current number's center
            num_center_x, num_center_y = _get_center(loc)
            distance = math.sqrt(
                (num_center_x - avg_center_x) ** 2 + (num_center_y - avg_center_y) ** 2
            )

            if distance < cluster_tol:
                cluster.append((num, loc, i))
                found_cluster = True
                break  # Add to first matching cluster and move to next number

        if not found_cluster:
            # Create a new cluster if no suitable one is found
            clusters_in_progress.append([(num, loc, i)])

    final_clusters: list[Cluster] = []
    for cluster_group in clusters_in_progress:
        if not cluster_group:
            continue

        cluster_numbers_list = [c[0] for c in cluster_group]
        original_indices = [c[2] for c in cluster_group]

        # Calculate bounding box for the entire cluster
        min_x1 = min(c[1][0] for c in cluster_group)
        min_y1 = min(c[1][1] for c in cluster_group)
        max_x2 = max(c[1][2] for c in cluster_group)
        max_y2 = max(c[1][3] for c in cluster_group)

        cluster_location = (min_x1, min_y1, max_x2, max_y2)
        final_clusters.append(
            Cluster(
                location=cluster_location,
                numbers=cluster_numbers_list,
                indices=original_indices,
            )
        )

    return final_clusters


def _preprocess_frame(frame: MatLike) -> MatLike:
    """Upsamples, grayscales, and applies CLAHE to a frame."""
    h_orig, w_orig = frame.shape[:2]
    up = cv2.resize(frame, (w_orig * 2, h_orig * 2), interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(up, cv2.COLOR_BGR2GRAY)
    proc = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)
    return proc


def _ocr_numbers_on_frame(
    frame: MatLike,
    *,
    tess_config: str = "-c tessedit_char_whitelist=0123456789",
    slice_ratio: float = 0.10,  # height of each slice as % of frame
    step_ratio: float = 0.05,  # vertical stride between slices
    dedup_tol: int = 3,  # pixel tolerance when collapsing duplicates
    min_confidence: int = 80,
) -> list[tuple[int, Location]]:
    """
    Extracts numeric strings from a single video frame using overlapping
    horizontal slices to avoid boundary loss.
    """
    proc_frame = _preprocess_frame(frame)

    # Slice parameters
    h_proc = proc_frame.shape[0]
    slice_h = int(h_proc * slice_ratio)
    step = int(h_proc * step_ratio)
    y_starts = range(0, h_proc - slice_h + 1, step)

    results: list[tuple[int, Location]] = []
    seen: list[tuple[str, int, int]] = []

    for y0 in y_starts:
        crop = proc_frame[y0 : y0 + slice_h, :]

        d_raw: Any = pytesseract.image_to_data(  # type: ignore
            crop, config=tess_config, output_type=Output.DICT
        )

        if not isinstance(d_raw, dict):
            logger.warning(
                f"pytesseract.image_to_data did not return a dict for crop at y0={y0}."
            )
            continue

        d = cast(dict[str, list[Any]], d_raw)

        required_keys = ["text", "left", "top", "width", "height", "conf"]
        if not all(key in d for key in required_keys):
            logger.warning(
                f"One or more required keys missing in tesseract output for crop at y0={y0}. Skipping crop."
            )
            continue

        num_words = len(d["text"])
        for i in range(num_words):
            try:
                confidence = int(d["conf"][i])
                if confidence < min_confidence:
                    continue

                text = d["text"][i].strip()
                if not text.isdigit():
                    continue

                # We have a numeric word
                (x, y, w, h) = (
                    d["left"][i],
                    d["top"][i],
                    d["width"][i],
                    d["height"][i],
                )

                # Global coordinates
                gx1, gy1 = x, y + y0
                gx2, gy2 = x + w, y + h + y0

                xc, yc = gx1 + w // 2, gy1 + h // 2

                if any(
                    text == seen_text
                    and abs(xc - seen_xc) <= dedup_tol
                    and abs(yc - seen_yc) <= dedup_tol
                    for seen_text, seen_xc, seen_yc in seen
                ):
                    continue

                seen.append((text, xc, yc))
                number = int(text)
                current_location: Location = (gx1, gy1, gx2, gy2)
                results.append((number, current_location))
            except (ValueError, IndexError):
                logger.warning(
                    f"Error processing item at index {i} for crop y0={y0}. Skipping."
                )
                continue

    return results


def _get_video_length(video_path: str) -> float:
    cap = cv2.VideoCapture(video_path)
    return cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)


def find_page_number_location(
    video_path: str, samples: int = 20, min_frame_spread: int = 3
) -> Optional[Location]:

    video_length = _get_video_length(video_path)
    if video_length == 0 or samples <= 0:
        return None
    step_size = video_length / samples

    # --- 1. Sample frames and run OCR ---
    all_numbers: list[tuple[int, Location, int]] = []

    cap = cv2.VideoCapture(video_path)
    for i in range(samples):
        time_sec = i * step_size
        cap.set(cv2.CAP_PROP_POS_MSEC, time_sec * 1000)
        ok, frame = cap.read()
        if not ok:
            continue

        new_numbers = _ocr_numbers_on_frame(frame, min_confidence=0)
        all_numbers.extend([(n, loc, i) for n, loc in new_numbers])
    cap.release()

    if not all_numbers:
        return None

    # Cluster the found numbers
    numbers_to_cluster = [(n, loc) for n, loc, _ in all_numbers]
    clusters = _cluster_numbers(numbers_to_cluster)

    # Filter 3a: Monotonically increasing
    monotonic_clusters = [
        cluster
        for cluster in clusters
        if _somewhat_monotinic_increasing(cluster.numbers)
    ]

    # Filter 3b: At all increasing (to avoid year numbers and similar)
    at_all_increasing_clusters = [
        cluster for cluster in monotonic_clusters if _at_all_increasing(cluster.numbers)
    ]

    # Filter 3c: Frame spread
    # Keep track of the spread (number of unique frames) for each cluster
    spread_clusters: list[FinalCluster] = []
    for cluster in at_all_increasing_clusters:
        frame_indices = {all_numbers[i][2] for i in cluster.indices}
        spread = len(frame_indices)
        if spread >= min_frame_spread:
            spread_clusters.append(
                FinalCluster(
                    location=cluster.location, numbers=cluster.numbers, spread=spread
                )
            )

    # Filter 3d: Minimum length
    final_clusters = [c for c in spread_clusters if len(c.numbers) > MIN_CLUSTER_LENGTH]

    if len(final_clusters) == 0:
        return None

    # Choose the one with the highest frame spread
    best_cluster = sorted(final_clusters, key=lambda x: x.spread)[-1]

    logger.info(
        f"Identified page number cluster (spread={best_cluster.spread}): {best_cluster.numbers}"
    )
    return best_cluster.location
