"""User progress endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserWordStatus, WordFamily
from app.schemas.schemas import StatusUpdate, WordStatusOut, UserStatsResponse

router = APIRouter()

# Text coverage estimates by frequency rank
# Based on research: top-2000 words ≈ 66% text coverage
COVERAGE_BY_RANK = [
    (100, 0.35),
    (200, 0.45),
    (500, 0.55),
    (1000, 0.60),
    (2000, 0.67),
    (5000, 0.80),
]


def get_or_create_user(db: Session, external_id: str) -> User:
    """Get or create a user by external_id."""
    user = db.query(User).filter(User.external_id == external_id).first()
    if not user:
        user = User(external_id=external_id)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@router.post("/user/status")
def set_word_status(
    body: StatusUpdate,
    user_external_id: str = Query("anonymous"),
    db: Session = Depends(get_db),
):
    if body.status not in ("unknown", "learning", "known"):
        raise HTTPException(400, "Status must be: unknown, learning, or known")

    user = get_or_create_user(db, user_external_id)

    # Check word family exists
    wf = db.get(WordFamily, body.word_family_id)
    if not wf:
        raise HTTPException(404, "Word family not found")

    # Upsert
    existing = db.query(UserWordStatus).filter(
        UserWordStatus.user_id == user.id,
        UserWordStatus.word_family_id == body.word_family_id,
    ).first()

    if existing:
        existing.status = body.status
    else:
        db.add(UserWordStatus(
            user_id=user.id,
            word_family_id=body.word_family_id,
            status=body.status,
        ))

    db.commit()
    return {"ok": True, "word_family_id": body.word_family_id, "status": body.status}


@router.get("/user/words", response_model=list[WordStatusOut])
def get_user_words(
    user_external_id: str = Query("anonymous"),
    status: str | None = Query(None),
    sort: str = Query("frequency"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, user_external_id)

    query = (
        db.query(UserWordStatus, WordFamily)
        .join(WordFamily, WordFamily.id == UserWordStatus.word_family_id)
        .filter(UserWordStatus.user_id == user.id)
    )

    if status:
        query = query.filter(UserWordStatus.status == status)

    if sort == "frequency":
        query = query.order_by(WordFamily.frequency_rank.asc().nullslast())
    elif sort == "date":
        query = query.order_by(UserWordStatus.updated_at.desc())
    else:
        query = query.order_by(WordFamily.main_lemma)

    rows = query.offset(offset).limit(limit).all()

    return [
        WordStatusOut(
            word_family_id=wf.id,
            lemma=wf.main_lemma,
            part_of_speech=wf.part_of_speech,
            translations_en=wf.translations_en or [],
            translations_ru=wf.translations_ru or [],
            level=wf.level,
            status=uws.status,
        )
        for uws, wf in rows
    ]


@router.get("/user/stats", response_model=UserStatsResponse)
def get_user_stats(
    user_external_id: str = Query("anonymous"),
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, user_external_id)

    # Count by status
    status_counts = dict(
        db.query(UserWordStatus.status, func.count())
        .filter(UserWordStatus.user_id == user.id)
        .group_by(UserWordStatus.status)
        .all()
    )

    total_known = status_counts.get("known", 0)
    total_learning = status_counts.get("learning", 0)

    # Total available words (with frequency rank = MVP vocabulary)
    total_words = db.query(func.count()).select_from(WordFamily).filter(
        WordFamily.frequency_rank.isnot(None),
        WordFamily.frequency_rank <= 2000,
    ).scalar() or 0

    total_unknown = total_words - total_known - total_learning

    # Estimate text coverage from known words
    if total_known > 0:
        max_rank = (
            db.query(func.max(WordFamily.frequency_rank))
            .join(UserWordStatus, UserWordStatus.word_family_id == WordFamily.id)
            .filter(
                UserWordStatus.user_id == user.id,
                UserWordStatus.status == "known",
            )
            .scalar() or 0
        )
        coverage = 0.0
        for rank_threshold, cov in COVERAGE_BY_RANK:
            if total_known <= rank_threshold:
                coverage = cov * (total_known / rank_threshold)
                break
            coverage = cov
    else:
        coverage = 0.0

    # Breakdown by level
    by_level = {}
    level_stats = (
        db.query(
            WordFamily.level,
            func.count().label("total"),
        )
        .filter(WordFamily.level.isnot(None))
        .group_by(WordFamily.level)
        .all()
    )

    known_by_level = dict(
        db.query(WordFamily.level, func.count())
        .join(UserWordStatus, UserWordStatus.word_family_id == WordFamily.id)
        .filter(
            UserWordStatus.user_id == user.id,
            UserWordStatus.status == "known",
            WordFamily.level.isnot(None),
        )
        .group_by(WordFamily.level)
        .all()
    )

    for level, total in level_stats:
        by_level[level] = {
            "known": known_by_level.get(level, 0),
            "total": total,
        }

    return UserStatsResponse(
        total_known=total_known,
        total_learning=total_learning,
        total_unknown=max(0, total_unknown),
        total_words=total_words,
        estimated_text_coverage=round(coverage, 2),
        by_level=by_level,
    )
