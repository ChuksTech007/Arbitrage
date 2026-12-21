# Product requirements

Status: planning. No implementation until Sportalon (or another provider) is validated.

Source: `docs/PROJECT_CONTEXT.md`.

## Problem

Nigerian football bettors need a way to discover, compare, and monitor odds across local bookmakers. International tools under-cover SportyBet, Bet9ja, and similar Nigerian books. We will build an odds intelligence product, not a thin wrapper around a provider UI.

## Users

- Recreational and serious football bettors in Nigeria who hold accounts at two or more local bookmakers.
- **Guests (no account):** browse opportunities, comparison, match centre, dashboard, public historical analytics (where licensed), and the full calculator.
- **Registered users (free):** watchlists; favourite matches and teams; saved calculations; Alerts Centre; manual bet tracking; personal activity history; preferences.

There is no paid tier at launch. No Free/Pro split and no paid-user-only functionality.

## Initial scope

| Item | Decision | Status |
|---|---|---|
| Sport | Football only | Confirmed (intent) |
| Match timing | Pre-match and live/in-play football | Confirmed product requirement (2026-11-28) |
| Starting bookmakers | SportyBet and Bet9ja proposed, unconfirmed | Proposed |
| Expansion target | 10–15+ bookmakers without a redesign | Confirmed (intent) |
| Execution | Users calculate here, then place bets themselves on each bookmaker’s website. No auto-betting | Confirmed |
| Access | Everything free at launch. No subscription gating or Free/Pro | Confirmed |
| Guests | Browse opportunities, comparison, matches, public history (where licensed), and the full calculator | Confirmed |
| Free registration | Watchlists, favourite matches/teams, saved calculations, alerts, bet tracking, personal history, preferences | Confirmed |
| Bookmaker view | Global catalog plus user-preferred bookmakers for personal results and alerts | Confirmed |
| Accuracy | More important than opportunity volume | Confirmed |
| Opportunity types | Surebets, value bets, and middles | Confirmed MVP (2026-11-28) |
| Odds comparison | Cross-bookmaker, including when no opportunity exists | Confirmed MVP |
| Match centre | Dedicated page per fixture, five tabs | Confirmed MVP (UX 2026-11-28) |
| Dashboard | Balanced overview; data-rich tables | Confirmed MVP UX (2026-11-28) |
| Notifications | Alerts Centre. In-app + immediate on by default; Telegram and email optional | Confirmed MVP |
| Calculator | Full arbitrage calculator, ₦, standalone mode | Confirmed MVP |
| Historical analytics | Public, where licensed. Movements, past opportunities, duration, ROI, charts | Confirmed MVP; storage depends on licence |
| Auto-betting | Excluded from initial release | Confirmed |
| Initial bookmaker pair | SportyBet + Bet9ja proposed | Unconfirmed |

Provider live/in-play coverage, raw odds, refresh frequency, latency, historical availability, stake limits, and storage rights are unresolved. See `docs/DATA_PROVIDER_RESEARCH.md`.

Future bookmakers (subject to feed availability and licence): BetKing, 1xBet, MSport, BetPawa, Betano, 22Bet, BangBet, Betway, AccessBet, NairaBet, and others.

## Product principles

- External providers supply data. We own matching, calculations, UX, and intelligence.
- Opportunities are never shown as guaranteed profit. Surface freshness, stake-limit risk, settlement differences, voids, and execution risk.
- Bookmaker-specific logic stays behind adapters. The rest of the system uses normalized entities.
- Pre-match and live/in-play are both first-class. Live is not a later add-on.
- Architecture stays provider-agnostic. Product features are not proof of provider capability.
- Live and pre-match prices are never mixed in one comparison or ranking row.
- Stale, suspended, mismatched, or invalid markets are not actionable. Historical records may be kept where the licence allows.
- Distinguish theoretical returns (raw odds math) from realistic returns (after rounding and known limits).
- Everything is free at launch. No subscription gating, Free/Pro restrictions, or paid-only features.
- Guests browse and calculate. Free registration is only for personal features (watchlists, saved calculations, alerts, bet tracking).
- Users place bets themselves on individual bookmaker websites. The platform does not place bets or log into bookmaker accounts.

