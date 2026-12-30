"""Backend input validators for URLs, uploaded images, colors, and slugs."""
import os
import re
import uuid
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import ValidationError

from .constants import DEFAULT_SECTION_ORDER

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_IMAGE_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
HEX_COLOR_RE = re.compile(r'^#[0-9a-fA-F]{6}$')
DOMAIN_RE = re.compile(r'^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$')


def validate_safe_url(value: str) -> str:
    """Allow only empty strings or http/https URLs (blocks javascript:, data:, etc.)."""
    cleaned = (value or '').strip()
    if not cleaned:
        return ''
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ('http', 'https') or not parsed.netloc:
        raise ValidationError('Please enter a valid URL starting with http:// or https://.')
    return cleaned


def validate_hex_color(value: str) -> str:
    cleaned = (value or '').strip()
    if not cleaned:
        return ''
    if not HEX_COLOR_RE.match(cleaned):
        raise ValidationError('Color must be a 6-digit hex code like #4f46e5.')
    return cleaned.lower()


def validate_custom_domain(value: str) -> str:
    cleaned = (value or '').strip().lower()
    if not cleaned:
        return ''
    if not DOMAIN_RE.match(cleaned):
        raise ValidationError('Enter a valid domain name such as portfolio.example.com.')
    return cleaned


def validate_section_order(order) -> list[str]:
    """Sanitize section ordering against the allowed whitelist."""
    if not isinstance(order, list):
        return list(DEFAULT_SECTION_ORDER)
    allowed = set(DEFAULT_SECTION_ORDER)
    result = []
    for item in order:
        if isinstance(item, str) and item in allowed and item not in result:
            result.append(item)
    for item in DEFAULT_SECTION_ORDER:
        if item not in result:
            result.append(item)
    return result


def _detect_image_type(header: bytes) -> str | None:
    """Inspect magic bytes to ensure uploaded file is genuinely JPEG, PNG, or WebP."""
    if header.startswith(b'\xff\xd8\xff'):
        return 'jpeg'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if len(header) >= 12 and header[:4] == b'RIFF' and header[8:12] == b'WEBP':
        return 'webp'
    return None


def validate_profile_image(uploaded_file) -> str:
    """Validate uploaded profile image extension, MIME type, size, and magic bytes.

    Returns the verified canonical extension ('.jpg', '.png', or '.webp').
    """
    max_size = getattr(settings, 'MAX_PROFILE_IMAGE_SIZE', 2 * 1024 * 1024)
    if uploaded_file.size > max_size:
        raise ValidationError('Profile image must be 2 MB or smaller.')
    if uploaded_file.size < 16:
        raise ValidationError('Uploaded file appears to be empty or corrupted.')

    ext = os.path.splitext(uploaded_file.name or '')[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Only JPG, PNG, and WebP images are allowed.')

    content_type = getattr(uploaded_file, 'content_type', '').lower()
    if content_type and content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise ValidationError('Unsupported image content type. Upload a JPG, PNG, or WebP file.')

    pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
    header = uploaded_file.read(32)
    if hasattr(uploaded_file, 'seek'):
        uploaded_file.seek(pos)

    detected = _detect_image_type(header)
    if detected is None:
        raise ValidationError('File contents do not match a valid JPG, PNG, or WebP image.')

    ext_map = {'jpeg': '.jpg', 'png': '.png', 'webp': '.webp'}
    expected_ext = ext_map[detected]
    if (ext in ('.jpg', '.jpeg') and detected != 'jpeg') or (ext == '.png' and detected != 'png') or (ext == '.webp' and detected != 'webp'):
        raise ValidationError('File extension does not match the image format.')

    return expected_ext


def safe_profile_image_upload_path(instance, filename: str) -> str:
    """Store uploads under a random UUID name to prevent path traversal and overwrites."""
    ext = os.path.splitext(filename or '')[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        ext = '.jpg'
    return f'profile_images/{uuid.uuid4().hex}{ext}'
