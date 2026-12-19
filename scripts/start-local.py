"""HN-001-003 | Start the full app on loopback with an isolated, persistent SQLite file."""

import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "frontend"
LOCAL = ROOT / ".hn-local"
SITE = "http://127.0.0.1:3100/"
children: list[subprocess.Popen] = []


def run(*args, cwd=ROOT):
    subprocess.run(args, cwd=cwd, check=True)


def server(*args, cwd=ROOT):
    children.append(subprocess.Popen(args, cwd=cwd))


def stop():
    for child in reversed(children):
        if child.poll() is None:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/T", "/F", "/PID", str(child.pid)], capture_output=True
                )
            else:
                child.terminate()
                try:
                    child.wait(5)
                except subprocess.TimeoutExpired:
                    child.kill()


def main():
    if os.getenv("VERCEL") or os.getenv("CI"):
        raise SystemExit("Local desktop launcher only.")
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("Install Python 3.12 and run this launcher with that version.")
    npm, node = shutil.which("npm"), shutil.which("node")
    if (
        not npm
        or not node
        or not subprocess.check_output([node, "-v"], text=True).startswith("v22.")
    ):
        raise SystemExit("Install Node.js 22 with npm. Reopen this window and try again.")
    if any(p.is_file() for p in WEB.glob(".env*") if p.name != ".env.example"):
        raise SystemExit(
            "Use a fresh project folder without frontend .env files for this isolated run."
        )
    for port in (3100, 3101, 8100):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
    LOCAL.mkdir(exist_ok=True)
    env_dir = LOCAL / "venv"
    python = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        run(sys.executable, "-m", "venv", env_dir)
    os.environ.update(
        ENVIRONMENT="development",
        DATABASE_URL="sqlite:///" + (LOCAL / "practice.db").as_posix(),
        DATABASE_URL_UNPOOLED="",
        JWT_SECRET_KEY=secrets.token_urlsafe(48),
        JWT_ALGORITHM="HS256",
        CORS_ORIGINS=SITE.rstrip("/"),
        NEXT_TELEMETRY_DISABLED="1",
        NEXT_PUBLIC_API_URL="/api",
        NEXT_PUBLIC_API_BASE_URL="/api",
        GOOGLE_CLIENT_ID="",
        GOOGLE_CLIENT_SECRET="",
    )
    print("Installing pinned dependencies and preparing the local database...", flush=True)
    run(python, "-m", "pip", "install", "-q", "-r", "requirements.txt")
    run(python, "-m", "alembic", "upgrade", "head")
    run(npm, "ci", "--no-audit", "--no-fund", cwd=WEB)
    run(npm, "run", "build", cwd=WEB)
    server(
        python,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8100",
        "--no-access-log",
    )
    server(
        node, "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", "3101", cwd=WEB
    )
    server(node, "scripts/e2e-gateway.mjs")
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(80):
        if any(c.poll() is not None for c in children):
            raise SystemExit("A service exited early. See the messages above.")
        try:
            for path in ["api/health", "api/instrument/", "bands/"]:
                with local.open(SITE + path, timeout=3) as response:
                    if response.status != 200:
                        raise OSError("Service not ready")
            break
        except OSError:
            time.sleep(0.5)
    else:
        raise SystemExit("Startup timed out. Check the service logs above.")
    print("Ready: " + SITE + "  Stop with Ctrl+C.", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(SITE)
    while all(c.poll() is None for c in children):
        time.sleep(1)
    raise SystemExit("A local service stopped.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopping Hamnavaz...")
    finally:
        stop()
