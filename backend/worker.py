"""One explicitly enabled scheduler per private database."""
import os
import signal
from threading import Event


def main():
    if os.getenv("ENABLE_DISPATCH") != "approved":
        raise SystemExit("Review destinations and approve dispatch before starting.")
    if not os.environ.get("DATABASE_URL", "").startswith(("postgresql://", "postgres://")):
        raise SystemExit("The worker requires a persistent PostgreSQL database")
    from backend.scheduler import start_scheduler
    stopped = Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stopped.set())
    scheduler = start_scheduler()
    if scheduler is None:
        raise SystemExit("Scheduler unavailable")
    try:
        stopped.wait()
    finally:
        scheduler.shutdown(wait=True)


if __name__ == "__main__":
    main()
