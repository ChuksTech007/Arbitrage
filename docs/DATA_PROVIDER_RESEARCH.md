# Data provider research

Last reviewed: 2026-11-28. Public Sportalon pages were last inspected on 2026-11-27. Product requirements for pre-match/live and the expanded MVP were recorded on 2026-11-28.

Evidence in this file comes from public Sportalon pages, one unauthenticated HTTP probe of documented endpoints, and previously recorded project decisions. Nothing here is a paid-trial result.

## Summary

Sportalon remains the leading candidate for Nigerian bookmaker coverage. Public API docs sell three JSON opportunity feeds (surebets, value bets, middles) at $50 per bookmaker per month. SportyBet and Bet9ja are listed.

A raw, per-bookmaker odds API is not documented. Unauthenticated probes of `/odds/api/`, `/compare-odds/api/`, `/fixtures/api/`, and `/bookmakers/api/` returned HTML 404 pages. Commercial rights to display the data on our own platform are unconfirmed and may conflict with consumer Terms of Use.

The product now requires both pre-match and live/in-play football, plus surebets, value bets, middles, comparison without an opportunity, match centre, configurable alerts, a full calculator, and historical analytics. Those are product decisions. Sportalon raw odds, live/in-play API coverage, refresh frequency, latency, historical availability, stake limits, fixture metadata, and storage rights remain unresolved.

Do not purchase a subscription until those gaps are closed in writing or via a trial.

## Previously excluded providers

| Provider | Status | Reason recorded in project context |
|---|---|---|
| BetRelay | Excluded as primary | Unsuitable for a broad, continuous scanner |
| OddsRelay | Excluded | Insufficient Nigerian bookmaker coverage |

OddsPapi, Odds-API.io, Sportradar, and others stay on the fallback list if Sportalon fails raw-odds, live/in-play, coverage, price, or licence checks.

Oddspedia is a UX reference only. We have not established that Sportalon is its odds provider.

## Sportalon products (public)

Sportalon is two commercial layers:

1. **Consumer Sports Arbitrage Package** — their website tools. Nigeria list price on 2026-11-27: ₦5,000 / week, ₦15,000 / month, ₦49,000 / year launch offer. Includes surebets finder, value bets, middles, odds comparison, calculator, live surebets, booking codes, Telegram alerts, bet tracker.
2. **Developer API** — https://sportalon.com/api/. $50 per selected bookmaker per month. “No setup fee.” Access is sales-gated: choose bookmakers, contact sales, receive a key.

