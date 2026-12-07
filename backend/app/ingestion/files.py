"""Checking uploaded files and storing originals on local disk.

Stored names never come from the user: files live at <storage>/<document id>/v<version>/original<.ext>,
so a crafted filename can't escape the storage folder (path traversal).
"""

import hashlib
import shutil
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path, PurePath

ALLOWED = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


class FileRejected(ValueError):
    """The upload is not acceptable; the message is safe to show the admin."""


@dataclass
class CheckedFile:
    original_filename: str
    extension: str
    mime_type: str
    size: int
    checksum: str
    data: bytes


def clean_filename(name: str | None) -> str:
    base = PurePath((name or "").replace("\\", "/")).name.strip()  # drop any folder parts
    base = "".join(ch for ch in base if ch.isprintable())
    return base[:200] or "document"


def check_file(name: str | None, data: bytes, max_bytes: int) -> CheckedFile:
    filename = clean_filename(name)
    extension = PurePath(filename).suffix.lower()
    if extension not in ALLOWED:
        raise FileRejected(f"{filename}: only PDF, DOCX and TXT files are supported.")
    if not data:
        raise FileRejected(f"{filename}: the file is empty.")
    if len(data) > max_bytes:
        raise FileRejected(f"{filename}: the file is larger than {max_bytes // (1024 * 1024)} MB.")

    # Check the content really is what the extension claims.
    if extension == ".pdf" and not data.startswith(b"%PDF"):
        raise FileRejected(f"{filename}: this is not a valid PDF file.")
    if extension == ".docx":
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                if "word/document.xml" not in archive.namelist():
                    raise FileRejected(f"{filename}: this is not a valid Word (.docx) file.")
        except zipfile.BadZipFile:
            raise FileRejected(f"{filename}: this is not a valid Word (.docx) file.") from None
    if extension == ".txt":
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            raise FileRejected(f"{filename}: text files must be UTF-8 encoded.") from None

    return CheckedFile(filename, extension, ALLOWED[extension], len(data), hashlib.sha256(data).hexdigest(), data)


def _inside(root: Path, path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError("Refusing to touch a path outside document storage.")
    return resolved


def save_version(root: Path, document_id: str, version: int, file: CheckedFile) -> Path:
    path = _inside(root, root / document_id / f"v{version}" / f"original{file.extension}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(file.data)
    return path


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def delete_document_files(root: Path, document_id: str) -> None:
    folder = _inside(root, root / document_id)
    if folder != root.resolve() and folder.exists():
        shutil.rmtree(folder)
