from sentence_transformers import SentenceTransformer


class EmbeddingService:

    def __init__(self):

        self.model = SentenceTransformer(
            "intfloat/multilingual-e5-small"
        )

    def embed_documents(self, texts: list[str]):

        prefixed_texts = [
            f"passage: {text}" for text in texts
        ]

        embeddings = self.model.encode(
            prefixed_texts,
            normalize_embeddings=True
        )

        return embeddings

    def embed_query(self, query: str):

        embedding = self.model.encode(
            f"query: {query}",
            normalize_embeddings=True
        )

        return embedding


embedding_service = EmbeddingService()