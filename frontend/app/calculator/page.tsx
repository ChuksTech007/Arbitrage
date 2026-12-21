"use client";

import { useEffect, useMemo, useState } from "react";
import { api, ngn, pct } from "@/lib/api";
import { Flash, Notice, PageHeader } from "@/components/ui";

type Leg = { label: string; odds: string; max_stake: string };

const empty: Leg[] = [
  { label: "Home", odds: "2.10", max_stake: "" },
  { label: "Draw", odds: "3.40", max_stake: "" },
  { label: "Away", odds: "3.80", max_stake: "" },
];

export default function Calculator() {
  const [bankroll, setBankroll] = useState("10000");
  const [increment, setIncrement] = useState("1");
  const [legs, setLegs] = useState<Leg[]>(empty);
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState("");
  const [saved, setSaved] = useState("");
  const [usingExampleOdds, setUsingExampleOdds] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const from = params.get("from");
    if (!from) return;
    api("/api/opportunities").then((d) => {
      const o = d.items.find((x: any) => String(x.id) === from);
      if (!o) return;
      setUsingExampleOdds(false);
      setLegs(
        o.legs.map((l: any) => ({
          label: `${l.bookmaker} ${l.label}`,
          odds: String(l.odds),
          max_stake: "",
        }))
      );
    });
  }, []);

  function setLeg(i: number, patch: Partial<Leg>) {
    setLegs((rows) => rows.map((r, idx) => (idx === i ? { ...r, ...patch } : r)));
  }

  async function run(e?: React.FormEvent) {
    e?.preventDefault();
    setErr("");
    try {
      const body = {
        bankroll: Number(bankroll),
        increment: Number(increment),
        legs: legs.map((l) => ({
          label: l.label,
          odds: Number(l.odds),
          max_stake: l.max_stake ? Number(l.max_stake) : null,
        })),
      };
      const r = await api("/api/calculator/allocate", { method: "POST", body: JSON.stringify(body) });
      setResult(r);
    } catch (ex: any) {
      setErr(ex.message);
    }
  }

  async function save() {
    try {
      await api("/api/account/calculations", {
        method: "POST",
        body: JSON.stringify({ title: "Saved arb", payload: { bankroll, increment, legs, result } }),
      });
      setSaved("Saved to your account");
    } catch (ex: any) {
      setSaved(ex.status === 401 ? "Sign in to save calculations" : ex.message);
    }
  }

  const implied = useMemo(() => {
    const odds = legs.map((l) => Number(l.odds)).filter((x) => x > 1);
    if (!odds.length) return 0;
    return odds.reduce((s, o) => s + 1 / o, 0);
  }, [legs]);

  return (
    <>
      <PageHeader
        title="Arbitrage calculator"
        description="Bankroll in Nigerian naira. Theoretical return is raw odds math. Realistic return applies ₦ rounding and stake limits. We do not place bets."
      />
      {usingExampleOdds && (
        <Notice>
          <strong>Example odds. </strong>
          Default 2.10 / 3.40 / 3.80 figures are for the standalone calculator. They are not live Nigerian bookmaker prices.
        </Notice>
      )}
      <div className="grid two">
        <form className="card" onSubmit={run}>
          <h3>Inputs</h3>
          <div className="grid" style={{ gridTemplateColumns: "1fr 1fr", gap: 10 }}>
            <div className="field">
              <label>Bankroll (₦)</label>
              <input value={bankroll} onChange={(e) => setBankroll(e.target.value)} inputMode="decimal" />
            </div>
            <div className="field">
              <label>Stake increment (₦)</label>
              <input value={increment} onChange={(e) => setIncrement(e.target.value)} inputMode="decimal" />
            </div>
          </div>
          {legs.map((l, i) => (
            <div key={i} className="grid calc-legs" style={{ gridTemplateColumns: "1.4fr 0.8fr 0.8fr", gap: 8 }}>
              <div className="field">
                <label>Selection {i + 1}</label>
                <input value={l.label} onChange={(e) => setLeg(i, { label: e.target.value })} />
              </div>
              <div className="field">
                <label>Decimal odds</label>
                <input value={l.odds} onChange={(e) => setLeg(i, { odds: e.target.value })} inputMode="decimal" />
              </div>
              <div className="field">
                <label>Max stake</label>
                <input value={l.max_stake} onChange={(e) => setLeg(i, { max_stake: e.target.value })} placeholder="optional" />
              </div>
            </div>
          ))}
          <div className="filters">
            <button type="button" className="btn ghost small" onClick={() => setLegs([...legs, { label: "", odds: "2.00", max_stake: "" }])}>
              Add leg
            </button>
            <button type="button" className="btn ghost small" onClick={() => setLegs(legs.slice(0, -1))} disabled={legs.length < 3}>
              Remove leg
            </button>
          </div>
          <p className="muted">
            Implied probability sum: {implied ? (implied * 100).toFixed(2) : "—"}% {implied && implied < 1 ? "(theoretical arb)" : ""}
          </p>
          <button className="btn" type="submit">
            Allocate stakes
          </button>
          {err && <p className="error">{err}</p>}
        </form>
        <div className="card">
          <h3>Result</h3>
          {!result && <p className="muted">Enter odds and allocate. Works as a standalone calculator with no feed.</p>}
          {result && (
            <>
              <div className="kpi-row">
                <div className="kpi">
                  <div className="kpi-label">Theoretical ROI</div>
                  <div className="kpi-value pos">{pct(result.theoretical_roi)}</div>
                </div>
                <div className="kpi">
                  <div className="kpi-label">Realistic ROI</div>
                  <div className="kpi-value pos">{pct(result.roi)}</div>
                </div>
                <div className="kpi">
                  <div className="kpi-label">Net profit</div>
                  <div className={`kpi-value ${result.net_profit >= 0 ? "pos" : "neg"}`}>{ngn(result.net_profit)}</div>
                </div>
              </div>
              <p className="muted">
                Expected payout {ngn(result.expected_payout)} · Total staked {ngn(result.total_staked)}
              </p>
              <div className="alloc">
                {result.legs.map((l: any, i: number) => {
                  const share = result.total_staked ? (Number(l.stake) / result.total_staked) * 100 : 0;
                  return (
                    <div className="alloc-row" key={i}>
                      <div className="alloc-meta">
                        <span>
                          {l.label} @ {l.odds}
                        </span>
                        <strong className="num">{ngn(l.stake)}</strong>
                      </div>
                      <div className="alloc-track">
                        <div className="alloc-fill" style={{ width: `${Math.max(0, Math.min(100, share))}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
              <div className="table-wrap" style={{ marginTop: 10 }}>
                <table>
                  <thead>
                    <tr>
                      <th>Selection</th>
                      <th className="metric">Stake (edit)</th>
                      <th className="metric">Payout</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.legs.map((l: any, i: number) => (
                      <tr key={i}>
                        <td>
                          {l.label} @ {l.odds}
                        </td>
                        <td className="metric">
                          <input
                            value={Math.round(l.stake)}
                            style={{ width: 110, minHeight: 36 }}
                            onChange={(e) => {
                              const next = result.legs.map((row: any, idx: number) => (idx === i ? { ...row, stake: Number(e.target.value) } : row));
                              setResult({ ...result, legs: next });
                            }}
                            onBlur={async () => {
                              try {
                                const r = await api("/api/calculator/evaluate", {
                                  method: "POST",
                                  body: JSON.stringify({
                                    bankroll: Number(bankroll),
                                    increment: Number(increment),
                                    legs: result.legs.map((row: any) => ({
                                      label: row.label,
                                      odds: row.odds,
                                      max_stake: row.max_stake,
                                      stake: Number(row.stake),
                                    })),
                                  }),
                                });
                                setResult(r);
                              } catch (ex: any) {
                                setErr(ex.message);
                              }
                            }}
                          />
                        </td>
                        <td className="metric num">{ngn(l.payout)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {result.manual && <p className="muted">Showing realistic return after your manual stake edits and ₦ rounding.</p>}
              <p className="muted">{result.disclaimer}</p>
              <button className="btn ghost" onClick={save} type="button">
                Save calculation
              </button>
              <Flash>{saved}</Flash>
            </>
          )}
        </div>
      </div>
    </>
  );
}
