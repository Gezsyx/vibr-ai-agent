def split_text(
    text: str,
    chunk_size: int = 1200,
    overlap: int = 200
):

    text = text.strip()

    chunks = []

    start = 0

    while start < len(text):

        end = min(
            start + chunk_size,
            len(text)
        )

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks