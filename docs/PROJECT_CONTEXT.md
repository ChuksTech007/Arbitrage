# Nigerian Sports Arbitrage & Odds Intelligence Platform

Last updated: 2026-11-28. A working simulated application now lives in `backend/` and `frontend/`. Sportalon is not connected.

This is the project’s shared starting context. Keep it updated as the project evolves.

Related files:

- `docs/PRODUCT_REQUIREMENTS.md` — product scope and MVP
- `docs/DATA_PROVIDER_RESEARCH.md` — Sportalon public-docs review (2026-11-27)
- `docs/SPORTALON_OUTREACH.md` — sales email draft and open questions
- `docs/SYSTEM_ARCHITECTURE.md` — proposed stack, blocked on data validation
- `docs/DECISIONS.md` — decision log
- `docs/DEVELOPMENT_PROGRESS.md` — current status

## 1. Project Overview

We are building a Nigerian-focused sports betting arbitrage and odds intelligence platform, inspired by platforms such as Oddspedia.

The platform will initially focus on football and Nigerian bookmakers.

The goal is to help users discover, compare, analyse and monitor betting odds across bookmakers. It should provide useful betting intelligence rather than simply display odds.

We want to build our own product, calculations, user experience and intelligence engine. External data providers will serve as data sources, not as the product itself.

## 2. Product Vision

The long-term vision is to develop a comprehensive odds intelligence platform with features including:

- Arbitrage / surebet detection for pre-match and live/in-play football.
- Odds comparison across bookmakers for pre-match and live/in-play.
- Value bet detection.
- Middle opportunities.
- Odds movement and price tracking for pre-match and live/in-play where data is available.
- Football fixtures and match centre, including explicit match-state tracking.
- Arbitrage and stake calculators.
- Historical odds analytics.
- Real-time opportunity monitoring.
- Customisable alerts and notifications for pre-match and live/in-play.
- User accounts (free, optional) for personal features.
- Possible paid plans only as a **later** vision. Launch has no subscription gating.

The confirmed MVP is listed in `docs/PRODUCT_REQUIREMENTS.md`. Accuracy still outranks opportunity volume. Historical collection is in MVP only where the provider and licence allow it. Launch has no paywall. Guests browse and calculate; a free account is required only for personal features.

## 3. Initial Scope

**Sports:** Football only.

**Match timing:** Both pre-match and live/in-play football. This is a confirmed product requirement as of 2026-11-28. It is not confirmation that Sportalon or any other provider supplies live coverage, refresh rate, latency, or historical live data.

**Initial bookmakers:** Two bookmakers.

SportyBet and Bet9ja are our proposed starting pair, but the pair must be confirmed before purchasing a subscription.

**Expansion:** The architecture must support adding approximately 10–15 or more bookmakers without redesigning the entire application.

Potential future bookmakers include BetKing, 1xBet, MSport, BetPawa, Betano, 22Bet, BangBet, Betway, AccessBet, NairaBet and others, subject to data-provider availability and commercial permission.

**Initial betting approach:** Opportunity discovery, comparison, and calculation. Users calculate exact selections, bookmaker-specific stakes, expected returns and profit on our platform, then open each bookmaker’s website and place bets themselves. No automatic betting and no bookmaker-account automation.

**Confirmed MVP (2026-11-28, in addition to pre-match and live/in-play):**

- Three opportunity types: surebets/arbitrage, value bets, and middles.
- Cross-bookmaker odds comparison even when no opportunity exists.
- A dedicated match centre page for every fixture.
- Configurable Alerts Centre (registered users): categories include new / improved / reduced / expired / reappearing for surebets, value bets, and middles; min profit/edge; pre-match/live; bookmaker selection; users choose which updates notify. Defaults: in-app on, immediate on, Telegram optional (requires connection), email optional (verified address, off by default), grouped summaries optional, quiet hours configurable, duplicates suppressed unless the opportunity changes meaningfully.
- Full arbitrage calculator for guests and registered users (bankroll, exact selections, bookmaker-specific stakes, auto allocation, return/profit/ROI, manual stake edits, ₦ display, stake limits where data exists, standalone manual-odds mode, realistic rounding, then open bookmaker websites).
- Historical analytics (odds movements; past surebets, value bets and middles; appearance/disappearance times; duration; historical profit/ROI; charts and filters). Storage and backfill depend on provider capability and commercial licence.
- Access: everything free at launch. No Free/Pro or paid-only features. Guests browse, compare, view matches, use public history where licensed, and use the full calculator. Free registration enables watchlists, favourite matches/teams, saved calculations, alerts, bet tracking, personal activity history, and preferences. Users may view the global catalog or restrict personal results/alerts to preferred bookmakers.

