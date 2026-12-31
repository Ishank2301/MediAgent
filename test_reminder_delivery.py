"""Provider-isolated regression suite. Run as a standalone Python process."""
import os
import sys
import subprocess
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch


def run():
    from backend.services import appointment_service as svc, reminders, email_service
    when = (datetime.utcnow() + timedelta(hours=2)).isoformat()
    def create(address="test@example.invalid"):
        return svc.create_appointment("owner", "Test", "", "", "", when, email=address)["id"]
    with patch.object(email_service, "send_appointment_reminder") as send, patch.object(
        email_service, "_configured", return_value=False) as configured:
        key = create()
        assert reminders.dispatch(key)["email"]["status"] == "provider_disabled"
        assert not svc.get_appointment(key)["reminder_sent"]
        configured.return_value = True
        cancelled = create()
        svc.delete_appointment(cancelled)
        reminders.dispatch(cancelled)
        assert reminders.dispatch(create(""))["email"]["status"] == "missing_destination"
        send.assert_not_called()
        send.return_value = {"success": False}
        assert reminders.dispatch(key)["email"]["status"] == "failed"
        assert not svc.get_appointment(key)["reminder_sent"]
        send.return_value = {"success": True}
        key = create()
        for _ in range(2):
            assert reminders.dispatch(key)["email"]["success"]
        assert send.call_count == 2 and svc.get_appointment(key)["reminder_sent"]
        key = create()
        send.side_effect = TimeoutError()
        for _ in range(2):
            assert reminders.dispatch(key)["email"]["status"] == "unknown"
        assert send.call_count == 3


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tmp) / "test.sqlite").as_posix()
        run()
        out = Path(tmp) / "release"
        subprocess.run([sys.executable, "prepare_api.py", str(out)], check=True)
        assert not any(p.suffix not in {".py", ".json", ".txt", ""} for p in out.rglob("*"))
        assert not any("test" in p.name for p in out.rglob("*.py"))
        from backend.storage import engine
        engine.dispose()
        print("Delivery and release checks passed")
