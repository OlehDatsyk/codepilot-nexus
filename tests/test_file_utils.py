"""Tests for safe upload handling - extension allow-list, size limits, and
binary detection. None of this ever executes the uploaded content."""
import pytest

from file_utils import (
    BinaryFileError,
    FileTooLargeError,
    UnsupportedFileTypeError,
    process_upload,
    validate_extension,
)


def test_validate_extension_allows_python():
    assert validate_extension("main.py") == ".py"


def test_validate_extension_rejects_unknown():
    with pytest.raises(UnsupportedFileTypeError):
        validate_extension("program.exe")


def test_process_upload_decodes_text():
    result = process_upload("app.js", b"console.log('hi');", max_size_bytes=1024)
    assert result.language == "javascript"
    assert "console.log" in result.content
    assert result.size_bytes == len(b"console.log('hi');")


def test_process_upload_rejects_oversized_file():
    with pytest.raises(FileTooLargeError):
        process_upload("big.py", b"x" * 2000, max_size_bytes=1000)


def test_process_upload_rejects_empty_file():
    with pytest.raises(UnsupportedFileTypeError):
        process_upload("empty.py", b"", max_size_bytes=1000)


def test_process_upload_rejects_binary_content():
    with pytest.raises(BinaryFileError):
        process_upload("weird.py", b"\x00\x01binary-looking", max_size_bytes=1000)


def test_process_upload_maps_extension_to_language():
    result = process_upload("styles.css", b"body { color: red; }", max_size_bytes=1000)
    assert result.language == "css"


def test_process_upload_unknown_but_allowed_extension_maps_to_expected_language():
    result = process_upload("Main.java", b"class Main {}", max_size_bytes=1000)
    assert result.language == "java"
