# Decision log

Use this file for decisions that are actually made. Proposals stay in `PROJECT_CONTEXT.md` and `SYSTEM_ARCHITECTURE.md` until they are accepted.

Legend: **Confirmed** · **Recommended** · **Assumed** · **Rejected**

## 2026-11-27 — Documentation bootstrap and Sportalon public review

| Decision | Status | Notes |
|---|---|---|
| Shared context lives in `docs/PROJECT_CONTEXT.md` | Confirmed | Supplied by project owner |
| Sportalon is the leading provider candidate | Confirmed as candidate only | Not selected. No purchase |
| Initial sport is football | Confirmed (intent) | From project context |
| Start with two bookmakers | Confirmed (intent) | SportyBet + Bet9ja proposed, unconfirmed |
| No auto-betting in v1 | Confirmed (intent) | |
| No spend until data is validated | Confirmed | |
| Build our own calc/intelligence layer; providers are sources | Confirmed (intent) | |
| Proposed stack: FastAPI, Postgres, Redis, Next.js, Telegram | Recommended | Not frozen. Reassess after trial |
| Sportalon public API is three opportunity feeds | Confirmed as public docs | Raw odds unconfirmed |
| Consumer Sportalon ToS allows us to republish their data | Assumed false until API licence says otherwise | Blocking question |
| BetRelay as primary feed | Rejected | Prior evaluation |
| OddsRelay | Rejected | Weak Nigerian coverage |

No architecture freeze. No provider contract.

## 2026-11-28 — Pre-match and live/in-play are both required

Agreed with ChatGPT and recorded by the project owner.

| Decision | Status | Notes |
|---|---|---|
| Platform must support pre-match and live/in-play football | Confirmed | Product requirement |
| Pre-match and live surebet detection | Confirmed | Product requirement |
| Pre-match and live odds comparison | Confirmed | Product requirement |
| Odds movement monitoring for both, where data is available | Confirmed | “Where data is available” is a product rule, not a provider claim |
| Opportunity alerts for both | Confirmed | Product requirement |
| Explicit match-state tracking | Confirmed | At least pre-match, live, ended |
| Market suspension handling | Confirmed | Suspended markets are not active opportunities |
| Timestamp and freshness validation | Confirmed | Live and pre-match are separate freshness problems |
| Strict matching of equivalent markets, periods and selections | Confirmed | Do not mix 90-minute with overtime/penalties |
| Recalculation when relevant odds change | Confirmed | Stale computed profit must not remain published |
| Sportalon (or any provider) supplies live/in-play coverage | Unresolved | Consumer UI has a Live toggle; API support unconfirmed |
| Live/in-play refresh frequency | Unresolved | |
| Live/in-play latency | Unresolved | |
| Historical live odds / movement | Unresolved | |
| Architecture freeze for live ingestion | Not decided | Still proposed only. No implementation |

Existing 2026-11-27 decisions remain in force.

## 2026-11-28 — Confirmed MVP scope

Agreed with ChatGPT after the pre-match/live decision. The earlier “recommended MVP (not yet agreed)” list in `PRODUCT_REQUIREMENTS.md` is superseded.

| Decision | Status | Notes |
|---|---|---|
| MVP opportunity types: surebets, value bets, middles | Confirmed | Our calculations; provider feeds are inputs |
| Cross-bookmaker odds comparison even with no opportunity | Confirmed | First-class surface |
| Dedicated match centre page per fixture | Confirmed | Detail limited to licensed fields |
| Configurable notifications (type, min edge, pre-match/live, books, Telegram + in-app, dedupe, frequency) | Confirmed | Implies persisted user identity; auth design not frozen |
| Full arbitrage calculator (bankroll, allocation, return/profit/ROI, manual stakes, ₦, limits where available, standalone, rounding) | Confirmed | Standalone mode has no feed dependency. ₦ increment rules unset |
| Historical analytics (movements, past opportunities, appear/disappear, duration, profit/ROI, charts/filters) | Confirmed as product | Storage and backfill depend on provider + licence |
| Historical data will be available from Sportalon | Unresolved | Do not assume raw odds or history |
| Exact initial bookmaker pair | Unconfirmed | SportyBet + Bet9ja still proposed |
| Automatic betting in initial release | Rejected (reaffirmed) | |
| Architecture freeze | Not decided | Provider-agnostic, still proposed |

2026-11-27 and earlier 2026-11-28 live/in-play decisions remain in force.

