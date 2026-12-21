"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { OpportunityTable, type Opportunity } from "@/components/OpportunityTable";
import { api, score, when } from "@/lib/api";
import { Flash, PageHeader, SkeletonBlock, StatCard } from "@/components/ui";

type Dash = {
  disclaimer: string;
  summary: { surebets: number; value: number; middles: number; live_matches: number; upcoming: number };
  filters: { competitions: string[]; markets: string[]; bookmakers: { slug: string; name: string }[] };
  top_surebets: Opportunity[];
  top_value: Opportunity[];
  top_middles: Opportunity[];
  live: any[];
  upcoming: any[];
  watchlist: any[];
  movements: any[];
  recent_alerts: any[];
};

export default function Dashboard() {
  const [data, setData] = useState<Dash | null>(null);
  const [err, setErr] = useState("");
  const [competition, setCompetition] = useState("");
  const [bookmaker, setBookmaker] = useState("");
  const [market, setMarket] = useState("");
  const [live, setLive] = useState("");
  const [preferred, setPreferred] = useState(false);

  useEffect(() => {
    let stop = false;
    const q = [
      competition && `competition=${encodeURIComponent(competition)}`,
      bookmaker && `bookmaker=${encodeURIComponent(bookmaker)}`,
      market && `market=${encodeURIComponent(market)}`,
      live === "live" ? "live=true" : live === "pre" ? "live=false" : "",
      preferred ? "preferred=true" : "",
    ]
      .filter(Boolean)
      .join("&");
    const load = () =>
      api(`/api/dashboard${q ? `?${q}` : ""}`)
        .then((d) => {
          if (stop) return;
          setData(d);
          setErr("");
        })
        .catch((e) => {
          if (!stop) setErr(e.message);
        });
    load();
    const t = setInterval(load, 8000);
    return () => {
      stop = true;
      clearInterval(t);
    };
  }, [competition, bookmaker, market, live, preferred]);

  if (err && !data)
    return (
      <Flash tone="err">
        Could not reach the odds service ({err}). If it has been idle it may be waking up — this page retries
        automatically.
      </Flash>
    );
  if (!data) return <SkeletonBlock rows={8} />;

  const watch = data.watchlist?.length ? data.watchlist : data.upcoming;

  return (
    <>
      <PageHeader
        title="Market overview"
        description="Live view of surebets, value bets and middles across Nigerian bookmakers — pre-match and in-play, never mixed."
      />
      <div className="filter-bar">
        <select value={live} onChange={(e) => setLive(e.target.value)}>
          <option value="">All timing</option>
          <option value="pre">Pre-match</option>
          <option value="live">Live</option>
        </select>
        <select value={competition} onChange={(e) => setCompetition(e.target.value)}>
          <option value="">All competitions</option>
          {(data.filters?.competitions || []).map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        <select value={market} onChange={(e) => setMarket(e.target.value)}>
          <option value="">All markets</option>
          {(data.filters?.markets || []).map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
        <select value={bookmaker} onChange={(e) => setBookmaker(e.target.value)}>
          <option value="">All books</option>
          {(data.filters?.bookmakers || []).map((b) => (
            <option key={b.slug} value={b.slug}>
              {b.name}
            </option>
          ))}
        </select>
        <label className="check">
          <input type="checkbox" checked={preferred} onChange={(e) => setPreferred(e.target.checked)} /> My books
        </label>
      </div>
      <div className="grid kpis">
        <StatCard value={data.summary.surebets} label="Active surebets" hint="Ranked by realistic ROI" icon="target" tone="sure" />
        <StatCard value={data.summary.value} label="Value bets" hint="Priced above consensus" icon="trend" tone="value" />
        <StatCard value={data.summary.middles} label="Middles" hint="Overlapping totals lines" icon="layers" tone="middle" />
        <StatCard value={data.summary.live_matches} label="Live matches" hint={`${data.summary.upcoming} upcoming`} icon="live" tone="live" />
      </div>
      <div className="grid two" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="card-head">
            <h3>Top surebets</h3>
            <Link href="/surebets" className="muted">
              View all
            </Link>
          </div>
          <OpportunityTable items={data.top_surebets} metric="roi" compact />
        </div>
        <div className="card">
          <div className="card-head">
            <h3>Live activity</h3>
            <Link href="/live" className="muted">
              Live board
            </Link>
          </div>
          <div className="fixture-list">
            {data.live.map((e) => (
              <Link href={`/matches/${e.id}`} className="fixture-row" key={e.id}>
                <div style={{ minWidth: 0 }}>
                  <strong>
                    {e.home} <span className="score">{score(e)}</span> {e.away}
                  </strong>
                  <div className="meta">{e.competition}</div>
                </div>
                <span className="badge live">
                  <span className="live-dot" />
                  {e.minute}&apos;
                </span>
              </Link>
            ))}
            {!data.live.length && <p className="muted">No live simulated matches.</p>}
          </div>
        </div>
      </div>
      <div className="grid even" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="card-head">
            <h3>Value bets</h3>
            <Link href="/value-bets" className="muted">
              View all
            </Link>
          </div>
          <OpportunityTable items={data.top_value} metric="edge" compact />
        </div>
        <div className="card">
          <div className="card-head">
            <h3>Middles</h3>
            <Link href="/middles" className="muted">
              View all
            </Link>
          </div>
          <OpportunityTable items={data.top_middles} metric="ev" compact />
        </div>
      </div>
      <div className="grid two" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="card-head">
            <h3>{data.watchlist?.length ? "Watchlist" : "Upcoming"}</h3>
            <Link href="/matches" className="muted">
              Fixtures
            </Link>
          </div>
          <div className="fixture-list">
            {watch.slice(0, 8).map((e: any) => (
              <Link href={`/matches/${e.id}`} className="fixture-row" key={`w-${e.id}`}>
                <div>
                  <strong>
                    {e.home} vs {e.away}
                  </strong>
                  <div className="meta">{e.competition}</div>
                </div>
                <span className="muted" style={{ fontSize: 12, whiteSpace: "nowrap" }}>
                  {e.match_state === "live" ? "Live" : when(e.kickoff)}
                </span>
              </Link>
            ))}
            {!watch.length && <p className="muted">No upcoming fixtures in this filter.</p>}
          </div>
        </div>
        <div className="card">
          <div className="card-head">
            <h3>Odds movements</h3>
          </div>
          <div className="fixture-list">
            {data.movements.map((m, i) => {
              const up = m.to_odds > m.from_odds;
              return (
                <Link href={`/matches/${m.event_id}`} className="fixture-row" key={i}>
                  <div>
                    <strong>{m.match}</strong>
                    <div className="meta">
                      {m.bookmaker} · {m.selection}
                    </div>
                  </div>
                  <span className={`num ${up ? "pos" : "neg"}`}>
                    {m.from_odds.toFixed(2)} → {m.to_odds.toFixed(2)}
                  </span>
                </Link>
              );
            })}
            {!data.movements.length && <p className="muted">Movements appear after the simulated feed ticks.</p>}
          </div>
        </div>
      </div>
      {!!data.recent_alerts.length && (
        <div className="card" style={{ marginTop: 16 }}>
          <div className="card-head">
            <h3>Recent alerts</h3>
            <Link href="/alerts" className="muted">
              Alerts centre
            </Link>
          </div>
          {data.recent_alerts.map((a) => (
            <div key={a.id} className="fixture-row">
              <div>
                <strong>{a.title}</strong>
                <div className="meta">{a.body}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
