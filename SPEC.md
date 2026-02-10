# Kartuli — Georgian Language Dictionary App

## Technical Specification

**Version:** 1.0
**Date:** February 10, 2026
**Status:** Pre-development

---

## 1. Product Vision

Dictionary app for learners of Georgian (A1–C1) built around the **Word Family** concept: one card per word regardless of which form the user searches. Solves the core problem that Georgian's rich morphology (hundreds of forms per verb) breaks traditional dictionaries.

**Core principle:** User searches any form → gets one unified card with the lemma, all forms, translations, derivatives, and corpus examples.

---

## 2. Target Audience

- Russian-speaking learners of Georgian (primary)
- English-speaking learners of Georgian (secondary)
- Levels A1 through C1
- Use cases: studying vocabulary, looking up unknown words from text/speech, tracking learning progress

---

## 3. Feature Set

### 3.1 MVP Features

**Search**
- Trilingual input: Georgian (ა-ჰ), English (a-z), Russian (а-я)
- Language auto-detection by alphabet
- Exact match against search index (forms, lemmas, translations)
- Fuzzy search for typos (pg_trgm)
- Disambiguation: when a form maps to multiple Word Families, show the most frequent one + "did you mean..." block
- Typo banner: "You searched: თბოლისი → Showing: თბილისი"

**Word Family Card**
- Main lemma + part of speech
- Translations in Russian and English
- All inflected forms with grammar tags and translations (ru + en)
- Verb forms organized by screeve (accordion UI, 4 screeves on MVP)
- Noun forms: 7 cases + postpositional forms
- Derivatives with meanings (ru + en)
- Corpus examples with highlighted forms and translations (ru + en)
- Frequency rank and CEFR level indicator

**User Progress**
- Per-word status: unknown / learning / known
- Status toggling directly on the word card (one tap)
- "My Words" screen with filtering by status
- Progress statistics: words known vs total, text coverage estimate
- Activity streak tracking

**Reverse Search**
- English → Georgian (search "want" → find უნდა)
- Russian → Georgian (search "хотеть" → find უნდა)
- Implemented via translation entries in the shared search index

**Admin / Data Management**
- SQLAdmin panel for CRUD operations on all entities
- Import pipeline for bulk data loading
- Manual correction of word families, forms, translations
- LLM-generated content flagged with source="llm", verified=false

### 3.2 Post-MVP Features

- Spaced repetition (SM-2 algorithm) using user_reviews table
- Per-form status tracking (e.g., "I know present tense but not aorist")
- Grammar patterns navigator ("Verbs with dative subjects", "Motion verbs with preverbs")
- Word of the Day (push notification, level-aware)
- Sentence parser: paste a full sentence → get breakdown of every word
- Camera OCR: photograph signs/menus → recognize and translate
- Personal mnemonics: user adds custom notes to any word
- Anki export: export words with status "learning" as Anki deck
- Offline mode: SQLite cache of top-2000 words on device (~2-3 MB)
- Related/thematic words on cards (semantic clusters)
- Full 11-screeve display (toggle in settings)

---

## 4. Architecture

```
┌──────────────────────────────────────────────────┐
│                    Clients                        │
│                                                   │
│  📱 Mobile App              🖥 Admin Panel         │
│  (React Native / Expo)      (SQLAdmin)            │
│  iOS + Android              Web-based             │
│                                                   │
└─────────────┬────────────────────┬───────────────┘
              │ HTTP/REST          │ HTTP
              ▼                    ▼
┌──────────────────────────────────────────────────┐
│                 FastAPI Backend                    │
│                                                   │
│  /api/search?q=...          Search (tri-lingual)  │
│  /api/word/{id}             Word Family card      │
│  /api/user/progress         User word statuses    │
│  /api/user/stats            Progress statistics   │
│  /api/admin/*               CRUD (via SQLAdmin)   │
│                                                   │
└─────────────┬────────────────────────────────────┘
              │
              ▼
┌──────────────────────────────────────────────────┐
│                  PostgreSQL 16                     │
│                                                   │
│  Dictionary tables    │  User tables              │
│  ─────────────────    │  ────────────             │
│  word_families        │  users                    │
│  forms                │  user_word_status         │
│  derivatives          │  user_form_status         │
│  corpus_examples      │  user_reviews (post-MVP)  │
│  corpus_links         │  user_settings            │
│  search_index         │                           │
│                                                   │
│  Extensions: pg_trgm (fuzzy search)               │
│                                                   │
└──────────────────────────────────────────────────┘
```

