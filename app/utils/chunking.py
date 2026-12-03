import re
from collections.abc import Sequence


def _validate_chunk_options(chunk_size: int, overlap: int) -> None:
    if chunk_size < 1:
        raise ValueError("chunk_size must be greater than zero.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be at least zero and smaller than chunk_size.")


def fixed_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text at exact character offsets, with an optional sliding overlap."""
    _validate_chunk_options(chunk_size, overlap)
    source = text.strip()
    if not source:
        return []

    chunks: list[str] = []
    start = 0
    step = chunk_size - overlap
    while start < len(source):
        chunk = source[start : start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(source):
            break
        start += step
    return chunks


def _split_by_separator(text: str, separator: str) -> list[str]:
    if separator == "":
        return list(text)
    parts = re.split(f"({re.escape(separator)})", text)
    merged: list[str] = []
    for index in range(0, len(parts), 2):
        part = parts[index]
        if index + 1 < len(parts):
            part += parts[index + 1]
        if part:
            merged.append(part)
    return merged


def _recursive_pieces(text: str, separators: Sequence[str], chunk_size: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    if not separators:
        return [text[index : index + chunk_size] for index in range(0, len(text), chunk_size)]

    separator_index = next(
        (index for index, separator in enumerate(separators) if not separator or separator in text),
        len(separators) - 1,
    )
    separator = separators[separator_index]
    pieces: list[str] = []
    for piece in _split_by_separator(text, separator):
        if len(piece) > chunk_size:
            pieces.extend(_recursive_pieces(piece, separators[separator_index + 1 :], chunk_size))
        elif piece:
            pieces.append(piece)
    return pieces


def recursive_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Prefer paragraph, line, sentence, word, then character boundaries."""
    _validate_chunk_options(chunk_size, overlap)
    source = text.strip()
    if not source:
        return []

    pieces = _recursive_pieces(source, ("\n\n", "\n", ". ", " ", ""), chunk_size)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if len(current) + len(piece) <= chunk_size:
            current += piece
            continue

        if current.strip():
            chunks.append(current.strip())
        carry = current[-overlap:] if overlap else ""
        while carry and len(carry) + len(piece) > chunk_size:
            carry = carry[1:]
        current = carry + piece

    if current.strip():
        chunks.append(current.strip())
    return chunks
