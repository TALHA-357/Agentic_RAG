from openai import OpenAI
from dotenv import load_dotenv
from config import EMBEDDING_MODEL, CHAT_MODEL
from functools import lru_cache

load_dotenv()
client = OpenAI()


# -----------------------------
# Cached Embeddings (CPU optimization)
# -----------------------------
embedding_cache = {}


def get_embedding(text):
    if text in embedding_cache:
        return embedding_cache[text]

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text
    )
    embedding = response.data[0].embedding
    embedding_cache[text] = embedding
    return embedding


def get_chat_completion(messages, model=CHAT_MODEL):
    response = client.chat.completions.create(
        model=model,
        messages=messages
    )
    return response.choices[0].message.content