### 4.1 Tech Stack

| Component          | Technology                          |
|--------------------|-------------------------------------|
| Language (backend) | Python 3.12                         |
| API framework      | FastAPI                             |
| ORM                | SQLAlchemy 2.0                      |
| DB migrations      | Alembic                             |
| Database           | PostgreSQL 16                       |
| Fuzzy search       | pg_trgm (built into PG)            |
| Admin panel        | SQLAdmin                            |
| Authentication     | Firebase Auth or Supabase Auth      |
| Mobile app         | React Native + Expo                 |
| Deploy (backend)   | Railway / Render / VPS              |
| Deploy (database)  | Supabase (free PG) or Neon          |

---

## 5. Database Schema

### 5.1 Dictionary Tables

```sql
-- Core entity: one record per word
CREATE TABLE word_families (
    id              SERIAL PRIMARY KEY,
    main_lemma      TEXT NOT NULL,           -- ნდომა
    part_of_speech  TEXT NOT NULL,           -- verb, noun, adj, adv, ...
    translations_en JSONB DEFAULT '[]',     -- ["wanting", "to want"]
    translations_ru JSONB DEFAULT '[]',     -- ["хотеть", "желать"]
    frequency_rank  INTEGER,                -- 87 (position in frequency list)
    level           TEXT,                   -- A1, A2, B1, B2, C1
    metadata        JSONB DEFAULT '{}',     -- etymology, notes, grammar hints
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- All inflected forms of a word
CREATE TABLE forms (
    id              SERIAL PRIMARY KEY,
    word_family_id  INTEGER NOT NULL REFERENCES word_families(id),
    surface_form    TEXT NOT NULL,           -- მინდოდა
    grammar_tags    JSONB NOT NULL,          -- {"screeve":"imperfect","person":"1sg"}
    translation_en  TEXT,                    -- "I wanted"
    translation_ru  TEXT,                    -- "я хотел(а)"
    source          TEXT DEFAULT 'wiktionary', -- wiktionary / unimorph / llm
    verified        BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Derived words linked to the family
CREATE TABLE derivatives (
    id              SERIAL PRIMARY KEY,
    word_family_id  INTEGER NOT NULL REFERENCES word_families(id),
    surface_form    TEXT NOT NULL,           -- მონდომება
    part_of_speech  TEXT,                    -- noun
    meaning_en      TEXT,                    -- "effort, endeavor"
    meaning_ru      TEXT,                    -- "старание, усилие"
    source          TEXT DEFAULT 'wiktionary',
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Example sentences
CREATE TABLE corpus_examples (
    id              SERIAL PRIMARY KEY,
    sentence        TEXT NOT NULL,           -- "რა გინდა?"
    translation_en  TEXT,                    -- "What do you want?"
    translation_ru  TEXT,                    -- "Что ты хочешь?"
    source          TEXT,                    -- news / opensubtitles / llm
    level           TEXT,                    -- A1, A2, ...
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Many-to-many: examples ↔ word families, with highlight positions
CREATE TABLE corpus_links (
    id                  SERIAL PRIMARY KEY,
    corpus_example_id   INTEGER NOT NULL REFERENCES corpus_examples(id),
    word_family_id      INTEGER NOT NULL REFERENCES word_families(id),
    form_id             INTEGER REFERENCES forms(id),
    highlight_start     INTEGER,             -- char position in sentence
    highlight_end       INTEGER
);

-- Denormalized search index: all searchable strings point to a word family
CREATE TABLE search_index (
    id              SERIAL PRIMARY KEY,
    surface_form    TEXT NOT NULL,           -- Georgian form, or EN/RU translation
    word_family_id  INTEGER NOT NULL REFERENCES word_families(id),
    source_type     TEXT NOT NULL,           -- form / lemma / translation_en / translation_ru
    UNIQUE(surface_form, word_family_id, source_type)
);

-- Indexes
CREATE INDEX idx_search_surface ON search_index (surface_form);
CREATE INDEX idx_search_trgm ON search_index USING gin (surface_form gin_trgm_ops);
CREATE INDEX idx_forms_family ON forms (word_family_id);
CREATE INDEX idx_derivatives_family ON derivatives (word_family_id);
CREATE INDEX idx_corpus_links_family ON corpus_links (word_family_id);
CREATE INDEX idx_corpus_links_example ON corpus_links (corpus_example_id);
CREATE INDEX idx_word_families_lemma ON word_families (main_lemma);
CREATE INDEX idx_word_families_freq ON word_families (frequency_rank);
```