## Confirmed match-timing requirements (2026-11-28)

These are product requirements. They are not evidence that Sportalon (or any other provider) currently supplies the data.

- Surebet detection for pre-match and for live/in-play football.
- Odds comparison for pre-match and for live/in-play football.
- Odds movement monitoring for both, where the licensed data includes it.
- Opportunity alerts for both.
- Explicit match-state tracking (at least pre-match, live, and ended).
- Market suspension handling: suspended markets must drop out of active opportunities and must not be compared as live prices.
- Timestamp and freshness validation, with live treated as a tighter freshness problem than pre-match. Exact thresholds remain unset until a feed’s refresh interval is known.
- Strict matching of equivalent markets, periods, and selections. Do not pair 90-minute markets with including-overtime, extra-time, or penalty markets.
- Recalculation when relevant odds change. Stale computed profit must not remain on screen or in alerts.

Unresolved on the provider side:

- Whether live/in-play odds and opportunities are in the API.
- Live vs pre-match refresh frequency.
- Live latency.
- Historical live odds / movement availability.
- Match-state and market-suspension fields in sample payloads.

## Confirmed MVP scope (2026-11-28)

Agreed with ChatGPT. This supersedes the earlier “recommended MVP (not yet agreed)” list. Pre-match and live/in-play requirements above remain in force.

These are product requirements. They do not confirm that Sportalon (or any other provider) supplies raw odds, historical data, stake limits, or live coverage.

### 1. Three opportunity types

The platform must detect and present:

- Surebets / arbitrage
- Value bets
- Middles

Calculations are ours. Provider pre-calculated feeds may be an input, not the product. A shared intelligence engine runs three detectors (surebet, value, middle). Every opportunity has a lifecycle: detection → validation → activation → updates → expiry.

**Surebets:** implied probability sum below 100%; stake distribution; expected payout; net profit and ROI; min/max stakes where data exists; validation and expiry; pre-match and live.

**Value bets:** positive expected value versus an estimated outcome probability; EV; comparison; optional model-confidence and historical-model-performance indicators. Methods and probability source are unset. Value calculations depend on validated probability estimates.

**Middles:** compatible overlapping lines; winning-range identification; stake allocation; EV; settlement and push scenarios. Exact middle math is unset.

### 2. Cross-bookmaker odds comparison

Users must compare equivalent markets and selections across bookmakers even when no surebet, value bet, or middle exists. Comparison is a first-class surface, not a by-product of the scanners.

### 3. Dedicated match centre

Every fixture has a detailed match page. Tab structure and content are specified under **Confirmed UX (2026-11-28)** below. Finer content (score, clock, match events, history) is shown only when the licensed feed and retained data support it.

### 4. Alerts Centre

Alerts are a registered-user feature (free account). Guests do not receive push alerts.

- Alerts for surebets, value bets, and middles.
- Minimum profit / edge thresholds.
- Pre-match / live filters.
- Bookmaker selection.
- Users control which opportunity updates trigger notifications.

**Notification categories (confirmed list; users opt in/out):**

- New surebet
- New value bet
- New middle
- Improved opportunity
- Reduced profitability
- Expired opportunity
- Reappearing opportunity

**Defaults and channels (confirmed):**

- In-app notifications enabled by default.
- Immediate alerts enabled by default.
- Telegram optional; requires the user to connect Telegram.
- Email optional; requires a verified address. Not on by default.
- Grouped summaries optional.
- Quiet hours configurable.
- Duplicate notifications suppressed unless an opportunity changes meaningfully. What counts as a “meaningful” change (odds, ROI, status) is not frozen.

