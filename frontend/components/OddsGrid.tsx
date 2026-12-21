"use client";

import { EmptyState } from "./ui";
import { BookChip } from "./OpportunityTable";

export function OddsGrid({ markets, event }: { markets: any[]; event?: any }) {
  if (!markets?.length) return <EmptyState title="No markets" body="No comparable markets for this match in the simulated feed." />;
  return (
    <>
      {event && (
        <p className="muted" style={{ marginTop: 0, marginBottom: 12 }}>
          {event.match_state === "live" ? "Live prices" : "Pre-match prices"} — these two timing modes are never mixed in one row.
        </p>
      )}
      {markets.map((m) => {
        const books: string[] = [];
        const slugs: Record<string, string> = {};
        m.outcomes.forEach((o: any) =>
          o.quotes.forEach((q: any) => {
            if (!books.includes(q.bookmaker)) books.push(q.bookmaker);
            if (q.slug) slugs[q.bookmaker] = q.slug;
          })
        );
        const best: Record<string, number> = {};
        m.outcomes.forEach((o: any) => {
          const mx = Math.max(...o.quotes.map((q: any) => q.odds), 0);
          best[o.selection_key] = mx;
        });
        return (
          <div className="card" key={m.id} style={{ marginBottom: 12 }}>
            <div className="card-head">
              <h3>
                {m.label}
              </h3>
              <span className={`badge ${m.status === "open" ? "ok" : ""}`}>{m.status}</span>
            </div>
            {m.status !== "open" && <p className="muted">Suspended markets are not used as actionable prices.</p>}
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Selection</th>
                    {books.map((b) => (
                      <th key={b} className="metric" style={{ textTransform: "none", letterSpacing: 0 }}>
                        <BookChip name={b} slug={slugs[b]} />
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {m.outcomes.map((o: any) => (
                    <tr key={o.selection_key}>
                      <td>{o.label}</td>
                      {books.map((b) => {
                        const q = o.quotes.find((x: any) => x.bookmaker === b);
                        const isBest = q && q.odds === best[o.selection_key];
                        return (
                          <td key={b} className={`metric num ${isBest ? "best-cell" : ""}`}>
                            {q ? q.odds.toFixed(2) : "—"}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        );
      })}
    </>
  );
}
