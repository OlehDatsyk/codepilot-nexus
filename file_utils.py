"""
CodePilot Nexus - Safe File Upload Handling
================================================
Uploaded files are read as text and forwarded to an AI provider for
analysis - they are NEVER executed, imported, or passed to a shell.
This module enforces the extension allow-list and size limit before any
content is touched, and safely decodes bytes to text without ever
`exec`-ing or `eval`-ing anything.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from schemas import ALLOWED_UPLOAD_EXTENSIONS, EXTENSION_LANGUAGE_MAP


class UnsupportedFileTypeError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


class BinaryFileError(Exception):
    pass


@dataclass
class UploadedFile:
    filename: str
    language: str
    content: str
    size_bytes: int


def validate_extension(filename: str) -> str:
    """Return the detected extension, or raise UnsupportedFileTypeError."""
    _, ext = os.path.splitext(filename.lower())
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_UPLOAD_EXTENSIONS))
        raise UnsupportedFileTypeError(
            f"File type '{ext or '(none)'}' is not supported. Allowed types: {allowed}"
        )
    return ext


def decode_safely(raw: bytes) -> str:
    """
    Decode uploaded bytes as text without ever executing them. Rejects
    content that looks like a binary file (contains NUL bytes) rather
    than silently mangling it.
    """
    if b"\x00" in raw:
        raise BinaryFileError("This file appears to be binary, not source code text.")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            # Last resort: latin-1 never raises, but warn via replacement
            # characters rather than crashing on unusual encodings.
            return raw.decode("latin-1", errors="replace")


def process_upload(filename: str, raw: bytes, *, max_size_bytes: int) -> UploadedFile:
    """
    Validate and decode an uploaded source file. Raises a typed error
    (caught by app.py and turned into a friendly 400 response) if the
    file is too large, an unsupported type, or looks binary.

    This function only ever reads bytes and decodes them to a Python
    string - at no point is the file executed, imported, or passed to a
    subprocess/shell.
    """
    if len(raw) == 0:
        raise UnsupportedFileTypeError("The uploaded file is empty.")
    if len(raw) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        raise FileTooLargeError(f"File is too large. Maximum allowed size is {max_mb:.1f} MB.")

    ext = validate_extension(filename)
    content = decode_safely(raw)
    language = EXTENSION_LANGUAGE_MAP.get(ext, "other")
    return UploadedFile(filename=filename, language=language, content=content, size_bytes=len(raw))
