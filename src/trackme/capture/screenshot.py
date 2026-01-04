"""Screenshot capture for macOS."""

import subprocess
import logging
from pathlib import Path
from PIL import Image

logger = logging.getLogger(__name__)


def capture_screenshot(output_path: Path, max_width: int = 7680) -> bool:
    """
    Capture screenshot using macOS screencapture utility.

    Captures all displays in a single combined image. For multi-monitor setups,
    the image will contain all screens side-by-side.

    Args:
        output_path: Path where the screenshot will be saved
        max_width: Maximum width for compression (default: 7680px for dual 4K monitors)

    Returns:
        True if capture successful, False otherwise
    """
    try:
        # First, try to detect number of displays
        displays = _detect_displays()

        if len(displays) == 1:
            # Single display - use simple capture
            return _capture_single_display(output_path, max_width)
        else:
            # Multiple displays - capture each and combine
            return _capture_multiple_displays(output_path, displays, max_width)

    except Exception as e:
        logger.error(f"Screenshot capture error: {e}")
        return False


def _detect_displays() -> list[int]:
    """
    Detect available displays.

    Returns:
        List of display numbers (1-indexed)
    """
    try:
        # Try to capture display info using system_profiler
        result = subprocess.run(
            ["system_profiler", "SPDisplaysDataType"], capture_output=True, timeout=5, text=True
        )

        # Count "Resolution:" occurrences
        display_count = result.stdout.count("Resolution:")
        return list(range(1, display_count + 1))

    except Exception as e:
        logger.warning(f"Could not detect displays, assuming 1: {e}")
        return [1]


def _capture_single_display(output_path: Path, max_width: int) -> bool:
    """Capture a single display."""
    temp_png = output_path.with_suffix(".temp.png")

    try:
        # Capture using macOS native screencapture
        result = subprocess.run(
            [
                "/usr/sbin/screencapture",
                "-x",  # No sound
                "-C",  # Capture cursor
                str(temp_png),
            ],
            capture_output=True,
            timeout=10,
            text=True,
        )

        if result.returncode != 0:
            logger.error(f"screencapture failed: {result.stderr}")
            return False

        if not temp_png.exists():
            logger.error("Screenshot file not created")
            return False

        # Compress and convert to JPEG
        compress_image(temp_png, output_path, max_width)

        # Clean up temp file
        temp_png.unlink(missing_ok=True)

        return output_path.exists()

    except subprocess.TimeoutExpired:
        logger.error("Screenshot capture timed out")
        return False
    finally:
        temp_png.unlink(missing_ok=True)


def _capture_multiple_displays(output_path: Path, displays: list[int], max_width: int) -> bool:
    """Capture multiple displays and combine them horizontally."""
    temp_files = []

    try:
        # Capture each display
        for display_num in displays:
            temp_png = output_path.parent / f"temp_display_{display_num}.png"
            temp_files.append(temp_png)

            result = subprocess.run(
                [
                    "/usr/sbin/screencapture",
                    "-x",  # No sound
                    "-C",  # Capture cursor
                    "-D",
                    str(display_num),  # Specific display
                    str(temp_png),
                ],
                capture_output=True,
                timeout=10,
                text=True,
            )

            if result.returncode != 0:
                logger.error(f"Failed to capture display {display_num}: {result.stderr}")
                return False

        # Combine images horizontally
        images = [Image.open(f) for f in temp_files]

        # Calculate combined dimensions
        total_width = sum(img.width for img in images)
        max_height = max(img.height for img in images)

        # Create combined image
        combined = Image.new("RGB", (total_width, max_height), (0, 0, 0))

        # Paste images side by side
        x_offset = 0
        for img in images:
            combined.paste(img, (x_offset, 0))
            x_offset += img.width

        # Save combined image to temp file
        temp_combined = output_path.with_suffix(".temp.png")
        combined.save(temp_combined, "PNG")

        # Compress and convert to JPEG
        compress_image(temp_combined, output_path, max_width)

        # Clean up
        temp_combined.unlink(missing_ok=True)
        for img in images:
            img.close()

        logger.info(f"Combined {len(displays)} displays into single screenshot")
        return output_path.exists()

    except Exception as e:
        logger.error(f"Error combining displays: {e}")
        return False
    finally:
        # Clean up all temp files
        for temp_file in temp_files:
            temp_file.unlink(missing_ok=True)


def compress_image(input_path: Path, output_path: Path, max_width: int = 3200) -> None:
    """
    Compress and resize image to reduce file size.

    Args:
        input_path: Source image path
        output_path: Destination image path
        max_width: Maximum width in pixels (3200px accommodates dual/triple monitors)
    """
    try:
        img = Image.open(input_path)

        # Resize if too large
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

        # Convert to RGB if needed (for JPEG)
        if img.mode in ("RGBA", "LA", "P"):
            rgb_img = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            rgb_img.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
            img = rgb_img

        # Save as JPEG with good quality
        img.save(output_path, "JPEG", quality=85, optimize=True)

    except Exception as e:
        logger.error(f"Image compression error: {e}")
        raise


def check_screen_recording_permission() -> bool:
    """
    Check if screen recording permission is granted.

    Returns:
        True if permission granted, False otherwise
    """
    temp_file = Path("/tmp/trackme_permission_test.png")

    try:
        result = subprocess.run(
            ["/usr/sbin/screencapture", "-x", str(temp_file)], capture_output=True, timeout=5
        )

        # Clean up test file
        temp_file.unlink(missing_ok=True)

        return result.returncode == 0

    except Exception:
        temp_file.unlink(missing_ok=True)
        return False
