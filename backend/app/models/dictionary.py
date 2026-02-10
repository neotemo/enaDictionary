"""Dictionary data models matching SPEC.md schema."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class WordFamily(Base):
    __tablename__ = "word_families"

    id: Mapped[int] = mapped_column(primary_key=True)
    main_lemma: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    part_of_speech: Mapped[str] = mapped_column(Text, nullable=False)
    translations_en: Mapped[dict] = mapped_column(JSONB, default=list)
    translations_ru: Mapped[dict] = mapped_column(JSONB, default=list)
    frequency_rank: Mapped[int | None] = mapped_column(Integer, index=True)
    level: Mapped[str | None] = mapped_column(Text)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    forms: Mapped[list["Form"]] = relationship(back_populates="word_family", lazy="selectin")
    derivatives: Mapped[list["Derivative"]] = relationship(back_populates="word_family", lazy="selectin")
    corpus_links: Mapped[list["CorpusLink"]] = relationship(back_populates="word_family")
    search_entries: Mapped[list["SearchIndex"]] = relationship(back_populates="word_family")


class Form(Base):
    __tablename__ = "forms"

    id: Mapped[int] = mapped_column(primary_key=True)
    word_family_id: Mapped[int] = mapped_column(ForeignKey("word_families.id"), nullable=False, index=True)
    surface_form: Mapped[str] = mapped_column(Text, nullable=False)
    grammar_tags: Mapped[dict] = mapped_column(JSONB, nullable=False)
    translation_en: Mapped[str | None] = mapped_column(Text)
    translation_ru: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Text, default="wiktionary")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    word_family: Mapped["WordFamily"] = relationship(back_populates="forms")


class Derivative(Base):
    __tablename__ = "derivatives"

    id: Mapped[int] = mapped_column(primary_key=True)
    word_family_id: Mapped[int] = mapped_column(ForeignKey("word_families.id"), nullable=False, index=True)
    surface_form: Mapped[str] = mapped_column(Text, nullable=False)
    part_of_speech: Mapped[str | None] = mapped_column(Text)
    meaning_en: Mapped[str | None] = mapped_column(Text)
    meaning_ru: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Text, default="wiktionary")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    word_family: Mapped["WordFamily"] = relationship(back_populates="derivatives")


class CorpusExample(Base):
    __tablename__ = "corpus_examples"

    id: Mapped[int] = mapped_column(primary_key=True)
    sentence: Mapped[str] = mapped_column(Text, nullable=False)
    translation_en: Mapped[str | None] = mapped_column(Text)
    translation_ru: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(Text)
    level: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    corpus_links: Mapped[list["CorpusLink"]] = relationship(back_populates="example")


class CorpusLink(Base):
    __tablename__ = "corpus_links"

    id: Mapped[int] = mapped_column(primary_key=True)
    corpus_example_id: Mapped[int] = mapped_column(ForeignKey("corpus_examples.id"), nullable=False, index=True)
    word_family_id: Mapped[int] = mapped_column(ForeignKey("word_families.id"), nullable=False, index=True)
    form_id: Mapped[int | None] = mapped_column(ForeignKey("forms.id"))
    highlight_start: Mapped[int | None] = mapped_column(Integer)
    highlight_end: Mapped[int | None] = mapped_column(Integer)

    example: Mapped["CorpusExample"] = relationship(back_populates="corpus_links")
    word_family: Mapped["WordFamily"] = relationship(back_populates="corpus_links")


class SearchIndex(Base):
    __tablename__ = "search_index"

    id: Mapped[int] = mapped_column(primary_key=True)
    surface_form: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    word_family_id: Mapped[int] = mapped_column(ForeignKey("word_families.id"), nullable=False)
    source_type: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("surface_form", "word_family_id", "source_type"),
        Index("idx_search_trgm", "surface_form", postgresql_using="gin",
              postgresql_ops={"surface_form": "gin_trgm_ops"}),
    )

    word_family: Mapped["WordFamily"] = relationship(back_populates="search_entries")
