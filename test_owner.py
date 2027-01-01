"""Run as a standalone test to avoid ever opening the real database."""
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path


def run_phase(phase):
    from fastapi.testclient import TestClient
    from backend.main import app
    client = TestClient(app)
    key = os.environ.pop("MEDIAGENT_OWNER_KEY")
    assert client.get("/health").status_code == 503
    assert client.get("/api/contacts").status_code == 503
    os.environ["MEDIAGENT_OWNER_KEY"] = key
    assert client.get("/health").json()["database"] == "connected"
    assert client.get("/api/appointments").status_code == 401
    assert client.get("/api/contacts", headers={"Authorization":"Bearer invalid"}).status_code == 401
    origin = "https://client.example.org"
    preflight = client.options("/api/contacts", headers={
        "Origin": origin, "Access-Control-Request-Method": "PUT",
        "Access-Control-Request-Headers": "Authorization,Content-Type"})
    assert preflight.headers["access-control-allow-origin"] == origin
    assert "access-control-allow-origin" not in client.get("/health", headers={"Origin":"https://other.example.org"}).headers
    client.headers["Authorization"] = "Bearer " + key
    info = {"email":"test@example.invalid","phone":""}
    if phase == "write":
        assert client.put("/api/contacts", json=info).json() == info
        assert client.post("/api/appointments", json={"title":" ", "scheduled_at":"bad"}).status_code == 422
        r = client.post("/api/appointments", json={"title":"Persistence test","scheduled_at":"2031-05-05T10:00"})
        assert r.status_code == 200
    assert client.get("/api/contacts").json() == info
    visits = client.get("/api/appointments").json()
    assert len(visits) == 1 and visits[0]["title"] == "Persistence test"
    if phase == "cancelled":
        assert visits[0]["status"] == "cancelled"
    if phase == "read":
        assert client.delete("/api/appointments/" + visits[0]["id"]).status_code == 200


if __name__ == "__main__":
    if len(sys.argv)==1:
        with tempfile.TemporaryDirectory() as tmp:
            env=dict(os.environ, DATABASE_URL="sqlite:///"+Path(tmp,"test.db").as_posix(),
                     MEDIAGENT_OWNER_KEY=secrets.token_urlsafe(48),
                     FRONTEND_ORIGINS="https://client.example.org", GEMINI_API_KEY="")
            if os.getenv("MEDIAGENT_TEST_URL"):
                from urllib.parse import urlsplit
                url = urlsplit(os.environ["MEDIAGENT_TEST_URL"])
                assert url.hostname == "127.0.0.1" and url.path == "/ci"
                env["DATABASE_URL"] = url.geturl()
            for phase in ("write","read","cancelled"):
                subprocess.run([sys.executable,__file__,phase],check=True,env=env)
        print("PASS owner gate, CORS, storage, input validation and process restart")
    elif sys.argv[1] in ("write","read","cancelled") and (
        os.environ.get("DATABASE_URL","").endswith("/test.db") or
        os.environ.get("DATABASE_URL") == os.environ.get("MEDIAGENT_TEST_URL", "never")
    ):
        run_phase(sys.argv[1])
    else:
        raise SystemExit("Run python test_owner.py")
