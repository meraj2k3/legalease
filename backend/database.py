from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "legalease.db"
UPLOAD_DIR = BASE_DIR / "temp_uploads"
CHROMA_DIR = BASE_DIR / "chroma_db"
EXPORT_DIR = BASE_DIR / "exports"

for directory in (UPLOAD_DIR, CHROMA_DIR, EXPORT_DIR):
    directory.mkdir(parents=True, exist_ok=True)

SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH.as_posix()}")

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DocumentRecord(Base):
    __tablename__ = "documents"

    id = Column(String(64), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(32), nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    page_count = Column(Integer, nullable=False, default=1)
    word_count = Column(Integer, nullable=False, default=0)
    char_count = Column(Integer, nullable=False, default=0)
    status = Column(String(32), nullable=False, default="uploaded")
    raw_text = Column(Text, nullable=False, default="")
    pages_json = Column(Text, nullable=False, default="[]")
    analysis_json = Column(Text, nullable=True)
    analysis_mode = Column(String(32), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    chat_messages = relationship(
        "ChatMessageRecord",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="ChatMessageRecord.created_at.asc()",
    )


class ChatMessageRecord(Base):
    __tablename__ = "chat_messages"

    id = Column(String(64), primary_key=True, index=True)
    document_id = Column(String(64), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(32), nullable=False)
    content = Column(Text, nullable=False)
    citations_json = Column(Text, nullable=False, default="[]")
    mode = Column(String(32), nullable=False, default="local")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document = relationship("DocumentRecord", back_populates="chat_messages")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
