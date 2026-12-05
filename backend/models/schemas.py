"""Pydantic v2 request and response schemas strictly matching docs/api_contract.json."""

from __future__ import annotations

from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator

SectionCode = Literal["moji_goi", "bunpou_dokkai", "choukai"]
ExamType = Literal["full_mock", "section_pack", "skill_drill"]
SkillDomain = Literal["kanji", "vocab", "grammar", "reading", "listening", "speaking"]
DrillSkillDomain = Literal[
    "kanji", "vocab", "grammar", "star_puzzle", "reading", "listening", "speaking"
]
AttemptStatus = Literal["in_progress", "completed", "abandoned"]
PromptType = Literal["shadowing", "mondai5_reflex"]


# ---------------------------------------------------------------------------
# Health & Dashboard
# ---------------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    db_ready: bool
    ffmpeg_available: bool


class DashboardTotals(BaseModel):
    exams: int
    full_mocks: int
    section_packs: int
    skill_drills: int
    active_questions: int
    quarantine_questions: int
    vocab_cards: int
    kanji_entries: int
    grammar_points: int
    listening_clips: int


class SkillStat(BaseModel):
    skill_domain: str
    total: int
    attempted: int
    correct: int
    accuracy_pct: float


class PredictedJlpt(BaseModel):
    col1_language: int
    col2_reading: int
    col3_listening: int
    total: int
    predicted_pass: bool
    basis_attempts: int


class SrsDueToday(BaseModel):
    mistakes_due: int
    flashcards_due: int


class RecentAttempt(BaseModel):
    attempt_id: int
    exam_title: str
    mode: ExamType
    status: AttemptStatus
    started_at: str
    completed_at: Optional[str] = None
    col1_score: Optional[int] = None
    col2_score: Optional[int] = None
    col3_score: Optional[int] = None
    total_score: Optional[int] = None
    passed: Optional[bool] = None


class DashboardSummaryResponse(BaseModel):
    totals: DashboardTotals
    skill_stats: list[SkillStat]
    predicted_jlpt: PredictedJlpt
    srs_due_today: SrsDueToday
    recent_attempts: list[RecentAttempt]


# ---------------------------------------------------------------------------
# Exams & Attempts
# ---------------------------------------------------------------------------
class SectionSummary(BaseModel):
    id: int
    section_code: SectionCode
    title: str
    time_limit_sec: int
    order_index: int
    question_count: int


class ExamSummary(BaseModel):
    id: int
    title: str
    exam_type: ExamType
    is_official_format: bool
    description: str
    mock_category: str = ""
    level: str = "N3"
    attempt_status: Literal["not_started", "in_progress", "completed"] = "not_started"
    in_progress_attempt_id: Optional[int] = None
    best_passed: Optional[bool] = None
    best_scaled_score_60: Optional[int] = None
    best_correct_count: Optional[int] = None
    best_total_count: Optional[int] = None
    best_total_score_180: Optional[int] = None
    total_questions: int
    total_duration_sec: int
    sections: list[SectionSummary]


class ExamListResponse(BaseModel):
    exams: list[ExamSummary]


class ExamDetailResponse(BaseModel):
    id: int
    title: str
    exam_type: str
    is_official_format: bool
    description: str
    mock_category: str = ""
    level: str = "N3"
    sections: list[SectionSummary]


class StartExamRequest(BaseModel):
    exam_id: int
    section_code: Optional[SectionCode] = None
    strict_mode: bool = False


class ExamMeta(BaseModel):
    id: Optional[int] = None
    title: str
    exam_type: str
    mock_category: str = ""


class ExamPassage(BaseModel):
    id: int
    mondai_number: int
    title: str
    content_ja: str
    content_furigana_html: Optional[str] = None
    media_image_url: Optional[str] = None


class ExamQuestion(BaseModel):
    id: int
    section_code: str
    passage_id: Optional[int] = None
    skill_domain: str
    mondai_number: int
    question_number: int
    stem_ja: str
    stem_furigana_html: Optional[str] = None
    options: list[str]
    hide_option_text_in_exam: bool
    star_target_index: Optional[int] = None
    weight: float
    audio_url: Optional[str] = None
    image_url: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class SavedAnswerItem(BaseModel):
    question_id: int
    selected_option: Optional[int] = None
    star_order: Optional[list[int]] = None
    is_flagged: bool = False
    time_spent_sec: float = 0.0


class StartExamResponse(BaseModel):
    attempt_id: int
    mode: ExamType
    strict_mode: bool
    exam: ExamMeta
    sections: list[SectionSummary]
    active_section_code: SectionCode
    time_limit_sec: int
    passages: list[ExamPassage]
    questions: list[ExamQuestion]
    saved_answers: list[SavedAnswerItem]


class GenerateDrillRequest(BaseModel):
    skill_domain: DrillSkillDomain
    mondai_numbers: Optional[list[int]] = None
    tags: Optional[list[str]] = None
    limit: int = Field(default=20, ge=1, le=100)
    time_limit_sec: Optional[int] = Field(default=None, ge=1)
    immediate_feedback: bool = False


