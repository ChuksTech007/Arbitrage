"use client";

import Link from "next/link";
import { Fragment, useState } from "react";
import { bookTone, pct, score } from "@/lib/api";
import { Icon } from "./icons";
import { EmptyState } from "./ui";

export type Opportunity = {
  id: number;
  type: string;
  status: string;
  is_live: boolean;
  market_label: string;
  market_type: string;
  theoretical_roi: number;
  realistic_roi: number;
  edge: number;
  age_seconds?: number | null;
  risk_flags: string[];
  event: {
    id: number;
    home: string;
    away: string;
    competition: string;
    match_state: string;
    minute?: number | null;
    home_score?: number | null;
    away_score?: number | null;
  } | null;
  legs: { bookmaker: string; slug: string; website_url: string; label: string; odds: number; stake_pct: number }[];
  payload?: Record<string, unknown>;
};

/** Seconds after which a listed price is shown as ageing (visual cue only; the engine enforces real staleness). */
const AGEING_SECONDS = 30;

const TYPE_TONE: Record<string, string> = { surebet: "", value: "value", middle: "middle" };
const TYPE_LABEL: Record<string, string> = { surebet: "Surebet", value: "Value", middle: "Middle" };

function metricValue(o: Opportunity) {
  return o.type === "surebet" ? pct(o.realistic_roi) : pct(o.edge);
}

function isActionable(o: Opportunity) {
  return o.status === "active";
}

function Metric({ o }: { o: Opportunity }) {
  return (
    <>
      <div className={`metric-main ${TYPE_TONE[o.type] || ""}`}>{metricValue(o)}</div>
      {o.type === "surebet" && <div className="metric-sub">theo {pct(o.theoretical_roi)}</div>}
      {o.type === "middle" && <div className="metric-sub">expected value</div>}
      {o.type === "value" && <div className="metric-sub">est. edge</div>}
    </>
  );
}

function Timing({ o }: { o: Opportunity }) {
  return o.is_live ? (
    <span className="badge live">
      <span className="live-dot" />
      Live {o.event?.minute ? `${o.event.minute}'` : ""}
    </span>
  ) : (
    <span className="badge info">Pre-match</span>
  );
}

function Age({ o }: { o: Opportunity }) {
  if (o.age_seconds == null) return <span className="muted">—</span>;
  return (
    <span className={`age${o.age_seconds > AGEING_SECONDS ? " stale" : ""}`} title="Seconds since these prices were last confirmed">
      {o.age_seconds}s
    </span>
  );
}

export function BookChip({ name, slug }: { name: string; slug?: string }) {
  return <span className={`book-chip b${bookTone(slug || name)}`}>{name}</span>;
}

function Books({ o }: { o: Opportunity }) {
  const seen = new Map<string, string>();
  o.legs.forEach((l) => {
    if (!seen.has(l.bookmaker)) seen.set(l.bookmaker, l.slug);
  });
  return (
    <div className="book-chips">
      {Array.from(seen.entries()).map(([name, slug]) => (
        <BookChip key={name} name={name} slug={slug} />
      ))}
    </div>
  );
}

function Fixture({ o, compact }: { o: Opportunity; compact?: boolean }) {
  if (!o.event) return <span className="muted">—</span>;
  const ev = o.event;
  const mid = ev.match_state === "prematch" || ev.home_score == null ? "vs" : score(ev);
  return (
    <div className="fx">
      <Link href={`/matches/${ev.id}`} className="match-title" onClick={(e) => e.stopPropagation()} title={`${ev.home} ${mid} ${ev.away}`}>
        {ev.home}
        <span className="vs">{mid}</span>
        {ev.away}
      </Link>
      <span className="fx-sub">
        {ev.competition}
        {compact ? ` · ${o.market_label}` : ""}
      </span>
    </div>
  );
}

