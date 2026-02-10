"""enaDictionary — FastAPI application."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqladmin import Admin, ModelView

from app.database import engine
from app.models import (
    WordFamily, Form, Derivative, CorpusExample, CorpusLink, SearchIndex,
    User, UserWordStatus, UserFormStatus, UserReview, UserSettings,
)
from app.api import search, word, user

app = FastAPI(
    title="enaDictionary API",
    description="Georgian Language Dictionary API",
    version="0.1.0",
)

# CORS — allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(search.router, prefix="/api", tags=["search"])
app.include_router(word.router, prefix="/api", tags=["word"])
app.include_router(user.router, prefix="/api", tags=["user"])


@app.get("/")
def root():
    return {"app": "enaDictionary", "version": "0.1.0", "docs": "/docs"}


# ── SQLAdmin ──

admin = Admin(app, engine, title="enaDictionary Admin")


class WordFamilyAdmin(ModelView, model=WordFamily):
    column_list = [WordFamily.id, WordFamily.main_lemma, WordFamily.part_of_speech,
                   WordFamily.frequency_rank, WordFamily.level]
    column_searchable_list = [WordFamily.main_lemma]
    column_sortable_list = [WordFamily.frequency_rank, WordFamily.main_lemma]
    page_size = 50


class FormAdmin(ModelView, model=Form):
    column_list = [Form.id, Form.surface_form, Form.word_family_id, Form.source]
    column_searchable_list = [Form.surface_form]
    page_size = 50


class DerivativeAdmin(ModelView, model=Derivative):
    column_list = [Derivative.id, Derivative.surface_form, Derivative.word_family_id]
    column_searchable_list = [Derivative.surface_form]
    page_size = 50


class CorpusExampleAdmin(ModelView, model=CorpusExample):
    column_list = [CorpusExample.id, CorpusExample.sentence, CorpusExample.source]
    column_searchable_list = [CorpusExample.sentence]
    page_size = 50


class SearchIndexAdmin(ModelView, model=SearchIndex):
    column_list = [SearchIndex.id, SearchIndex.surface_form,
                   SearchIndex.word_family_id, SearchIndex.source_type]
    column_searchable_list = [SearchIndex.surface_form]
    page_size = 50


class UserAdmin(ModelView, model=User):
    column_list = [User.id, User.external_id, User.email, User.native_language, User.level]
    page_size = 50


class UserWordStatusAdmin(ModelView, model=UserWordStatus):
    column_list = [UserWordStatus.id, UserWordStatus.user_id,
                   UserWordStatus.word_family_id, UserWordStatus.status]
    page_size = 50


admin.add_view(WordFamilyAdmin)
admin.add_view(FormAdmin)
admin.add_view(DerivativeAdmin)
admin.add_view(CorpusExampleAdmin)
admin.add_view(SearchIndexAdmin)
admin.add_view(UserAdmin)
admin.add_view(UserWordStatusAdmin)
