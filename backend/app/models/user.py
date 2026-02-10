"""User models matching SPEC.md schema."""

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, Text, ForeignKey, UniqueConstraint, CheckConstraint, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(Text)
    display_name: Mapped[str | None] = mapped_column(Text)
    native_language: Mapped[str] = mapped_column(Text, default="ru")
    level: Mapped[str] = mapped_column(Text, default="A1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserWordStatus(Base):
    __tablename__ = "user_word_status"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    word_family_id: Mapped[int] = mapped_column(ForeignKey("word_families.id"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "word_family_id"),
        CheckConstraint("status IN ('unknown', 'learning', 'known')"),
        Index("idx_user_word_status_user", "user_id"),
        Index("idx_user_word_status_status", "user_id", "status"),
    )


class UserFormStatus(Base):
    __tablename__ = "user_form_status"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    form_id: Mapped[int] = mapped_column(ForeignKey("forms.id"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "form_id"),
        CheckConstraint("status IN ('unknown', 'learning', 'known')"),
    )


class UserReview(Base):
    __tablename__ = "user_reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    word_family_id: Mapped[int] = mapped_column(ForeignKey("word_families.id"), nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    quality: Mapped[int | None] = mapped_column(Integer)
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    interval_days: Mapped[float] = mapped_column(Float, default=1.0)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)

    __table_args__ = (
        UniqueConstraint("user_id", "word_family_id"),
        CheckConstraint("quality BETWEEN 1 AND 5"),
        Index("idx_user_reviews_next", "user_id", "next_review_at"),
    )


class UserSettings(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    translation_lang: Mapped[str] = mapped_column(Text, default="ru+en")
    screeve_mode: Mapped[str] = mapped_column(Text, default="basic")
    theme: Mapped[str] = mapped_column(Text, default="light")
    level: Mapped[str] = mapped_column(Text, default="A1")
