import time

from sentence_transformers import SentenceTransformer

MODEL_NAME = "intfloat/multilingual-e5-small"

_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME, device="cpu")
    return _model


def embed_passages(texts: list[str]):
    """Pour les documents (offres, profil). E5 exige le préfixe 'passage: '."""
    model = get_model()
    return model.encode(
        [f"passage: {t}" for t in texts], normalize_embeddings=True
    )


def embed_query(text: str):
    """Pour une requête de recherche. E5 exige le préfixe 'query: '."""
    model = get_model()
    return model.encode(f"query: {text}", normalize_embeddings=True)


if __name__ == "__main__":
    start = time.time()
    vecs = embed_passages(
        ["Pipeline ETL avec Airflow", "Construction de flux de données", "Recette de cuisine marocaine"]
    )
    print(f"Durée (avec chargement) : {time.time() - start:.1f} s")
    print("Dimension des vecteurs :", vecs.shape)
    print("Similarité 1-2 (proches)   :", round(float(vecs[0] @ vecs[1]), 3))
    print("Similarité 1-3 (éloignées) :", round(float(vecs[0] @ vecs[2]), 3))