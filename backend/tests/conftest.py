import os

# Must happen before any `app.*` import anywhere in the test session.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_aerosync.db")
os.environ.setdefault("CHROMA_PERSIST_DIR", "./test_chroma_store")
