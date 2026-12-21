"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { OpportunityTable } from "@/components/OpportunityTable";
import { OddsGrid } from "@/components/OddsGrid";
import { Sparkline } from "@/components/Sparkline";
import { api, initials, pct, score, when } from "@/lib/api";
import { EmptyState, Flash, Segmented, SkeletonBlock, StatCard } from "@/components/ui";

const TABS = ["Overview", "Odds Comparison", "Opportunities", "Odds History", "Live Centre"] as const;

export default function MatchCentre() {
  const params = useParams();
  const id = params.id;
  const [tab, setTab] = useState<(typeof TABS)[number]>("Overview");
  const [data, setData] = useState<any>(null);
  const [watched, setWatched] = useState(false);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    const load = () => api(`/api/events/${id}`).then(setData);
    load();
    const t = setInterval(load, 8000);
    return () => clearInterval(t);
  }, [id]);

  async function watch() {
    try {
      await api(`/api/account/watchlist/${id}`, { method: "POST" });
      setWatched(true);
      setMsg("Added to watchlist");
    } catch (e: any) {
      setMsg(e.status === 401 ? "Sign in to use watchlists" : e.message);
    }
  }

  if (!data) return <SkeletonBlock rows={7} />;
  const ev = data.event;
  const live = ev.match_state === "live";
  const surebets = (data.opportunities || []).filter((o: any) => o.type === "surebet").length;
  const value = (data.opportunities || []).filter((o: any) => o.type === "value").length;
  const middles = (data.opportunities || []).filter((o: any) => o.type === "middle").length;

  return (
    <>
      <div className={`card match-hero${live ? " is-live" : ""}`}>
        <div className="match-hero-top">
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <span className="comp">{ev.competition}</span>
            {live ? (
              <span className="badge live">
                <span className="live-dot" />
                Live {ev.minute}&apos;
              </span>
            ) : (
              <span className="badge info">{ev.match_state === "prematch" ? "Pre-match" : ev.match_state}</span>
            )}
          </div>
          <button className="btn ghost small" type="button" onClick={watch}>
            {watched ? "Watching" : "Add to watchlist"}
          </button>
        </div>
        <div className="scoreboard">
          <div className="team">
            <span className="crest home" aria-hidden="true">{initials(ev.home)}</span>
            <span className="name">
              {ev.home}
              <span className="side">Home</span>
            </span>
          </div>
          <div className="mid">
            <div className="big-score">{score(ev)}</div>
            <div className="when">{live ? "In play" : when(ev.kickoff)}</div>
          </div>
          <div className="team away">
            <span className="name">
              {ev.away}
              <span className="side">Away</span>
            </span>
            <span className="crest away" aria-hidden="true">{initials(ev.away)}</span>
          </div>
        </div>
        <div className="match-hero-foot">{live ? "Showing in-play prices only" : "Showing pre-match prices only"} · live and pre-match prices are never mixed</div>
      </div>
      <Flash>{msg}</Flash>
      <Segmented value={tab} onChange={(v) => setTab(v as (typeof TABS)[number])} options={TABS.map((t) => ({ value: t, label: t }))} />
      {tab === "Overview" && (
        <>
          <div className="grid kpis">
            <StatCard value={data.opportunities.length} label="Detected opportunities" hint={`${surebets} sure · ${value} value · ${middles} middle`} icon="target" tone="sure" />
            <StatCard value={(data.odds || []).length} label="Comparable markets" hint="Across connected bookmakers" icon="compare" tone="value" />
            <StatCard value={live ? `${ev.minute}'` : "Pre"} label="Match status" hint={live ? "In play" : "Not started"} icon={live ? "live" : "clock"} tone={live ? "live" : "middle"} />
          </div>
          <div className="card" style={{ marginTop: 14 }}>
            <h3>Best available 1X2</h3>
            <OddsGrid markets={(data.odds || []).filter((m: any) => m.market_type === "1x2")} event={ev} />
          </div>
          {!!data.opportunities.length && (
            <div className="card" style={{ marginTop: 14 }}>
              <h3>Opportunity snapshot</h3>
              {data.opportunities.slice(0, 4).map((o: any) => (
                <div key={o.id} className="fixture-row">
                  <div>
                    <strong style={{ textTransform: "capitalize" }}>{o.type === "surebet" ? "Surebet" : o.type === "value" ? "Value bet" : "Middle"}</strong>
                    <div className="meta">{o.market_label}</div>
                  </div>
                  <span className="pos num">{o.type === "surebet" ? pct(o.realistic_roi) : pct(o.edge)}</span>
                </div>
              ))}
            </div>
          )}
        </>
      )}
      {tab === "Odds Comparison" && <OddsGrid markets={data.odds} event={ev} />}
      {tab === "Opportunities" && (
        <div className="card">
          <OpportunityTable items={data.opportunities} metric="roi" showType />
        </div>
      )}
      {tab === "Odds History" && (
        <div className="card">
          <h3>Stored snapshots (this demo session)</h3>
          {(data.history_series || []).map((s: any) => (
            <div key={s.key} style={{ marginBottom: 16 }}>
              <strong>
                {s.bookmaker} · {s.outcome}
              </strong>
              <div className="muted">
                open {s.opening.toFixed(2)} · high {s.highest.toFixed(2)} · low {s.lowest.toFixed(2)} · last {s.latest.toFixed(2)}
              </div>
              <Sparkline points={s.points} />
            </div>
          ))}
          {!(data.history || []).length && <EmptyState title="No snapshots yet" body="They appear as the simulated feed ticks." />}
          {!!(data.history || []).length && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>When</th>
                    <th>Book</th>
                    <th>Market</th>
                    <th className="metric">Odds</th>
                  </tr>
                </thead>
                <tbody>
                  {data.history.map((h: any, i: number) => (
                    <tr key={i}>
                      <td className="muted">{when(h.captured_at)}</td>
                      <td>{h.bookmaker}</td>
                      <td>{h.outcome}</td>
                      <td className="metric num">{h.odds.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
      {tab === "Live Centre" && (
        <div className="card">
          {live ? (
            <>
              <div className="card-head">
                <h3>
                  <span className="live-dot" /> Live {ev.minute}&apos;
                </h3>
                <span className="big-score" style={{ fontSize: 22 }}>
                  {ev.home_score}–{ev.away_score}
                </span>
              </div>
              <div className="timeline">
                {(ev.last_events || []).map((x: any, i: number) => (
                  <div key={i} className="timeline-item">
                    <div className="min">{x.minute}&apos;</div>
                    <div>
                      <strong>{x.type}</strong>
                      <div className="muted">
                        {x.team} {x.player}
                      </div>
                    </div>
                  </div>
                ))}
                {!(ev.last_events || []).length && <p className="muted">No live events recorded yet.</p>}
              </div>
            </>
          ) : (
            <EmptyState title="Not live" body="The Live Centre is empty until match state is live." />
          )}
        </div>
      )}
    </>
  );
}