**Confirmed UX (2026-11-28):** Balanced dashboard overview; dark/light user-controlled themes; responsive desktop/mobile; sidebar grouped as Discover / Markets / Tools / Account; opportunity tables with expandable rows (not cards as primary); ranking by verified net ROI (surebets), estimated positive edge (value bets), and expected value (middles); match centre with five tabs (Overview, Odds Comparison, Opportunities, Odds History, Live Centre). Live and pre-match prices are never mixed. Stale or suspended markets are not actionable. Full spec: `docs/PRODUCT_REQUIREMENTS.md`.

These are product and UX requirements. They are not evidence that Sportalon supplies raw odds, historical data, stake limits, live coverage, match events, or any particular market. The initial bookmaker pair remains unconfirmed. UX specs are not permission to implement.

## 4. Data Provider Strategy

Sportalon is currently our leading data-provider candidate.

Official website: https://sportalon.com/

API documentation: https://sportalon.com/api/

Pricing: https://sportalon.com/pricing/

The previously discussed commercial pricing is $50 per bookmaker per month. The client has indicated willingness to pay this price even if we eventually expand to 10–15 bookmakers.

We will initially subscribe to only two bookmakers.

Important: We have not yet confirmed that all required data products are included in the $50 price.

Sportalon has previously been identified as offering feeds for:

- Surebets.
- Value bets.
- Middles.

The documented endpoints we have discussed include:

- `/surebets/api/`
- `/valuebets/api/`
- `/middles/api/`

Public documentation reviewed on 2026-11-27 shows those three endpoints as pre-calculated opportunity feeds. A raw bookmaker-odds API is not documented. See `docs/DATA_PROVIDER_RESEARCH.md`.

### Critical questions to confirm with Sportalon

1. Does the package provide raw, independently collected odds for each bookmaker?
2. Are surebets, value bets and middles included in the same subscription?
3. Are pre-match and in-play odds available? How are match state and market suspension flagged? (Product requires both; provider support is unresolved.)
4. What is the actual odds refresh frequency and latency for pre-match and for live/in-play, measured separately?
5. Are historical odds and odds movement available for pre-match and for live/in-play?
6. Are fixtures, competitions, results and market metadata available?
7. Are bookmaker limits or maximum stake information available?
8. Does the API support bulk retrieval?
9. Are WebSockets or webhooks available?
10. What are the API rate limits?
11. Can we commercially display, process and redistribute the data through our own platform, and retain historical odds and opportunity snapshots for analytics?
12. Are there additional setup, licensing or usage charges?
13. Are discounts available when expanding to 5, 10 or 15 bookmakers?

Do not assume a feature exists until it has been confirmed through documentation, sample responses or the provider.

## 5. Core Technical Requirements

The platform must:

- Ingest odds from authorized data sources.
- Normalize bookmaker names, fixtures, competitions, markets and outcomes.
- Match the same football events across bookmakers.
- Compare equivalent markets and selections.
- Support both pre-match and live/in-play surebet detection.
- Support both pre-match and live/in-play odds comparison.
- Monitor odds movement for pre-match and live/in-play where data is available.
- Send opportunity alerts for both pre-match and live/in-play.
- Track match state explicitly (at least pre-match, live, and ended; finer states if the feed provides them).
- Handle market suspension: do not treat a suspended market as a live opportunity.
- Validate timestamps and odds freshness, with live and pre-match treated as separate freshness problems.
- Match only equivalent markets, periods, and selections (for example 90 minutes vs including overtime).
- Recalculate opportunities when relevant odds change.
- Identify expired or stale opportunities.
- Calculate arbitrage percentages and stake allocation.
- Calculate expected profit after stake rounding.
- Detect and present surebets, value bets, and middles using our own calculations where licensed data allows.
- Offer cross-bookmaker odds comparison for matched markets even when no opportunity exists.
- Provide a dedicated match centre page per fixture.
- Support an Alerts Centre for free registered users: opportunity type, minimum profit/edge, pre-match vs live, bookmaker selection, which updates notify, in-app (default on), immediate (default on), optional Telegram after the user connects it, optional email after a verified address (off by default), optional grouped summaries, configurable quiet hours, and duplicate suppression unless the opportunity changes meaningfully.
- Provide a full arbitrage calculator to guests and registered users: bankroll, exact selections, bookmaker-specific stakes, automatic stake allocation, expected return, net profit, ROI, manual stake adjustment with recalculation, ₦ display, stake limits where data is available, standalone manual-odds mode, and realistic rounding. After calculating, users open bookmaker websites themselves.
- Store historical odds and opportunity records where the data license and provider allow it, and expose **public** historical analytics from that store. Personal activity history is registered-only.
- Process updates efficiently.
- Support adding more bookmakers.
- Provide reliable data to the frontend and notification system.

