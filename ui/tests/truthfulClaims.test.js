import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { SCORE_BANDS } from '../src/lib/flagInfo.js'

// D-UNIVERSE-HUB-001 / D-CLAIMS-001 (2026-12-27): the pages said a 1-to-12 composite risk score "tells Pinnacle Quant
// how to treat a bullish signal" and that flags turn a BUY into an AVOID. No code calculates that score and Quant never
// reads Sentinel's flags. Until it is built, every page must say "planned, not built", and nothing may state it as live.

const here = rel => new URL(rel, import.meta.url)
const read = rel => fs.readFileSync(here(rel), 'utf8')
const methodology = read('../src/pages/Methodology.jsx')
const scoring = read('../src/pages/Scoring.jsx')
const flagInfo = read('../src/lib/flagInfo.js')
const universe = read('../src/pages/Universe.jsx')
const nav = read('../src/components/NavBar.jsx')
const app = read('../src/App.jsx')

test('the composite score is described as planned, not built, on both pages', () => {
  for (const [name, src] of [['Methodology', methodology], ['Scoring', scoring]]) {
    assert.ok(src.includes('planned, not built yet'), name)
    assert.ok(src.includes('would do (planned)'), name)
    assert.ok(!/tells Pinnacle Quant how to treat/.test(src), name)
    assert.ok(!/combines signals from all three products into a/.test(src), name)
  }
})

test('the pages say what is live: only the Veridia link, and Sentinel flags change no signal', () => {
  // said twice on Methodology: in the opening paragraph and in the status box above the score
  assert.ok((methodology.match(/do not change any (?:Pinnacle Quant )?signal/g) || []).length >= 2)
  assert.match(methodology, /Veridia's wide-band flag moves a Pinnacle Quant BUY to\s+WATCH/)
  assert.match(scoring, /do not change any Pinnacle Quant signal/)
})

test('the score bands describe a design, never an order or current behaviour', () => {
  assert.ok(flagInfo.includes('PLANNED, NOT BUILT'))
  for (const b of SCORE_BANDS) {
    assert.ok(!/BUY|AVOID|→/.test(b.action), b.action)
    assert.ok(/shown/i.test(b.action), b.action)
  }
})

test('no page still carries the old labels', () => {
  const dir = here('../src/pages/')
  for (const f of fs.readdirSync(dir)) {
    const src = fs.readFileSync(new URL(f, dir), 'utf8')
    for (const bad of ['Strong Buy', 'High Risk', 'Buy signals', '→ AVOID']) assert.ok(!src.includes(bad), `${f}: ${bad}`)
  }
})

test('the Universe page is a redirect to the Hub page, with no copy of the old table', () => {
  assert.ok(universe.includes("export const HUB_UNIVERSE_URL = 'https://platform.pinnacletranscore.com/universe'"))
  assert.ok(universe.includes('window.location.replace(HUB_UNIVERSE_URL)'))
  assert.ok(universe.includes('href={HUB_UNIVERSE_URL}'))          // a link for visitors whose browser blocks the redirect
  assert.ok(!universe.includes('fetch('))
  assert.ok(universe.split('\n').length < 60)
})

test('no typed ticker count in the menu or the portfolios page', () => {
  assert.ok(!/\d+[ -]tickers?/.test(nav))
  assert.ok(!/\d+-ticker/.test(app))
  assert.ok(nav.includes("path: '/universe'") && nav.includes('Universe (on the Pinnacle Hub)'))
  assert.ok(app.includes('<Route path="/universe"'))                 // old links keep working
})
