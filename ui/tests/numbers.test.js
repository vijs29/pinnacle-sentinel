import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8')

test('"Companies monitored" is counted by the server, never typed into the page', () => {
  const s = read('src/pages/Landing.jsx')
  assert.ok(!/label="Companies monitored" value="\d/.test(s), 'a number is typed again')
  assert.match(s, /label="Companies monitored" value=\{stats\?\.companies_monitored/)
  assert.match(s, /apiFetch\('\/api\/stats'\)/)
})
