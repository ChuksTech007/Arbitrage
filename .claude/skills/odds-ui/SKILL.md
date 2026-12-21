---
name: odds-ui
description: Build, change, restyle or review any screen, component or style in the Odds Intelligence web UI (frontend/ — Next.js 14, React, TypeScript, plain CSS). Use for new pages, tables, filters, match-centre tabs, calculator UI, dashboard widgets, dark/light theme fixes, mobile layout, and UI bug fixes. Enforces the project's confirmed UX rules (live vs pre-match separation, stale/suspended not actionable, simulated-data labelling, ₦ formatting, expandable tables).
---

# Odds Intelligence UI

The web app is the product. Users find opportunities here, compare odds and calculate stakes, then place their bets themselves on bookmaker websites. Accuracy and honesty come before looking exciting.

## Before you change anything

1. Read `docs/PRODUCT_REQUIREMENTS.md` (UX sections) if the change touches a screen's content or behaviour.
2. Open the page and the components it uses. Reuse what is there before writing anything new.
3. Check what the API returns: `backend/app/routers/public.py`, `account.py` and `backend/app/serialize.py`. Don't invent fields. If the UI needs data the API lacks, say so and add it to the backend deliberately.

## Stack and layout

- Next.js 14 App Router, React 18, TypeScript. **No UI library, no Tailwind, no CSS-in-JS.** All styling is in `frontend/app/globals.css`. Don't add a dependency without asking the user.
- Pages: `frontend/app/<route>/page.tsx`, mostly `"use client"`. Match centre: `frontend/app/matches/[id]/page.tsx`.
- Shell, sidebar and top bar: `frontend/components/Shell.tsx`. The `NAV` array holds the sidebar groups. Keep the confirmed grouping **Discover / Markets / Tools / Account**.
- Shared pieces in `frontend/components/ui.tsx`: `PageHeader`, `StatCard`, `EmptyState`, `SignInPrompt`, `SkeletonBlock`, `Notice`, `Flash`, `Segmented`, `Toggle`, `TextLink`.
- Domain components: `OpportunityTable` (expandable rows), `Scanner` (filters plus the table for surebets, value bets and middles), `OddsGrid`, `MatchesBoard`, `Sparkline`. Icons are in `icons.tsx` (`<Icon name=... />`). Add new icons there.
- Data comes from `frontend/lib/api.ts`. Use `api(path, opts)`, which adds the bearer token and throws an `Error` with `.status`. Use the formatters: `pct()`, `ngn()`, `when()`, `score()`. Don't hand-roll number, currency or date formatting.

## Styling rules

- Use the CSS variables only: `--bg`, `--surface*`, `--line*`, `--text`, `--text-soft`, `--muted`, `--accent*`, `--live*`, `--warn*`, `--danger`, `--info*`, `--radius*`, `--space-1..6`, `--shadow*`. **No hex colours in components or new CSS rules.** Every colour must work in both `:root` (dark) and `[data-theme="light"]`.
- Reuse the existing classes before adding new ones: `card`, `card-head`, `btn`, `icon-btn`, `badge` (`live`, `info`, …), `tabs`, `filter-bar`, `field`, `table-wrap`, `row-details`, `legs`/`leg`, `book-chip(s)`, `kpi*`, `pos`/`neg`, `num`, `muted`, `empty`, `notice`, `skeleton`. To list them all: `grep -o '^\.[a-z][a-z0-9_-]*' frontend/app/globals.css | sort -u`.
- Numbers (odds, stakes, ROI) use the `num` class, which sets the IBM Plex Mono font. Show positive values with `pos` and negative values with `neg`.
- Keep inline `style={{}}` to one-off layout tweaks. Anything used twice gets a class in `globals.css`, placed next to related rules.
- Responsive: design desktop first, but check down to about 380px wide. On mobile, tables collapse to compact expandable rows. The `opp-cards` fallback is for mobile only and must not become the primary view.
- Accessibility: real `<button>`/`<a>` elements, `aria-selected` on tabs, `role="switch"` on toggles, visible focus (`--focus`), and labels on icon-only buttons.

## Product rules (confirmed — do not break)

1. **Simulated data is always labelled.** Keep the `sim-banner` and "Simulated demo data" wording until a licensed provider is connected. Never make demo data look like real bookmaker prices.
2. **Never mix live and pre-match prices** in the same row, comparison or calculation. Show timing with `badge live` (with `live-dot` and the minute) or `badge info` "Pre-match".
3. **Stale, suspended, mismatched or invalid markets are not actionable.** Show them as such (muted, flagged, no "open bookmaker" call to action) or leave them out of actionable lists. Show freshness (`age_seconds`) where opportunities are listed.
4. **Never say "guaranteed profit" or "risk-free".** Show theoretical and realistic (after ₦ rounding and limits) returns separately, and surface `risk_flags`.
5. **Ranking:** surebets by realistic net ROI, value bets by edge, middles by expected value.
6. **Opportunity lists are expandable tables**, not cards.
7. **The match centre has five tabs:** Overview (default), Odds Comparison, Opportunities, Odds History, Live Centre. Hide or empty a panel when the data isn't available. Never fake it.
8. **Access:** everything is free. Guests browse and use the full calculator. Personal features (watchlists, alerts, saved calculations, bets, preferences) show `SignInPrompt` for guests. No paywalls and no "Pro" badges.
9. **No hardcoded bookmaker names or URLs.** Bookmakers come from the API (`legs[].bookmaker`, `website_url`). Users open bookmaker sites themselves, and nothing places bets automatically.
10. Currency is ₦, always through `ngn()`.

## Every screen needs these states

Loading (`SkeletonBlock`), empty (`EmptyState` with a helpful message), error (`Flash tone="err"` or `Notice` with the API error), signed out (`SignInPrompt` where relevant), and both themes.

## Checking your work

1. Type-check: `cd frontend && npx tsc --noEmit`. It must show no errors.
2. If the API changed, run the backend tests: `cd backend; $env:PYTHONPATH="."; py -3.12 run_tests.py`.
3. If a browser tool is available, run the API (port 8000) and `npm run dev` (port 3000). Open the page in dark and light themes and at mobile width, and click through the changed interactions. If no browser tool is available, say so and give the user a short manual checklist. Don't claim it was visually checked.
4. Update `docs/DEVELOPMENT_PROGRESS.md` when a feature is added or changed.

## Report back

What changed (with file links), which product rules it touches, how it was checked (type-check result, browser or manual), and anything left undone.
