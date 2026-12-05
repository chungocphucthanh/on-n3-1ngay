export type SectionCode = 'moji_goi' | 'bunpou_dokkai' | 'choukai';
export type ExamType = 'full_mock' | 'section_pack' | 'skill_drill';
export type MockCategory =
  | 'full_mock'
  | 'kanji_mock'
  | 'vocab_mock'
  | 'moji_goi_mock'
  | 'grammar_mock'
  | 'reading_mock'
  | 'listening_mock'
  | 'bunpou_dokkai_mock';
export type ExamAttemptStatus = 'not_started' | 'in_progress' | 'completed';
export type SkillDomain = 'kanji' | 'vocab' | 'grammar' | 'reading' | 'listening' | 'speaking';
export type DrillSkillDomain = SkillDomain | 'star_puzzle';
export type AttemptStatus = 'in_progress' | 'completed' | 'abandoned';
export type DictTab = 'all' | 'vocab' | 'kanji' | 'grammar';
export type FlashcardCategory = 'Hán Việt' | 'Thuần Nhật' | 'Katakana' | 'Phó từ' | 'Từ láy';
export type SpeakingPromptType = 'shadowing' | 'mondai5_reflex';
export type MoraDiffStatus = 'correct' | 'missing' | 'extra' | 'sub';

export interface HealthResponse {
  status: string;
  db_ready: boolean;
  ffmpeg_available: boolean;
}

export interface DashboardTotals {
  exams: number;
  full_mocks: number;
  section_packs: number;
  skill_drills: number;
  active_questions: number;
  quarantine_questions: number;
  vocab_cards: number;
  kanji_entries: number;
  grammar_points: number;
  listening_clips: number;
}

export interface SkillStat {
  skill_domain: string;
  total: number;
  attempted: number;
  correct: number;
  accuracy_pct: number;
}

export interface PredictedJlpt {
  col1_language: number;
  col2_reading: number;
  col3_listening: number;
  total: number;
  predicted_pass: boolean;
  basis_attempts: number;
}

export interface SrsDueToday {
  mistakes_due: number;
  flashcards_due: number;
}

export interface RecentAttempt {
  attempt_id: number;
  exam_title: string;
  mode: ExamType;
  status: AttemptStatus;
  started_at: string;
  completed_at: string | null;
  col1_score: number | null;
  col2_score: number | null;
  col3_score: number | null;
  total_score: number | null;
  passed: boolean | null;
}

export interface DashboardSummaryResponse {
  totals: DashboardTotals;
  skill_stats: SkillStat[];
  predicted_jlpt: PredictedJlpt;
  srs_due_today: SrsDueToday;
  recent_attempts: RecentAttempt[];
}

export interface SectionSummary {
  id: number;
  section_code: SectionCode;
  title: string;
  time_limit_sec: number;
  order_index: number;
  question_count: number;
}

export interface ExamSummary {
  id: number;
  title: string;
  exam_type: ExamType;
  mock_category?: string;
  level?: string;
  is_official_format: boolean;
  description: string;
  total_questions: number;
  total_duration_sec: number;
  sections: SectionSummary[];
  attempt_status?: ExamAttemptStatus;
  in_progress_attempt_id?: number | null;
  best_passed?: boolean | null;
  best_scaled_score_60?: number | null;
  best_correct_count?: number | null;
  best_total_count?: number | null;
  best_total_score_180?: number | null;
}

export interface ExamsListResponse {
  exams: ExamSummary[];
}

export interface ExamDetailResponse {
  id: number;
  title: string;
  exam_type: string;
  mock_category?: string;
  is_official_format: boolean;
  description: string;
  sections: SectionSummary[];
}

export interface ExamPassage {
  id: number;
  mondai_number: number;
  title: string;
  content_ja: string;
  content_furigana_html: string | null;
  media_image_url: string | null;
}

export interface ExamQuestion {
  id: number;
  section_code: string;
  passage_id: number | null;
  skill_domain: string;
  mondai_number: number;
  question_number: number;
  stem_ja: string;
  stem_furigana_html: string | null;
  options: string[];
  hide_option_text_in_exam: boolean;
  star_target_index: number | null;
  weight: number;
  audio_url: string | null;
  image_url: string | null;
  tags: string[];
}

export interface SavedAnswer {
  question_id: number;
  selected_option: number | null;
  star_order: number[] | null;
  is_flagged: boolean;
  time_spent_sec: number;
}

export interface StartExamRequest {
  exam_id: number;
  section_code?: SectionCode;
  strict_mode?: boolean;
}

