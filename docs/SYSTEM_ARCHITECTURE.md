# System architecture

Status: proposed for the paid provider. A simulated implementation now exists (`backend/`, `frontend/`) using the canonical models below. Sportalon remains unconnected. Do not treat the demo as evidence of Sportalon capabilities.

See `docs/DATA_PROVIDER_RESEARCH.md` for what is actually confirmed about Sportalon.

## Design goals

- Ingest authorized odds, normalize them, match events/markets, and run our own calculations.
- Support pre-match and live/in-play football as first-class modes (product requirement, 2026-11-28).
- Detect surebets, value bets, and middles; serve dashboard, comparison, match centre, calculator, notifications, and historical analytics as specified in `PRODUCT_REQUIREMENTS.md`.
- Start with two bookmakers; add bookmakers behind adapters, not by rewriting the app. Keep the design provider-agnostic.
- Prefer accuracy, freshness, and honest risk copy over opportunity volume.
- No automatic betting in v1. Users open bookmaker websites themselves.
- Launch has no user-facing paywall. Guests use browse + calculator; registered users get personal features.

Live/in-play coverage, refresh frequency, latency, and historical availability from the provider are unresolved. Do not freeze polling intervals, push vs poll, or schema until trial payloads exist.

## Proposed stack

Assessed against public Sportalon docs and the requirements. Still a proposal.

| Area | Proposal | Why it still fits | Hold until |
|---|---|---|---|
| Backend | Python, FastAPI, asyncio, httpx, Pydantic | Matches a polling HTTPS JSON API and our calc layer | Trial payloads exist |
| Database | PostgreSQL | Fixtures, odds snapshots, opportunities, users | Schema after field list is known |
| Cache / pub-sub | Redis | Freshness keys and WebSocket fan-out | Confirm pre-match and live update rates separately |
| Workers | Python processes | Poll provider, expire stale rows, send alerts | Confirm rate limits and live latency |
| Frontend | Next.js + React + TypeScript | Dashboard, expandable tables, calculator, match centre | TypeScript recommended. Theme and nav are UX decisions, not a frozen UI kit |
| Realtime | WebSockets | Push opportunity add/update/expire to the UI | Confirm we are allowed to retain/push |
| Alerts | In-app Alerts Centre (default); Telegram and email optional | Confirmed product defaults | Transport, email provider, and “meaningful change” rules not designed |

Do not add Kafka, Kubernetes, a second database, or a message bus unless a measured need appears.

## Two possible ingestion shapes

### A. Raw odds (preferred)

```
Provider odds feed
  → poller / adapter
  → normalize bookmaker, event, market, outcome
  → match events across books
  → snapshot store (Postgres) + hot cache (Redis)
  → our arb / value / middle calculators
  → opportunity validator (freshness, completeness, risk flags)
  → API + WebSocket + Telegram
```

This is the architecture implied by the project rules.

Proposed processing steps (not frozen): ingest → preserve raw payload where the licence allows → identify fixture/bookmaker → normalize market/outcome → validate odds → store canonical rows → run independent surebet/value/middle detectors → rank and publish. Do not skip validation or mix live with pre-match.

Live/in-play processing is part of this pipeline, not a later bolt-on. Provider push vs poll remains unresolved.

### B. Pre-calculated opportunity feeds only (fallback, product conflict)

Public Sportalon API currently documents this shape.

```
GET /surebets/api/  GET /valuebets/api/  GET /middles/api/
  → poller
  → store provider opportunities + returned odds
  → recompute stake splits and profit after rounding
  → mark stale when a row disappears or updated_at ages out
  → API + WebSocket + Telegram
```

This cannot power independent odds comparison, match centre, our own value/middle detection, or movement tracking. It also conflicts with “do not build around a provider’s pre-calculated surebets alone.” Use it only after an explicit product decision. The confirmed MVP needs shape A (or an equivalent full-market feed).

## Normalization (when raw odds exist)

Keep bookmaker-specific parsing in adapters.

Canonical entities (names are illustrative until the schema is designed):

- `bookmaker` — stable slug (`sportybet-ng`, `bet9ja`), display name, country
- `event` — sport, competition, home, away, kickoff, provider IDs, **match_state**
- `market` — type (`1x2`, `ou`, `ah`, …), line, **period**, raw label, **status** (open / suspended / settled when the feed provides it)
- `outcome` — selection key, decimal odds, captured_at
- `opportunity` — type (`surebet` / `value` / `middle`), legs, profit_pct or edge, computed_at, first_seen_at, last_seen_at, expires_at, risk_flags, pre-match vs live
- `user_alert_preference` — types, min edge, books, pre-match/live, which updates notify, in-app, immediate, optional Telegram, optional grouped summaries, quiet hours (illustrative; auth not designed)
- Guest vs registered is an access rule, not a billing rule. No subscription or entitlements table is required for launch.

Matching should use kickoff + team aliases + competition, with a manual override table for misses. Do not assume Sportalon’s `match` string is a stable ID until we see one.

Strict equivalence: only compare markets that share market type, period, line, and selection meaning. A 90-minute 1X2 is not equivalent to a match-including-overtime 1X2.

## Proposed live/in-play handling (not frozen)

These are design notes for Phase 2. They are not an implementation plan.