Auth implementation is not frozen. There is no paid notification tier.

### 5. Full arbitrage calculator

Available to guests and registered users with the same capability. No registration wall.

- Total bankroll input.
- Exact selections and bookmaker-specific stakes.
- Automatic stake allocation across outcomes.
- Expected return, net profit, and ROI.
- Manual stake adjustment with recalculation.
- Nigerian naira (₦) display.
- Bookmaker stake limits where data is available.
- Standalone mode using manually entered odds (no live feed required).
- Realistic stake rounding. Exact ₦ increment rules are still unset.
- After calculating, the user opens each bookmaker’s website and places the bets themselves.

### 6. Historical analytics

Publicly accessible to guests, subject to provider licensing and retained data.

- Historical odds movements.
- Opening, highest, lowest, and latest odds.
- Previous surebet, value bet, and middle opportunities.
- Appearance and disappearance times.
- Opportunity duration.
- Historical profit and ROI statistics.
- Charts and filters by bookmaker, fixture, market, and date.

Collection and storage depend on provider capabilities and commercial licensing. Forward collection of our own computed opportunities is allowed only if the licence permits retention. Provider backfill of history is unresolved. Personal activity history remains a registered-user feature.

## Confirmed UX (2026-11-28)

Agreed with ChatGPT. These are product/UX specifications. They are not permission to implement, and they do not confirm provider markets, live events, or history.

### Main dashboard

**Direction:** balanced overview. Combine:

- Opportunity summaries (active surebets, value bets, middles)
- Top-ranked opportunities
- Live match activity
- Upcoming fixtures
- Odds movement highlights
- Recent notifications
- Tracked football matches (watchlists for registered users; global live/upcoming for guests)

Filter by bookmaker, competition, market, date, and match status.

**Visual:** dark and light themes with user-controlled switching; responsive desktop and mobile; professional sports-trading / odds-intelligence appearance.

**Sidebar navigation (grouped):**

- Discover: Dashboard, Surebets, Value Bets, Middles
- Markets: Odds Comparison, Matches, Live
- Tools: Calculator, History & Analytics
- Account: Alerts, Settings

**Opportunity presentation:** data-rich tables with expandable rows as the primary display (not cards). Default columns:

- Fixture
- Competition
- Market
- Opportunity type
- Best edge / ROI
- Bookmakers
- Pre-match / Live
- Data freshness
- Action to view details

Mobile uses a compact expandable layout.

**Ranking (actionable lists only):**

- Surebets: highest verified net ROI
- Value bets: highest estimated positive edge
- Middles: highest calculated expected value

Exclude stale, suspended, mismatched, or invalid opportunities from actionable rankings. Label theoretical return separately from realistic return (after stake rounding and known limits). Exact formulas for “verified net ROI”, value-bet edge, and middle EV remain unset.

### Match centre tabs

Every fixture page has five tabs:

1. **Overview** (default) — teams, competition, kickoff date/time, match status, best available odds, detected opportunities, data freshness, favourite/bookmark, alert options.
2. **Odds Comparison** — bookmaker-by-bookmaker tables; market categories and filters; highest-odds highlighting; price differences; pre-match and live **separated**; freshness and suspension indicators. Proposed initial market categories (availability is provider-dependent): 1X2, Over/Under, Both Teams to Score, Asian Handicap, European Handicap, Double Chance, Correct Score.
3. **Opportunities** — surebets, value bets, and middles for **this fixture only**; bookmaker odds, market details, expected returns, stake distribution, freshness; calculator shortcuts. Invalid or expired rows leave the actionable list; historical records stay where retention is permitted.
4. **Odds History** — charts; multiple bookmakers; opening, highest, lowest, and latest; market and outcome selectors; time filters; separate pre-match and live histories. Show only history that actually exists in retained data.
5. **Live Centre** — live score, clock, and match status; live odds and market movements; match events (goals, cards, substitutions) **where supported**.

