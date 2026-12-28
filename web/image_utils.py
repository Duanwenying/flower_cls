"""Shared image upload validation helpers."""

import io

from PIL import Image, UnidentifiedImageError


MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000
PIL_FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
    "BMP": "image/bmp",
    "GIF": "image/gif",
}


def read_limited_bytes(file_storage, max_bytes=MAX_IMAGE_BYTES):
    """Read at most max_bytes plus one byte to detect oversized uploads."""
    if not file_storage or not file_storage.filename:
        return None, "上传文件为空"

    image_bytes = file_storage.read(max_bytes + 1)
    if not image_bytes:
        return None, "上传文件为空"
    if len(image_bytes) > max_bytes:
        return (
            None,
            f"图片不能超过 {max_bytes // (1024 * 1024)}MB",
        )
    return image_bytes, None


def inspect_image_bytes(image_bytes, max_pixels=MAX_IMAGE_PIXELS):
    """Validate an image and return its Pillow format, MIME type and size."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as probe:
            image_format = (probe.format or "").upper()
            width, height = probe.size
            if width <= 0 or height <= 0:
                return None, "图片尺寸无效"
            if width * height > max_pixels:
                return (
                    None,
                    "图片分辨率过高，请压缩到 2500 万像素以内",
                )
            probe.verify()
    except (
        Image.DecompressionBombError,
        UnidentifiedImageError,
        OSError,
        ValueError,
    ):
        return None, "上传文件不是有效图片"

    image_mime = PIL_FORMAT_TO_MIME.get(image_format)
    if not image_mime:
        return None, "仅支持 JPG、PNG、WEBP、BMP 或 GIF 图片"

    return (
        {
            "format": image_format,
            "mime": image_mime,
            "width": width,
            "height": height,
        },
        None,
    )


def load_rgb_image(image_bytes, max_pixels=MAX_IMAGE_PIXELS):
    """Validate image bytes and return a decoded RGB Pillow image."""
    metadata, error = inspect_image_bytes(
        image_bytes,
        max_pixels=max_pixels,
    )
    if error:
        return None, error

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            rgb_image = image.convert("RGB")
    except (
        Image.DecompressionBombError,
        UnidentifiedImageError,
        OSError,
        ValueError,
    ):
        return None, "上传文件不是有效图片"

    return rgb_image, None
