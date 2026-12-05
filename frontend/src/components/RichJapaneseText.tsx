import React from 'react';
import { useDictStore } from '../stores/dictStore';

export interface RichJapaneseTextProps {
  text: string;
  furiganaHtml?: string | null;
  showFurigana?: boolean;
  enableWordClick?: boolean;
  highlightQuote?: string | null;
  mixedViJa?: boolean;
  className?: string;
  inline?: boolean;
}

type AllowedTag = 'u' | 'ruby' | 'rt' | 'b' | 'mark';

type AstNode =
  | { type: 'text'; value: string }
  | { type: 'br' }
  | { type: 'tag'; tag: AllowedTag; children: AstNode[] };

const ALLOWED_TAGS = new Set<string>(['u', 'ruby', 'rt', 'b', 'mark', 'br']);
const JAPANESE_CHAR_RE = /[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9faf々〆ヵヶ]/;
const JAPANESE_RUN_RE = /([\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9faf々〆ヵヶー]+)/g;

function parseSafeRichAst(rawInput: string): AstNode[] {
  if (!rawInput) return [];

  // Strip dangerous script/style blocks completely before tokenizing
  const cleaned = rawInput
    .replace(/\r\n?/g, '\n')
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, '')
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, '');

  const rootChildren: AstNode[] = [];
  const stack: { tag: AllowedTag | 'root'; children: AstNode[] }[] = [
    { tag: 'root', children: rootChildren },
  ];

  const tagRe = /<\/?([a-zA-Z][a-zA-Z0-9]*)\b[^>]*\/?>/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = tagRe.exec(cleaned)) !== null) {
    if (match.index > lastIndex) {
      const textSegment = cleaned.slice(lastIndex, match.index);
      if (textSegment) {
        stack[stack.length - 1].children.push({ type: 'text', value: textSegment });
      }
    }

    const fullTag = match[0];
    const tagName = match[1].toLowerCase();
    const isClosing = fullTag.startsWith('</');

    if (ALLOWED_TAGS.has(tagName)) {
      if (tagName === 'br') {
        if (!isClosing) {
          stack[stack.length - 1].children.push({ type: 'br' });
        }
      } else {
        const allowedTag = tagName as AllowedTag;
        if (!isClosing) {
          stack.push({ tag: allowedTag, children: [] });
        } else {
          let foundIdx = -1;
          for (let i = stack.length - 1; i >= 1; i--) {
            if (stack[i].tag === allowedTag) {
              foundIdx = i;
              break;
            }
          }
          if (foundIdx !== -1) {
            while (stack.length - 1 >= foundIdx) {
              const popped = stack.pop()!;
              if (popped.tag !== 'root') {
                stack[stack.length - 1].children.push({
                  type: 'tag',
                  tag: popped.tag,
                  children: popped.children,
                });
              }
            }
          }
          // Orphan closing tag is silently dropped
        }
      }
    }
    // Non-whitelisted tags are silently stripped

    lastIndex = tagRe.lastIndex;
  }

  if (lastIndex < cleaned.length) {
    const tail = cleaned.slice(lastIndex);
    if (tail) {
      stack[stack.length - 1].children.push({ type: 'text', value: tail });
    }
  }

  // Close any unclosed open tags cleanly
  while (stack.length > 1) {
    const popped = stack.pop()!;
    if (popped.tag !== 'root') {
      stack[stack.length - 1].children.push({
        type: 'tag',
        tag: popped.tag,
        children: popped.children,
      });
    }
  }

  return rootChildren;
}

function filterAstForFurigana(nodes: AstNode[], showFurigana: boolean): AstNode[] {
  const out: AstNode[] = [];
  for (const node of nodes) {
    if (node.type === 'tag') {
      if (node.tag === 'rt' && !showFurigana) {
        continue;
      }
      out.push({
        type: 'tag',
        tag: node.tag,
        children: filterAstForFurigana(node.children, showFurigana),
      });
    } else {
      out.push(node);
    }
  }
  return out;
}

function collectBaseText(nodes: AstNode[]): string {
  let acc = '';
  for (const n of nodes) {
    if (n.type === 'text') {
      acc += n.value;
    } else if (n.type === 'br') {
      acc += '\n';
    } else if (n.tag !== 'rt') {
      acc += collectBaseText(n.children);
    }
  }
  return acc;
}

