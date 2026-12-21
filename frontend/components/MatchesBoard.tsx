"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, score, when } from "@/lib/api";
import { EmptyState, PageHeader, Segmented } from "@/components/ui";

export function MatchesBoard({ liveOnly = false }: { liveOnly?: boolean }) {
  const [status, setStatus] = useState(liveOnly ? "live" : "all");
  const [items, setItems] = useState<any[]>([]);

  useEffect(() => {
    const load = () =>
      api(`/api/events?status=${status}`).then((d) => {
        setItems(d.items);
      });
    load();
    const t = setInterval(load, 8000);
    return () => clearInterval(t);
  }, [status]);

  return (
    <>
      <PageHeader
        title={liveOnly ? "Live" : "Matches"}
        description={
          liveOnly
            ? "In-play simulated football. Live and pre-match prices are never mixed."
            : "All simulated football fixtures. Open a match centre for comparison, history, and opportunities."
        }
      />
      {!liveOnly && (
        <Segmented
          value={status}
          onChange={setStatus}
          options={[
            { value: "all", label: "All" },
            { value: "live", label: "Live" },
            { value: "prematch", label: "Pre-match" },
          ]}
        />
      )}
      <div className="card">
        {!items.length && <EmptyState title="No fixtures" body="Nothing in the simulated feed matches this filter." />}
        {!!items.length && (
          <>
            <div className="table-wrap desktop-table">
              <table>
                <thead>
                  <tr>
                    <th>Match</th>
                    <th>Competition</th>
                    <th>State</th>
                    <th>Kickoff</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((e) => (
                    <tr key={e.id}>
                      <td>
                        <div className="fx">
                          <Link href={`/matches/${e.id}`} className="match-title">
                            {e.home}
                            <span className="vs">{score(e)}</span>
                            {e.away}
                          </Link>
                        </div>
                      </td>
                      <td>{e.competition}</td>
                      <td>
                        {e.match_state === "live" ? (
                          <span className="badge live">
                            <span className="live-dot" />
                            {e.minute}&apos;
                          </span>
                        ) : (
                          <span className="badge info">{e.match_state === "prematch" ? "Pre-match" : e.match_state}</span>
                        )}
                      </td>
                      <td className="muted">{when(e.kickoff)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="opp-cards">
              {items.map((e) => (
                <Link href={`/matches/${e.id}`} className="opp-card" key={e.id} style={{ display: "block" }}>
                  <strong>
                    {e.home} {score(e)} {e.away}
                  </strong>
                  <div className="muted">
                    {e.competition} · {e.match_state === "live" ? `${e.minute}'` : e.match_state}
                  </div>
                </Link>
              ))}
            </div>
          </>
        )}
      </div>
    </>
  );
}
