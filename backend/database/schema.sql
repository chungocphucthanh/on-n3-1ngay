-- N3 Mazii Local Exam Hub - Single Source of Truth SQLite Schema
-- Requires SQLite 3.35+ with FTS5 enabled.
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;

CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path_or_url TEXT NOT NULL UNIQUE,
    sha256 TEXT,
    source_type TEXT NOT NULL,
    meta_json TEXT NOT NULL DEFAULT '{}',
    imported_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS exams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    exam_type TEXT NOT NULL CHECK (exam_type IN ('full_mock', 'section_pack', 'skill_drill')),
    is_official_format INTEGER NOT NULL DEFAULT 0 CHECK (is_official_format IN (0, 1)),
    description TEXT NOT NULL DEFAULT '',
    mock_category TEXT NOT NULL DEFAULT '',
    source_id INTEGER REFERENCES sources(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    section_code TEXT NOT NULL CHECK (section_code IN ('moji_goi', 'bunpou_dokkai', 'choukai')),
    title TEXT NOT NULL,
    time_limit_sec INTEGER NOT NULL,
    order_index INTEGER NOT NULL DEFAULT 1,
    UNIQUE(exam_id, section_code)
);

CREATE TABLE IF NOT EXISTS passages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
    mondai_number INTEGER NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    content_ja TEXT NOT NULL DEFAULT '',
    content_furigana_html TEXT NOT NULL DEFAULT '',
    translation_vi TEXT NOT NULL DEFAULT '',
    media_image_path TEXT,
    transcript_ja TEXT NOT NULL DEFAULT '',
    transcript_vi TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
    passage_id INTEGER REFERENCES passages(id) ON DELETE SET NULL,
    source_id INTEGER REFERENCES sources(id) ON DELETE SET NULL,
    skill_domain TEXT NOT NULL CHECK (skill_domain IN ('kanji', 'vocab', 'grammar', 'reading', 'listening', 'speaking')),
    mondai_number INTEGER NOT NULL,
    question_number INTEGER NOT NULL DEFAULT 1,
    stem_ja TEXT NOT NULL,
    stem_furigana_html TEXT NOT NULL DEFAULT '',
    options_json TEXT NOT NULL,
    hide_option_text_in_exam INTEGER NOT NULL DEFAULT 0 CHECK (hide_option_text_in_exam IN (0, 1)),
    star_target_index INTEGER,
    star_correct_order_json TEXT,
    correct_option INTEGER CHECK (correct_option IS NULL OR (correct_option >= 1 AND correct_option <= 4)),
    weight REAL NOT NULL DEFAULT 1.0,
    explanation_vi TEXT NOT NULL DEFAULT '',
    option_breakdown_json TEXT NOT NULL DEFAULT '[]',
    evidence_quote_ja TEXT NOT NULL DEFAULT '',
    audio_path TEXT,
    audio_start_sec REAL,
    audio_end_sec REAL,
    image_path TEXT,
    tags_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'quarantine')),
    content_hash TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS vocab_cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    word_ja TEXT NOT NULL,
    reading_kana TEXT NOT NULL DEFAULT '',
    romaji TEXT NOT NULL DEFAULT '',
    han_viet TEXT NOT NULL DEFAULT '',
    han_viet_ascii TEXT NOT NULL DEFAULT '',
    meaning_vi TEXT NOT NULL DEFAULT '',
    meaning_en TEXT NOT NULL DEFAULT '',
    example_ja TEXT NOT NULL DEFAULT '',
    example_vi TEXT NOT NULL DEFAULT '',
    pos_tags TEXT NOT NULL DEFAULT '',
    category_tags TEXT NOT NULL DEFAULT '',
    audio_path TEXT,
    example_audio_path TEXT,
    jlpt_level TEXT NOT NULL DEFAULT 'N3',
    source_id INTEGER REFERENCES sources(id) ON DELETE SET NULL,
    srs_repetitions INTEGER NOT NULL DEFAULT 0,
    srs_interval_days INTEGER NOT NULL DEFAULT 0,
    srs_ease_factor REAL NOT NULL DEFAULT 2.5,
    srs_next_review_at TEXT,
    is_user_saved INTEGER NOT NULL DEFAULT 0 CHECK (is_user_saved IN (0, 1)),
    UNIQUE(word_ja, reading_kana)
);