function applyHighlightQuote(nodes: AstNode[], quote: string): AstNode[] {
  const q = quote.trim();
  if (!q) return nodes;

  // Map visible base characters (excluding <rt> and existing <mark>) to ranges
  interface LeafSpan {
    start: number;
    end: number;
  }
  const fullText = collectBaseText(nodes);
  const ranges: LeafSpan[] = [];
  let searchFrom = 0;
  while (searchFrom < fullText.length) {
    const idx = fullText.indexOf(q, searchFrom);
    if (idx === -1) break;
    ranges.push({ start: idx, end: idx + q.length });
    searchFrom = idx + q.length;
  }
  if (ranges.length === 0) return nodes;

  let cursor = 0;

  function transform(list: AstNode[], insideRtOrMark: boolean): AstNode[] {
    const res: AstNode[] = [];
    for (const node of list) {
      if (node.type === 'br') {
        cursor += 1;
        res.push(node);
        continue;
      }
      if (node.type === 'tag') {
        if (node.tag === 'rt') {
          res.push(node);
          continue;
        }
        const nextInside = insideRtOrMark || node.tag === 'mark';
        const nodeStart = cursor;
        const transformedChildren = transform(node.children, nextInside);
        const nodeEnd = cursor;
        // If a <ruby> itself falls completely inside a highlight range, wrap the ruby
        if (
          !insideRtOrMark &&
          node.tag === 'ruby' &&
          ranges.some((r) => nodeStart >= r.start && nodeEnd <= r.end)
        ) {
          res.push({
            type: 'tag',
            tag: 'mark',
            children: [{ type: 'tag', tag: 'ruby', children: node.children }],
          });
        } else {
          res.push({
            type: 'tag',
            tag: node.tag,
            children: transformedChildren,
          });
        }
        continue;
      }

      // Text node
      const len = node.value.length;
      const tStart = cursor;
      const tEnd = cursor + len;
      cursor = tEnd;

      if (insideRtOrMark || len === 0) {
        res.push(node);
        continue;
      }

      const overlapping = ranges.filter((r) => r.start < tEnd && r.end > tStart);
      if (overlapping.length === 0) {
        res.push(node);
        continue;
      }

      let pos = 0;
      for (const r of overlapping) {
        const localStart = Math.max(0, r.start - tStart);
        const localEnd = Math.min(len, r.end - tStart);
        if (localStart > pos) {
          res.push({ type: 'text', value: node.value.slice(pos, localStart) });
        }
        if (localEnd > localStart) {
          res.push({
            type: 'tag',
            tag: 'mark',
            children: [{ type: 'text', value: node.value.slice(localStart, localEnd) }],
          });
        }
        pos = localEnd;
      }
      if (pos < len) {
        res.push({ type: 'text', value: node.value.slice(pos) });
      }
    }
    return res;
  }

  return transform(nodes, false);
}

function splitTopLevelParagraphs(nodes: AstNode[]): AstNode[][] {
  const paragraphs: AstNode[][] = [[]];

  const pushPara = () => {
    if (paragraphs[paragraphs.length - 1].length > 0) {
      paragraphs.push([]);
    }
  };

  for (let i = 0; i < nodes.length; i++) {
    const node = nodes[i];
    if (node.type === 'text') {
      if (node.value.includes('\n\n')) {
        const parts = node.value.split(/\n{2,}/);
        parts.forEach((part, idx) => {
          if (idx > 0) pushPara();
          if (part) {
            paragraphs[paragraphs.length - 1].push({ type: 'text', value: part });
          }
        });
      } else {
        paragraphs[paragraphs.length - 1].push(node);
      }
    } else if (node.type === 'br') {
      // Collapse double <br><br> (with optional whitespace) into paragraph break
      let nextIdx = i + 1;
      while (
        nextIdx < nodes.length &&
        nodes[nextIdx].type === 'text' &&
        (nodes[nextIdx] as { type: 'text'; value: string }).value.trim() === ''
      ) {
        nextIdx++;
      }
      if (nextIdx < nodes.length && nodes[nextIdx].type === 'br') {
        pushPara();
        i = nextIdx;
      } else {
        paragraphs[paragraphs.length - 1].push(node);
      }
    } else {
      paragraphs[paragraphs.length - 1].push(node);
    }
  }

  return paragraphs.filter((p) => p.length > 0);
}

function extractJapaneseBaseTextFromElement(el: HTMLElement): string {
  let out = '';
  const walk = (node: Node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      out += node.textContent ?? '';
      return;
    }
    if (node.nodeType === Node.ELEMENT_NODE) {
      const elem = node as HTMLElement;
      if (elem.tagName.toLowerCase() === 'rt') return;
      elem.childNodes.forEach(walk);
    }
  };
  walk(el);
  return out.trim();
}

