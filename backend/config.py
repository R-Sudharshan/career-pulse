import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres@/careerpulse")
EXTENSION_ORIGIN = os.getenv("EXTENSION_ORIGIN", "")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
POLL_MINUTES = 30
TICK_SECONDS = 60
