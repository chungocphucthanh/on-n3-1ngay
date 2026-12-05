import type {
  AnalyzeSelectionResponse,
  AttemptDetailResponse,
  CheckDrillAnswerRequest,
  CheckDrillAnswerResponse,
  DashboardSummaryResponse,
  DeleteQuarantineResponse,
  DictSearchResponse,
  DictTab,
  ExamDetailResponse,
  ExamsListResponse,
  ExamType,
  FlashcardsListResponse,
  FlashcardSummaryResponse,
  GenerateDrillRequest,
  GenerateDrillResponse,
  HealthResponse,
  KanjiDetailResponse,
  MistakesDueResponse,
  MockCategory,
  QuarantineListResponse,
  ReviewFlashcardResponse,
  ReviewMistakeResponse,
  SaveFlashcardRequest,
  SaveFlashcardResponse,
  SaveProgressRequest,
  SaveProgressResponse,
  SectionCode,
  SpeakingEvaluateResponse,
  SpeakingPromptsResponse,
  SpeakingPromptType,
  StartExamRequest,
  StartExamResponse,
  SubmitSectionRequest,
  SubmitSectionResponse,
  UpdateQuarantineRequest,
  UpdateQuarantineResponse,
} from '../types/api';

class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (!(init?.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(path, { ...init, headers });
  if (!res.ok) {
    let detail: unknown = undefined;
    let msg = `HTTP ${res.status} ${res.statusText}`;
    try {
      const json = await res.json();
      detail = json;
      if (typeof json?.detail === 'string') {
        msg = json.detail;
      } else if (typeof json?.message === 'string') {
        msg = json.message;
      }
    } catch {
      // ignore non-JSON error bodies
    }
    throw new ApiError(res.status, msg, detail);
  }
  return res.json() as Promise<T>;
}

function qs(params: Record<string, string | number | boolean | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') {
      sp.set(k, String(v));
    }
  }
  const str = sp.toString();
  return str ? `?${str}` : '';
}

