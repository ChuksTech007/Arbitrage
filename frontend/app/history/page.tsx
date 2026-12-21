"use client";

import { useEffect, useState } from "react";
import { OpportunityTable } from "@/components/OpportunityTable";
import { Sparkline } from "@/components/Sparkline";
import { api, pct } from "@/lib/api";
import { PageHeader, SkeletonBlock, StatCard } from "@/components/ui";

export default function History() {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    api("/api/history/analytics").then(setData);
  }, []);
  if (!data) return <SkeletonBlock rows={6} />;
  const byType = data.totals?.by_type || {};
  return (
    <>
      <PageHeader title="History & Analytics" description={data.note || "Session snapshots from the simulated engine."} />
      <div className="grid kpis">
        <StatCard value={data.totals.all} label="Opportunities recorded" />
        <StatCard value={data.totals.active} label="Currently active" />
        <StatCard value={pct(data.avg_surebet_realistic_roi)} label="Avg surebet realistic ROI" />
        <StatCard value={`${Math.round(data.avg_expired_duration_seconds)}s`} label="Avg duration (expired)" />
      </div>
      <div className="grid kpis" style={{ marginTop: 12 }}>
        <StatCard value={byType.surebet || 0} label="Surebets" />
        <StatCard value={byType.value || 0} label="Value bets" />
        <StatCard value={byType.middle || 0} label="Middles" />
        <StatCard value={data.snapshots || 0} label="Odds snapshots" />
      </div>
      <div className="card" style={{ marginTop: 14 }}>
        <h3>Surebet realistic ROI over this demo session</h3>
        <Sparkline points={data.roi_points || []} height={72} />
      </div>
      <div className="card" style={{ marginTop: 14 }}>
        <h3>Recent opportunity lifecycle</h3>
        <OpportunityTable items={data.recent} metric="roi" showType />
      </div>
    </>
  );
}
