# Pinnacle Sentinel — Validation Methodology

*Last updated: 2026-08-09 (v2.0)*

> **Note to future Claude:** This file is organized newest-first within the
> "Latest Methodology Updates" section. When adding new methodology, insert
> a new dated subsection at the TOP of that section. Keep the older foundational
> sections (Purpose, Flag Inventory, etc.) below. Version History is always last.

---

## Latest Methodology Updates (newest first)

### Calibration day counts trading days (INF-035, 2026-12-17)

The public calibration-day counter now counts completed NYSE trading days since launch (2026-06-18). Weekends and market holidays are skipped. On 2026-12-17 the value is 126 (the old weekday-only count read 130).

### 2026-08-09 — Six-State Signal Lifecycle + Earnings Extraction

**Sentinel's new role — not just flags, but timing:**

Sentinel has always detected red flags in SEC filings. The six-state signal
lifecycle model (D-SIGNAL-LIFECYCLE-001) adds a new dimension: WHEN a flag
appears relative to a Quant prediction matters as much as WHETHER it appears.

A flag present at signal time (T=0) is already reflected in market prices —
it's been there, analysts know about it. A flag appearing between T=0 and T+3,
after a buy signal fired, is new negative information that the signal could not
have anticipated. This timing distinction is critical for explaining why signals
succeed or fail.

**Flag timing across the six states:**

| When flag appears | Predicted effect on signal outcome |
|-------------------|-----------------------------------|
| Before T=0 (pre-existing) | Moderate miss predictor — partially priced in |
| Between T=0 and T+3 | Strong miss predictor — new negative information |
| Between T=0 and T+5 | Very strong miss predictor at 5d horizon |
| Between T=0 and T+21 | Significant miss predictor at 21d horizon |
| Flag RESOLVES by T+21 | Potential recovery signal — governance improving |

**Earnings extraction from 8-K corpus (D-SENTINEL-EARNINGS-001):**

Sentinel ingests 365,000+ SEC filings including Item 2.02 8-K filings (earnings
results). Currently, Quant only knows whether earnings occurred (`had_earnings=True`)
— not whether the company beat or missed estimates.

The planned enhancement: a Claude-powered background script reads Item 2.02
filings, extracts actual EPS, estimated EPS, beat/miss, and surprise percentage,
and writes to `platform_earnings_results` on the hub DB. This feeds State 3 (T+5)
of the lifecycle model.

Why this matters:
- **Earnings miss + bullish signal = amplified loss** — the company disappointed
  while we predicted it would outperform
- **Earnings beat + bullish signal = amplified win** — the company confirmed our
  signal's direction
- A binary `had_earnings` flag cannot distinguish these two opposite outcomes

**Sentinel flag severity validation:**

The six-state model creates a feedback loop that validates Sentinel's own
flag severity assumptions. Currently we treat all CFO resignations as equally
serious. The lifecycle model will tell us:

- CFO resignation → Quant 21d hit rate drops X points (empirical, from outcomes)
- Material weakness → Quant 5d hit rate drops Y points
- Auditor change → minimal 5d impact, significant 42d impact

This converts qualitative severity judgments into empirically validated numbers.

---

## Purpose

This document describes how Pinnacle Sentinel detects, scores, and validates
SEC filing red flags. It is the technical and epistemic standard against which
every claim made by the product is measured.

The same verify-don't-assert discipline that runs through Pinnacle Quant and
Pinnacle Veridia applies here: a flag type that doesn't predict underperformance
is a disclosed null result, not a hidden failure.

---

## What Sentinel Claims (and What It Does Not)

**Claims:**
- Detects structured red flags in SEC filings across 500 S&P 500 companies (503 tickers: Alphabet, Fox Corporation and News Corp are listed under two share classes each; 500 counted on the server 2026-12-26)
- 9 disclosure-based flags + 3 quantitative flags (12 total, all in production)
- Confluence scoring: 1 flag = WATCH, 2+ flags = ALERT
- 365,387+ filings ingested, 2,746 flag events detected

**Does NOT claim:**
- Any flag predicts underperformance — **none have passed the Six-Stage Gauntlet**
- Statistical validation — walk-forward backtests not yet run
- Trading signals — Sentinel is a red-flag detector, not a signal engine
- Live integration with Quant — planned but gated on Stage 4 validation