export interface StartExamResponse {
  attempt_id: number;
  mode: ExamType;
  strict_mode: boolean;
  exam: {
    id: number;
    title: string;
    exam_type: string;
  };
  sections: SectionSummary[];
  active_section_code: SectionCode;
  time_limit_sec: number;
  passages: ExamPassage[];
  questions: ExamQuestion[];
  saved_answers: SavedAnswer[];
}

export interface GenerateDrillRequest {
  skill_domain: DrillSkillDomain;
  mondai_numbers?: number[] | null;
  tags?: string[] | null;
  limit?: number;
  time_limit_sec?: number | null;
  immediate_feedback?: boolean;
}

export interface GenerateDrillResponse {
  attempt_id: number;
  mode: 'skill_drill';
  section_code: SectionCode;
  time_limit_sec: number;
  passages: ExamPassage[];
  questions: ExamQuestion[];
}

export interface OptionBreakdownItem {
  option_number: number;
  text: string;
  reading_kana: string;
  han_viet: string;
  meaning_vi: string;
  is_correct: boolean;
}

export interface CheckDrillAnswerRequest {
  attempt_id: number;
  question_id: number;
  selected_option?: number | null;
  star_order?: number[] | null;
}

export interface CheckDrillAnswerResponse {
  attempt_id: number;
  is_correct: boolean;
  graded_question: GradedQuestion;
}

export interface SectionResult {
  section_code: string;
  raw_earned_weight: number;
  raw_max_weight: number;
  scaled_score_60: number;
  correct_count: number;
  total_count: number;
  accuracy_pct: number;
  avg_time_sec: number;
}

export interface MondaiBreakdown {
  mondai_number: number;
  skill_domain: string;
  correct: number;
  total: number;
  accuracy_pct: number;
  earned_weight: number;
  max_weight: number;
}

export interface GradedPassage {
  id: number;
  mondai_number: number;
  title: string;
  content_ja: string;
  content_furigana_html: string;
  translation_vi: string;
  media_image_url: string | null;
  transcript_ja: string;
  transcript_vi: string;
}

export interface GradedQuestion {
  id: number;
  section_code: string;
  passage_id: number | null;
  skill_domain: string;
  mondai_number: number;
  question_number: number;
  stem_ja: string;
  stem_furigana_html: string;
  options: string[];
  hide_option_text_in_exam: boolean;
  star_target_index: number | null;
  star_correct_order: number[] | null;
  selected_option: number | null;
  correct_option: number | null;
  is_correct: boolean;
  is_flagged: boolean;
  weight: number;
  explanation_vi: string;
  evidence_quote_ja: string;
  option_breakdown?: OptionBreakdownItem[];
  audio_url: string | null;
  image_url: string | null;
  tags: string[];
}

export interface FinalJlptResult {
  col1_language: number;
  col2_reading: number;
  col3_listening: number;
  total: number;
  passed: boolean;
  fail_reasons: string[];
}

export interface AttemptDetailResponse {
  attempt_id: number;
  exam: {
    id: number;
    title: string;
    exam_type: string;
  };
  mode: string;
  strict_mode: boolean;
  status: AttemptStatus;
  current_section_code: string | null;
  sections: SectionSummary[];
  active_section_code: string | null;
  time_limit_sec: number;
  passages: (ExamPassage | GradedPassage)[];
  questions: (ExamQuestion | GradedQuestion)[];
  saved_answers: SavedAnswer[];
  section_results: SectionResult[];
  final_jlpt_result: FinalJlptResult | null;
}

export interface SaveProgressRequest {
  section_code?: string;
  answers: SavedAnswer[];
}

export interface SaveProgressResponse {
  saved_count: number;
  attempt_id: number;
}

export interface SubmitSectionRequest {
  section_code: SectionCode;
  answers: SavedAnswer[];
}

export interface SubmitSectionResponse {
  attempt_id: number;
  section_result: SectionResult;
  mondai_breakdown: MondaiBreakdown[];
  graded_passages: GradedPassage[];
  graded_questions: GradedQuestion[];
  next_section_code: SectionCode | null;
  final_jlpt_result: FinalJlptResult | null;
}

export interface VocabEntry {
  id: number;
  word_ja: string;
  reading_kana: string;
  romaji: string;
  han_viet: string;
  meaning_vi: string;
  meaning_en: string;
  example_ja: string;
  example_vi: string;
  pos_tags: string;
  category_tags: string;
  audio_url: string | null;
  jlpt_level: string;
  is_user_saved: boolean;
}

export interface KanjiEntry {
  id: number;
  literal: string;
  han_viet: string;
  onyomi: string[];
  kunyomi: string[];
  radical: string;
  stroke_count: number;
  jlpt_level: string;
  meaning_vi: string;
  meaning_en: string;
  svg_paths: string[];
}