function segmentJapaneseWordAtOffset(text: string, offset: number): string {
  if (!text) return '';
  const clamped = Math.max(0, Math.min(text.length - 1, offset));

  if (typeof Intl !== 'undefined' && 'Segmenter' in Intl) {
    try {
      const SegmenterCtor = (
        Intl as unknown as {
          Segmenter: new (
            locale: string,
            opts: { granularity: 'word' },
          ) => {
            segment: (input: string) => Iterable<{ segment: string; index: number; isWordLike?: boolean }>;
          };
        }
      ).Segmenter;
      const segmenter = new SegmenterCtor('ja', { granularity: 'word' });
      for (const seg of segmenter.segment(text)) {
        const start = seg.index;
        const end = start + seg.segment.length;
        if (clamped >= start && clamped < end && JAPANESE_CHAR_RE.test(seg.segment)) {
          return seg.segment.trim();
        }
      }
    } catch {
      // fall through to regex extraction
    }
  }

  // Fallback: expand contiguous Japanese run around offset
  let left = clamped;
  while (left > 0 && JAPANESE_CHAR_RE.test(text[left - 1])) {
    left--;
  }
  let right = clamped + 1;
  while (right < text.length && (JAPANESE_CHAR_RE.test(text[right]) || text[right] === 'ー')) {
    right++;
  }
  const chunk = text.slice(left, right).trim();
  if (!JAPANESE_CHAR_RE.test(chunk)) return '';
  return chunk.slice(0, 12);
}

function extractClickedJapaneseWord(e: React.MouseEvent<HTMLElement>): string {
  const target = e.target as HTMLElement | null;
  if (!target) return '';

  // 1. If user clicked inside <u> or <ruby>, prefer its clean base Japanese word
  const semanticParent = target.closest('ruby, u') as HTMLElement | null;
  if (semanticParent && e.currentTarget.contains(semanticParent)) {
    const text = extractJapaneseBaseTextFromElement(semanticParent);
    if (text && JAPANESE_CHAR_RE.test(text) && text.length <= 16) {
      return text;
    }
  }

  // 2. Try browser caret position at click coordinates
  const doc = document as Document & {
    caretRangeFromPoint?: (x: number, y: number) => Range | null;
    caretPositionFromPoint?: (
      x: number,
      y: number,
    ) => { offsetNode: Node; offset: number } | null;
  };

  let textNode: Node | null = null;
  let offset = 0;

  if (typeof doc.caretRangeFromPoint === 'function') {
    const range = doc.caretRangeFromPoint(e.clientX, e.clientY);
    if (range) {
      textNode = range.startContainer;
      offset = range.startOffset;
    }
  } else if (typeof doc.caretPositionFromPoint === 'function') {
    const pos = doc.caretPositionFromPoint(e.clientX, e.clientY);
    if (pos) {
      textNode = pos.offsetNode;
      offset = pos.offset;
    }
  }

  if (textNode && textNode.nodeType === Node.TEXT_NODE && textNode.textContent) {
    const word = segmentJapaneseWordAtOffset(textNode.textContent, offset);
    if (word) return word;
  }

  // 3. Fallback to clicked span's Japanese text
  const raw = extractJapaneseBaseTextFromElement(target);
  if (raw && JAPANESE_CHAR_RE.test(raw)) {
    const m = raw.match(/[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9faf々〆ヵヶー]+/);
    return m ? m[0].slice(0, 12) : '';
  }

  return '';
}

