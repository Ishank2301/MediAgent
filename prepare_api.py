"""Assemble only the backend sources. Never send an existing database or .env file."""
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
dest = Path(sys.argv[1]).resolve()
dest.mkdir(parents=True, exist_ok=True)
if any(dest.iterdir()):
    raise ValueError("Use a new empty release directory")
sources = ['backend/__init__.py', 'backend/agents/__init__.py', 'backend/agents/chat_agent.py', 'backend/agents/medical_agent.py', 'backend/api/__init__.py', 'backend/api/adherence.py', 'backend/api/appointments.py', 'backend/api/export.py', 'backend/api/history.py', 'backend/api/medical.py', 'backend/api/medicine.py', 'backend/api/notifications.py', 'backend/api/prescription.py', 'backend/api/search.py', 'backend/api/sessions.py', 'backend/main.py', 'backend/scheduler.py', 'backend/services/__init__.py', 'backend/services/adherence_service.py', 'backend/services/appointment_service.py', 'backend/services/email_service.py', 'backend/services/interaction_service.py', 'backend/services/llm_service.py', 'backend/services/medicine_info_service.py', 'backend/services/memory_service.py', 'backend/services/ocr_service.py', 'backend/services/pdf_service.py', 'backend/services/search_agent.py', 'backend/services/session_service.py', 'backend/services/upload_service.py', 'backend/services/whatsapp_service.py', 'backend/storage.py', 'backend/triage/__init__.py', 'backend/triage/rules.py', 'backend/services/reminders.py']
for source in sources:
    p = root / source
    if p.is_symlink() or p.resolve() != p:
        raise RuntimeError("Unexpected symlink")
    target = dest / p.relative_to(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p, target)
shutil.copyfile(root / "requirements-hosted.txt", dest / "requirements.txt")
(dest / "main.py").write_text("from backend.main import app\n")
(dest / ".python-version").write_text("3.12")
(dest / "vercel.json").write_text('{"framework":"fastapi"}')
(dest / ".vercelignore").write_text(".env*\n*.db*\n__pycache__/\n")
