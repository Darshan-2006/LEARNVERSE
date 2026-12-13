"""Root development launcher for LEARNVERSE (starts backend and frontend)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def main() -> int:
    python_exe = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
    if not python_exe.exists():
        python_exe = Path(sys.executable)

    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"

    print("[LEARNVERSE] Running backend migrations...")
    subprocess.run(
        [str(python_exe), "-m", "alembic", "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        check=True,
    )

    print("[LEARNVERSE] Starting FastAPI backend on http://127.0.0.1:8000 ...")
    backend_proc = subprocess.Popen(
        [
            str(python_exe),
            "-m",
            "uvicorn",
            "app.main:app",
            "--reload",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        cwd=str(BACKEND_DIR),
    )

    print("[LEARNVERSE] Starting Vite frontend on http://127.0.0.1:5173 ...")
    frontend_proc = subprocess.Popen(
        [npm_cmd, "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173"],
        cwd=str(FRONTEND_DIR),
    )

    def shutdown(*_: object) -> None:
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        backend_code = backend_proc.wait()
        frontend_code = frontend_proc.wait()
        return backend_code or frontend_code
    except KeyboardInterrupt:
        shutdown()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
