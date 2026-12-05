import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);

const esbuild = require('esbuild');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');

const COMPONENT_PATH = path.resolve(__dirname, '../RichJapaneseText.tsx');

function loadRichJapaneseText() {
  const result = esbuild.buildSync({
    entryPoints: [COMPONENT_PATH],
    bundle: true,
    write: false,
    format: 'cjs',
    platform: 'node',
    packages: 'external',
    jsx: 'automatic',
  });
  const code = result.outputFiles[0].text;
  const mod = { exports: {} };
  const fn = new Function('exports', 'require', 'module', '__filename', '__dirname', code);
  fn(mod.exports, require, mod, COMPONENT_PATH, path.dirname(COMPONENT_PATH));
  const Component = mod.exports.RichJapaneseText ?? mod.exports.default;
  assert.equal(typeof Component, 'function', 'RichJapaneseText component must be exported');
  return Component;
}

function decodeHtmlEntities(str) {
  return str
    .replace(/&#x([0-9a-fA-F]+);/g, (_, hex) => String.fromCodePoint(parseInt(hex, 16)))
    .replace(/&#(\d+);/g, (_, dec) => String.fromCodePoint(parseInt(dec, 10)))
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&');
}

function stripTagsToText(html) {
  return decodeHtmlEntities(html.replace(/<[^>]*>/g, ''));
}

function findElements(html, tagName) {
  const re = new RegExp(`<${tagName}\\b([^>]*)>([\\s\\S]*?)<\\/${tagName}>`, 'gi');
  const matches = [];
  let m;
  while ((m = re.exec(html)) !== null) {
    matches.push({ attrs: m[1], innerHtml: m[2], text: stripTagsToText(m[2]) });
  }
  return matches;
}

const RichJapaneseText = loadRichJapaneseText();

test('renders <u> segment as real underline element with lang="ja" and zero raw tags', () => {
  const html = renderToStaticMarkup(
    React.createElement(RichJapaneseText, {
      text: '今度引っ越すマンションは、<u>家賃</u>が今の二倍だ。',
    }),
  );

  assert.match(html, /lang="ja"/);
  const uEls = findElements(html, 'u');
  assert.equal(uEls.length, 1);
  assert.equal(uEls[0].text, '家賃');
  assert.match(uEls[0].attrs, /underline-offset-\[6px\]/);
  assert.match(uEls[0].attrs, /lang="ja"/);

  const textContent = stripTagsToText(html);
  assert.equal(textContent, '今度引っ越すマンションは、家賃が今の二倍だ。');
  assert.ok(!textContent.includes('<u>'));
  assert.ok(!textContent.includes('</u>'));
  assert.ok(!textContent.includes('<ruby>'));
  assert.ok(!textContent.includes('<br>'));
});

test('renders <rt> when showFurigana={true} and omits <rt> when showFurigana={false}', () => {
  const withFuri = renderToStaticMarkup(
    React.createElement(RichJapaneseText, {
      text: '漢字を勉強する。',
      furiganaHtml: '<ruby>漢字<rt>かんじ</rt></ruby>を<ruby>勉強<rt>べんきょう</rt></ruby>する。',
      showFurigana: true,
    }),
  );
  const rtVisible = findElements(withFuri, 'rt');
  assert.equal(rtVisible.length, 2);
  assert.deepEqual(
    rtVisible.map((r) => r.text),
    ['かんじ', 'べんきょう'],
  );

  const withoutFuri = renderToStaticMarkup(
    React.createElement(RichJapaneseText, {
      text: '漢字を勉強する。',
      furiganaHtml: '<ruby>漢字<rt>かんじ</rt></ruby>を<ruby>勉強<rt>べんきょう</rt></ruby>する。',
      showFurigana: false,
    }),
  );
  assert.equal(findElements(withoutFuri, 'rt').length, 0);
  assert.equal(stripTagsToText(withoutFuri), '漢字を勉強する。');

  // Even when passed directly in `text`, showFurigana={false} omits <rt>
  const inlineTextNoFuri = renderToStaticMarkup(
    React.createElement(RichJapaneseText, {
      text: '<ruby>漢字<rt>かんじ</rt></ruby>',
      showFurigana: false,
    }),
  );
  assert.equal(findElements(inlineTextNoFuri, 'rt').length, 0);
  assert.equal(stripTagsToText(inlineTextNoFuri), '漢字');
});

test('mixedViJa={true} scopes root to lang="vi" while preserving lang="ja" on Japanese segments', () => {
  const html = renderToStaticMarkup(
    React.createElement(RichJapaneseText, {
      text: 'Từ trọng tâm: <u>家賃</u> (<ruby>やちん<rt>やちん</rt></ruby>) nghĩa là tiền thuê nhà.',
      mixedViJa: true,
      showFurigana: true,
    }),
  );

  assert.match(html, /^<(?:div|span)\b[^>]*\blang="vi"/);
  const uEls = findElements(html, 'u');
  assert.equal(uEls.length, 1);
  assert.equal(uEls[0].text, '家賃');
  assert.match(uEls[0].attrs, /lang="ja"/);

  const rubyEls = findElements(html, 'ruby');
  assert.equal(rubyEls.length, 1);
  assert.match(rubyEls[0].attrs, /lang="ja"/);
});

test('safely strips unsafe <script> tags and orphan </u> without leaking raw tag text', () => {
  const unsafeHtml = renderToStaticMarkup(
    React.createElement(RichJapaneseText, {
      text: '<script>alert(1)</script>これは</u>テスト<u>です</u>',
    }),
  );

  assert.ok(!unsafeHtml.toLowerCase().includes('<script'));
  assert.ok(!unsafeHtml.toLowerCase().includes('&lt;script'));
  assert.ok(!unsafeHtml.includes('&lt;/u&gt;'));
  assert.ok(!unsafeHtml.includes('&lt;u&gt;'));

  const uEls = findElements(unsafeHtml, 'u');
  assert.equal(uEls.length, 1);
  assert.equal(uEls[0].text, 'です');

  const textContent = stripTagsToText(unsafeHtml);
  assert.ok(!textContent.includes('<script>'));
  assert.ok(!textContent.includes('</script>'));
  assert.ok(!textContent.includes('</u>'));
  assert.ok(!textContent.includes('<u>'));
  assert.ok(textContent.includes('これはテストです'));
});
