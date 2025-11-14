import tempfile
import os
from pathlib import Path
from typing import BinaryIO

from app.core.logging_config import get_logger

logger = get_logger(__name__)


def save_upload_file_tmp(upload_file: BinaryIO, suffix: str = ".csv") -> Path:
    """
    Save an uploaded file to a temporary location.

    Args:
        upload_file: File-like object to save
        suffix: File suffix/extension

    Returns:
        Path to saved temporary file

    Raises:
        IOError: If file cannot be saved
    """
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            tmp_file.write(upload_file.read())
            tmp_path = Path(tmp_file.name)

        logger.debug(f"Saved upload to temporary file: {tmp_path}")
        return tmp_path

    except Exception as e:
        logger.error(f"Error saving upload file: {str(e)}", exc_info=True)
        raise IOError(f"Failed to save upload file: {str(e)}")


def cleanup_temp_file(file_path: Path) -> None:
    """
    Safely delete a temporary file.

    Args:
        file_path: Path to file to delete
    """
    try:
        if file_path.exists():
            os.unlink(file_path)
            logger.debug(f"Cleaned up temporary file: {file_path}")
    except Exception as e:
        logger.warning(f"Could not delete temporary file {file_path}: {str(e)}")


def ensure_directory_exists(directory: Path) -> None:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        directory: Path to directory
    """
    try:
        directory.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Ensured directory exists: {directory}")
    except Exception as e:
        logger.error(f"Could not create directory {directory}: {str(e)}", exc_info=True)
        raise IOError(f"Failed to create directory: {str(e)}")
