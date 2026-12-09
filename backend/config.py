import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres@/careerpulse")
EXTENSION_ORIGIN = os.getenv("EXTENSION_ORIGIN", "")
POLL_MINUTES = 30
TICK_SECONDS = 60
