import logging
import os

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 768
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
MAX_BATCH_SIZE = 20


def _get_embedding_model() -> str:
    return os.getenv("EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL


def is_embedding_configured() -> bool:
    project_id = (
        os.getenv("VERTEX_PROJECT_ID", "").strip()
        or os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
    )
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    return bool(project_id or api_key)


def _get_client() -> genai.Client | None:
    project_id = (
        os.getenv("VERTEX_PROJECT_ID", "").strip()
        or os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
    )
    if project_id:
        location = os.getenv("VERTEX_LOCATION", "").strip() or "us-central1"
        return genai.Client(vertexai=True, project=project_id, location=location)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        return genai.Client(api_key=api_key)

    return None


def embed_texts(
    texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT"
) -> list[list[float] | None]:
    if not texts:
        return []

    client = _get_client()
    if client is None:
        return [None] * len(texts)

    model = _get_embedding_model()
    results: list[list[float] | None] = []

    try:
        for i in range(0, len(texts), MAX_BATCH_SIZE):
            batch = texts[i : i + MAX_BATCH_SIZE]
            response = client.models.embed_content(
                model=model,
                contents=batch,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=EMBEDDING_DIM,
                ),
            )
            embeddings = getattr(response, "embeddings", None) or []
            if len(embeddings) != len(batch):
                logger.warning(
                    "Embedding response count mismatch: expected %d, got %d",
                    len(batch),
                    len(embeddings),
                )
                return [None] * len(texts)

            for item in embeddings:
                values = getattr(item, "values", None)
                if values is None:
                    results.append(None)
                else:
                    results.append([float(x) for x in values])
    except Exception as exc:
        logger.warning("Failed to generate embeddings (%s): %s", type(exc).__name__, exc)
        return [None] * len(texts)

    return results


def embed_query(query: str) -> list[float] | None:
    if not query or not query.strip():
        return None
    return embed_texts([query], task_type="RETRIEVAL_QUERY")[0]