export interface GrammarExample {
  ja: string;
  vi: string;
}

export interface GrammarEntry {
  id: number;
  pattern_ja: string;
  reading_kana: string;
  meaning_vi: string;
  formation_rule: string;
  explanation_vi: string;
  examples: GrammarExample[];
  jlpt_level: string;
}

export interface DictSearchResponse {
  query: string;
  latency_ms: number;
  vocab: VocabEntry[];
  kanji: KanjiEntry[];
  grammar: GrammarEntry[];
}

export interface KanjiDetailResponse {
  kanji: KanjiEntry;
  related_vocab: VocabEntry[];
}

export interface SelectionToken {
  surface: string;
  lemma: string;
  reading_kana: string;
  pos: string;
}

export interface AnalyzeSelectionResponse {
  text: string;
  tokens: SelectionToken[];
  vocab_matches: VocabEntry[];
  kanji_breakdown: KanjiEntry[];
  grammar_matches: GrammarEntry[];
}

export interface Flashcard {
  id: number;
  word_ja: string;
  reading_kana: string;
  romaji: string;
  han_viet: string;
  meaning_vi: string;
  meaning_en: string;
  example_ja: string;
  example_vi: string;
  category_tags: string;
  audio_url: string | null;
  example_audio_url: string | null;
  jlpt_level: string;
  srs_repetitions: number;
  srs_interval_days: number;
  srs_ease_factor: number;
  srs_next_review_at: string | null;
  is_user_saved: boolean;
}

export interface FlashcardsListResponse {
  total: number;
  cards: Flashcard[];
}

export interface FlashcardMasteryBuckets {
  unlearned: number;
  fuzzy: number;
  familiar: number;
  mastered: number;
}

export type MasteryBucketKey = 'unlearned' | 'fuzzy' | 'familiar' | 'mastered';

export interface FlashcardSummaryResponse {
  total: number;
  saved_count?: number;
  due_count?: number;
  buckets: FlashcardMasteryBuckets;
  categories?: { name: string; count: number }[];
}

export interface SaveFlashcardRequest {
  vocab_id?: number | null;
  word_ja: string;
  reading_kana?: string;
  han_viet?: string;
  meaning_vi?: string;
}

export interface SaveFlashcardResponse {
  card: Flashcard;
}

export interface ReviewFlashcardResponse {
  card_id: number;
  srs_repetitions: number;
  srs_interval_days: number;
  srs_ease_factor: number;
  srs_next_review_at: string;
}

export interface SpeakingPrompt {
  id: string;
  question_id: number | null;
  prompt_type: SpeakingPromptType;
  title: string;
  prompt_ja: string;
  reference_ja: string;
  reference_kana: string;
  translation_vi: string;
  audio_url: string | null;
}

export interface SpeakingPromptsResponse {
  prompts: SpeakingPrompt[];
}

export interface MoraDiffItem {
  mora: string;
  status: MoraDiffStatus;
  expected: string | null;
  actual: string | null;
}

export interface SpeakingEvaluateResponse {
  session_id: number;
  prompt_type: string;
  reference_ja: string;
  reference_kana: string;
  transcript_ja: string;
  transcript_kana: string;
  mora_accuracy_pct: number;
  speech_rate_mora_sec: number;
  duration_sec: number;
  engine_device: string;
  mora_diff: MoraDiffItem[];
}

export interface MistakeItem {
  srs_id: number;
  question_id: number;
  mistake_count: number;
  consecutive_correct: number;
  interval_days: number;
  next_review_at: string;
  graduated: boolean;
  question: GradedQuestion;
}

export interface MistakesDueResponse {
  total_due: number;
  items: MistakeItem[];
}

export interface ReviewMistakeResponse {
  question_id: number;
  consecutive_correct: number;
  interval_days: number;
  ease_factor: number;
  next_review_at: string;
  graduated: boolean;
}

export interface QuarantineItem {
  id: number;
  exam_title: string;
  section_code: string;
  skill_domain: string;
  mondai_number: number;
  question_number: number;
  stem_ja: string;
  options: string[];
  correct_option: number | null;
  explanation_vi: string;
  source_path: string;
  audio_url: string | null;
  image_url: string | null;
  tags: string[];
}

export interface QuarantineListResponse {
  total: number;
  items: QuarantineItem[];
}

export interface UpdateQuarantineRequest {
  stem_ja: string;
  options: string[];
  correct_option: number;
  explanation_vi?: string;
  skill_domain?: string;
  mondai_number?: number;
}

export interface UpdateQuarantineResponse {
  id: number;
  status: 'active';
  correct_option: number;
}

export interface DeleteQuarantineResponse {
  deleted: boolean;
  id: number;
}
