"use client";

import { useEffect, useState } from "react";
import { api, score } from "@/lib/api";
import { OddsGrid } from "@/components/OddsGrid";
import { PageHeader, SkeletonBlock } from "@/components/ui";

export default function Comparison() {
  const [events, setEvents] = useState<any[]>([]);
  const [id, setId] = useState<number | null>(null);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api("/api/events").then((d) => {
      setEvents(d.items);
      if (d.items[0]) setId(d.items[0].id);
    });
  }, []);

  useEffect(() => {
    if (!id) return;
    const load = () => api(`/api/comparison?event_id=${id}`).then(setData);
    load();
    const t = setInterval(load, 8000);
    return () => clearInterval(t);
  }, [id]);

  return (
    <>
      <PageHeader title="Odds Comparison" description="Equivalent markets across configurable demo bookmakers, including when no opportunity exists." />
      <div className="filter-bar">
        <select value={id ?? ""} onChange={(e) => setId(Number(e.target.value))}>
          {events.map((e) => (
            <option key={e.id} value={e.id}>
              {e.home} {score(e)} {e.away} ({e.match_state})
            </option>
          ))}
        </select>
      </div>
      {!data && <SkeletonBlock rows={5} />}
      {data && <OddsGrid markets={data.markets} event={data.event} />}
    </>
  );
}