Accuracy is more important than showing a large number of opportunities.

The platform must never present an opportunity as guaranteed profit without accounting for odds movement, stake limits, market settlement differences, voids and execution risks.

## 6. Proposed Technology Stack

These are proposed technologies, not immutable decisions.

| Area | Proposed technology |
|---|---|
| Main backend | Python |
| API framework | FastAPI |
| Asynchronous processing | asyncio |
| HTTP client | httpx |
| Data validation | Pydantic |
| Database | PostgreSQL |
| Caching | Redis |
| Background processing | Python workers |
| Frontend | Next.js, React, TypeScript (TypeScript recommended, not frozen) |
| Real-time communication | WebSockets |
| Notifications | In-app Alerts Centre (default); Telegram and email optional |

The coding agent should assess these choices against the actual provider API and project requirements before implementation.

Do not introduce unnecessary technologies or services.

## 7. Product Modules

The planned modules include:

1. Dashboard (balanced overview; confirmed MVP UX).
2. Surebet / arbitrage scanner (pre-match and live/in-play).
3. Odds comparison (pre-match and live/in-play).
4. Value bet scanner.
5. Middle opportunities.
6. Football fixtures and match centre (including match state).
7. Arbitrage calculator.
8. Odds movement tracker (pre-match and live/in-play where data is available).
9. Historical analytics.
10. Alerts Centre (registered users; in-app default; Telegram and email optional).
11. User authentication and profiles (free optional accounts at launch).
12. Subscription and access management — not in launch; no user-facing paid plans.
13. Administrative dashboard.

Modules 1–11 are confirmed MVP, subject to licensed data (auth is free optional accounts). Dashboard UX is confirmed (2026-11-28). Module 12 is not a launch feature. Module 13 remains later. Auth design is not frozen.

## 8. Development Phases

### Phase 1: Provider research and validation

- Contact Sportalon. **Initial outreach email sent. Awaiting Sportalon’s response.**
- Request a trial for two bookmakers.
- Obtain API documentation and sample responses.
- Verify available data products.
- Verify commercial usage rights.
- Evaluate data quality, coverage and refresh frequency.
- Evaluate live/in-play coverage, latency, match-state and market-suspension fields, and historical live availability. These remain unresolved.
- Evaluate raw odds (or an equivalent full-market comparison feed), fixture/match-centre metadata, stake limits, and the right to store historical odds and opportunity snapshots. These remain unresolved.

### Phase 2: System design

- Define database schema.
- Define API contracts.
- Design bookmaker and event normalization.
- Design match-state tracking and market-suspension handling.
- Design the odds ingestion pipeline for pre-match and live/in-play.
- Define the architecture for future bookmaker expansion.

### Phase 3: Backend and intelligence engine

- Implement provider integration.
- Build ingestion and normalization.
- Build event and market matching with strict market, period and selection equivalence.
- Build arbitrage calculations and recalculation when relevant odds change.
- Build opportunity validation, freshness checks and suspension handling.
- Build value-bet and middle detection alongside surebets.
- Build historical tracking where the licence allows storage.

### Phase 4: Frontend

- Build dashboard (balanced overview, expandable tables, ranking rules, dark/light theme).
- Build opportunity tables for surebets, value bets and middles.
- Build cross-bookmaker odds comparison independent of opportunities (pre-match and live separated).
- Build the full arbitrage calculator, including standalone manual-odds mode.
- Build match centre with the five agreed tabs; hide unsupported panels.
- Build Alerts Centre (in-app + immediate default; optional Telegram; optional grouped summaries; quiet hours; duplicate suppression).
- Build user-facing historical analytics where stored data exists.
- Integrate real-time updates.

### Phase 5: Testing and launch

- Validate calculations.
- Test stale odds detection for pre-match and live/in-play.
- Test event and market matching, including period and selection equivalence.
- Test match-state transitions and market suspension.
- Compare platform output with actual bookmaker prices.
- Test alerts.
- Launch free, with no user-facing paywall. Optional free registration for personal features.

### Phase 6: Expansion

- Add more bookmakers.
- Add more markets.
- Additional sports after football launch is validated.
- Improve analytics.
- Introduce advanced user features.