## 2026-11-28 — Dashboard and match-centre UX

Agreed with ChatGPT. Product/UX specifications only. No implementation. Architecture remains proposed.

| Decision | Status | Notes |
|---|---|---|
| Dashboard is a balanced overview | Confirmed UX | Summaries, top surebets/value/middles, live activity, upcoming fixtures, movement, recent alerts |
| Dark and light themes, user-controlled | Confirmed UX | |
| Responsive desktop and mobile | Confirmed UX | Compact expandable tables on mobile |
| Sports-trading / odds-intelligence visual direction | Confirmed UX | Component library unset |
| Sidebar: Discover / Markets / Tools / Account | Confirmed UX | Discover: Dashboard, Surebets, Value Bets, Middles. Markets: Odds Comparison, Matches, Live. Tools: Calculator, History & Analytics. Account: Alerts, Settings |
| Opportunity primary display: expandable data-rich tables, not cards | Confirmed UX | Default columns listed in `PRODUCT_REQUIREMENTS.md` |
| Ranking: surebets by verified net ROI; value by estimated +edge; middles by EV | Confirmed UX | Formulas unset. Actionable lists exclude stale/suspended/mismatched/invalid |
| Distinguish theoretical vs realistic returns | Confirmed | |
| Match centre: five tabs (Overview default, Odds Comparison, Opportunities, Odds History, Live Centre) | Confirmed UX | Hide or empty panels when data/licence missing |
| Proposed match-centre market categories: 1X2, OU, BTTS, AH, EH, Double Chance, Correct Score | Proposed | Provider-dependent; do not assume availability |
| Never mix live and pre-match prices | Confirmed (reaffirmed) | |
| Stale/suspended not actionable; history retained where licensed | Confirmed (reaffirmed) | |
| Favourite/bookmark and per-match alerts | Confirmed UX | Storage/auth not designed |
| Live Centre events (goals, cards, substitutions) | Confirmed as product if feed supports | Unresolved provider capability |
| Begin frontend implementation | Rejected for now | Phase 1 still open |

Earlier 2026-11-27 and 2026-11-28 decisions remain in force. Dashboard is now in confirmed MVP (it was previously listed only as a long-term module, with MVP described as modules 2–10).

## 2026-11-28 — Access model, Alerts Centre, execution path

Agreed with ChatGPT and recorded after the Phase 1 consistency audit. Product decisions. Architecture remains proposed. Phase 1 remains open (Sportalon reply outstanding).

| Decision | Status | Notes |
|---|---|---|
| Everything free at launch | Confirmed | No subscription gating, Free/Pro, or paid-only features |
| Guests browse opportunities and use the full calculator without registering | Confirmed | Same calculator for guests and registered users |
| Free registration enables watchlists, saved calculations, alerts, bet tracking | Confirmed | Optional account |
| Users calculate then place bets themselves on each bookmaker’s website | Confirmed | Exact selections, bookmaker-specific stakes, expected return and profit |
| Automated betting / bookmaker-account automation | Rejected (reaffirmed) | |
| Alerts Centre is a registered-user feature | Confirmed | Guests do not receive push alerts |
| In-app notifications enabled by default | Confirmed | |
| Immediate alerts enabled by default | Confirmed | |
| Telegram optional; requires user connection | Confirmed | Not a required launch channel |
| Grouped summaries optional | Confirmed | |
| Quiet hours configurable | Confirmed | Timezone and UI unset |
| Duplicate notifications suppressed unless the opportunity changes meaningfully | Confirmed | “Meaningful change” definition unset |
| Users control which opportunity updates trigger notifications | Confirmed | |
| User-facing paid plans / billing at launch | Rejected | Module 12 is not in launch. Later vision only |
| Sportalon initial outreach | Confirmed sent | Awaiting response. Not “uncontacted” |
| Architecture freeze | Not decided | Still proposed |

Earlier decisions remain in force except where this block supersedes “Telegram and in-app as equal required channels”, “paying subscribers”, “full billing later”, and “launch with controlled access”.

## 2026-11-28 — Vision brief merge (ChatGPT product/architecture paper)

Evaluated against existing docs. Additive product items recorded. Architecture remains proposed. Live-last delivery phasing **not accepted**.