A third product, **virtual sports data** (https://sportalon.com/virtual-sports-data/), is historical virtual-football fixtures, odds, and results. It is out of MVP scope.

Founder named on the about page: Collins Awusa (https://collinsawusa.com). Contact: https://sportalon.com/contact/, live chat, `support@sportalon.com`.

## Documented API

Source: https://sportalon.com/api/ on 2026-11-27.

| Item | Public claim |
|---|---|
| Endpoints | `GET https://sportalon.com/surebets/api/`, `/valuebets/api/`, `/middles/api/` |
| Format | JSON over HTTPS |
| Auth | `Authorization: Bearer <key>` or `X-API-Key`. Keys in the URL are refused |
| Rate limit | Per-minute limit per key; excess returns HTTP 429. Numeric limit unpublished |
| Pricing | $50 / bookmaker / month. Plan “includes surebets, value bets and middles for the selected bookmakers, in JSON” |
| Setup fee | “No setup fee” |

Published surebets example (marketing sample, dated `2026-10-23T14:02:11Z`):

```json
{
  "ok": true,
  "updated_at": "2026-10-23T14:02:11Z",
  "opportunities": [{
    "match": "Arsenal vs Chelsea",
    "sport": "soccer",
    "market": "Over / Under 2.5",
    "profit_pct": 2.41,
    "legs": [
      { "bookmaker": "SportyBet", "label": "Over 2.5", "odds": 2.10, "stake_pct": 48.4 },
      { "bookmaker": "Bet9ja", "label": "Under 2.5", "odds": 1.98, "stake_pct": 51.6 }
    ]
  }]
}
```

Fields present in that sample: `ok`, `updated_at`, `opportunities[].match`, `sport`, `market`, `profit_pct`, `legs[].bookmaker`, `label`, `odds`, `stake_pct`.

Fields not in the sample, therefore unconfirmed: event IDs, kickoff, competition, live vs pre-match, per-leg timestamps, market/outcome IDs, stake limits, deep links, previous odds, unique opportunity IDs.

Value-bet and middle response schemas are not published.

### Unauthenticated probes (2026-11-27)

No API key was sent.

| URL | Result |
|---|---|
| `GET /surebets/api/` | HTTP 401 JSON: `{"ok": false, "message": "The surebets API requires an API subscription. Send your key as 'Authorization: Bearer <key>'."}` |
| `GET /valuebets/api/` | HTTP 401 JSON, same message text (“surebets API”) |
| `GET /middles/api/` | HTTP 401 JSON, same message text (“surebets API”) |
| `GET /odds/api/` | HTML 404 |
| `GET /compare-odds/api/` | HTML 404 |
| `GET /fixtures/api/` | HTML 404 |
| `GET /bookmakers/api/` | HTML 404 |

The three documented feeds exist behind auth. A public raw-odds or fixtures API was not found at those guessed paths. Guessed paths are not a complete inventory.

## Nigerian bookmaker coverage (public lists)

SportyBet and Bet9ja appear on both the API bookmaker picker and the consumer bookmakers page.

Also listed for Nigeria on https://sportalon.com/api/ (non-exhaustive relative to our expansion list): BetKing, 1xBet, MSport, BetPawa, Betano, 22Bet, BangBet, Betway, AccessBet, Nairabet, NaijaBet.

The consumer bookmakers page reports 48 Nigeria country-sites and 220 country-sites overall. Country-specific brands (SportyBet NG vs GH) are separate rows.

## Consumer UI observations (preview, 2026-11-27)

These are Sportalon’s own product, not our API trial.

| Tool | Observed |
|---|---|
| Surebets | “Found 3,146 surebets”, “3s ago”. Prematch/Live toggle. Arb age filter. Top preview rows included 22Bet / 1xBet / LiveScore Bet / Surebet247 vs Polymarket at ~22–25% profit |
| Value bets | “Found 1,389”, EV % and Fair columns, Prematch/Live |
| Middles | “Found 943”, middle % and miss %, “Arb only” filter, Prematch/Live |
| Compare odds | “Found 47 fixtures”, “4s ago”. Football 1X2 and other markets. Live and prematch described in copy |

Marketing copy: bookmakers “scanned around the clock” and “listed prices are re-checked every few seconds”. Exact poll interval is unconfirmed.

High-margin rows involving Polymarket in the public preview are a quality risk. Liquidity, fees, and settlement on exchanges differ from Nigerian sportsbooks. Our product must not treat those as cash-certain.

## Answers to the 13 critical questions

| # | Question | Public evidence | Status |
|---|---|---|---|
| 1 | Raw, independently collected odds per bookmaker? | API page documents opportunity feeds only. Compare-odds copy says they pull bookmaker odds internally. No raw-odds endpoint is documented. Confirmed MVP comparison and match centre need full-market odds, not only opportunity lists | Unconfirmed. Leading risk. Blocking for comparison / match centre |
| 2 | Surebets, value bets, middles in the same $50 plan? | API pricing copy: plan includes all three for selected bookmakers | Publicly claimed. Confirm in a quote |
| 3 | Pre-match and in-play? | Consumer tools have Prematch/Live. Monthly consumer plan lists “Live (in-play) surebets”. API sample has no live flag, match state, or market-suspension field. Product now requires both modes | Unresolved for the API. Blocking for product fit |
| 4 | Actual refresh frequency and latency? | “Every few seconds” / UI “3s ago”. API `updated_at` only in the sample. Pre-match and live must be measured separately | Unresolved |
| 5 | Historical odds and movement (pre-match and live)? | Virtual-football history is a separate product. Real-football history/movement API not documented. `/history/` on the site is prediction history | Unresolved for real football |
| 6 | Fixtures, competitions, results, market metadata? | Sample has `match`, `sport`, `market` strings only | Unconfirmed |
| 7 | Bookmaker limits / max stake? | Not mentioned | Unconfirmed |
| 8 | Bulk retrieval? | Virtual sports data offers CSV/bulk. Sports API is undocumented beyond three GET feeds | Unconfirmed |
| 9 | WebSockets or webhooks? | Not mentioned. Auth section describes polling GET | Unconfirmed; polling is the documented model |
| 10 | Rate limits? | Per-minute, HTTP 429. Numeric cap unpublished | Partially confirmed |
| 11 | Commercial display / process / redistribute on our platform, including retaining historical snapshots? | Consumer Terms of Use (below) restrict scrape, resale, redistribute, and competing products. API commercial licence unpublished | Unconfirmed. Blocking for product and for historical analytics |
| 12 | Extra setup, licensing, usage charges? | “No setup fee” on the API page | Partially confirmed. Confirm redistribution / seat / caching fees |
| 13 | Volume discounts at 5 / 10 / 15 books? | Not published. Price is additive per bookmaker | Unconfirmed |

## Licensing risk

https://sportalon.com/terms-of-use/ (effective 1 Jan 2026, updated 27 Nov 2026) includes:

- “Do not scrape, resell, or redistribute our data or alerts. Use the information only for your own betting with legitimate bookmakers.”
- “Do not use our data to build or train a competing product.”

Those terms are written for the consumer site. The developer API is sold for “your app or bot”. Whether a public Nigerian odds-intelligence product is permitted is a sales/legal question, not something we can infer.

Do not scrape the consumer site for production data. Do not buy the ₦15,000 consumer plan as a substitute for an API licence.

## Implications for our architecture

If Sportalon only licenses the three opportunity feeds:

- We can display their surebets / value bets / middles and recompute stake splits from the returned odds.
- We cannot independently match full books, run our own scanner across all markets, or power a true odds-comparison / match-centre / movement tracker from that feed.
- That collides with the rule: do not build around a provider’s pre-calculated surebets alone.

If they also license raw odds (even as a separate SKU), the original architecture still holds: ingest → normalize → match → calculate → alert.

Live/in-play product fit now also depends on:

- Licensed live football odds or live opportunity feeds for the chosen two bookmakers.
- Match-state and market-suspension fields, or an equivalent way to avoid publishing suspended prices.
- Refresh frequency and latency tight enough for in-play (numeric bar unset until we see a trial).
- Historical live movement if we are to track live odds movement; otherwise movement is pre-match-only where data exists.

Confirmed MVP also depends on (all unresolved):

- Raw or full-market odds so comparison and match centre work when no arb exists. Opportunity-only feeds are not enough.
- Fixture identifiers and metadata for a per-match page.
- Stake-limit fields if the calculator is to apply bookmaker limits automatically; otherwise limits stay “unknown”.
- Licence to retain odds snapshots and opportunity lifecycle records. Without it, historical analytics cannot be stored.
- Provider historical backfill. Without it, history starts when we begin ingesting.

Phase 2 design waits on those answers. Architecture is not frozen and stays provider-agnostic.

## Open work

1. Send the outreach in `docs/SPORTALON_OUTREACH.md`.
2. Request a time-boxed trial for SportyBet + Bet9ja.
3. Ask for sample JSON for all three feeds plus any raw-odds / fixtures endpoints, including **live** samples.
4. Get written commercial-use terms.
5. Record live coverage, refresh, latency, match state, suspension, historical live availability, raw/full-market odds, fixture metadata, stake limits, and snapshot-retention rights as pass/fail evidence.
6. If Sportalon cannot supply licensed raw (or full-market) odds **and** usable live/in-play football data **and** retention rights needed for history, reopen OddsPapi, Odds-API.io, Sportradar, and others.
