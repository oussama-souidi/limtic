# Loaded automatically by gunicorn (cwd /app).
def post_worker_init(worker):
    """Load the embedding model before the first request, so the first search is not ~6 s."""
    from apps.documents import embeddings

    if embeddings.enabled():
        embeddings.embed(["warm-up"], kind="query")
