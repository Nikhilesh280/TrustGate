"""Keep pytest collection independent of credentials in a developer's .env."""
import os

# Each test binds its own disposable database. Production URI resolution is unnecessary.
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("APP_ENV", "test")