### 5.2 User Tables

```sql
CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    external_id     TEXT UNIQUE NOT NULL,    -- Firebase/Supabase UID
    email           TEXT,
    display_name    TEXT,
    native_language TEXT DEFAULT 'ru',       -- ru / en
    level           TEXT DEFAULT 'A1',
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Word-level status: unknown / learning / known
CREATE TABLE user_word_status (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    word_family_id  INTEGER NOT NULL REFERENCES word_families(id),
    status          TEXT NOT NULL CHECK (status IN ('unknown', 'learning', 'known')),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, word_family_id)
);

-- Form-level status (post-MVP, for advanced learners)
CREATE TABLE user_form_status (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    form_id         INTEGER NOT NULL REFERENCES forms(id),
    status          TEXT NOT NULL CHECK (status IN ('unknown', 'learning', 'known')),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, form_id)
);

-- Spaced repetition data (post-MVP)
CREATE TABLE user_reviews (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    word_family_id  INTEGER NOT NULL REFERENCES word_families(id),
    reviewed_at     TIMESTAMPTZ DEFAULT NOW(),
    quality         INTEGER CHECK (quality BETWEEN 1 AND 5), -- SM-2
    next_review_at  TIMESTAMPTZ,
    interval_days   REAL DEFAULT 1.0,
    ease_factor     REAL DEFAULT 2.5,
    UNIQUE(user_id, word_family_id)
);

CREATE TABLE user_settings (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) UNIQUE,
    translation_lang TEXT DEFAULT 'ru+en',  -- ru / en / ru+en
    screeve_mode    TEXT DEFAULT 'basic',    -- basic (4) / full (11)
    theme           TEXT DEFAULT 'light',    -- light / dark
    level           TEXT DEFAULT 'A1'
);

-- Indexes
CREATE INDEX idx_user_word_status_user ON user_word_status (user_id);
CREATE INDEX idx_user_word_status_status ON user_word_status (user_id, status);
CREATE INDEX idx_user_reviews_next ON user_reviews (user_id, next_review_at);
```

---

## 6. Search Logic

### 6.1 Algorithm

```
Input: query string q

Step 1: Detect language
  ა-ჰ  → Georgian
  a-z  → English
  а-я  → Russian

Step 2: Exact match
  SELECT word_family_id, source_type
  FROM search_index
  WHERE surface_form = q

Step 3: If no exact match → fuzzy search
  SELECT word_family_id, surface_form,
         similarity(surface_form, q) AS sim
  FROM search_index
  WHERE surface_form % q
  ORDER BY sim DESC
  LIMIT 10

Step 4: Return results
  - Single match → return Word Family card
  - Multiple matches → return primary (highest frequency) + disambiguation list
  - Fuzzy match → return card + typo warning banner
  - No match → "Word not found" + suggest feedback
```

### 6.2 Search Index Contents

| surface_form     | word_family_id | source_type      |
|------------------|----------------|------------------|
| მინდა            | 42             | form             |
| მინდოდა          | 42             | form             |
| უნდა             | 42             | lemma            |
| ნდომა            | 42             | lemma            |
| want             | 42             | translation_en   |
| to want          | 42             | translation_en   |
| хотеть           | 42             | translation_ru   |
| желать           | 42             | translation_ru   |
| სიმართლე         | 15             | lemma            |
| სიმართლეზე       | 15             | form             |
| truth            | 15             | translation_en   |
| правда           | 15             | translation_ru   |

---

## 7. Georgian Morphology Scope

### 7.1 Verb Screeves

