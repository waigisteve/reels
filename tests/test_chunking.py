from reels_kb.services.chunking import chunk_text


def test_chunk_text_keeps_small_text_as_one_chunk() -> None:
    assert chunk_text("one two three", max_words=10, overlap_words=2) == ["one two three"]


def test_chunk_text_uses_overlap() -> None:
    chunks = chunk_text(" ".join(str(i) for i in range(12)), max_words=5, overlap_words=2)

    assert chunks == [
        "0 1 2 3 4",
        "3 4 5 6 7",
        "6 7 8 9 10",
        "9 10 11",
    ]
