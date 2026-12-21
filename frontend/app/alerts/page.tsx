"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Flash, PageHeader, SignInPrompt, SkeletonBlock, Toggle } from "@/components/ui";

const PREF_LABELS: Record<string, string> = {
  in_app: "In-app notifications",
  immediate: "Immediate delivery",
  telegram: "Telegram (optional)",
  email: "Email (optional)",
  grouped_summaries: "Grouped summaries",
};

export default function Alerts() {
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    api("/api/account/alerts")
      .then(setData)
      .catch((e) => setErr(e.status === 401 ? "signin" : e.message));
  }, []);

  async function save(patch: Record<string, unknown>) {
    setMsg("");
    try {
      const prefs = await api("/api/account/alerts", { method: "PUT", body: JSON.stringify(patch) });
      setData((d: any) => ({ ...d, preferences: prefs }));
      setMsg("Saved");
    } catch (e: any) {
      setMsg(e.message);
    }
  }

  if (err === "signin") {
    return <SignInPrompt title="Sign in to use alerts" body="Alerts Centre is for registered users. Guests can still browse markets and use the calculator." />;
  }
  if (err) return <p className="error">{err}</p>;
  if (!data) return <SkeletonBlock rows={6} />;
  const p = data.preferences;

  return (
    <>
      <PageHeader
        title="Alerts Centre"
        description="In-app and immediate on by default. Telegram and email stay off until connected/verified. Duplicates are suppressed unless ROI/edge moves by at least 0.5 percentage points."
        actions={
          <button className="btn ghost" type="button" onClick={() => api("/api/account/notifications/read-all", { method: "POST" })}>
            Mark all read
          </button>
        }
      />
      <div className="grid two">
        <div className="card">
          <h3>Preferences</h3>
          {(["in_app", "immediate", "telegram", "email", "grouped_summaries"] as const).map((k) => (
            <Toggle key={k} checked={!!p[k]} onChange={(v) => save({ [k]: v })} label={PREF_LABELS[k]} />
          ))}
          <div className="field" style={{ marginTop: 14 }}>
            <label>Min surebet ROI (decimal, e.g. 0.01 = 1%)</label>
            <input defaultValue={p.min_surebet_roi} onBlur={(e) => save({ min_surebet_roi: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Min value edge</label>
            <input defaultValue={p.min_value_edge} onBlur={(e) => save({ min_value_edge: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Timing</label>
            <select defaultValue={p.timing} onChange={(e) => save({ timing: e.target.value })}>
              <option value="both">Pre-match and live</option>
              <option value="prematch">Pre-match only</option>
              <option value="live">Live only</option>
            </select>
          </div>
          <div className="field">
            <label>Quiet hours start (Africa/Lagos)</label>
            <input defaultValue={p.quiet_hours_start || ""} placeholder="22:00" onBlur={(e) => save({ quiet_hours_start: e.target.value || null })} />
          </div>
          <div className="field">
            <label>Quiet hours end</label>
            <input defaultValue={p.quiet_hours_end || ""} placeholder="07:00" onBlur={(e) => save({ quiet_hours_end: e.target.value || null })} />
          </div>
          <Flash>{msg}</Flash>
        </div>
        <div className="card">
          <h3>In-app notifications</h3>
          {!data.notifications.length && <p className="muted">None yet. They appear as the engine detects changes.</p>}
          {data.notifications.map((n: any) => (
            <div key={n.id} className="fixture-row">
              <div>
                <strong>{n.title}</strong>
                <div className="meta">{n.body}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