Georgian has 11 screeves (tense-aspect-mood combinations) across 3 series:

| Series | Screeve            | Georgian          | MVP |
|--------|--------------------|-------------------|-----|
| I      | Present            | აწმყო             | ✅  |
| I      | Imperfect          | უწყვეტელი         | ✅  |
| I      | Present Subjunct.  | აწმყოს კავშირებითი | ❌  |
| I      | Future             | მყოფადი           | ✅  |
| I      | Conditional        | ხოლმეობითი        | ❌  |
| I      | Future Subjunct.   | მყოფადის კავშირ.   | ❌  |
| II     | Aorist             | წყვეტილი          | ✅  |
| II     | Aorist Subjunct.   | II კავშირებითი     | ❌  |
| III    | Perfect            | I თურმეობითი      | ❌  |
| III    | Pluperfect         | II თურმეობითი     | ❌  |
| III    | Perfect Subjunct.  | III კავშირებითი    | ❌  |

**MVP: 4 screeves × 6 persons = 24 base verb forms**
**Full: 11 screeves × 6 persons = 66 base verb forms**

### 7.2 Noun Declension

7 base cases: nominative, ergative, dative, genitive, instrumental, adverbial, vocative.

Plus postpositional forms (already present in Wiktionary data):
-ზე (on), -ში (in), -სთან (near), -კენ (towards), -გან (from), -მდე (until), -თვის (for), etc.

### 7.3 Additional Morphology

- Negation: არ (not), ვერ (cannot) — stored as form variants
- Particles: -ო (reported speech), -მეთქი/-თქო (quotative), -ც (emphatic)
- One verb can generate 200-300 searchable surface forms with all combinations

---

## 8. Form Translation Strategy

### 8.1 Template-Based Verb Translations

Instead of writing 24+ individual translations per verb, use templates per screeve:

```json
{
  "verb": "უნდა",
  "screeve_templates": {
    "present": {
      "en": "{subject} want(s)",
      "ru": "{subject} хочу/хочешь/хочет/хотим/хотите/хотят"
    },
    "imperfect": {
      "en": "{subject} wanted",
      "ru": "{subject} хотел(а)/хотели"
    }
  }
}
```

Subject substitution by person:

| Person | EN       | RU      |
|--------|----------|---------|
| 1sg    | I        | я       |
| 2sg    | you      | ты      |
| 3sg    | he/she   | он(а)   |
| 1pl    | we       | мы      |
| 2pl    | you      | вы      |
| 3pl    | they     | они     |

### 8.2 Translation Sources

| Source                    | Coverage    | Quality  | Cost   |
|---------------------------|-------------|----------|--------|
| kaikki.org EN Wiktionary  | ~18,500 EN  | Human    | Free   |
| kaikki.org RU Wiktionary  | Partial RU  | Human    | Free   |
| Claude API (batch en→ru)  | Gap-fill    | High     | ~$5    |
| Claude API (form transl.) | Templates   | High     | ~$10   |

Strategy: parse both EN and RU Wiktionary first, fill gaps with Claude API batch.

---

## 9. Data Sources & Pipeline

### 9.1 Primary Sources

**kaikki.org (Wiktionary extract) — MAIN**
- ~18,500 Georgian lemmas with English translations
- Includes: POS, etymology, IPA, declension forms with tags
- Postpositional forms already included and tagged
- Format: JSONL, one entry per lemma
- License: CC BY-SA 3.0

**UniMorph (github.com/unimorph/kat) — VERBS**
- 21,054 verb forms in 118 tables
- 69,236 noun forms in 3,644 tables
- 1,805 adjective forms
- Semi-automatically generated, verified by native speakers
- Format: TSV (lemma \t form \t tags)
- License: CC BY-SA 2.0

**Frequency Lists**
- Leipzig Corpora Collection: 10K-1M words (CC BY-4.0)
- OpenSubtitles: 50K+ words (conversational)
- Research corpus: 9,831 lemmas covering 66.77% of text

### 9.2 Pipeline

