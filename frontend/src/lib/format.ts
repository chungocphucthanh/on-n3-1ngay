export function formatDuration(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = s % 60;
  const pad = (n: number) => String(n).padStart(2, '0');
  if (hrs > 0) {
    return `${pad(hrs)}:${pad(mins)}:${pad(secs)}`;
  }
  return `${pad(mins)}:${pad(secs)}`;
}

export function formatTimerHMS(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = s % 60;
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${pad(hrs)}:${pad(mins)}:${pad(secs)}`;
}

export function sectionTitleJa(code: string): string {
  switch (code) {
    case 'moji_goi':
      return '文字・語彙';
    case 'bunpou_dokkai':
      return '文法・読解';
    case 'choukai':
      return '聴解';
    default:
      return code;
  }
}

const CLEAN_CATEGORY_WHITELIST = new Set([
  'Hán Việt',
  'Thuần Nhật',
  'Katakana',
  'Phó từ',
  'Từ láy',
]);

export function formatUserCategoryTag(raw: string | null | undefined): string {
  if (!raw) return '';
  const parts = raw
    .split(/[,;|]/)
    .map((s) => s.trim())
    .filter(Boolean);
  for (const p of parts) {
    if (CLEAN_CATEGORY_WHITELIST.has(p)) return p;
  }
  if (parts.some((p) => p === 'N3_BoSung' || p.toLowerCase() === 'bosung')) {
    return 'N3 Bổ sung';
  }
  return '';
}

export function formatMinutesLabel(seconds: number): string {
  const mins = Math.round(seconds / 60);
  return `${mins} phút`;
}

export function sectionLabelVi(code: string): string {
  switch (code) {
    case 'moji_goi':
      return 'Từ vựng · Kanji (文字・語彙)';
    case 'bunpou_dokkai':
      return 'Ngữ pháp · Đọc hiểu (文法・読解)';
    case 'choukai':
      return 'Nghe hiểu (聴解)';
    default:
      return code;
  }
}

export function sectionShortVi(code: string): string {
  switch (code) {
    case 'moji_goi':
      return 'Phần 1: Từ vựng';
    case 'bunpou_dokkai':
      return 'Phần 2: Ngữ pháp & Đọc';
    case 'choukai':
      return 'Phần 3: Nghe hiểu';
    default:
      return code;
  }
}

export function skillLabelVi(domain: string): string {
  switch (domain) {
    case 'kanji':
      return 'Kanji';
    case 'vocab':
      return 'Từ vựng';
    case 'grammar':
      return 'Ngữ pháp';
    case 'star_puzzle':
      return 'Ghép sao ★';
    case 'reading':
      return 'Đọc hiểu';
    case 'listening':
      return 'Nghe hiểu';
    case 'speaking':
      return 'Luyện nói';
    default:
      return domain;
  }
}

export function formatDateTimeVi(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

let activeSharedAudio: HTMLAudioElement | null = null;

export function playQuickAudio(url: string | null | undefined): void {
  if (!url) return;
  if (activeSharedAudio) {
    activeSharedAudio.pause();
    activeSharedAudio = null;
  }
  const audio = new Audio(url);
  activeSharedAudio = audio;
  void audio.play().catch(() => {
    // ignore autoplay restriction error
  });
}

export function escapeHtml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/**
 * Highlights evidence_quote_ja inside plain text or furigana HTML safely.
 */
export function buildHighlightedPassageHtml(
  contentJa: string,
  furiganaHtml: string | null | undefined,
  showFurigana: boolean,
  evidenceQuoteJa?: string | null,
): string {
  const baseHtml = showFurigana && furiganaHtml ? furiganaHtml : escapeHtml(contentJa);
  const quote = evidenceQuoteJa?.trim();
  if (!quote) return baseHtml;

  // Try direct substring match first (works on plain text and often in HTML when quote has no tags)
  const escapedQuote = escapeHtml(quote);
  if (baseHtml.includes(escapedQuote)) {
    return baseHtml.replace(
      escapedQuote,
      `<mark id="evidence-highlight" class="rounded bg-amber-300/80 px-1 py-0.5 text-slate-900 ring-2 ring-amber-400 dark:bg-amber-400/35 dark:text-amber-100">${escapedQuote}</mark>`,
    );
  }

  // If furigana HTML breaks up characters with <ruby> tags, match ignoring <rt>...</rt> or tags
  // Fallback: render plain text with highlight if furigana prevents direct match
  if (contentJa.includes(quote)) {
    const plainEscaped = escapeHtml(contentJa);
    return plainEscaped.replace(
      escapedQuote,
      `<mark id="evidence-highlight" class="rounded bg-amber-300/80 px-1 py-0.5 text-slate-900 ring-2 ring-amber-400 dark:bg-amber-400/35 dark:text-amber-100">${escapedQuote}</mark>`,
    );
  }

  return baseHtml;
}

export interface MondaiBannerInfo {
  titleJa: string;
  subtitleVi: string;
}

export function getMondaiBanner(
  sectionCode: string,
  skillDomain: string,
  mondaiNumber: number,
): MondaiBannerInfo {
  if (sectionCode === 'choukai' || skillDomain === 'listening') {
    switch (mondaiNumber) {
      case 1:
        return {
          titleJa: '問題１　課題理解',
          subtitleVi: 'Nghe hiểu nhiệm vụ: Chọn hành động tiếp theo phù hợp nhất.',
        };
      case 2:
        return {
          titleJa: '問題２　ポイント理解',
          subtitleVi: 'Nghe hiểu điểm chính: Đọc trước 4 đáp án và nắm bắt ý trọng tâm.',
        };
      case 3:
        return {
          titleJa: '問題３　概要理解',
          subtitleVi: 'Nghe hiểu khái quát: Không có chữ gợi ý, nắm chủ đề và ý định người nói.',
        };
      case 4:
        return {
          titleJa: '問題４　発話表現',
          subtitleVi: 'Biểu hiện phát ngôn: Quan sát tranh và chọn câu nói tự nhiên theo mũi tên.',
        };
      case 5:
        return {
          titleJa: '問題５　即時応答',
          subtitleVi: 'Phản xạ nhanh: Nghe câu hỏi ngắn và chọn câu trả lời 1, 2, 3 phù hợp.',
        };
      default:
        return {
          titleJa: `問題${mondaiNumber}`,
          subtitleVi: 'Nghe hiểu JLPT N3',
        };
    }
  }

  if (sectionCode === 'moji_goi' || skillDomain === 'kanji' || skillDomain === 'vocab') {
    switch (mondaiNumber) {
      case 1:
        return {
          titleJa: '問題１　漢字読み',
          subtitleVi: 'Chọn cách đọc Hiragana đúng cho từ Kanji được gạch chân.',
        };
      case 2:
        return {
          titleJa: '問題２　表記',
          subtitleVi: 'Chọn chữ Kanji viết đúng cho từ được gạch chân.',
        };
      case 3:
        return {
          titleJa: '問題３　文脈規定',
          subtitleVi: 'Chọn từ vựng phù hợp nhất để điền vào chỗ trống trong câu.',
        };
      case 4:
        return {
          titleJa: '問題４　言い換え類義',
          subtitleVi: 'Chọn từ hoặc cụm từ có nghĩa gần nhất với phần gạch chân.',
        };
      case 5:
        return {
          titleJa: '問題５　用法',
          subtitleVi: 'Chọn câu sử dụng từ vựng đã cho tự nhiên và chính xác nhất.',
        };
      default:
        return {
          titleJa: `問題${mondaiNumber}`,
          subtitleVi: 'Từ vựng · Chữ Hán JLPT N3',
        };
    }
  }

  // bunpou_dokkai / grammar / reading
  if (skillDomain === 'grammar' || (sectionCode === 'bunpou_dokkai' && mondaiNumber <= 3)) {
    switch (mondaiNumber) {
      case 1:
        return {
          titleJa: '問題１　文の文法１（文法形式の判断）',
          subtitleVi: 'Chọn mẫu ngữ pháp hoặc trợ từ đúng nhất điền vào chỗ trống.',
        };
      case 2:
        return {
          titleJa: '問題２　文の文法２（文の組み立て）',
          subtitleVi: 'Sắp xếp 4 mảnh câu vào vị trí trống và chọn mảnh ở vị trí dấu sao ★.',
        };
      case 3:
        return {
          titleJa: '問題３　文章の文法',
          subtitleVi: 'Đọc đoạn văn bên trái và chọn ngữ pháp/liên từ phù hợp cho từng chỗ trống.',
        };
      default:
        break;
    }
  }

  switch (mondaiNumber) {
    case 4:
      return {
        titleJa: '問題４　内容理解（短文）',
        subtitleVi: 'Đọc hiểu đoạn văn ngắn và trả lời câu hỏi nội dung.',
      };
    case 5:
      return {
        titleJa: '問題５　内容理解（中文）',
        subtitleVi: 'Đọc hiểu đoạn văn trung bình và nắm bắt luận điểm tác giả.',
      };
    case 6:
      return {
        titleJa: '問題６　内容理解（長文）',
        subtitleVi: 'Đọc hiểu bài văn dài và phân tích chi tiết từng đoạn.',
      };
    case 7:
      return {
        titleJa: '問題７　情報検索',
        subtitleVi: 'Tìm kiếm thông tin chính xác từ thông báo, bảng biểu bên trái.',
      };
    default:
      return {
        titleJa: `問題${mondaiNumber}`,
        subtitleVi: skillLabelVi(skillDomain),
      };
  }
}

