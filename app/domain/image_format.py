from enum import StrEnum

_HEIF_BRANDS = frozenset({b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1", b"heim", b"heis"})

_EXTENSIONS = {
    "jpeg": "jpg",
    "png": "png",
    "webp": "webp",
    "cr2": "cr2",
    "heif": "heic",
}

_CONTENT_TYPES = {
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "cr2": "image/x-canon-cr2",
    "heif": "image/heif",
}

_ALLOWED_DESCRIPTION = "jpg/jpeg/png/webp/cr2/heif"


class UnsupportedImageFormatError(ValueError):
    """Raised when uploaded bytes are not an allowed image format."""


class ImageTooLargeError(ValueError):
    """Raised when an uploaded file exceeds the configured size limit."""


class ImageFormat(StrEnum):
    JPEG = "jpeg"
    PNG = "png"
    WEBP = "webp"
    CR2 = "cr2"
    HEIF = "heif"

    @property
    def extension(self) -> str:
        return _EXTENSIONS[self.value]

    @property
    def content_type(self) -> str:
        return _CONTENT_TYPES[self.value]


_EXTENSION_FORMATS = {
    "jpg": ImageFormat.JPEG,
    "jpeg": ImageFormat.JPEG,
    "png": ImageFormat.PNG,
    "webp": ImageFormat.WEBP,
    "cr2": ImageFormat.CR2,
    "heic": ImageFormat.HEIF,
    "heif": ImageFormat.HEIF,
}


def format_from_filename(filename: str) -> ImageFormat | None:
    """Return the allowed image format implied by a filename extension."""
    if "." not in filename:
        return None
    extension = filename.rsplit(".", 1)[-1].lower()
    return _EXTENSION_FORMATS.get(extension)


def detect_image_format(content: bytes) -> ImageFormat | None:
    """Detect the image format from its magic bytes, or return None if unsupported."""
    if content.startswith(b"\xff\xd8\xff"):
        return ImageFormat.JPEG
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ImageFormat.PNG
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ImageFormat.WEBP
    if len(content) >= 10 and content[:4] == b"II*\x00" and content[8:10] == b"CR":
        return ImageFormat.CR2
    if len(content) >= 12 and content[4:8] == b"ftyp" and content[8:12] in _HEIF_BRANDS:
        return ImageFormat.HEIF
    return None


def validate_upload(content: bytes, max_upload_bytes: int) -> ImageFormat:
    """Validate uploaded bytes against size and format rules."""
    if len(content) > max_upload_bytes:
        limit_mb = max_upload_bytes // (1024 * 1024)
        raise ImageTooLargeError(f"文件大小超过限制（最大 {limit_mb}MB）")
    image_format = detect_image_format(content)
    if image_format is None:
        raise UnsupportedImageFormatError(f"不支持的图片格式，仅支持 {_ALLOWED_DESCRIPTION}")
    return image_format
