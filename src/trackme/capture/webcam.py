"""Webcam capture for macOS."""

import cv2
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class WebcamCapture:
    """Handles webcam photo capture."""

    def __init__(self):
        self.camera = None

    def capture(self, output_path: Path) -> bool:
        """
        Capture single frame from webcam.

        Args:
            output_path: Path where the photo will be saved

        Returns:
            True if capture successful, False otherwise
        """
        cap = None
        try:
            # Initialize camera (0 = default camera)
            cap = cv2.VideoCapture(0)

            if not cap.isOpened():
                logger.error("Failed to open camera")
                return False

            # Read frame
            ret, frame = cap.read()

            if not ret or frame is None:
                logger.error("Failed to read frame from camera")
                return False

            # Save as JPEG
            cv2.imwrite(str(output_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])

            return output_path.exists()

        except Exception as e:
            logger.error(f"Webcam capture error: {e}")
            return False

        finally:
            if cap is not None:
                cap.release()

    def __del__(self):
        """Cleanup camera resources."""
        if self.camera is not None:
            self.camera.release()


def check_camera_permission() -> bool:
    """
    Check if camera access permission is granted.

    Returns:
        True if permission granted, False otherwise
    """
    try:
        cap = cv2.VideoCapture(0)
        has_permission = cap.isOpened()
        cap.release()
        return has_permission
    except Exception:
        return False


def capture_webcam_photo(output_path: Path) -> bool:
    """
    Convenience function to capture a single webcam photo.

    Args:
        output_path: Path where the photo will be saved

    Returns:
        True if capture successful, False otherwise
    """
    webcam = WebcamCapture()
    return webcam.capture(output_path)