export const api = {
  // 1. Health
  health(): Promise<HealthResponse> {
    return request<HealthResponse>('/api/health');
  },

  // 2. Dashboard
  getDashboardSummary(): Promise<DashboardSummaryResponse> {
    return request<DashboardSummaryResponse>('/api/dashboard/summary');
  },

  // 3. Exams list
  getExams(examType?: ExamType, mockCategory?: MockCategory | string): Promise<ExamsListResponse> {
    return request<ExamsListResponse>(
      `/api/exams${qs({ exam_type: examType, mock_category: mockCategory })}`,
    );
  },

  // 4. Exam detail
  getExamDetail(examId: number): Promise<ExamDetailResponse> {
    return request<ExamDetailResponse>(`/api/exams/${examId}`);
  },

  // 5. Start exam
  startExam(body: StartExamRequest): Promise<StartExamResponse> {
    return request<StartExamResponse>('/api/exams/start', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  },

  // 6. Generate skill drill
  generateDrill(body: GenerateDrillRequest): Promise<GenerateDrillResponse> {
    return request<GenerateDrillResponse>('/api/drills/generate', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  },

  // 6b. Check single drill answer immediately
  checkDrillAnswer(body: CheckDrillAnswerRequest): Promise<CheckDrillAnswerResponse> {
    return request<CheckDrillAnswerResponse>('/api/drills/check-answer', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  },

  // 7. Get attempt
  getAttempt(attemptId: number, sectionCode?: SectionCode): Promise<AttemptDetailResponse> {
    return request<AttemptDetailResponse>(
      `/api/attempts/${attemptId}${qs({ section_code: sectionCode })}`,
    );
  },

  // 8. Save attempt progress
  saveProgress(attemptId: number, body: SaveProgressRequest): Promise<SaveProgressResponse> {
    return request<SaveProgressResponse>(`/api/attempts/${attemptId}/save-progress`, {
      method: 'POST',
      body: JSON.stringify(body),
    });
  },

  // 9. Submit section
  submitSection(attemptId: number, body: SubmitSectionRequest): Promise<SubmitSectionResponse> {
    return request<SubmitSectionResponse>(`/api/attempts/${attemptId}/submit-section`, {
      method: 'POST',
      body: JSON.stringify(body),
    });
  },

  // 10. Dict search
  dictSearch(q: string, tab: DictTab = 'all', limit = 20): Promise<DictSearchResponse> {
    return request<DictSearchResponse>(`/api/dict/search${qs({ q, tab, limit })}`);
  },

  // 11. Kanji detail
  getKanjiDetail(literal: string): Promise<KanjiDetailResponse> {
    return request<KanjiDetailResponse>(`/api/dict/kanji/${encodeURIComponent(literal)}`);
  },

  // 12. Analyze selection
  analyzeSelection(text: string): Promise<AnalyzeSelectionResponse> {
    return request<AnalyzeSelectionResponse>('/api/dict/analyze-selection', {
      method: 'POST',
      body: JSON.stringify({ text }),
    });
  },

  // 13. Flashcards list
  getFlashcards(params?: {
    tag?: string;
    category?: string;
    saved_only?: boolean;
    due_only?: boolean;
    mastery?: 'unlearned' | 'fuzzy' | 'familiar' | 'mastered';
    q?: string;
    limit?: number;
    offset?: number;
  }): Promise<FlashcardsListResponse> {
    return request<FlashcardsListResponse>(`/api/flashcards${qs(params ?? {})}`);
  },

  // 13b. Optional Flashcards summary (graceful fallback if backend does not expose it)
  getFlashcardsSummary(params?: { saved_only?: boolean }): Promise<FlashcardSummaryResponse> {
    return request<FlashcardSummaryResponse>(`/api/flashcards/summary${qs(params ?? {})}`);
  },

  // 14. Save flashcard
  saveFlashcard(body: SaveFlashcardRequest): Promise<SaveFlashcardResponse> {
    return request<SaveFlashcardResponse>('/api/flashcards/save', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  },

  // 15. Review flashcard
  reviewFlashcard(cardId: number, quality: number): Promise<ReviewFlashcardResponse> {
    return request<ReviewFlashcardResponse>(`/api/flashcards/${cardId}/review`, {
      method: 'POST',
      body: JSON.stringify({ quality }),
    });
  },

  // 16. Speaking prompts
  getSpeakingPrompts(
    promptType: SpeakingPromptType = 'shadowing',
    limit = 20,
  ): Promise<SpeakingPromptsResponse> {
    return request<SpeakingPromptsResponse>(
      `/api/speaking/prompts${qs({ prompt_type: promptType, limit })}`,
    );
  },

  // 17. Speaking evaluate (multipart/form-data)
  evaluateSpeaking(params: {
    audio: Blob;
    filename?: string;
    reference_ja: string;
    prompt_type: SpeakingPromptType;
    question_id?: number | null;
  }): Promise<SpeakingEvaluateResponse> {
    const form = new FormData();
    form.append('audio', params.audio, params.filename ?? 'recording.webm');
    form.append('reference_ja', params.reference_ja);
    form.append('prompt_type', params.prompt_type);
    if (params.question_id !== undefined && params.question_id !== null) {
      form.append('question_id', String(params.question_id));
    }
    return request<SpeakingEvaluateResponse>('/api/speaking/evaluate', {
      method: 'POST',
      body: form,
    });
  },

  // 18. Mistakes due
  getMistakesDue(limit = 50, includeGraduated = false): Promise<MistakesDueResponse> {
    return request<MistakesDueResponse>(
      `/api/mistakes/due${qs({ limit, include_graduated: includeGraduated })}`,
    );
  },

  // 19. Review mistake
  reviewMistake(questionId: number, isCorrect: boolean): Promise<ReviewMistakeResponse> {
    return request<ReviewMistakeResponse>(`/api/mistakes/${questionId}/review`, {
      method: 'POST',
      body: JSON.stringify({ is_correct: isCorrect }),
    });
  },

  // 20. Quarantine list
  getQuarantine(limit = 50, offset = 0): Promise<QuarantineListResponse> {
    return request<QuarantineListResponse>(`/api/quarantine${qs({ limit, offset })}`);
  },

  // 21. Update quarantine item
  updateQuarantine(
    questionId: number,
    body: UpdateQuarantineRequest,
  ): Promise<UpdateQuarantineResponse> {
    return request<UpdateQuarantineResponse>(`/api/quarantine/${questionId}`, {
      method: 'PUT',
      body: JSON.stringify(body),
    });
  },

  // 22. Delete quarantine item
  deleteQuarantine(questionId: number): Promise<DeleteQuarantineResponse> {
    return request<DeleteQuarantineResponse>(`/api/quarantine/${questionId}`, {
      method: 'DELETE',
    });
  },
};

export { ApiError };
