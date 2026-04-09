import type { FraudTrendPoint } from "@/types";

import { EmptyState } from "@/components/shared/empty-state";
import { formatCompactNumber } from "@/lib/format";

export function LineTrendChart({ points }: { points: FraudTrendPoint[] }) {
  if (points.length === 0) {
    return (
      <EmptyState
        title="No trend points available"
        description="Fraud trend visualization will appear once matching alerts are available."
      />
    );
  }

  const maxValue = Math.max(...points.map((point) => point.alert_count), 1);
  const width = 100;
  const height = 44;
  const coordinates = points
    .map((point, index) => {
      const x = (index / Math.max(points.length - 1, 1)) * width;
      const y = height - (point.alert_count / maxValue) * height;
      return `${x},${y}`;
    })
    .join(" ");
  const areaCoordinates = `0,${height} ${coordinates} ${width},${height}`;

  return (
    <div className="space-y-4">
      <div className="rounded-[1.6rem] border border-white/10 bg-[linear-gradient(180deg,rgba(255,255,255,0.03)_0%,rgba(255,255,255,0.015)_100%)] p-4">
        <svg viewBox={`0 0 ${width} ${height}`} className="h-40 w-full">
          <defs>
            <linearGradient id="trendStroke" x1="0%" x2="100%" y1="0%" y2="0%">
              <stop offset="0%" stopColor="#34d7c3" />
              <stop offset="100%" stopColor="#f6b94f" />
            </linearGradient>
            <linearGradient id="trendFill" x1="0%" x2="0%" y1="0%" y2="100%">
              <stop offset="0%" stopColor="rgba(52,215,195,0.26)" />
              <stop offset="100%" stopColor="rgba(52,215,195,0)" />
            </linearGradient>
          </defs>
          {[25, 50, 75].map((gridLine) => (
            <line
              key={gridLine}
              x1="0"
              x2={width}
              y1={height - (gridLine / 100) * height}
              y2={height - (gridLine / 100) * height}
              stroke="rgba(255,255,255,0.08)"
              strokeDasharray="2 3"
            />
          ))}
          <polygon fill="url(#trendFill)" points={areaCoordinates} />
          <polyline
            fill="none"
            points={coordinates}
            stroke="url(#trendStroke)"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth="2.8"
          />
          {points.map((point, index) => {
            const x = (index / Math.max(points.length - 1, 1)) * width;
            const y = height - (point.alert_count / maxValue) * height;

            return (
              <circle
                key={point.date}
                cx={x}
                cy={y}
                fill="#07121f"
                r="1.8"
                stroke="#34d7c3"
                strokeWidth="1.2"
              />
            );
          })}
        </svg>
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        {points.slice(-3).map((point) => (
          <div
            key={point.date}
            className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]"
          >
            <p className="text-xs uppercase tracking-[0.18em] text-slate-400">{point.date}</p>
            <p className="mt-2 text-xl font-semibold tracking-[-0.03em] text-white">
              {point.alert_count} alerts
            </p>
            <p className="mt-1 text-sm text-slate-300">
              {formatCompactNumber(point.suspicious_volume)} suspicious volume
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
