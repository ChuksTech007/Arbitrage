# Development progress

## Current status (2026-11-28)

| Item | State |
|---|---|
| Stage | Simulated application running. Phase 1 provider validation still open |
| Provider | Simulated adapter in use. Sportalon stub present, not connected |
| Subscription | Not purchased |
| Trial | Not started. Initial outreach email sent; awaiting Sportalon response |
| Initial books | Configurable JSON. Demo NG Alpha / Demo NG Beta in the simulator. SportyBet + Bet9ja still unconfirmed |
| Match timing | Pre-match and live both implemented in the simulator and engine |
| Architecture | Canonical models + provider adapter. SQLite default. Postgres-ready. Redis not used yet |
| Application code | FastAPI backend + Next.js frontend. Intelligence engine calculates surebets, value, middles |

## Completed

- Captured the owner brief into `docs/PROJECT_CONTEXT.md` and `AGENTS.md`.
- Split product, architecture, decisions, and progress into the `docs/` files that were empty.
- Reviewed Sportalon public site, API page, pricing, terms, bookmakers, and consumer tools (2026-11-27).
- Probed documented API URLs without a key: `/surebets/api/`, `/valuebets/api/`, `/middles/api/` return HTTP 401 JSON. Guessed raw-odds URLs returned HTML 404.
- Drafted sales email and question list in `docs/SPORTALON_OUTREACH.md`.
- 2026-11-28: recorded confirmed product requirement for pre-match **and** live/in-play (surebets, comparison, movement where data exists, alerts, match state, suspension, freshness, strict matching, recalculation). Provider live coverage left unresolved. Architecture not frozen. No application code.
- 2026-11-28 (later): recorded confirmed MVP — three opportunity types; comparison without an opportunity; match centre; configurable Telegram + in-app alerts; full ₦ calculator; historical analytics subject to licence. Previous “recommended MVP not yet agreed” superseded. Phase 1 still open.
- 2026-11-28 (UX): recorded dashboard and match-centre UX — balanced overview; dark/light themes; sidebar grouping; expandable tables; ranking rules; five match-centre tabs. Provider markets/events/history still unresolved. No implementation.
- 2026-11-28 (audit follow-up): recorded free-at-launch access (guests browse + full calculator; free registration for watchlists, saved calculations, alerts, bet tracking); Alerts Centre defaults; manual placement on bookmaker websites. Sportalon **has received** the initial outreach email; waiting for their reply. Phase 1 still open. No implementation.
- 2026-11-28 (vision brief): merged additive ChatGPT product items — public guest history, dashboard filters, favourite teams, preferred-bookmaker personal view, alert categories, optional email, opportunity lifecycle. Recorded value/middle method details as intent with formulas unset. **Rejected** scheduling live detection as a last delivery phase. TypeScript recommended, architecture still proposed. Phase 1 still open.

- 2026-11-28 (implementation): built a working app on a simulated provider. Canonical models, ingest, independent surebet/value/middle engine, Next.js product UI, auth/personal features, admin monitoring. Sportalon adapter is an explicit stub.
- 2026-11-28 (continue): dashboard/scanner filters; opportunity freshness column; preferred-bookmaker lists; calculator manual stake re-evaluation; match-centre best 1X2 + history sparklines; admin cards; Asian Handicap in the simulator.
- 2026-11-30 (follow-up): login page no longer shows an admin password. First API start writes `data/admin-credentials.txt` (or uses `ADMIN_PASSWORD` from `.env`). Test suite opens a throwaway SQLite file instead of `data/app.db`.

- 2026-12-21 (UI redesign + hosting prep): polished dark theme with a refined light theme (labelled Dark/Light switch); self-hosted Inter + IBM Plex Mono (Google Fonts download was timing out locally, leaving a fallback font); single DEMO banner replaces repeated per-page "Simulated" notices; opportunity tables with fixture/competition stacked, compact dashboard variant, coloured bookmaker chips, freshness dots, type column for mixed lists, legs as cards with "Calculate stakes"; match-centre hero with initials crests and framed score; responsive fixes. Simulator re-priced so demo numbers look like real markets (surebets ~1.4–3.6%, middle EV ~5%, goals from expected-goals rate). Movements/history show bookmaker names, not slugs. Hosting prep: `ENVIRONMENT=production` refuses default/short `SECRET_KEY` or missing `ADMIN_PASSWORD`; optional non-admin `DEMO_EMAIL`/`DEMO_PASSWORD` login; `WEB_UI_URL`; `render.yaml`; `.env.example`; README hosting steps. Project UI skill at `.claude/skills/odds-ui/SKILL.md`.

## Not started

- Sportalon reply, trial key, and sample payloads.
- Real provider ingestion.
- Telegram/email delivery (flags only).
- PostgreSQL in local demo (SQLite is the default).

## Outstanding issues

1. Raw odds availability from Sportalon is the main product risk.
2. Commercial redistribution / competing-product licence is blocking.
3. Sample JSON for value bets and middles is unpublished.
4. Rate limit number, live vs pre-match flags, match state, market suspension, history, and stake limits are unpublished.
5. Live/in-play API coverage, refresh frequency, latency, and historical live availability are unresolved.
6. Provider backfill of history is unavailable; demo history is session-collected only.
7. Implementation chose identifiable methods for fair probability, middles, rounding, and “meaningful change” — see `docs/DECISIONS.md`. These are working defaults for ChatGPT review, not a frozen product math spec.

## Next steps

1. Client-present the simulated app (banner makes the demo nature explicit).
2. Wait for Sportalon’s response to the outreach already sent.
3. Store the reply and any sample payloads (redact keys).
4. Go / no-go on Sportalon in `docs/DECISIONS.md`.
5. Swap the simulated adapter for a real one without rewriting the engine or UI.

## Tests run

- `backend/run_tests.py`: 51/51 passed (2026-12-21; adds production-config and demo-login tests). Earlier: 43/43 passed (calculator, fair/value/middle detectors, simulated ingest+engine, Sportalon stub, engine edge cases, SQLite persistence round-trip, admin 401/403 and secret scan, isolated test database).
- FastAPI TestClient: health/meta simulated flags, opportunity lists, calculator, register/watchlist, admin forbidden for non-admin, admin overview with Sportalon `not_configured`, unauthenticated admin 401, secret strings absent from public and admin JSON.
- HTTP check of running app: Next.js `http://localhost:3000` product routes 200 and include the SIMULATED banner; API health/dashboard/opportunities labelled simulated; `/api/admin/*` 401 without a token. No Playwright/browser MCP was available, so click-through QA is a manual checklist. 2026-12-21: visual QA via headless Edge screenshots (dark, light, 390px mobile; expanded rows); `next build` passes.

## Quality review (2026-11-30)

- Startup alert processing now snapshots existing opportunities before the first ingest, matching the poll loop (avoids treating persisted rows as brand-new on restart).
- Engine drops non-finite and ≤1.0 odds when packing quotes.
- Calculator standalone defaults are labelled as example odds, not live prices.
- Simulated live fixtures recycle at 90' so a long-running demo keeps live markets.
- Persistence: users, preferred books, watchlists, saved calculations, bets, alert prefs, notifications, odds quotes/snapshots, and opportunity history live in SQLite. In-memory only: SimulatedProvider clock/tick, `runtime.last_engine_stats` / `previous_opps` / `ws_clients`, auth token and theme in `localStorage`.
- Not ready for a real provider: Sportalon remains a stub; Phase 1 (trial, sample payloads, commercial rights, live coverage) is still open.
