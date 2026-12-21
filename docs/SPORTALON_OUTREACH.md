# Sportalon outreach

Status: **Initial outreach email sent. Awaiting Sportalon’s response.**

Do not purchase until the replies (or trial payloads) close the gaps in `docs/DATA_PROVIDER_RESEARCH.md`.

The body below is the record of the questions we sent. Follow-up, if needed, should describe our users as visitors to a **free** website plus optional free registered accounts — not as paying subscribers of our product. (Sportalon’s own API fee is a separate cost.)

## How to contact

| Channel | URL / address |
|---|---|
| API sales form | https://sportalon.com/contact/?subject=API%20access |
| Contact page | https://sportalon.com/contact/ |
| Email | support@sportalon.com |
| Live chat | Chat widget on sportalon.com |

## Sent email (record)

**To:** support@sportalon.com  
**Subject:** API trial — SportyBet + Bet9ja, raw odds and commercial use

Hello Sportalon team,

We are building a Nigerian football odds-intelligence platform (comparison, surebets, value bets, middles, and alerts) for users who bet with local bookmakers. The product must cover **both pre-match and live/in-play** football.

We would like a time-boxed API trial for two Nigeria bookmakers: **SportyBet** and **Bet9ja**.

Before we subscribe, please confirm the following in writing and, if possible, send sample JSON (or a trial key).

1. **Raw odds.** Does the $50/bookmaker/month API include raw, independently collected odds for each selected bookmaker, or only the pre-calculated `/surebets/api/`, `/valuebets/api/`, and `/middles/api/` feeds? If raw odds exist, please share the endpoint list and a sample payload.

2. **Products in the $50 fee.** Please confirm that surebets, value bets, and middles for the selected bookmakers are all included. Is odds comparison data included?

3. **Pre-match and in-play.** Are both available on the API? How are they flagged in the JSON? Do you expose match state (pre-match, live, half-time, ended, abandoned) and market status (open, suspended, settled)? Please send a live sample as well as a pre-match sample.

4. **Refresh frequency and latency.** What is the actual odds / opportunity refresh interval **and observed latency** for pre-match and for in-play, measured separately?

5. **History and movement.** Can we retrieve historical odds and odds-movement snapshots for real football (not virtual football), for both pre-match and live/in-play?

6. **Fixtures and metadata.** Do you provide fixture IDs, team names, competitions, kickoff times, results, and stable market/outcome identifiers?

7. **Stake limits.** Do you provide bookmaker max-stake or limit information?

8. **Bulk retrieval.** Can we pull a full snapshot of selected bookmakers’ football markets in one request, or only opportunity lists?

9. **Push delivery.** Are WebSockets or webhooks available, or is polling the only supported model?

10. **Rate limits.** What is the per-minute (and any daily) request limit on a two-bookmaker key?

11. **Commercial licence.** We need to ingest, store, process, calculate our own surebets/value bets/middles, display odds comparison and a per-fixture match centre, and send Telegram and in-app alerts to paying users. We also need to retain historical odds snapshots and opportunity lifecycle records for analytics. Please confirm this is permitted under the API licence, and state any attribution, caching, retention, or redistribution limits. The consumer Terms of Use prohibit resale, redistribution, and competing products; we need the API terms that apply instead.

12. **Other fees.** Beyond $50 per bookmaker per month, are there setup, licensing, seat, or usage charges?

13. **Volume pricing.** Are discounts available at 5, 10, or 15 Nigerian bookmakers?

We will not scrape the consumer site. We want a proper API licence.

Thank you,  
[Name]  
[Company / project]  
[Email]  
[Country: Nigeria]

## What we need back before paying

- Trial key or dated sample responses for surebets, value bets, middles, and any raw-odds / fixtures endpoints, including **pre-match and live** examples.
- Written yes/no on commercial display on our platform.
- Numeric rate limit.
- Confirmation that SportyBet NG and Bet9ja are the two books on the trial.
- Written answers on live coverage, refresh frequency, latency, match state, market suspension, historical live availability, full-market/comparison odds, fixture metadata, stake limits, and the right to retain historical snapshots.

## Follow-up if the licence question comes back

Our launch product is **free**. Guests browse and calculate; optional free accounts get alerts and personal features. If Sportalon asks who the data is shown to, describe unauthenticated visitors plus free registered users — not paying subscribers of our site. Their API invoice is separate.

## After they reply

1. File the reply (redact keys) under `docs/` or attach it to `DECISIONS.md`.
2. Compare sample fields to the requirements in `PRODUCT_REQUIREMENTS.md`.
3. Record a go / no-go in `docs/DECISIONS.md`.
4. Only then discuss architecture freeze and implementation.