```
Step 1: Load kaikki.org JSONL
  → Create word_families from each lemma
  → Extract: translations (EN), POS, etymology, forms (incl. postpositions), derivatives
  → Result: ~18K word families, ~200K+ forms

Step 2: Load Russian Wiktionary from kaikki.org
  → Match lemmas to existing word_families
  → Add translations_ru
  → Result: partial RU coverage

Step 3: Enrich verbs from UniMorph
  → Match lemmas to existing word_families
  → Add missing verb forms with verified screeve tags
  → Result: +21K verified verb forms

Step 4: Add frequency data
  → For each surface form in frequency lists:
     - If in search_index → add frequency to word_family
     - If not found → mark as unknown
  → Sort word_families by cumulative frequency
  → Top 2,000 = MVP core vocabulary

Step 5: Fill gaps with Claude API (batch)
  → Top-2000 lemmas without RU translations → translate
  → Verb form templates → generate per-screeve translations
  → Corpus examples → generate 5,000 examples for top-500 words
  → All flagged: source="llm", verified=false

Step 6: Build search_index
  → Insert all Georgian forms (source_type=form)
  → Insert all lemmas (source_type=lemma)
  → Insert all EN translations (source_type=translation_en)
  → Insert all RU translations (source_type=translation_ru)
```

### 9.3 Form-to-Lemma Mapping

```python
# Pseudocode
unimorph = load_tsv("kat.tsv")
form_to_lemma = {form: (lemma, tags) for lemma, form, tags in unimorph}

wiktionary = load_json("kaikki-ka.jsonl")
lemma_dict = {entry.word: entry for entry in wiktionary}

freq_list = load_freq("ka_freq.txt")

for surface_form, frequency in freq_list:
    if surface_form in lemma_dict:
        family_id = get_or_create_family(surface_form)
        # Direct lemma match — add translations, forms from Wiktionary
    elif surface_form in form_to_lemma:
        lemma, tags = form_to_lemma[surface_form]
        family_id = get_or_create_family(lemma)
        # Inflected form — link to family with grammar tags
    else:
        unknown_words.append(surface_form)
```

### 9.4 Expected Data Volume

| Table            | Records (estimated) |
|------------------|---------------------|
| word_families    | ~18,000 total (~2,000 MVP priority) |
| forms            | ~300,000+ (including postpositions) |
| derivatives      | ~5,000              |
| corpus_examples  | ~5,000 (top-500 words, LLM-generated for MVP) |
| search_index     | ~350,000+ unique entries (Georgian + EN + RU) |

---

## 10. API Endpoints

### 10.1 Search

```
GET /api/search?q={query}&limit=10

Response:
{
  "query": "მინდა",
  "detected_language": "ka",
  "exact_match": {
    "word_family_id": 42,
    "lemma": "ნდომა",
    "part_of_speech": "verb",
    "translations_en": ["to want"],
    "translations_ru": ["хотеть"]
  },
  "also_found": [],           // disambiguation
  "fuzzy_correction": null    // or {"original": "თბოლისი", "corrected": "თბილისი"}
}
```

### 10.2 Word Family Card

```
GET /api/word/{word_family_id}?user_id={user_id}

Response:
{
  "id": 42,
  "main_lemma": "ნდომა",
  "part_of_speech": "verb",
  "translations_en": ["to want", "wanting"],
  "translations_ru": ["хотеть", "желать"],
  "frequency_rank": 87,
  "level": "A1",
  "metadata": {
    "grammar_note": "Indirect verb, subject in dative case"
  },
  "user_status": "learning",    // from user_word_status
  "forms_by_screeve": {
    "present": [
      {"surface_form": "მინდა", "person": "1sg", "translation_en": "I want", "translation_ru": "я хочу"},
      {"surface_form": "გინდა", "person": "2sg", "translation_en": "you want", "translation_ru": "ты хочешь"},
      ...
    ],
    "imperfect": [...],
    "aorist": [...],
    "future": [...]
  },
  "derivatives": [
    {"surface_form": "მონდომება", "meaning_en": "effort", "meaning_ru": "старание", "pos": "noun"},
    {"surface_form": "სანდომი", "meaning_en": "desirable", "meaning_ru": "желательный", "pos": "adj"}
  ],
  "examples": [
    {
      "sentence": "რა გინდა?",
      "translation_en": "What do you want?",
      "translation_ru": "Что ты хочешь?",
      "highlights": [{"start": 3, "end": 8, "form": "გინდა"}]
    }
  ]
}
```

