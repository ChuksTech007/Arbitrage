"use client";

import { useEffect, useState } from "react";
import { api, pct } from "@/lib/api";
import { PageHeader, Segmented, SignInPrompt, SkeletonBlock, StatCard } from "@/components/ui";

const TABS = ["Overview", "Provider", "Ingestion", "Engine", "Notifications", "Errors & Logs"] as const;

function asRecord(v: unknown): Record<string, unknown> {
  return v && typeof v === "object" && !Array.isArray(v) ? (v as Record<string, unknown>) : {};
}

export default function Admin() {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Overview");
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const path = {
      Overview: "/api/admin/overview",
      Provider: "/api/admin/provider",
      Ingestion: "/api/admin/ingestion",
      Engine: "/api/admin/engine",
      Notifications: "/api/admin/notifications",
      "Errors & Logs": "/api/admin/logs",
    }[tab];
    setLoading(true);
    api(path)
      .then(setData)
      .catch((e) => setErr(e.status === 401 || e.status === 403 ? "Admin sign-in required." : e.message))
      .finally(() => setLoading(false));
  }, [tab]);

  const byType = asRecord(data?.active_by_type);
  const lastScan = asRecord(data?.last_scan);

  return (
    <>
      <PageHeader
        title="Administrator monitoring"
        description="Private panel. Secrets are never displayed. Figures are from the simulated provider until Sportalon is connected."
      />
      <Segmented
        value={tab}
        onChange={(v) => {
          setData(null);
          setErr("");
          setTab(v as (typeof TABS)[number]);
        }}
        options={TABS.map((t) => ({ value: t, label: t }))}
      />
      {err === "Admin sign-in required." && (
        <SignInPrompt title="Admin sign-in required" body="Monitoring is private. Sign in with an administrator account to view ingestion, engine, and provider status." />
      )}
      {err && err !== "Admin sign-in required." && <p className="error">{err}</p>}
      {loading && !data && !err && <SkeletonBlock rows={5} />}
      {data && tab === "Overview" && (
        <div className="grid kpis">
          <StatCard value={data.users} label="Users" />
          <StatCard value={data.events} label="Events" />
          <StatCard value={data.live_events} label="Live events" />
          <StatCard value={data.active_opportunities} label="Active opportunities" />
          <StatCard value={data.notifications} label="Notifications" />
          <StatCard value={data.last_ingest?.status || "—"} label="Last ingest" />
        </div>
      )}
      {data && tab === "Provider" && (
        <div className="grid two">
          <div className="card">
            <h3>Active adapter</h3>
            <p>
              {data.active_provider?.provider} · {data.active_provider?.status}
            </p>
            <p className="muted">{data.active_provider?.message}</p>
          </div>
          <div className="card">
            <h3>Sportalon stub</h3>
            <p>
              Status <span className="badge">{data.sportalon_stub?.status}</span>
            </p>
            <p>Commercially verified: {String(data.sportalon_stub?.commercially_verified)}</p>
            <p className="muted">{data.sportalon_stub?.message}</p>
            <p className="muted">API keys are never shown.</p>
          </div>
        </div>
      )}
      {data && tab === "Ingestion" && (
        <div className="card">
          <p className="muted">
            Poll {data.poll_interval_seconds}s · pre-match stale {data.prematch_stale_seconds}s · live stale {data.live_stale_seconds}s
          </p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Status</th>
                  <th className="metric">Quotes</th>
                  <th className="metric">Stale rejected</th>
                  <th className="metric">Opportunities</th>
                  <th className="metric">Errors</th>
                </tr>
              </thead>
              <tbody>
                {(data.runs || []).map((r: any) => (
                  <tr key={r.id}>
                    <td className="num">{r.id}</td>
                    <td>
                      <span className={`badge ${r.status === "ok" ? "ok" : ""}`}>{r.status}</span>
                    </td>
                    <td className="metric">{r.quotes_stored}</td>
                    <td className="metric">{r.stale_rejected}</td>
                    <td className="metric">{r.opportunities_found}</td>
                    <td className="metric">{r.errors}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {data && tab === "Engine" && (
        <>
          <div className="grid kpis">
            <StatCard value={Number(byType.surebet || 0)} label="Active surebets" />
            <StatCard value={Number(byType.value || 0)} label="Active value" />
            <StatCard value={Number(byType.middle || 0)} label="Active middles" />
            <StatCard value={data.expired} label="Expired" />
            <StatCard value={pct(data.min_surebet_roi)} label="Min surebet ROI" />
            <StatCard value={pct(data.min_value_edge)} label="Min value edge" />
          </div>
          <div className="card" style={{ marginTop: 14 }}>
            <h3>Fair model</h3>
            <p>{data.fair_model}</p>
            <p className="muted">Min middle EV {pct(data.min_middle_ev)}</p>
          </div>
          {!!Object.keys(lastScan).length && (
            <div className="card" style={{ marginTop: 14 }}>
              <h3>Last scan</h3>
              <div className="grid kpis">
                {Object.entries(lastScan).map(([k, v]) => (
                  <StatCard key={k} value={typeof v === "number" ? v : String(v)} label={k.replaceAll("_", " ")} />
                ))}
              </div>
            </div>
          )}
        </>
      )}
      {data && tab === "Notifications" && (
        <div className="grid kpis">
          <StatCard value={data.total} label="Total" />
          <StatCard value={data.unread} label="Unread" />
          <StatCard value={data.channels?.in_app} label="In-app" />
          <StatCard value={data.channels?.telegram} label="Telegram" />
          <StatCard value={data.channels?.email} label="Email" />
        </div>
      )}
      {data && tab === "Errors & Logs" && (
        <div className="card">
          {!(data.items || []).length && <p className="muted">No error logs yet.</p>}
          {(data.items || []).map((r: any) => (
            <div key={r.id} className="fixture-row">
              <div>
                <span className="badge">{r.level}</span> {r.source}
                <div className="meta">{r.message}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