CREATE TABLE IF NOT EXISTS kanji_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    literal TEXT NOT NULL UNIQUE,
    han_viet TEXT NOT NULL DEFAULT '',
    han_viet_ascii TEXT NOT NULL DEFAULT '',
    onyomi_json TEXT NOT NULL DEFAULT '[]',
    kunyomi_json TEXT NOT NULL DEFAULT '[]',
    radical TEXT NOT NULL DEFAULT '',
    stroke_count INTEGER NOT NULL DEFAULT 0,
    jlpt_level TEXT NOT NULL DEFAULT '',
    meaning_vi TEXT NOT NULL DEFAULT '',
    meaning_en TEXT NOT NULL DEFAULT '',
    svg_paths_json TEXT NOT NULL DEFAULT '[]',
    examples_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS grammar_points (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern_ja TEXT NOT NULL UNIQUE,
    reading_kana TEXT NOT NULL DEFAULT '',
    meaning_vi TEXT NOT NULL DEFAULT '',
    formation_rule TEXT NOT NULL DEFAULT '',
    explanation_vi TEXT NOT NULL DEFAULT '',
    examples_json TEXT NOT NULL DEFAULT '[]',
    jlpt_level TEXT NOT NULL DEFAULT 'N3',
    source_id INTEGER REFERENCES sources(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER REFERENCES exams(id) ON DELETE SET NULL,
    mode TEXT NOT NULL CHECK (mode IN ('full_mock', 'section_pack', 'skill_drill')),
    strict_mode INTEGER NOT NULL DEFAULT 0 CHECK (strict_mode IN (0, 1)),
    status TEXT NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed', 'abandoned')),
    current_section_code TEXT,
    config_json TEXT NOT NULL DEFAULT '{}',
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    col1_score INTEGER,
    col2_score INTEGER,
    col3_score INTEGER,
    total_score INTEGER,
    passed INTEGER CHECK (passed IS NULL OR passed IN (0, 1)),
    fail_reasons_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS attempt_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    section_code TEXT NOT NULL,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    selected_option INTEGER,
    star_order_json TEXT,
    is_correct INTEGER CHECK (is_correct IS NULL OR is_correct IN (0, 1)),
    is_flagged INTEGER NOT NULL DEFAULT 0 CHECK (is_flagged IN (0, 1)),
    time_spent_sec REAL NOT NULL DEFAULT 0.0,
    answered_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(attempt_id, question_id)
);

CREATE TABLE IF NOT EXISTS section_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    section_code TEXT NOT NULL CHECK (section_code IN ('moji_goi', 'bunpou_dokkai', 'choukai')),
    raw_earned_weight REAL NOT NULL DEFAULT 0.0,
    raw_max_weight REAL NOT NULL DEFAULT 0.0,
    scaled_score_60 INTEGER NOT NULL DEFAULT 0,
    correct_count INTEGER NOT NULL DEFAULT 0,
    total_count INTEGER NOT NULL DEFAULT 0,
    accuracy_pct REAL NOT NULL DEFAULT 0.0,
    avg_time_sec REAL NOT NULL DEFAULT 0.0,
    mondai_breakdown_json TEXT NOT NULL DEFAULT '[]',
    submitted_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(attempt_id, section_code)
);

CREATE TABLE IF NOT EXISTS mistake_srs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL UNIQUE REFERENCES questions(id) ON DELETE CASCADE,
    repetitions INTEGER NOT NULL DEFAULT 0,
    consecutive_correct INTEGER NOT NULL DEFAULT 0,
    interval_days INTEGER NOT NULL DEFAULT 1,
    ease_factor REAL NOT NULL DEFAULT 2.5,
    next_review_at TEXT NOT NULL DEFAULT (datetime('now')),
    mistake_count INTEGER NOT NULL DEFAULT 1,
    last_wrong_at TEXT NOT NULL DEFAULT (datetime('now')),
    graduated INTEGER NOT NULL DEFAULT 0 CHECK (graduated IN (0, 1))
);

CREATE TABLE IF NOT EXISTS speaking_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER REFERENCES questions(id) ON DELETE SET NULL,
    prompt_type TEXT NOT NULL CHECK (prompt_type IN ('shadowing', 'mondai5_reflex')),
    reference_ja TEXT NOT NULL,
    reference_kana TEXT NOT NULL,
    transcript_ja TEXT NOT NULL,
    transcript_kana TEXT NOT NULL,
    mora_accuracy_pct REAL NOT NULL DEFAULT 0.0,
    speech_rate_mora_sec REAL NOT NULL DEFAULT 0.0,
    diff_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS exam_section_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    display_question_number INTEGER NOT NULL DEFAULT 1,
    order_index INTEGER NOT NULL DEFAULT 1,
    UNIQUE(section_id, question_id)
);

-- Full-Text Search (FTS5) indexes for sub-10ms Mazii dictionary lookups
CREATE VIRTUAL TABLE IF NOT EXISTS dict_vocab_fts USING fts5(
    vocab_id UNINDEXED,
    word_ja,
    reading_kana,
    romaji,
    han_viet,
    han_viet_ascii,
    meaning_vi,
    meaning_en,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE VIRTUAL TABLE IF NOT EXISTS dict_kanji_fts USING fts5(
    kanji_id UNINDEXED,
    literal,
    han_viet,
    han_viet_ascii,
    onyomi,
    kunyomi,
    meaning_vi,
    meaning_en,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE VIRTUAL TABLE IF NOT EXISTS dict_grammar_fts USING fts5(
    grammar_id UNINDEXED,
    pattern_ja,
    meaning_vi,
    formation_rule,
    explanation_vi,
    tokenize='unicode61 remove_diacritics 2'
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_questions_section_mondai_status
    ON questions(section_id, mondai_number, status);
CREATE INDEX IF NOT EXISTS idx_questions_skill_status
    ON questions(skill_domain, status);
CREATE INDEX IF NOT EXISTS idx_questions_content_hash
    ON questions(content_hash);
CREATE INDEX IF NOT EXISTS idx_vocab_cards_word_ja
    ON vocab_cards(word_ja);
CREATE INDEX IF NOT EXISTS idx_vocab_cards_reading_kana
    ON vocab_cards(reading_kana);
CREATE INDEX IF NOT EXISTS idx_vocab_cards_jlpt
    ON vocab_cards(jlpt_level, is_user_saved);
CREATE INDEX IF NOT EXISTS idx_attempt_answers_attempt_section
    ON attempt_answers(attempt_id, section_code);
CREATE INDEX IF NOT EXISTS idx_mistake_srs_due
    ON mistake_srs(graduated, next_review_at);
CREATE INDEX IF NOT EXISTS idx_esq_section_order
    ON exam_section_questions(section_id, order_index, display_question_number);