### 10.3 User Progress

```
POST /api/user/status
Body: {"word_family_id": 42, "status": "learning"}

GET /api/user/words?status=learning&sort=frequency&limit=50

GET /api/user/stats
Response:
{
  "total_known": 156,
  "total_learning": 83,
  "total_unknown": 1761,      // out of MVP 2000
  "estimated_text_coverage": 0.18,
  "by_level": {
    "A1": {"known": 140, "total": 180},
    "A2": {"known": 16, "total": 400}
  },
  "streak_days": 3,
  "weekly_activity": [5, 12, 3, 0, 0, 0, 0]
}
```

---

## 11. UI Screens

### 11.1 Navigation

Four bottom tabs:

| Tab | Icon | Screen    | Purpose                    |
|-----|------|-----------|----------------------------|
| 1   | 🔍   | Search    | Main screen, search input  |
| 2   | 📚   | My Words  | Filter by status           |
| 3   | 📊   | Progress  | Stats and motivation       |
| 4   | ⚙️   | Settings  | Language, level, theme     |

### 11.2 Search Screen

- Large search input field (center of screen)
- Auto-detect language by alphabet (ka / en / ru)
- Recent searches (last 3)
- Word of the Day block (level-aware)

### 11.3 Word Family Card — Verb Example

```
┌──────────────────────────────────────┐
│ ← უნდა / ნდომა                 [♡]  │
│ verb · A1 · #87                      │
│                                      │
│ хотеть · to want                     │
│                                      │
│ [ не знаю ] [ учу ] [ ✓ знаю ]      │
│                                      │
│ ─── Forms ──────────────────────────  │
│                                      │
│ Present (აწმყო)                   ▼  │
│ ┌──────────────────────────────────┐ │
│ │ მინდა     я хочу      I want    │ │
│ │ გინდა     ты хочешь   you want  │ │
│ │ უნდა      он(а) хочет he wants  │ │
│ │ გვინდა    мы хотим    we want   │ │
│ │ გინდათ    вы хотите   you want  │ │
│ │ უნდათ     они хотят   they want │ │
│ └──────────────────────────────────┘ │
│                                      │
│ Imperfect (უწყვეტელი)            ▶  │
│ Aorist (წყვეტილი)                 ▶  │
│ Future (მყოფადი)                  ▶  │
│                                      │
│ ─── Examples ───────────────────────  │
│                                      │
│  "რა **გინდა**?"                     │
│   Что ты хочешь?                     │
│   What do you want?                  │
│                                      │
│ ─── Related ────────────────────────  │
│  მონდომება (старание / effort)       │
│  სანდომი (желательный / desirable)   │
│                                      │
└──────────────────────────────────────┘
```

### 11.4 Word Family Card — Noun Example

```
┌──────────────────────────────────────┐
│ ← სიმართლე                     [♡]  │
│ noun · A2 · #342                     │
│                                      │
│ правда, истина · truth               │
│                                      │
│ [ не знаю ] [ учу ] [ ✓ знаю ]      │
│                                      │
│ ─── Cases ──────────────────────────  │
│                                      │
│ Nom.   სიმართლე      правда         │
│ Erg.   სიმართლემ     правда (erg.)  │
│ Dat.   სიმართლეს     правде         │
│ Gen.   სიმართლის     правды         │
│ Inst.  სიმართლით     правдой        │
│ Voc.   სიმართლეო     правда!        │
│ Adv.   სიმართლად     по правде      │
│                                      │
│ ─── With postpositions ──────────  ▶ │
│  (სიმართლეზე, -ში, -კენ...)         │
│                                      │
│ ─── Derivatives ────────────────────  │
│  მართალი — правдивый / truthful      │
│                                      │
└──────────────────────────────────────┘
```

### 11.5 My Words Screen

- Tab bar: [All] [Unknown] [Learning] [Known]
- Count badges: 🔴 1,247  🟡 83  🟢 156
- List of words: lemma + primary translation + status dot
- Sort options: frequency / date added / alphabetical
- Tap → opens Word Family card
- Swipe right → cycle status

### 11.6 Progress Screen