---

## Core Principles

1. **Detect, don't predict (yet)** — flag detection is built and verified. Prediction validation is next.
2. **Verify against real filings** — every detector verified against actual SEC EDGAR filings before deployment.
3. **Disclose limitations** — flags with unresolved root causes are disabled and documented (D-014, D-015).
4. **Gate on gauntlet** — no flag goes LIVE (publicly visible, integrated with Quant) without all six stages.
5. **Honest confluence** — scoring is additive, capped, and explained. No black-box scores.

---

## Flag Inventory (Current State, 2026-08-04)

### Category 1 — Disclosure-Based (9 flags)

| Flag | Source | Status |
|------|--------|--------|
| Late filing (NT 10-K / NT 10-Q) | Filing existence | ✅ Production |
| Auditor change | 8-K Item 4.01/4.02 | ✅ Production |
| CFO resignation | 8-K Item 5.02 | ✅ Production |
| Material weakness | 8-K Item 4.02, 10-K | ✅ Production |
| Debt covenant violation | 8-K text detection | ✅ Production |
| Financial restatement | 8-K text detection | ✅ Production |
| Going concern | 10-K footnote detection | ✅ Production |
| SEC investigation/subpoena | 8-K text detection | ✅ Production |
| Revenue recognition change | 8-K text detection | ✅ Production |

### Category 2 — Quantitative (3 flags)

| Flag | Method | Status |
|------|--------|--------|
| Beneish M-Score | 8 XBRL variables | ✅ Production |
| Altman Z-Score | 5 XBRL variables | ✅ Production |
| Sloan Accruals Ratio | XBRL accruals | ✅ Production |

### Disabled (2 flags, documented root cause)

| Flag | Root Cause | Decision |
|------|-----------|---------|
| Related-party transactions | Parser unreliable across filing formats | D-014 |
| Say-on-pay vote failure | Data not reliably structured in EDGAR | D-015 |

### In Progress (1 flag)

| Flag | Status |
|------|--------|
| Accelerated insider selling | Ingestion built (285K+ Form 4s), cluster-detection logic pending |

---

## Confluence Scoring

- 1 flag on a company in a rolling window → **WATCH**
- 2+ flags on a company in a rolling window → **ALERT**
- Score is capped at 12 (one point per distinct flag type, no double-counting)
- Score is additive — each flag contributes independently

---

## Six-Stage Signal Gauntlet

**None of Sentinel's 12 flags have passed any stage.** Current status:

| Stage | Description | Status |
|-------|-------------|--------|
| 1 | Hypothesis registration (falsifiable, written before data) | ⏳ Partially done via strategy.md |
| 2 | Walk-forward backtest (500+ samples, p<0.05) | ❌ Not started |
| 3 | Factor model validation (Fama-French alpha) | ❌ Not started |
| 4 | Forward validation (100+ graded live flags) | ❌ Not started (`sentinel_outcomes` table exists, nothing populates it) |
| 5 | Automated daily audit (20 consecutive clean days) | ❌ Not started |
| 6 | Honest track record publication | ❌ Not started |

**Until Stage 4 is reached:** flag data gated behind Vijay's account.
**Public visitors see:** "validation in progress" placeholder.

---

## Data Sources

- **SEC EDGAR submissions API** — 500 S&P 500 companies (503 constituents on the list), 4 form types (8-K, NT 10-K, NT 10-Q, Form 4)
- **SEC EDGAR XBRL companyfacts API** — financial facts for quantitative scoring
- **No paid data sources** — EDGAR is free and public

---

## Outcome Grading (Planned)

> Superseded 2026-12-28: the periods below (T+30, T+90, T+180, T+365 calendar days) are replaced by 63, 126 and 252 trading days counted from the filing's acceptance date; see "How Sentinel counts holding periods" below.

When Stage 4 begins:
- Record price at flag date (T=0)
- Grade at T+30, T+90, T+180, T+365 vs SPY
- Measure: excess return, decline >10%/>20%, bankruptcy/delisting
- All outcomes stored in `pinnacle_sentinel_outcomes` table

---

## Known Limitations

