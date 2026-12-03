"""Image I/O utilities with EXIF scrubbing."""
import base64
import io
import cv2
import numpy as np
from PIL import Image


def read_image_bgr(data: bytes) -> np.ndarray:
    """Decode bytes -> BGR array. Applies EXIF rotation (phone photos), then drops all metadata."""
    from PIL import ImageOps

    pil_img = Image.open(io.BytesIO(data))
    pil_img.draft("RGB", (1280, 1280))  # JPEG: decode at reduced size -> far less RAM on small free hosts
    pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
    pil_img.thumbnail((1280, 1280))  # pipeline works at <=1024px anyway  # pixels now match what the user sees
    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)


def encode_png_base64(img: np.ndarray) -> str:
    """
    Encode numpy array as base64 PNG data URI.
    Expects RGBA or grayscale image.
    """
    # Encode as PNG
    success, buffer = cv2.imencode(".png", img)
    if not success:
        raise ValueError("Failed to encode image as PNG")

    # Convert to base64
    b64_str = base64.b64encode(buffer).decode("utf-8")
    return f"data:image/png;base64,{b64_str}"


def resize_max(img: np.ndarray, max_size: int) -> np.ndarray:
    """Resize image so largest dimension is max_size, maintaining aspect ratio."""
    h, w = img.shape[:2]
    if max(h, w) <= max_size:
        return img

    scale = max_size / max(h, w)
    new_w = int(w * scale)
    new_h = int(h * scale)
    return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
