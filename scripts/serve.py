"""Apply versioned migrations, optionally initialize the demo, then serve one process."""
import os
import subprocess
import sys


def main():
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
    if os.getenv("DEMO_WORKSPACE", "").strip():
        subprocess.run([sys.executable, "-m", "app.seed"], check=True)
    os.execvp(sys.executable, [
        sys.executable, "-m", "uvicorn", "app.main:app",
        "--host", "0.0.0.0", "--port", os.getenv("PORT", "8000"),
    ])


if __name__ == "__main__":
    main()