A ChatGPT delivery plan that schedules live odds and live opportunity detection as a final phase is **not** the project plan. Live/in-play remains in scope from Phase 2/3 design and intelligence onward, subject to licensed feed quality. Repo Phase 1 (provider validation) is still the current phase.

## 9. Important Research Findings

### BetRelay

Previously evaluated and not selected as the primary data solution. Its limitations for our intended broad, continuous scanner make it unsuitable as the foundation of the project.

### OddsRelay

Previously evaluated and excluded due to its lack of suitable Nigerian bookmaker coverage.

### Other providers

OddsPapi, Odds-API.io, Sportradar and other providers may be reconsidered if Sportalon cannot meet our raw odds, live/in-play, coverage, pricing or licensing requirements.

### Oddspedia

Oddspedia is a product and UX reference. We have not established that Sportalon is its underlying odds provider. Do not claim that it is.

### Sportalon public review (2026-11-27)

Sportalon is still the leading candidate for Nigerian bookmaker coverage. Public API docs describe three JSON opportunity feeds at $50 per bookmaker per month, with SportyBet and Bet9ja listed. A raw odds API, historical real-football odds, WebSockets, stake limits, and commercial redistribution rights are unconfirmed. Live/in-play API coverage, refresh frequency, latency, match-state fields, market-suspension fields, and historical live data are unresolved. Consumer Terms of Use restrict scraping, resale, redistribution, and building a competing product. Full notes: `docs/DATA_PROVIDER_RESEARCH.md`.

## 10. Project Rules

- Do not assume provider capabilities without evidence.
- Do not spend money before the required data has been validated.
- Do not build around a provider's pre-calculated surebets alone.
- Prioritise access to raw bookmaker odds where available and commercially permitted.
- Build our own intelligence and calculation layer.
- Keep the architecture extensible and provider-agnostic.
- Start with two bookmakers, not 10–15. The exact pair is still unconfirmed.
- Support both pre-match and live/in-play football. This is a product requirement. Provider live coverage remains unresolved.
- Never mix live and pre-match prices. Do not present stale or suspended markets as actionable.
- Do not implement automatic betting in the initial version. Users place bets on bookmaker websites themselves.
- Launch is free. No user-facing subscription gating, Free/Pro, or paid-only features. Guests browse and use the full calculator. Free registration is for watchlists, saved calculations, alerts, and bet tracking.
- Do not invent API endpoints, response fields or credentials.
- Do not hardcode bookmaker-specific assumptions throughout the application.
- Keep secrets in environment variables.
- Write maintainable, tested and documented code.
- Explain significant architectural decisions before implementing them.
- Keep project documentation updated as decisions and progress change.

## 11. Current Project Status

**Current stage:** Research and planning. Phase 1 remains open. Public-docs review completed 2026-11-27. Pre-match/live, MVP scope, dashboard/match-centre UX, free-at-launch access, and Alerts Centre defaults were confirmed as product requirements on 2026-11-28. Initial Sportalon outreach email has been sent. Awaiting their response. No trial key yet. UX specs are not an implementation start.

**Provider selected:** Not yet finalised. Sportalon remains the leading candidate.

**Provider subscription purchased:** No.

**Initial bookmaker pair:** SportyBet and Bet9ja proposed, awaiting confirmation.

**Match timing:** Product requires both pre-match and live/in-play. Provider live coverage, refresh frequency, latency and historical availability are unresolved.

**Data trial:** Not yet completed.

**Architecture:** Proposed, not finalised. Blocked on confirmation of raw odds, live/in-play feed quality, historical storage rights, and commercial rights. Provider-agnostic. Not frozen.

**Development:** Full implementation has not started.

**Immediate next milestone:** Receive Sportalon’s reply, file it (redact keys), and validate the actual data against `docs/PRODUCT_REQUIREMENTS.md`. Do not purchase until that validation is done.

## 12. How to Collaborate on This Project

The project owner is working with ChatGPT as a planning, research, architecture and technical review partner, alongside a separate coding agent.

The coding agent should:

1. Read this document before making project decisions.
2. Inspect existing files before creating or modifying code.
3. Ask questions when essential information is missing.
4. Distinguish confirmed decisions from recommendations and assumptions.
5. Explain proposed architectural changes.
6. Avoid implementing large features without an agreed scope.
7. Update the project documentation after meaningful decisions or completed work.
8. Report completed work, files changed, tests run, outstanding issues and next steps.

The goal is to collaborate intelligently, not blindly execute instructions.

**This document is the project's shared starting context. Keep it updated as the project evolves.**
