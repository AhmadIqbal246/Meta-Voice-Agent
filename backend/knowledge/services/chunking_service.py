"""Split document text into overlapping chunks for embedding."""

import re

_SPACES = re.compile(r"[ \t\f\v ]+")
_MANY_NEWLINES = re.compile(r"\n{3,}")
# Preferred split points, strongest first.
_BREAKS = ("\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ")


def normalize_text(text):
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [_SPACES.sub(" ", line).strip() for line in text.split("\n")]
    return _MANY_NEWLINES.sub("\n\n", "\n".join(lines)).strip()


def split_text(text, *, chunk_size=1000, overlap=200):
    """Return chunks of at most ``chunk_size`` chars overlapping by ~``overlap``.

    Chunks end at the strongest natural boundary (paragraph, sentence, word)
    found in the second half of the window.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size.")

    text = normalize_text(text)
    if not text:
        return []

    chunks = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            end = _best_break(text, start, end, chunk_size)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        next_start = max(end - overlap, start + 1)
        # Don't start the next chunk in the middle of a word.
        space = text.find(" ", next_start, end)
        start = space + 1 if space != -1 else next_start
    return chunks


def _best_break(text, start, end, chunk_size):
    min_end = start + chunk_size // 2
    for separator in _BREAKS:
        position = text.rfind(separator, min_end, end)
        if position != -1:
            return position + len(separator)
    return end