1. **No flags validated** — detection built, prediction unproven
2. **CFO resignation precision** — keyword-based, some false positives (documented)
3. **Form 4 duplicate issue** — sequential-ID duplicate rows for some filings, root cause pending (D-019)
4. **NLP gap** — going concern uses footnote detection, not full NLP
5. **Universe limited to S&P 500** — 500 companies (503 constituents on the list), not full market

---

## Session Audit Methodology (INF-017)

### What it is
A platform-wide discipline that catches drift between documentation and reality
before it compounds. Runs at the start and end of every working session.

### Standard checks (all products)

| Check | What it catches |
|-------|-----------------|
| Venv correct | Wrong Python environment — silently breaks installs |
| Directory correct | Running from wrong repo — patches land in wrong place |
| Journal current | Missing entry after commits — future sessions get stale context |
| Git clean | Uncommitted changes — work lost if session ends |
| Key docs committed | decisions.md, strategy.md, FOUNDER_OPERATING_MANUAL.md |
| Sync with origin | Local diverged from remote |
| **Production health** |  on live URL — catches post-deploy failures |
| Ledger presence | JSONL ledger exists where expected |
| DB connectivity | Database reachable with correct credentials |

### Architecture — canonical module + thin wrapper
One canonical module handles all standard checks. This product wraps it with
its own configuration. When the platform standard changes, only one file updates.



### Standard — 0 errors before closing any session
Warnings are acceptable mid-session. Errors are not. A session that ends
with errors has left the platform in an inconsistent state.

### Full documentation
Complete architecture, check table, and adding-new-product instructions:
 → Session Audit Methodology

---

## Site Crawl (Visitor-View Audit)

> **Status: in use.** The crawler is `tools/audit/site_crawl.py` (tests: `tests/test_site_crawl.py`). Run it against the local dev server before any UI deploy and against the live site after one. The standard is 0 errors.

The platform's other audits look at the system from the inside (containers, databases, git, row counts). The site crawler looks at it the way a visitor does: it opens every page of the product's website and reports a page that fails to load, a dead or duplicated menu entry, a link that no longer works, a stale date, repeated text or a page that scrolls sideways on a phone. It follows the platform standard, which is 0 errors before any UI deploy.

Full description, what it checks and what it does not: pinnacle-infra METHODOLOGY.md, "Site Crawl Methodology". The same crawler is in use for Veridia, the Hub and Sentinel.

Sentinel settings: pages whose dates are historical content, not freshness signals, are listed in `STATIC_DATE_ROUTES` (`/`, `/infrastructure`, `/beneish`, `/altman`, `/flags/*`, `/platform-methodology`); pages that legitimately repeat shared text are in `DUP_OK_ROUTES` (`/`, `/flags/*`). `/platform-intelligence` needs a login, so the crawler expects a redirect to `/login`. Links to sec.gov are checked with a descriptive User-Agent that includes a contact email and a 0.2-second delay between requests, as SEC's fair-access policy requires; without that SEC answers 403.

---

## Platform Documentation (INF-014)

### The self-documenting platform

This product is one of four components in a self-documenting platform architecture.
Each product maintains its own `docs/FOUNDER_OPERATING_MANUAL.md` — the authoritative
record of how it is built, validated, deployed, and operated. Every night at 9pm ET,
an automated assembler reads all four documents and publishes a unified master document.

**The platform documents itself. No human assembles it. No human forgets to update it.**

The assembled master document is served through this product's
`/api/platform/founder-manual` endpoint (auth-gated) and is available to
authorized users via the Founder's Manual link in the Infrastructure dropdown.

### Why this matters

Distributed documentation drifts. A central document becomes a bottleneck.
The Pinnacle solution: each product owns its truth, the assembler owns the synthesis.
Edit this product's `docs/FOUNDER_OPERATING_MANUAL.md` and by 9pm ET tonight,
the master document reflects the change.

### Technical details

Full architecture, pipeline diagram, and design rationale documented in:
**Pinnacle Platform Hub → Methodology → The Self-Documenting Platform (INF-014)**

