"""Utilities for file and folder management, hashing, and sorting."""

import hashlib
import os
import re

from talk_to_text.utils.config import get_settings


def natural_keys(text: str) -> list[int | str]:
    """
    Split a filename into numeric and non-numeric segments for natural sorting.

    :param text: The text or filename to split.
    :returns: A list of integers and strings representing sorted keys.
    """
    return [
        int(c) if c.isdigit() else c for c in re.split("_", os.path.basename(text))[1]
    ]


def jpgs_in_folder(folder_path: str) -> list[str]:
    """
    List all PNG images in a folder sorted naturally by filename.

    :param folder_path: Path to the directory containing image files.
    :returns: Sorted list of PNG file paths in the folder.
    """
    files = [
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.lower().endswith(".png")
    ]
    return sorted(files, key=natural_keys)


def clean_folder(folder_path: str) -> None:
    """
    Remove all JPG files from a given folder.

    :param folder_path: Path to the directory to clean.
    :returns: None
    """
    for f in os.listdir(folder_path):
        if f.lower().endswith(".jpg"):
            os.remove(os.path.join(folder_path, f))


def get_unused_folder() -> str:
    """
    Create and return a new unused folder path within the data cache directory.

    :returns: Path to the newly created folder.
    """
    folder_name = os.urandom(16).hex()
    settings = get_settings()
    cache_dir = settings.get_abs_path(settings.data_path.path)
    folder_path = os.path.join(cache_dir, folder_name)
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)
        return folder_path
    return get_unused_folder()


def allowed_file(filename: str, extension: str) -> bool:
    """
    Check if a given filename has an allowed extension.

    :param filename: Name of the file to check.
    :param extension: Sequence or set of allowed file extensions (without dot).
    :returns: True if filename has one of the allowed extensions, False otherwise.
    """
    return "." in filename and filename.rsplit(".", 1)[1].lower() in set(extension)


def file_hash(path: str) -> str:
    """
    Compute the MD5 hash of a file's content, truncated to 10 characters.

    :param path: Path to the input file.
    :returns: First 10 hex characters of the MD5 hash.
    :raises FileNotFoundError: If the file does not exist.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")

    # check if absolute path
    if not os.path.isabs(path):
        path = os.path.abspath(get_settings().get_abs_path(path))

    with open(path, "rb") as file:
        return hashlib.md5(file.read(), usedforsecurity=False).hexdigest()[:10]
