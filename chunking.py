import tiktoken
from config import CHUNK_SIZE, CHUNK_OVERLAP


def chunk_text(text):
    encoder = tiktoken.get_encoding("cl100k_base")
    tokens = encoder.encode(text)

    chunks = []
    for i in range(0, len(tokens), CHUNK_SIZE - CHUNK_OVERLAP):
        chunk = tokens[i:i + CHUNK_SIZE]
        chunks.append(encoder.decode(chunk))

    return chunks