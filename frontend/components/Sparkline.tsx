"use client";

export function Sparkline({ points, width = 640, height = 56 }: { points: number[]; width?: number; height?: number }) {
  if (!points || points.length < 2) return <span className="muted">Not enough snapshots yet</span>;
  const min = Math.min(...points);
  const max = Math.max(...points);
  const span = max - min || 1;
  const coords = points.map((p, i) => {
    const x = (i / (points.length - 1)) * width;
    const y = height - ((p - min) / span) * (height - 8) - 4;
    return [x, y] as const;
  });
  const d = coords.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const area = `${d} L${width},${height} L0,${height} Z`;
  const last = points[points.length - 1];
  return (
    <svg
      width="100%"
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      role="img"
      aria-label={`series, latest ${last.toFixed(2)}`}
      style={{ display: "block", maxWidth: "100%" }}
    >
      <path d={area} fill="var(--accent-dim)" />
      <path d={d} fill="none" stroke="var(--accent)" strokeWidth="2" />
    </svg>
  );
}
