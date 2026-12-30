"""Assemble only the backend sources. Never send an existing database or .env file."""
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
dest = Path(sys.argv[1]).resolve()
dest.mkdir(parents=True, exist_ok=True)
for p in (root / "backend").rglob("*.py"):
    if p.is_symlink():
        raise RuntimeError("Unexpected symlink")
    target = dest / p.relative_to(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p, target)
shutil.copyfile(root / "requirements-hosted.txt", dest / "requirements.txt")
(dest / "main.py").write_text("from backend.main import app\n")
(dest / ".python-version").write_text("3.12")
(dest / "vercel.json").write_text('{"framework":"fastapi"}')
(dest / ".vercelignore").write_text(".env*\n*.db*\n__pycache__/\n")