| Item | Detail |
|------|--------|
| Source file | `docs/FOUNDER_OPERATING_MANUAL.md` (this repo — edit here) |
| Assembled output | `pinnacle-platform-hub/docs/FOUNDER_OPERATING_MANUAL.md` (never edit directly) |
| DB table | `platform_founder_manual` (id=1, upserted nightly) |
| Endpoint | `GET /api/platform/founder-manual` (auth required) |
| Assembly schedule | Nightly 9pm ET via pinnacle-ops cron (INF-014) |

**Layout checks (2026-11-07).** The crawler's layout checks (INF-034) found on live Sentinel: small tap targets on a phone, 10 px labels, and two dim colours (universe NONE badge, the Extreme flag colour). Fixed in `ui/src/phone.css`, `ui/src/legible.css`, `Universe.jsx` and `lib/flagInfo.js`; UI tests pin each. The live crawl after deploy closes this.


---

## What is live and what is planned between the products (D-CLAIMS-001, 2026-12-27)
Live: Pinnacle Veridia's wide-band flag moves a Pinnacle Quant BUY signal to WATCH (D-016). Not live: any effect of Sentinel's flags on a Quant signal, and the composite 1-to-12 risk score. The public Methodology and Scoring pages say so ("planned, not built yet"); the score bands describe a design. The Universe view is the Pinnacle Hub's page; this site's /universe redirects to it. A claim about how the products work together must be checked in the code before it goes on a page; `ui/tests/truthfulClaims.test.js` fails if the planned-not-built wording is removed.

## Trading days and holding periods (D-TRADINGDAYS-001, 2026-12-28)
Every holding period on every Pinnacle product is counted in NYSE trading days from one shared calendar, never from the price rows a particular ticker happens to have. The rules below were agreed on 2026-12-28 and apply to every new series; results already stored are not changed. Each product's own section says what is built and what is not.