class GenerateDrillResponse(BaseModel):
    attempt_id: int
    mode: Literal["skill_drill"] = "skill_drill"
    section_code: SectionCode
    time_limit_sec: int
    passages: list[ExamPassage]
    questions: list[ExamQuestion]


class SaveProgressRequest(BaseModel):
    section_code: Optional[str] = None
    answers: list[SavedAnswerItem]


class SaveProgressResponse(BaseModel):
    saved_count: int
    attempt_id: int


class SubmitSectionRequest(BaseModel):
    section_code: SectionCode
    answers: list[SavedAnswerItem]


class SectionResultSummary(BaseModel):
    section_code: str
    raw_earned_weight: float
    raw_max_weight: float
    scaled_score_60: int
    correct_count: int
    total_count: int
    accuracy_pct: float
    avg_time_sec: float


class MondaiBreakdownItem(BaseModel):
    mondai_number: int
    skill_domain: str
    correct: int
    total: int
    accuracy_pct: float
    earned_weight: float
    max_weight: float


class GradedPassage(BaseModel):
    id: int
    mondai_number: int
    title: str
    content_ja: str
    content_furigana_html: str
    translation_vi: str
    media_image_url: Optional[str] = None
    transcript_ja: str
    transcript_vi: str


class OptionBreakdownItem(BaseModel):
    option_number: int
    text: str
    reading_kana: str = ""
    han_viet: str = ""
    meaning_vi: str = ""
    is_correct: bool = False


class GradedQuestion(BaseModel):
    id: int
    section_code: str
    passage_id: Optional[int] = None
    skill_domain: str
    mondai_number: int
    question_number: int
    stem_ja: str
    stem_furigana_html: str
    options: list[str]
    hide_option_text_in_exam: bool
    star_target_index: Optional[int] = None
    star_correct_order: Optional[list[int]] = None
    selected_option: Optional[int] = None
    correct_option: Optional[int] = None
    is_correct: bool
    is_flagged: bool
    weight: float
    explanation_vi: str
    option_breakdown: list[OptionBreakdownItem] = Field(default_factory=list)
    evidence_quote_ja: str
    audio_url: Optional[str] = None
    image_url: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class CheckDrillAnswerRequest(BaseModel):
    attempt_id: int
    question_id: int
    selected_option: Optional[int] = Field(default=None, ge=1, le=4)
    star_order: Optional[list[int]] = None


class CheckDrillAnswerResponse(BaseModel):
    attempt_id: int
    is_correct: bool
    graded_question: GradedQuestion


class FinalJlptResult(BaseModel):
    col1_language: int
    col2_reading: int
    col3_listening: int
    total: int
    passed: bool
    fail_reasons: list[str]


class SubmitSectionResponse(BaseModel):
    attempt_id: int
    section_result: SectionResultSummary
    mondai_breakdown: list[MondaiBreakdownItem]
    graded_passages: list[GradedPassage]
    graded_questions: list[GradedQuestion]
    next_section_code: Optional[str] = None
    final_jlpt_result: Optional[FinalJlptResult] = None


class AttemptDetailResponse(BaseModel):
    attempt_id: int
    exam: dict[str, Any]
    mode: str
    strict_mode: bool
    status: AttemptStatus
    current_section_code: Optional[str] = None
    sections: list[SectionSummary]
    active_section_code: Optional[str] = None
    time_limit_sec: int
    passages: list[Union[GradedPassage, ExamPassage]]
    questions: list[Union[GradedQuestion, ExamQuestion]]
    saved_answers: list[SavedAnswerItem]
    section_results: list[SectionResultSummary]
    final_jlpt_result: Optional[FinalJlptResult] = None


# ---------------------------------------------------------------------------
# Dictionary & Morphological Analysis
# ---------------------------------------------------------------------------
class VocabEntry(BaseModel):
    id: int
    word_ja: str
    reading_kana: str
    romaji: str
    han_viet: str
    meaning_vi: str
    meaning_en: str
    example_ja: str
    example_vi: str
    pos_tags: str
    category_tags: str
    audio_url: Optional[str] = None
    jlpt_level: str
    is_user_saved: bool


class KanjiEntry(BaseModel):
    id: int
    literal: str
    han_viet: str
    onyomi: list[str]
    kunyomi: list[str]
    radical: str
    stroke_count: int
    jlpt_level: str
    meaning_vi: str
    meaning_en: str
    svg_paths: list[str]


class GrammarExample(BaseModel):
    ja: str
    vi: str


class GrammarEntry(BaseModel):
    id: int
    pattern_ja: str
    reading_kana: str
    meaning_vi: str
    formation_rule: str
    explanation_vi: str
    examples: list[GrammarExample]
    jlpt_level: str


class DictSearchResponse(BaseModel):
    query: str
    latency_ms: float
    vocab: list[VocabEntry]
    kanji: list[KanjiEntry]
    grammar: list[GrammarEntry]


class KanjiDetailResponse(BaseModel):
    kanji: KanjiEntry
    related_vocab: list[VocabEntry]


class AnalyzeSelectionRequest(BaseModel):
    text: str = Field(..., min_length=1)


