"""Create a private local configuration without overwriting existing credentials."""
from pathlib import Path
import os
import secrets

ROOT = Path(__file__).resolve().parents[1]


def main():
    values = {}
    for line in (ROOT / ".env.example").read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            values[key] = value
    for key in ("POSTGRES_PASSWORD", "SESSION_SECRET", "DEMO_REVIEWER_PASSWORD", "MCP_CONNECTOR_TOKEN"):
        values[key] = secrets.token_urlsafe(32)
    values["DATABASE_URL"] = values["DATABASE_URL"].replace("REPLACE", values["POSTGRES_PASSWORD"])
    try:
        fd = os.open(ROOT / ".env", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        print("Using existing .env")
        return
    with os.fdopen(fd, "w", encoding="utf-8") as target:
        target.writelines(f"{key}={value}\n" for key, value in values.items())
    print("Created .env. The local reviewer sign-in is stored in the DEMO_REVIEWER fields.")


if __name__ == "__main__":
    main()