### The rules
1. **One calendar.** Not trading days: weekends, the ten scheduled NYSE holidays (New Year's Day, Martin Luther King Jr. Day, Washington's Birthday, Good Friday, Memorial Day, Juneteenth from 2022, Independence Day, Labor Day, Thanksgiving, Christmas Day) and unscheduled closures (so far 2018-12-05 and 2025-01-09, national days of mourning). A holiday on a Saturday is observed on the Friday before and one on a Sunday on the Monday after; the exception is New Year's Day on a Saturday, which NYSE does not observe (2028). Half days count as full trading days, because they have a close and the close is what is graded. The calendar is checked against NYSE's published list for 2026 to 2029 and against known yearly counts (251 trading days in 2026, 250 in 2025), and it refuses any date outside 2017 to 2029.
2. **Day 0 and day N.** Day 0 is the day the signal is made. Day 1 is the first trading day after it, and a period of N trading days ends at the close of day N. Example: a signal on Friday 2026-12-18 graded at 5 trading days ends at the close of Monday 2026-12-28, because Friday 25 December is closed.
3. **Stock and benchmark start together.** The stock's start price and the benchmark's (SPY) start price are taken at the same moment, and both periods end at the same close.
4. **Excess return** is the stock's return minus the benchmark's over exactly those dates, from dividend- and split-adjusted prices.
5. **No silent gaps.** If the price for the end day is not there yet, the grader tries again for up to 5 more trading days (a starting value; each product's owner confirms it when the grader is built). After that the row is marked "not graded" with the reason. A stock that stopped trading before its end day is marked ungradable with that reason. A row is never graded on a different day.
6. **Every graded row keeps its start date and its end date**, so anyone can check it against the calendar.
7. **The calendar is checked against real prices.** Before grading, the calendar is compared with the benchmark's price bars. A trading day with no bar, or a bar on a day the calendar calls closed, stops grading and raises an alert, because the calendar would be missing a closure or a holiday.
8. **Overlapping periods.** Daily signals share their long periods (63 and 252 days), so each result is published with the number of independent, non-overlapping periods behind it, and the statistics allow for the overlap.
9. **Labels.** 5 trading days is shown as "1 week", 63 as "1 quarter" and 252 as "1 year", always with "trading days" beside it. A real year has 250 to 253 trading days.

### Approved holding periods (2026-12-26)
Quant 5, 63 and 252 trading days; Veridia 1, 5 and 10; Sentinel 63, 126 and 252. The 3-day and 21-day periods were dropped. Results already stored at 3, 5, 21 and 42 days are kept as they are and labelled as earlier series; each new period starts as a new forward series.

## How Sentinel counts holding periods (D-TRADINGDAYS-001, 2026-12-28)
Approved periods: 63, 126 and 252 trading days. They replace the planned T+30, T+90, T+180 and T+365 calendar-day grading. Day 0 is the day the SEC accepted the filing that produced the flag, never the end of the fiscal period the filing covers. A filing accepted at or after 4:00 pm Eastern, or on a day the market is closed, has as day 0 the next trading day. The start price is the close of day 0, for the stock and for the benchmark (proposed; confirmed when the grading job is built).
**Why the filing date.** A 10-K arrives a median 51 days after its period ends (10th to 90th percentile: 38 to 59 days; 4,541 filings), longer than the whole 21-trading-day period dropped above. A flag built from annual figures and dated at the period end would let a result use information nobody had yet. Those flags are re-dated to the filing's acceptance date before anything is graded.
**Status.** Nothing is graded yet (no flag has a price at filing). The calendar is built and tested in the Hub. Not built in Sentinel: the re-dating of flags built from annual figures, the copy of the calendar file and the grading job.

## How every product is deployed (D-INF-UNIFY-001, 2026-12-31)
Quant, Veridia, Sentinel and the Platform Hub are deployed by one process. It is the same steps in the same order for all four, so a deploy of any product can be checked the same way and none can be skipped by accident.

**The steps.**
1. **One deploy at a time.** The deploy takes a lock on the server first. If another deploy holds it, this one stops before changing anything. A failed deploy keeps the lock on purpose, so nothing is deployed over a half-finished one; a person looks at the server first and then releases it.
2. **Dry run first.** Every deploy is first run in a mode that shows what would change and changes nothing. It never prints secrets.
3. **Built on the server from the committed code.** The server pulls the latest commit of the product's `main` branch from GitHub and builds from that. Nothing built on a laptop is ever copied to the server, because a laptop build can be older than the code on GitHub and no one would notice.
4. **A fresh build.** The product image is built with no cache, so what runs is always what was just pulled.
5. **A health check from inside the container.** The new container must answer its own health address before the deploy goes on, with retries; if it does not, the deploy stops.
6. **The Platform Hub's page.** The Hub is the one product whose web page is served from separate files. In the same run, after its API passed the health check, its page is built on the server in a throwaway container from the same commit and published; a build that produces no page publishes nothing.
7. **A commit stamp.** The deploy writes the commit it just deployed to a public address, `/version.txt` on each product's site, so anyone can see which version is live.
8. **A public check.** The last step reads that public address from outside the server. It must answer with the commit just deployed; a healthy container that the public site does not show (a stale proxy setting, a page that was not published) fails here and stops the deploy.

**Verified afterwards.** The final verification of the run also loads the public address of all four products, and a separate verifier compares each product's published commit with the current `main` on GitHub (identical, or differing only in files the site does not serve, such as documents and tests).

**Rules.** A deploy never uses a mode that prints differences of rendered files, because those files contain secrets. The access token used to pull code is hidden from all output. The deploy process is pinned by tests that fail if a product loses a step, the order changes, or the Hub's page is left out of the Hub deploy.

## Version History

> **Note to future Claude:** Add newest version at the top of this table.

| Version | Date | Changes |
|---------|------|---------|
| 3.4 | Dec 2026 | How every product is deployed: one shared deploy process (D-INF-UNIFY-001). |
| 3.3 | Dec 2026 | Trading days and holding periods: shared rules and how Sentinel counts them (D-TRADINGDAYS-001). |
| 3.1 | Nov 2026 | Site Crawl section (planned status). |
| 3.2 | Nov 2026 | Site Crawl in use for Sentinel; Sentinel crawl settings; SEC User-Agent note. |
| 2.0 | Aug 2026 | Six-State Signal Lifecycle section added. Earnings extraction methodology. Flag severity validation framework. |
| 3.0 | Aug 2026 | Session Audit Methodology section added (INF-017). |
| 2.0 | Aug 2026 | Platform Documentation section added (INF-014 self-documenting platform). |
| 1.0 | Aug 2026 | Initial methodology document. 12 flags documented, Six-Stage Gauntlet status, confluence scoring, known limitations. |