function Details({ o }: { o: Opportunity }) {
  const actionable = isActionable(o);
  const flags = o.risk_flags.filter((f) => f !== "simulated" && f !== "live");
  return (
    <>
      <div className="legs">
        {o.legs.map((l, i) => (
          <div className="leg" key={i}>
            <div style={{ minWidth: 0 }}>
              <div className="leg-sel">{l.label}</div>
              <div className="leg-meta">
                <BookChip name={l.bookmaker} slug={l.slug} />
                <span>stake {l.stake_pct.toFixed(1)}%</span>
              </div>
            </div>
            <div>
              <div className="leg-odds num">{l.odds.toFixed(2)}</div>
              {actionable && l.website_url && (
                <a className="leg-link" href={l.website_url} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}>
                  Open site ↗
                </a>
              )}
            </div>
          </div>
        ))}
      </div>
      {!!flags.length && (
        <div className="risk-flags">
          {flags.map((f) => (
            <span key={f} className="badge sim">
              {f}
            </span>
          ))}
        </div>
      )}
      <div className="details-foot">
        <p>
          {actionable
            ? "Place each bet yourself on the bookmaker's website. Prices can move, hit stake limits, void or settle differently."
            : "This opportunity is no longer active and should not be acted on."}
          {o.type === "surebet" && " Realistic ROI is after ₦ rounding and known stake limits."}
        </p>
        <div className="details-actions">
          {o.event && (
            <Link className="btn ghost small" href={`/matches/${o.event.id}`}>
              Match centre
            </Link>
          )}
          {o.type === "surebet" && actionable && (
            <Link className="btn small" href={`/calculator?from=${o.id}`}>
              Calculate stakes
            </Link>
          )}
        </div>
      </div>
    </>
  );
}

export function OpportunityTable({
  items,
  metric,
  compact = false,
  showType = false,
}: {
  items: Opportunity[];
  metric: "roi" | "edge" | "ev";
  /** Narrow layout for dashboard cards: market folds under the fixture, books hidden. */
  compact?: boolean;
  /** Show a type column (for mixed lists such as history or match centre). */
  showType?: boolean;
}) {
  const [open, setOpen] = useState<number | null>(null);
  if (!items.length) {
    return <EmptyState title="No active opportunities" body="Nothing in the feed matches these filters right now. The scanner refreshes every few seconds." />;
  }
  const metricLabel = showType ? "Return" : metric === "roi" ? "Realistic ROI" : metric === "ev" ? "EV" : "Edge";
  const cols = 4 + (compact ? 0 : 2) + (showType ? 1 : 0) + 1;
  return (
    <>
      <div className="table-wrap desktop-table">
        <table>
          <thead>
            <tr>
              <th style={{ width: 28 }} aria-label="Expand" />
              <th>Fixture</th>
              {showType && <th>Type</th>}
              {!compact && <th>Market</th>}
              <th className="metric">{metricLabel}</th>
              {!compact && <th className="hide-sm">Books</th>}
              <th>Timing</th>
              <th className="nowrap">Age</th>
            </tr>
          </thead>
          <tbody>
            {items.map((o) => {
              const isOpen = open === o.id;
              return (
                <Fragment key={o.id}>
                  <tr
                    className={`expandable${isOpen ? " open" : ""}`}
                    onClick={() => setOpen(isOpen ? null : o.id)}
                    aria-expanded={isOpen}
                    style={isActionable(o) ? undefined : { opacity: 0.6 }}
                  >
                    <td>
                      <span className="chev">
                        <Icon name="chevron" size={14} />
                      </span>
                    </td>
                    <td className="fx-cell">
                      <Fixture o={o} compact={compact} />
                    </td>
                    {showType && (
                      <td>
                        <span className={`badge ${o.type === "value" ? "info" : o.type === "middle" ? "violet" : "ok"}`}>{TYPE_LABEL[o.type] || o.type}</span>
                      </td>
                    )}
                    {!compact && <td className="mkt">{o.market_label}</td>}
                    <td className="metric">
                      <Metric o={o} />
                    </td>
                    {!compact && (
                      <td className="hide-sm">
                        <Books o={o} />
                      </td>
                    )}
                    <td className="nowrap">
                      <Timing o={o} />
                    </td>
                    <td className="nowrap">
                      <Age o={o} />
                    </td>
                  </tr>
                  {isOpen && (
                    <tr className="row-details">
                      <td colSpan={cols}>
                        <Details o={o} />
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="opp-cards">
        {items.map((o) => {
          const isOpen = open === o.id;
          return (
            <div className="opp-card" key={o.id} style={isActionable(o) ? undefined : { opacity: 0.6 }}>
              <div className="opp-card-top">
                <Fixture o={o} compact />
                <div style={{ textAlign: "right" }}>
                  <Metric o={o} />
                </div>
              </div>
              <div className="opp-card-meta">
                <Timing o={o} />
                <Age o={o} />
                <Books o={o} />
              </div>
              <button className="btn ghost small" type="button" style={{ marginTop: 10, width: "100%" }} onClick={() => setOpen(isOpen ? null : o.id)} aria-expanded={isOpen}>
                {isOpen ? "Hide legs" : "Show legs"}
              </button>
              {isOpen && (
                <div style={{ marginTop: 10 }}>
                  <Details o={o} />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </>
  );
}