| Decision | Status | Notes |
|---|---|---|
| Public historical analytics for guests (where licensed) | Confirmed | Resolves prior unset. Personal activity history stays registered-only |
| Dashboard filters: bookmaker, competition, market, date, match status | Confirmed UX | |
| Favourite matches **and teams**; personal activity history; preference management | Confirmed | Registered users |
| Global catalog plus preferred-bookmaker personal view/alerts | Confirmed | |
| Alert categories: new / improved / reduced / expired / reappearing (per type) | Confirmed | Users opt in/out |
| Email as a notification channel | Confirmed optional | Requires verified address. Not on by default. Telegram remains optional |
| Opportunity lifecycle: detect → validate → activate → update → expire | Confirmed product | Implementation unset |
| Value bets need estimated probabilities; confidence and model-performance indicators | Product intent | Probability source, model, and formulas **unset**. Do not invent a model |
| Middles: winning range, push/settlement handling | Product intent | Exact math unset |
| Frontend TypeScript | Recommended | Stack still proposed |
| Ingestion pipeline: ingest → preserve raw where permitted → identify → normalize → validate → store → calculate → rank/publish | Proposed | Same as existing adapter design; not frozen |
| ChatGPT delivery Phase 6 “live monitoring last” | Rejected | Conflicts with confirmed first-class live/in-play. Live classification stays in ingestion from the start |
| ChatGPT delivery Phases 2–5 as a replacement for repo phases | Not accepted | Repo Phase 1 (provider validation) still open. Remaining delivery sprints unfrozen |
| Additional sports in the initial release | Rejected | Football only at launch; architecture may allow later sports |
| Sportalon selected | Unresolved | Candidate only; awaiting reply |

Existing free-at-launch, no auto-betting, five-tab match centre, and dashboard table UX remain in force.

## 2026-11-28 — Simulated implementation (working defaults)

Owner instructed implementation to proceed with a simulated provider. These are **working defaults** for the demo app. They are not a Sportalon confirmation and should be reviewed with ChatGPT.

| Decision | Status | Notes |
|---|---|---|
| Build the real app on a simulated adapter until Sportalon is purchased | Confirmed (owner handoff) | UI must label demo data. Never present as live bookmaker prices |
| Local database | SQLite default | Models are Postgres-ready. Redis skipped for v1 |
| Auth | HMAC signed tokens + PBKDF2 passwords | Recommended for demo. Not a frozen identity product |
| Demo bookmakers | `demo-ng-alpha`, `demo-ng-beta` via `BOOKMAKERS_JSON` | Not SportyBet/Bet9ja. Pair remains unconfirmed |
| Fair probability | Multiplicative de-vig of consensus books | Identifiable and replaceable |
| Middles | Over L1 vs Under L2 with integer win window; Poisson EV | Lambda inferred from consensus Over 2.5 when present |
| Stake rounding | ₦1 increment | Configurable `STAKE_INCREMENT_NGN` |
| Meaningful alert change | ±0.5 percentage points on ROI/edge | Working definition of the previously unset rule |
| Quiet hours timezone | Africa/Lagos (UTC+1) | Working default |
| Sportalon adapter | Stub raises `ProviderNotConfigured` | Does not invent endpoints. Health is `not_configured` |
| Telegram / email send | Not delivered | Connect/verify flags only. In-app notifications are implemented |
| Outbound bookmaker links | Homepage URL from bookmaker config | Deep-link format still unset |

## 2026-12-21 — Demo polish and hosting

Owner decisions for the client preview. Phase 1 (Sportalon) is still open; this is a demo of the simulated app.

| Decision | Status | Notes |
|---|---|---|
| Visual direction: polished dark default, light theme available | Confirmed (owner) | Theme toggle is a labelled Dark/Light switch |
| One "DEMO" banner instead of per-page simulated notices | Confirmed (owner) | Simulated labelling rule still met by the persistent banner |
| Simulated numbers should look like real markets | Confirmed (owner) | Surebets ~1–4%, value edges ~2–5%, middle EV ~5% |
| Hosting: Vercel (web) + Render (API), free tiers | Confirmed (owner) | SQLite is ephemeral on Render free; acceptable for a demo only |
| Client access: one shared demo login (non-admin) | Confirmed (owner) | `DEMO_EMAIL` / `DEMO_PASSWORD` env vars |
| Production refuses unsafe config | Implemented | Default/short `SECRET_KEY` or missing `ADMIN_PASSWORD` stops startup |
| Self-host fonts instead of next/font/google | Implemented | SIL OFL fonts in `frontend/public/fonts` |