class MorphToken(BaseModel):
    surface: str
    lemma: str
    reading_kana: str
    pos: str


class AnalyzeSelectionResponse(BaseModel):
    text: str
    tokens: list[MorphToken]
    vocab_matches: list[VocabEntry]
    kanji_breakdown: list[KanjiEntry]
    grammar_matches: list[GrammarEntry]


# ---------------------------------------------------------------------------
# Flashcards & Mistakes SRS
# ---------------------------------------------------------------------------
class Flashcard(BaseModel):
    id: int
    word_ja: str
    reading_kana: str
    romaji: str
    han_viet: str
    meaning_vi: str
    meaning_en: str
    example_ja: str
    example_vi: str
    category_tags: str
    audio_url: Optional[str] = None
    example_audio_url: Optional[str] = None
    jlpt_level: str
    srs_repetitions: int
    srs_interval_days: int
    srs_ease_factor: float
    srs_next_review_at: Optional[str] = None
    is_user_saved: bool


class FlashcardListResponse(BaseModel):
    total: int
    cards: list[Flashcard]


class FlashcardMasteryBuckets(BaseModel):
    unlearned: int
    fuzzy: int
    familiar: int
    mastered: int


class FlashcardCategoryCount(BaseModel):
    name: str
    count: int


class FlashcardSummaryResponse(BaseModel):
    total: int
    saved_count: int
    due_count: int
    buckets: FlashcardMasteryBuckets
    categories: list[FlashcardCategoryCount]


class SaveFlashcardRequest(BaseModel):
    vocab_id: Optional[int] = None
    word_ja: str
    reading_kana: str = ""
    han_viet: str = ""
    meaning_vi: str = ""


class SaveFlashcardResponse(BaseModel):
    card: Flashcard


class ReviewFlashcardRequest(BaseModel):
    quality: int = Field(..., ge=0, le=5)


class ReviewFlashcardResponse(BaseModel):
    card_id: int
    srs_repetitions: int
    srs_interval_days: int
    srs_ease_factor: float
    srs_next_review_at: str


class MistakeItem(BaseModel):
    srs_id: int
    question_id: int
    mistake_count: int
    consecutive_correct: int
    interval_days: int
    next_review_at: str
    graduated: bool
    question: GradedQuestion


class MistakesDueResponse(BaseModel):
    total_due: int
    items: list[MistakeItem]


class ReviewMistakeRequest(BaseModel):
    is_correct: bool


class ReviewMistakeResponse(BaseModel):
    question_id: int
    consecutive_correct: int
    interval_days: int
    ease_factor: float
    next_review_at: str
    graduated: bool


# ---------------------------------------------------------------------------
# Speaking & Shadowing
# ---------------------------------------------------------------------------
class SpeakingPrompt(BaseModel):
    id: str
    question_id: Optional[int] = None
    prompt_type: PromptType
    title: str
    prompt_ja: str
    reference_ja: str
    reference_kana: str
    translation_vi: str
    audio_url: Optional[str] = None


class SpeakingPromptsResponse(BaseModel):
    prompts: list[SpeakingPrompt]


class MoraDiffItem(BaseModel):
    mora: str
    status: Literal["correct", "missing", "extra", "sub"]
    expected: Optional[str] = None
    actual: Optional[str] = None


class SpeakingEvaluateResponse(BaseModel):
    session_id: int
    prompt_type: str
    reference_ja: str
    reference_kana: str
    transcript_ja: str
    transcript_kana: str
    mora_accuracy_pct: float
    speech_rate_mora_sec: float
    duration_sec: float
    engine_device: str
    mora_diff: list[MoraDiffItem]


# ---------------------------------------------------------------------------
# Quarantine Queue
# ---------------------------------------------------------------------------
class QuarantineItem(BaseModel):
    id: int
    exam_title: str
    section_code: str
    skill_domain: str
    mondai_number: int
    question_number: int
    stem_ja: str
    options: list[str]
    correct_option: Optional[int] = None
    explanation_vi: str
    source_path: str
    audio_url: Optional[str] = None
    image_url: Optional[str] = None
    tags: list[str]


class QuarantineListResponse(BaseModel):
    total: int
    items: list[QuarantineItem]


class UpdateQuarantineRequest(BaseModel):
    stem_ja: str = Field(..., min_length=1)
    options: list[str]
    correct_option: int
    explanation_vi: str = ""
    skill_domain: Optional[SkillDomain] = None
    mondai_number: Optional[int] = Field(default=None, ge=1, le=7)

    @model_validator(mode="after")
    def validate_options_and_answer(self) -> "UpdateQuarantineRequest":
        if len(self.options) not in (3, 4):
            raise ValueError("options must contain either 3 or 4 choices")
        if not (1 <= self.correct_option <= len(self.options)):
            raise ValueError(
                f"correct_option must be between 1 and {len(self.options)}"
            )
        return self


class UpdateQuarantineResponse(BaseModel):
    id: int
    status: str
    correct_option: int


class DeleteQuarantineResponse(BaseModel):
    deleted: bool
    id: int
