"""This deployment is private to one owner. Never share a database between owners."""
import os
from sqlalchemy import Column, Integer, String, create_engine, select
from sqlalchemy.orm import declarative_base, Session

def database_url():
    """A missing nonproduction binding must never select the production store."""
    stage = os.environ.get("VERCEL_ENV")
    if stage and stage != "production":
        isolated = os.getenv("ISOLATED_DATABASE_URL")
        if not isolated or isolated == os.getenv("DATABASE_URL"):
            raise RuntimeError("A separate ISOLATED_DATABASE_URL is required")
        return isolated
    return os.getenv("DATABASE_URL", "" if stage else "sqlite:///./mediagent.db")


url = database_url()
if url.startswith("postgres://"):
    url = "postgresql://" + url[len("postgres://"):]
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(
    url, pool_pre_ping=True, hide_parameters=True,
    connect_args={"check_same_thread": False, "timeout": 15} if url.startswith("sqlite") else {},
)
Base = declarative_base()


class Contacts(Base):
    __tablename__ = "owner_contacts"
    id = Column(Integer, primary_key=True)
    email = Column(String(254), nullable=False)
    phone = Column(String(32), nullable=False)


def check_storage():
    with engine.connect() as conn:
        conn.execute(select(Contacts.id).limit(1))


def contact_info(values=None):
    with Session(engine) as db:
        if values is not None:
            db.merge(Contacts(id=1, email=values.email.strip(), phone=values.phone.strip()))
            db.commit()
        row = db.get(Contacts, 1)
        return {"email": row.email, "phone": row.phone} if row else {"email": "", "phone": ""}


Base.metadata.create_all(engine)