export const RichJapaneseText: React.FC<RichJapaneseTextProps> = ({
  text,
  furiganaHtml,
  showFurigana = true,
  enableWordClick = false,
  highlightQuote,
  mixedViJa = false,
  className = '',
  inline = false,
}) => {
  const effectiveShowFurigana = showFurigana !== false;
  const source =
    effectiveShowFurigana && furiganaHtml && furiganaHtml.trim() ? furiganaHtml : text ?? '';

  const parsedAst = parseSafeRichAst(source);
  const furiganaFilteredAst = filterAstForFurigana(parsedAst, effectiveShowFurigana);
  const highlightedAst =
    highlightQuote && highlightQuote.trim()
      ? applyHighlightQuote(furiganaFilteredAst, highlightQuote)
      : furiganaFilteredAst;

  let firstMarkAssigned = false;

  const renderTextWithNewlinesAndLang = (
    value: string,
    keyPrefix: string,
    insideJaTag: boolean,
  ): React.ReactNode[] => {
    const lines = value.split('\n');
    const out: React.ReactNode[] = [];

    lines.forEach((line, lineIdx) => {
      if (lineIdx > 0) {
        out.push(<br key={`${keyPrefix}-br-${lineIdx}`} />);
      }
      if (!line) return;

      if (mixedViJa && !insideJaTag && JAPANESE_CHAR_RE.test(line)) {
        const segments = line.split(JAPANESE_RUN_RE);
        segments.forEach((seg, segIdx) => {
          if (!seg) return;
          if (JAPANESE_CHAR_RE.test(seg)) {
            out.push(
              <span
                key={`${keyPrefix}-${lineIdx}-ja-${segIdx}`}
                lang="ja"
                className={`font-jp${enableWordClick ? ' cursor-pointer hover:text-[#1E64D8] dark:hover:text-sky-400' : ''}`}
              >
                {seg}
              </span>,
            );
          } else {
            out.push(<React.Fragment key={`${keyPrefix}-${lineIdx}-vi-${segIdx}`}>{seg}</React.Fragment>);
          }
        });
      } else {
        out.push(<React.Fragment key={`${keyPrefix}-${lineIdx}`}>{line}</React.Fragment>);
      }
    });

    return out;
  };

  const renderNodes = (
    nodes: AstNode[],
    keyPrefix: string,
    insideJaTag: boolean,
  ): React.ReactNode[] => {
    return nodes.map((node, idx) => {
      const k = `${keyPrefix}-${idx}`;
      if (node.type === 'br') {
        return <br key={k} />;
      }
      if (node.type === 'text') {
        return (
          <React.Fragment key={k}>
            {renderTextWithNewlinesAndLang(node.value, k, insideJaTag)}
          </React.Fragment>
        );
      }

      switch (node.tag) {
        case 'u':
          return (
            <u
              key={k}
              lang="ja"
              className={`font-jp underline underline-offset-[6px] decoration-2 decoration-slate-800 dark:decoration-slate-200${
                enableWordClick ? ' cursor-pointer hover:decoration-[#1E64D8]' : ''
              }`}
            >
              {renderNodes(node.children, k, true)}
            </u>
          );
        case 'ruby':
          return (
            <ruby key={k} lang="ja" className="font-jp">
              {renderNodes(node.children, k, true)}
            </ruby>
          );
        case 'rt':
          return (
            <rt key={k} className="text-[0.58em] font-medium text-[#1E64D8] dark:text-sky-400">
              {renderNodes(node.children, k, true)}
            </rt>
          );
        case 'b':
          return (
            <strong key={k} className="font-bold">
              {renderNodes(node.children, k, insideJaTag)}
            </strong>
          );
        case 'mark': {
          const markId = !firstMarkAssigned ? 'evidence-highlight' : undefined;
          firstMarkAssigned = true;
          return (
            <mark
              key={k}
              id={markId}
              className="rounded bg-amber-200/90 px-1 py-0.5 text-slate-900 ring-2 ring-amber-400 dark:bg-amber-400/35 dark:text-amber-100"
            >
              {renderNodes(node.children, k, insideJaTag)}
            </mark>
          );
        }
        default:
          return <React.Fragment key={k}>{renderNodes(node.children, k, insideJaTag)}</React.Fragment>;
      }
    });
  };

  const handleClick = (e: React.MouseEvent<HTMLElement>) => {
    if (!enableWordClick) return;
    if (typeof window !== 'undefined') {
      const sel = window.getSelection();
      if (sel && sel.toString().trim().length > 0) {
        return;
      }
    }
    const word = extractClickedJapaneseWord(e);
    if (word) {
      e.stopPropagation();
      useDictStore.getState().openDrawer({ query: word, tab: 'vocab', kanjiLiteral: null });
    }
  };

  const rootLang = mixedViJa ? 'vi' : 'ja';
  const rootClasses = [
    mixedViJa ? '' : 'font-jp',
    enableWordClick ? 'cursor-pointer' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ');

  if (inline) {
    return (
      <span
        lang={rootLang}
        className={rootClasses || undefined}
        onClick={enableWordClick ? handleClick : undefined}
      >
        {renderNodes(highlightedAst, 'in', !mixedViJa)}
      </span>
    );
  }

  const paragraphs = splitTopLevelParagraphs(highlightedAst);

  return (
    <div
      lang={rootLang}
      className={rootClasses || undefined}
      onClick={enableWordClick ? handleClick : undefined}
    >
      {paragraphs.length > 0
        ? paragraphs.map((pNodes, pIdx) => (
            <p key={`p-${pIdx}`} className="mb-3 last:mb-0">
              {renderNodes(pNodes, `p-${pIdx}`, !mixedViJa)}
            </p>
          ))
        : null}
    </div>
  );
};
