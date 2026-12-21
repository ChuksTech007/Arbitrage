"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { PageHeader, SignInPrompt, SkeletonBlock, Toggle } from "@/components/ui";

export default function Settings() {
  const [me, setMe] = useState<any>(null);
  const [watch, setWatch] = useState<any>(null);
  const [bets, setBets] = useState<any[]>([]);
  const [team, setTeam] = useState("");
  const [bet, setBet] = useState({ event_label: "", bookmaker: "", market: "", selection: "", odds: "1.90", stake: "1000", notes: "" });
  const [err, setErr] = useState("");
  const [books, setBooks] = useState<any[]>([]);

  function reload() {
    api("/api/auth/me")
      .then(setMe)
      .catch((e) => setErr(e.status === 401 ? "signin" : e.message));
    api("/api/account/watchlist")
      .then(setWatch)
      .catch(() => null);
    api("/api/account/bets")
      .then((d) => setBets(d.items))
      .catch(() => null);
    api("/api/meta")
      .then((d) => setBooks(d.bookmakers || []))
      .catch(() => null);
  }

  useEffect(() => {
    reload();
  }, []);

  if (err === "signin") {
    return <SignInPrompt title="Sign in to manage your account" body="Registration is free. Guests can still browse markets, comparison, and the full calculator." />;
  }
  if (err) return <p className="error">{err}</p>;
  if (!me) return <SkeletonBlock rows={6} />;

  const selected: string[] = me.preferred_bookmakers || [];

  return (
    <>
      <PageHeader title="Settings" description="Personal bookmakers, watchlists, favourite teams, and manual bet tracking. Users place bets on bookmaker websites." />
      <div className="grid two">
        <div className="card">
          <h3>Account</h3>
          <p>{me.email}</p>
          <Toggle
            checked={!!me.telegram_connected}
            onChange={async (v) => {
              await api("/api/account/settings", { method: "PUT", body: JSON.stringify({ telegram_connected: v }) });
              reload();
            }}
            label="Telegram connected (demo flag — no messages are sent)"
          />
          <Toggle
            checked={!!me.email_verified}
            onChange={async (v) => {
              await api("/api/account/settings", { method: "PUT", body: JSON.stringify({ email_verified: v }) });
              reload();
            }}
            label="Email verified (demo flag — no email is sent)"
          />
          <h3 style={{ marginTop: 18 }}>Preferred bookmakers</h3>
          <p className="muted">Restrict personal opportunity lists and alerts to these books. Empty means all.</p>
          {books.map((b) => {
            const on = selected.includes(b.slug);
            return (
              <Toggle
                key={b.slug}
                checked={on}
                onChange={async (v) => {
                  const next = v ? [...selected, b.slug] : selected.filter((s) => s !== b.slug);
                  await api("/api/account/settings", { method: "PUT", body: JSON.stringify({ preferred_bookmakers: next }) });
                  reload();
                }}
                label={b.name}
              />
            );
          })}
        </div>
        <div className="card">
          <h3>Favourite teams</h3>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await api("/api/account/favourites", { method: "POST", body: JSON.stringify({ team }) });
              setTeam("");
              reload();
            }}
          >
            <div className="field">
              <label>Team</label>
              <input value={team} onChange={(e) => setTeam(e.target.value)} />
            </div>
            <button className="btn small" type="submit">
              Add
            </button>
          </form>
          {(watch?.teams || []).map((t: string) => (
            <div key={t} className="fixture-row">
              <div>{t}</div>
              <button className="btn ghost small" type="button" onClick={() => api(`/api/account/favourites/${encodeURIComponent(t)}`, { method: "DELETE" }).then(reload)}>
                Remove
              </button>
            </div>
          ))}
        </div>
      </div>
      <div className="card" style={{ marginTop: 14 }}>
        <h3>Watchlist</h3>
        {(watch?.events || []).map((e: any) => (
          <div key={e.id} className="fixture-row">
            <div>
              {e.home} vs {e.away}
              <div className="meta">{e.competition}</div>
            </div>
          </div>
        ))}
        {!watch?.events?.length && <p className="muted">Open a match centre and add fixtures here.</p>}
      </div>
      <div className="card" style={{ marginTop: 14 }}>
        <h3>Manual bet tracking</h3>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            await api("/api/account/bets", {
              method: "POST",
              body: JSON.stringify({ ...bet, odds: Number(bet.odds), stake: Number(bet.stake) }),
            });
            reload();
          }}
        >
          <div className="grid calc-legs" style={{ gridTemplateColumns: "repeat(3, 1fr)", gap: 8 }}>
            {(["event_label", "bookmaker", "market", "selection", "odds", "stake"] as const).map((k) => (
              <div className="field" key={k}>
                <label>{k.replaceAll("_", " ")}</label>
                <input value={(bet as any)[k]} onChange={(e) => setBet({ ...bet, [k]: e.target.value })} required />
              </div>
            ))}
          </div>
          <button className="btn small" type="submit">
            Log bet
          </button>
        </form>
        <div className="table-wrap" style={{ marginTop: 12 }}>
          <table>
            <thead>
              <tr>
                <th>Match</th>
                <th>Book</th>
                <th>Selection</th>
                <th className="metric">Stake</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {bets.map((b) => (
                <tr key={b.id}>
                  <td>{b.event_label}</td>
                  <td>{b.bookmaker}</td>
                  <td>
                    {b.selection} @ {b.odds}
                  </td>
                  <td className="metric">₦{b.stake}</td>
                  <td>
                    <select
                      value={b.status}
                      onChange={(e) =>
                        api(`/api/account/bets/${b.id}/status`, { method: "POST", body: JSON.stringify({ status: e.target.value }) }).then(reload)
                      }
                    >
                      {["open", "won", "lost", "void", "push"].map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