- Progress bar: N / 2000 words known
- Estimated text coverage percentage
- Breakdown by CEFR level (A1, A2, B1, ...)
- Weekly activity chart (bar chart, Mon–Sun)
- Streak counter with fire emoji

### 11.7 Settings Screen

- Interface language: [ru] [en] [ka]
- Translation language: [ru + en] [only ru] [only en]
- Screeve display: [4 basic] [all 11]
- Level: [A1] [A2] [B1] [B2] [C1]
- Dark theme: toggle
- Offline data: download button (~2.3 MB)

---

## 12. Design Principles

**Georgian text large.** Minimum 18-20sp for Georgian characters. The Mkhedruli script is complex for beginners; small text causes strain.

**Color-coded statuses everywhere.**
- ⚪ Gray = unknown
- 🟡 Yellow = learning
- 🟢 Green = known

Consistent across: word card, word list, statistics.

**Minimum taps to result.** Open app → type word → see card (2 taps). Set status → 1 more tap on the card. No modals, no confirmations.

**Accordion for complexity.** Screeves collapsed by default (except present tense). Postpositions collapsed. User reveals complexity on demand.

**Bilingual by default.** Russian translation primary (larger font), English secondary (smaller). Respects user's native_language setting.

---

## 13. Development Phases

### Phase 0: Data (1-2 weeks)
- Download kaikki.org Georgian JSONL
- Download UniMorph kat TSV
- Download frequency lists
- Write merge/import pipeline
- Load into PostgreSQL
- Verify data quality and coverage

### Phase 1: Backend API (2-3 weeks)
- PostgreSQL schema + Alembic migrations
- FastAPI project structure
- SQLAlchemy models
- Search endpoint (exact + fuzzy)
- Word Family card endpoint
- User progress endpoints (status CRUD, stats)
- SQLAdmin panel setup

### Phase 2: Admin & Data Quality (1-2 weeks)
- SQLAdmin customization for word_families, forms
- Bulk import endpoint
- Claude API batch job for missing RU translations
- Claude API batch job for form translation templates
- Claude API batch job for corpus examples (top-500 words)
- Data verification workflow

### Phase 3: Mobile App (3-4 weeks)
- React Native (Expo) project setup
- Search screen
- Word Family card screen (verb + noun variants)
- My Words screen with status management
- Progress screen with statistics
- Settings screen
- Authentication (Firebase/Supabase)

### Phase 4: Post-MVP Features (ongoing)
- Spaced repetition (SM-2)
- Per-form status tracking
- Grammar patterns navigator
- Word of the Day push notifications
- Sentence parser
- Anki export
- Offline mode (SQLite on device)
- Camera OCR

---

## 14. Key Decisions Log

| Decision | Choice | Rationale |
|----------|--------|-----------|
| MVP screeves | 4 of 11 | Present, Imperfect, Aorist, Future cover ~90% of usage |
| MVP vocabulary | Top 2,000 words | 9,831 lemmas = 66.77% text coverage; 2,000 is achievable |
| Translation languages | RU + EN always | Primary audience is Russian-speaking |
| Search architecture | Denormalized search_index | Single table for all languages, simple and fast |
| Fuzzy search | pg_trgm | No extra infrastructure, works with Georgian script |
| Admin panel | SQLAdmin | Zero extra code, integrates with SQLAlchemy models |
| Mobile framework | React Native (Expo) | Cross-platform from one codebase, sufficient for content app |
| Postposition handling | Already in Wiktionary | No special parsing needed — kaikki.org includes tagged postpositional forms |
| Form translations | Template-based | One translation per screeve, not per form. Reduces work 6x |
| RU translations source | Wiktionary RU + Claude API | Human-verified base, LLM fills gaps |

---

## 15. Open Questions

- **Corpus source for post-MVP:** Parse news sites vs use existing parallel corpora vs expand LLM-generated examples?
- **Verification workflow:** How to efficiently verify LLM-generated translations and examples? Community contributions?
- **Disambiguation UX:** How to handle high-frequency homonyms gracefully on mobile?
- **Monetization:** Free with ads? Freemium (basic free, spaced repetition paid)? One-time purchase?
- **Localization of UI:** Support Georgian-language interface for native speakers using app as general dictionary?
