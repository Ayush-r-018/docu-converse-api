import pytest

from app.utils.chunking import fixed_chunks, recursive_chunks


def test_fixed_chunks_use_requested_overlap() -> None:
    chunks = fixed_chunks("abcdefghij", chunk_size=4, overlap=1)
    assert chunks == ["abcd", "defg", "ghij"]


def test_recursive_chunks_prefer_paragraph_boundaries() -> None:
    text = "alpha beta\n\ncharlie delta"
    chunks = recursive_chunks(text, chunk_size=14, overlap=0)
    assert chunks == ["alpha beta", "charlie delta"]
    assert all(len(chunk) <= 14 for chunk in chunks)


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (5, 5), (5, -1)],
)
def test_chunkers_reject_invalid_sizes(chunk_size: int, overlap: int) -> None:
    with pytest.raises(ValueError):
        fixed_chunks("some text", chunk_size, overlap)
    with pytest.raises(ValueError):
        recursive_chunks("some text", chunk_size, overlap)


def test_recursive_chunks_split_oversized_words_into_characters() -> None:
    assert recursive_chunks("abcdefgh", chunk_size=3, overlap=0) == ["abc", "def", "gh"]
