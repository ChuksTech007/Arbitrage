"use client";

import { useEffect, useState } from "react";
import { OpportunityTable, type Opportunity } from "@/components/OpportunityTable";
import { api } from "@/lib/api";
import { PageHeader, Segmented } from "./ui";

export function Scanner({
  type,
  title,
  metric,
  blurb,
}: {
  type: string;
  title: string;
  metric: "roi" | "edge" | "ev";
  blurb: string;
}) {
  const [live, setLive] = useState<"all" | "live" | "pre">("all");
  const [competition, setCompetition] = useState("");
  const [bookmaker, setBookmaker] = useState("");
  const [preferred, setPreferred] = useState(false);
  const [items, setItems] = useState<Opportunity[]>([]);
  const [err, setErr] = useState("");
  const [books, setBooks] = useState<any[]>([]);
  const [comps, setComps] = useState<string[]>([]);

  useEffect(() => {
    api("/api/meta")
      .then((d) => setBooks(d.bookmakers || []))
      .catch(() => null);
    api("/api/events")
      .then((d) => setComps(d.competitions || []))
      .catch(() => null);
  }, []);

  useEffect(() => {
    const q = [
      `type=${type}`,
      live === "live" ? "live=true" : live === "pre" ? "live=false" : "",
      competition ? `competition=${encodeURIComponent(competition)}` : "",
      bookmaker ? `bookmaker=${encodeURIComponent(bookmaker)}` : "",
      preferred ? "preferred=true" : "",
    ]
      .filter(Boolean)
      .join("&");
    const load = () =>
      api(`/api/opportunities?${q}`)
        .then((d) => {
          setItems(d.items);
        })
        .catch((e) => setErr(e.message));
    load();
    const t = setInterval(load, 8000);
    return () => clearInterval(t);
  }, [type, live, competition, bookmaker, preferred]);

  return (
    <>
      <PageHeader title={title} description={blurb} />
      <div className="filter-bar">
        <select value={competition} onChange={(e) => setCompetition(e.target.value)}>
          <option value="">All competitions</option>
          {comps.map((c: string) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        <select value={bookmaker} onChange={(e) => setBookmaker(e.target.value)}>
          <option value="">All books</option>
          {books.map((b: any) => (
            <option key={b.slug} value={b.slug}>
              {b.name}
            </option>
          ))}
        </select>
        <label className="check">
          <input type="checkbox" checked={preferred} onChange={(e) => setPreferred(e.target.checked)} /> My books
        </label>
      </div>
      <Segmented
        value={live}
        onChange={(v) => setLive(v as typeof live)}
        options={[
          { value: "all", label: "All timing" },
          { value: "pre", label: "Pre-match" },
          { value: "live", label: "Live" },
        ]}
      />
      {err && <p className="error">{err}</p>}
      <div className="card">
        <div className="card-head">
          <h3>{items.length} opportunities</h3>
        </div>
        <OpportunityTable items={items} metric={metric} />
      </div>
    </>
  );
}