- Persist match state on the event. At minimum: pre-match, live, ended. Use richer states if the feed supplies them (kickoff, HT, 2H, extra time, penalties, abandoned).
- Persist market status. A suspended or closed market must remove or freeze related opportunities until the market is open again with fresh odds.
- Run freshness checks on every odds row. Live and pre-match need separate age thresholds. Numeric thresholds wait on measured refresh intervals.
- Recalculate an opportunity when any of its legs’ odds change, when a leg is suspended, or when match state changes in a way that invalidates the market.
- Drop or flag opportunities whose source odds are older than the live (or pre-match) threshold.
- Show match state, market status, and age in the UI and in alerts.

Push vs poll for live data is unresolved. WebSockets remain a proposed UI transport. They are not a confirmed provider capability.

## Calculation rules (ours)

- Arbitrage when the sum of implied probabilities across a complete, equivalent market is below 1, after converting decimal odds.
- Stake allocation from those implied probabilities; show expected return, net profit, and ROI after Naira rounding.
- Present **theoretical** return (raw odds math) separately from **realistic** return (after rounding and known stake limits). Actionable rankings use verified net ROI / edge / EV, not theoretical-only figures.
- Actionable ranking (product rule; numeric formulas unset): surebets by highest verified net ROI; value bets by highest estimated positive edge; middles by highest calculated expected value. Omit stale, suspended, mismatched, and invalid rows from those lists.
- Value bets and middles use the same matched markets; fair-odds / middle-window methods are not frozen.
- Drop or flag incomplete markets, mismatched periods, mixed-rule markets (for example including overtime vs 90 minutes), and suspended markets.
- Recalculate when relevant odds change; do not leave a previous profit_pct published.
- Calculator supports feed-backed legs and standalone manually entered odds. Output includes exact selections and bookmaker-specific stakes. The user then opens each bookmaker’s website; we do not place the bet. How we link out (deep link vs homepage) is unset.
- Apply bookmaker stake limits in allocation when the feed provides them; otherwise show that the limit is unknown.
- Attach risk flags: stale, live, suspended, missing limit, exchange/prediction-market liquidity, possible void.

## Proposed product surfaces (not frozen)

UX structure below is a confirmed product spec (`PRODUCT_REQUIREMENTS.md`). How it is implemented (components, CSS, routes) is not frozen.

- **Dashboard** is a balanced overview: opportunity summaries; top surebets, value bets, and middles; live match activity; upcoming fixtures; odds movement; recent alerts. Primary lists are expandable tables, not cards.
- **Comparison** reads matched outcomes for a market across books, including rows with no arb/value/middle. Pre-match and live prices stay in separate tables or filters; they are never mixed in one row.
- **Match centre** is one page per canonical event with five tabs: Overview, Odds Comparison, Opportunities (this fixture only), Odds History, Live Centre. Omit or empty a tab/panel when the feed or retained data does not support it.
- **Live** nav is a first-class Markets entry for in-play fixtures, distinct from pre-match Matches. Same match-state model as the rest of the app.
- **Dashboard, scanners, comparison, match centre, calculator, and public history** (where licensed) are available without an account. Dashboard lists filter by bookmaker, competition, market, date, and match status.
- Registered users may follow preferred bookmakers so personal opportunity lists and alerts are a subset of the global catalog.
- **Watchlists, saved calculations, Alerts Centre, and bet tracking** require a free registered account.
- **Notifications (Alerts Centre)** evaluate new/updated/expired opportunities against user preferences. Defaults: in-app on, immediate on. Telegram only after the user connects it. Grouped summaries off unless the user enables them. Honour quiet hours. Suppress duplicates unless the opportunity changes meaningfully. Users choose which update kinds notify. In-app transport is unset (proposed WebSockets are a candidate, not a decision).
- **History** writes odds snapshots and opportunity lifecycle (first seen, last seen, duration) only if the licence allows retention. Backfill from the provider is unresolved; without it, history starts at go-live. Odds History tab shows only stored snapshots.

Do not add a CSS-in-JS library, component kit, or charting library to the stack until Phase 2. Charting is required for history UX; the specific library is unset.

Do not add a second database, a dedicated search engine, or a separate notification SaaS unless a measured need appears.

Copy in the UI: opportunities can move, hit limits, void, or settle differently. Never label them guaranteed.

## Freshness

- Persist `captured_at` on every odds row and `computed_at` on every opportunity.
- Expire opportunities when source odds age past a threshold, when a market is suspended, or when the provider row disappears.
- Use separate freshness thresholds for pre-match and live/in-play. Thresholds TBD after we know each poll/push interval and observed latency.
- Show match state, age, and suspension in the UI and in the Alerts Centre (Telegram only if the user connected it).

## Auth, secrets, expansion

- Provider keys and Telegram tokens live in environment variables.
- Adding a bookmaker should mean: adapter + alias list + feed entitlement. No scattered `if bookmaker == "Bet9ja"` in calculators or UI.

## What is deliberately not designed yet

- Postgres table DDL
- Public HTTP API contracts
- Frontend component map, CSS/theme implementation, and charting library
- Subscription billing (not in launch)
- Auto-betting and bookmaker-account login
- Bookmaker outbound link format
- Definition of a “meaningful” opportunity change for alerts
- Quiet-hours timezone handling
- Live poll interval, live worker topology, and provider push vs poll
- Value-bet probability source/model, middle-window and push math, ₦ rounding increments, and historical retention schema
- Email sending provider

Those wait on Phase 1 close-out.


