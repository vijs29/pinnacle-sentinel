import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const src = f => readFileSync(new URL(`../src/pages/${f}`, import.meta.url), 'utf8')

test('Platform Methodology fetches through BASE_URL, not a bare relative path', () => {
  const s = src('PlatformMethodology.jsx')
  assert.match(s, /fetch\(`\$\{BASE_URL\}\/api\/platform\/methodology`\)/)
  assert.doesNotMatch(s, /fetch\('\/api\/platform\/methodology'\)/)
})

test('Universe is a redirect to the live hub page and reads no data of its own (D-UNIVERSE-HUB-001)', () => {
  // It used to read the local backend in dev and the hub in production; the page is now retired in favour of the Hub's.
  const s = src('Universe.jsx')
  assert.match(s, /window\.location\.replace\(HUB_UNIVERSE_URL\)/)
  assert.doesNotMatch(s, /fetch\(|BASE_URL/)
})

test('Platform Intelligence never bypasses the login gate, even in dev', () => {
  const s = src('PlatformIntelligence.jsx')
  assert.match(s, /shouldRedirectToLogin\(token, false\)/)
  assert.doesNotMatch(s, /shouldRedirectToLogin\(token, import\.meta\.env\.DEV\)/)
})

test('Landing hero does not accuse companies of hiding anything', () => {
  const s = src('Landing.jsx')
  assert.doesNotMatch(s, /hiding something/i)
  assert.match(s, /intelligence available in SEC filings/)
  assert.match(s, /not a conclusion about intent/)
})