Empty or hidden tabs/sections are required when the feed or licence does not supply that data. Do not invent scores, events, or history.

### Access and execution (launch)

- The whole product is free at launch, including comparison, match centre, dashboard, scanners, calculator, and **public** history where licensed data exists.
- Registration is free and optional. It enables watchlists, favourite matches and teams, saved calculations, Alerts Centre, manual bet tracking, personal activity history, and preferences.
- The catalog is global (all supported bookmakers). Registered users can restrict personal opportunity lists and alerts to preferred bookmakers.
- Favourite/bookmark on the match centre is a watchlist action and requires a free account to persist.
- Calculator shortcuts stay usable for guests; saving a calculation requires an account.
- Deep-link vs generic bookmaker homepage is unset. The product requirement is that the user leaves our site and bets on the bookmaker’s own site.

## Long-term modules

1. Dashboard (balanced overview; confirmed MVP UX)
2. Surebet / arbitrage scanner (pre-match and live/in-play)
3. Odds comparison (pre-match and live/in-play)
4. Value bet scanner
5. Middle opportunities
6. Football fixtures and match centre (match state)
7. Arbitrage calculator
8. Odds movement tracker (pre-match and live/in-play where data is available)
9. Historical analytics
10. Alerts and notifications (pre-match and live/in-play)
11. User authentication and profiles (free optional accounts at launch)
12. Subscription and access management — **not in launch**. No user-facing paid plans at launch.
13. Administrative dashboard

## Implementation order (not frozen)

Build only what licensed data can support. Suggested order after Phase 1:

1. Ingestion, normalization, event/market matching for two bookmakers, including match state and market status.
2. Surebet, value-bet, and middle detection with our own math, freshness, suspension handling, and risk flags.
3. Odds comparison for matched football markets even when no opportunity exists.
4. Recalculation when relevant odds change.
5. Full arbitrage calculator, including standalone manual-odds mode.
6. Match centre per fixture (five tabs; hide unsupported panels).
7. Dashboard overview using the same opportunity tables and ranking rules.
8. Alerts Centre for registered users (in-app + immediate default; optional Telegram and email; optional grouped summaries; quiet hours; duplicate suppression).
9. Historical store and analytics where the licence allows retention. Bet tracking and saved calculations need a free account.
10. Free optional accounts for watchlists, saved calculations, alerts, bet tracking, bookmarks, and theme. No billing.

If a provider only licenses pre-calculated opportunity feeds, comparison, match centre, independent scanners, and movement tracking cannot be built as specified. That path still conflicts with “do not build around a provider’s pre-calculated surebets alone” and remains a go/no-go, not a silent fallback.

ChatGPT proposed a six-step *delivery* sequence that puts live monitoring last. That sequence is **not accepted**. Live/in-play remains a first-class product requirement, not a post-launch add-on. Implementation order above still includes match state and live classification in ingestion from the start. Numeric delivery-sprint planning stays unfrozen.

## Non-goals for the initial version

- Automatic betting or bookmaker account login. Users place bets on bookmaker websites themselves.
- User-facing subscription gating, Free/Pro plans, or paid-only features.
- Sports other than football.
- Ten or more bookmakers at launch.
- Claiming Sportalon is Oddspedia’s data source.

## Success for Phase 1

- Written answers (or trial samples) covering the 13 Sportalon questions in `docs/PROJECT_CONTEXT.md`.
- Separate evidence for pre-match and live/in-play: coverage, refresh frequency, latency, match-state fields, market-suspension fields, and historical availability.
- Confirmed commercial rights to display and process the data on our platform.
- A go / no-go on Sportalon before any paid subscription. A feed that cannot support licensed live/in-play football fails the current product requirement.
- Evidence for raw (or full-market) odds, fixture metadata, stake limits, historical backfill, and the right to retain snapshots, each marked pass/fail/unresolved. Comparison, match centre, and historical analytics in this MVP depend on those answers.
