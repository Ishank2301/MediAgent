"""Record an attempt before calling an external service. Never replay an uncertain send."""
from datetime import datetime
from sqlalchemy.exc import IntegrityError

from backend.services import email_service, whatsapp_service
from backend.services.appointment_service import (
    Appointment, ReminderDelivery, SessionLocal, get_appointment,
)


def outcome(name):
    return {"success": name == "sent", "status": name, "message": name.replace("_", " ")}


def dispatch(appointment_id, channels=("email", "whatsapp"), expected=None):
    apt = get_appointment(appointment_id)
    if not apt:
        return {}
    occurrence = datetime.fromisoformat(apt["scheduled_at"])
    results = {}
    for channel in dict.fromkeys(channels):
        if channel not in ("email", "whatsapp"):
            continue
        key = (appointment_id, channel, occurrence)
        field, configured, send = (
            ("email", email_service._configured, email_service.send_appointment_reminder)
            if channel == "email" else
            ("phone", whatsapp_service._configured, whatsapp_service.send_appointment_whatsapp)
        )
        with SessionLocal() as db:
            current = db.get(Appointment, appointment_id)
            if (not current or current.status != "upcoming" or current.scheduled_at != occurrence
                    or (expected and expected != apt["scheduled_at"])):
                results[channel] = outcome("cancelled_or_changed")
                continue
            previous = db.get(ReminderDelivery, key)
            if previous:
                if previous.outcome in {"sent", "unknown", "failed"}:
                    results[channel] = outcome(previous.outcome)
                    continue
                # Reclaim a previously unavailable channel through a conditional write.
                claimed = db.query(ReminderDelivery).filter_by(
                    appointment_id=appointment_id, channel=channel, occurrence=occurrence,
                    outcome=previous.outcome).update({"outcome": "unknown"})
                if not claimed:
                    results[channel] = outcome("unknown")
                    continue
            else:
                db.add(ReminderDelivery(appointment_id=appointment_id, channel=channel,
                                        occurrence=occurrence, outcome="unknown"))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                results[channel] = outcome("unknown")
                continue
        latest = get_appointment(appointment_id)
        if not latest or latest["status"] != "upcoming" or latest["scheduled_at"] != apt["scheduled_at"]:
            state = "cancelled_or_changed"
        elif not latest.get(field):
            state = "missing_destination"
        elif not configured():
            state = "provider_disabled"
        else:
            try:
                response = send(latest[field], latest)
                state = "unknown" if response.get("uncertain") else (
                    "sent" if response.get("success") is True and not response.get("simulated") else "failed")
            except Exception:
                state = "unknown"
        with SessionLocal() as db:
            db.get(ReminderDelivery, key).outcome = state
            if state == "sent":
                db.query(Appointment).filter_by(id=appointment_id, scheduled_at=occurrence,
                                                status="upcoming").update({"reminder_sent": True})
            db.commit()
        results[channel] = outcome(state)
    return results
