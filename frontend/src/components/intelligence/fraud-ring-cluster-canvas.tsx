"use client";

import { useMemo, useState } from "react";
import { Network, ShieldAlert } from "lucide-react";

import type { FraudGraphCluster, FraudGraphEdge, FraudGraphNode, FraudRingAnalysis } from "@/types";

import { formatCompactNumber, formatCurrency, titleCase } from "@/lib/format";
import { Panel } from "@/components/shared/panel";
import { StatusPill } from "@/components/shared/status-pill";

const laneOrder = ["customer", "wallet", "transaction", "device", "alert"] as const;
const laneLabels: Record<(typeof laneOrder)[number], string> = {
  customer: "Customers",
  wallet: "Wallets",
  transaction: "Transactions",
  device: "Devices",
  alert: "Alerts"
};

function severityColor(severity: string | null) {
  switch (severity) {
    case "critical":
      return { fill: "#fb7185", stroke: "#fb7185" };
    case "high":
      return { fill: "#f59e0b", stroke: "#f59e0b" };
    case "medium":
      return { fill: "#38bdf8", stroke: "#38bdf8" };
    default:
      return { fill: "#34d7c3", stroke: "#34d7c3" };
  }
}

function clusterSortWeight(cluster: FraudGraphCluster) {
  const rank = { critical: 4, high: 3, medium: 2, low: 1 }[cluster.risk_level] ?? 0;
  return rank * 1_000_000 + cluster.alert_count * 10_000 + cluster.total_exposure;
}

export function FraudRingClusterCanvas({ analysis }: { analysis: FraudRingAnalysis }) {
  const [selectedClusterId, setSelectedClusterId] = useState<string | null>(
    analysis.clusters[0]?.cluster_id ?? null
  );

  const selectedCluster = useMemo(
    () => analysis.clusters.find((cluster) => cluster.cluster_id === selectedClusterId) ?? analysis.clusters[0],
    [analysis.clusters, selectedClusterId]
  );

  const clusterNodes = useMemo(
    () =>
      selectedCluster
        ? analysis.nodes.filter((node) => node.cluster_id === selectedCluster.cluster_id)
        : ([] as FraudGraphNode[]),
    [analysis.nodes, selectedCluster]
  );
  const clusterEdges = useMemo(
    () =>
      selectedCluster
        ? analysis.edges.filter((edge) => edge.cluster_id === selectedCluster.cluster_id)
        : ([] as FraudGraphEdge[]),
    [analysis.edges, selectedCluster]
  );

  const positions = useMemo(() => {
    const byType = new Map<string, FraudGraphNode[]>();
    for (const type of laneOrder) {
      byType.set(type, clusterNodes.filter((node) => node.entity_type === type));
    }
    const width = 980;
    const height = Math.max(360, clusterNodes.length * 44);
    const marginTop = 58;
    const marginBottom = 50;
    const spacingX = width / (laneOrder.length + 1);
    const coordinates = new Map<string, { x: number; y: number }>();

    laneOrder.forEach((type, index) => {
      const nodesOfType = byType.get(type) ?? [];
      const x = spacingX * (index + 1);
      if (nodesOfType.length === 0) {
        return;
      }
      const usableHeight = height - marginTop - marginBottom;
      const step = nodesOfType.length === 1 ? 0 : usableHeight / (nodesOfType.length - 1);
      nodesOfType.forEach((node, nodeIndex) => {
        coordinates.set(node.id, {
          x,
          y: marginTop + (nodesOfType.length === 1 ? usableHeight / 2 : step * nodeIndex)
        });
      });
    });

    return { width, height, coordinates };
  }, [clusterNodes]);

  const sortedClusters = useMemo(
    () => [...analysis.clusters].sort((left, right) => clusterSortWeight(right) - clusterSortWeight(left)),
    [analysis.clusters]
  );

  return (
    <Panel
      title="Fraud ring explorer"
      subtitle="Connected suspicious entities grouped into analyst-friendly ring dossiers."
      action={
        <div className="flex items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs uppercase tracking-[0.2em] text-slate-300">
          <Network className="h-3.5 w-3.5 text-helix-teal" />
          {analysis.summary.connected_component_count} live clusters
        </div>
      }
    >
      <div className="grid gap-5 xl:grid-cols-[0.42fr_0.58fr]">
        <div className="space-y-3">
          {sortedClusters.map((cluster) => {
            const isSelected = cluster.cluster_id === selectedCluster?.cluster_id;
            return (
              <button
                key={cluster.cluster_id}
                type="button"
                onClick={() => setSelectedClusterId(cluster.cluster_id)}
                className={`w-full rounded-[1.45rem] border px-4 py-4 text-left transition ${
                  isSelected
                    ? "border-helix-teal/40 bg-helix-teal/10 shadow-[0_0_0_1px_rgba(52,215,195,0.12)]"
                    : "border-white/10 bg-white/[0.03] hover:border-white/20 hover:bg-white/[0.06]"
                }`}
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-sm font-semibold text-white">{cluster.label}</p>
                    <p className="mt-2 text-xs uppercase tracking-[0.22em] text-slate-500">
                      {cluster.top_rule_codes.length
                        ? cluster.top_rule_codes.map((code) => titleCase(code)).join(" • ")
                        : "Behavioral anomaly cluster"}
                    </p>
                  </div>
                  <StatusPill value={cluster.risk_level} />
                </div>
                <div className="mt-4 grid grid-cols-2 gap-3 text-sm text-slate-300">
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">Exposure</p>
                    <p className="mt-2 font-semibold text-white">{formatCurrency(cluster.total_exposure)}</p>
                  </div>
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">Signals</p>
                    <p className="mt-2 font-semibold text-white">
                      {cluster.alert_count} alerts / {cluster.suspicious_transaction_count} txns
                    </p>
                  </div>
                </div>
              </button>
            );
          })}
        </div>

        {selectedCluster ? (
          <div className="space-y-4">
            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
                <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Cluster exposure</p>
                <p className="mt-3 text-2xl font-semibold text-white">
                  {formatCurrency(selectedCluster.total_exposure)}
                </p>
              </div>
              <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
                <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Connected entities</p>
                <p className="mt-3 text-2xl font-semibold text-white">
                  {formatCompactNumber(selectedCluster.node_count)}
                </p>
              </div>
              <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
                <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Alert density</p>
                <p className="mt-3 text-2xl font-semibold text-white">
                  {selectedCluster.alert_count}/{selectedCluster.suspicious_transaction_count}
                </p>
              </div>
            </div>

            <div className="overflow-x-auto rounded-[1.6rem] border border-white/10 bg-slate-950/70 p-4">
              <svg
                viewBox={`0 0 ${positions.width} ${positions.height}`}
                className="min-w-[920px]"
                role="img"
                aria-label={`${selectedCluster.label} graph`}
              >
                {laneOrder.map((lane, index) => {
                  const x = (positions.width / (laneOrder.length + 1)) * (index + 1);
                  return (
                    <g key={lane}>
                      <text
                        x={x}
                        y={22}
                        textAnchor="middle"
                        className="fill-slate-500 text-[11px]"
                        style={{ letterSpacing: "0.24em", textTransform: "uppercase" }}
                      >
                        {laneLabels[lane]}
                      </text>
                    </g>
                  );
                })}

                {clusterEdges.map((edge) => {
                  const source = positions.coordinates.get(edge.source);
                  const target = positions.coordinates.get(edge.target);
                  if (!source || !target) {
                    return null;
                  }
                  return (
                    <line
                      key={edge.id}
                      x1={source.x}
                      y1={source.y}
                      x2={target.x}
                      y2={target.y}
                      stroke="rgba(148,163,184,0.28)"
                      strokeWidth={edge.risk_score && edge.risk_score >= 70 ? 2.5 : 1.4}
                    />
                  );
                })}

                {clusterNodes.map((node) => {
                  const position = positions.coordinates.get(node.id);
                  if (!position) {
                    return null;
                  }
                  const color = severityColor(node.severity);
                  return (
                    <g key={node.id} transform={`translate(${position.x}, ${position.y})`}>
                      <circle
                        r={node.emphasis === "critical" ? 16 : node.emphasis === "high" ? 13 : 11}
                        fill={color.fill}
                        fillOpacity={0.18}
                        stroke={color.stroke}
                        strokeWidth={2}
                      />
                      <text x={0} y={4} textAnchor="middle" className="fill-slate-100 text-[10px] font-semibold">
                        {node.entity_type.slice(0, 1).toUpperCase()}
                      </text>
                      <text x={0} y={26} textAnchor="middle" className="fill-white text-[11px] font-medium">
                        {node.label.length > 18 ? `${node.label.slice(0, 18)}…` : node.label}
                      </text>
                      {node.secondary_label ? (
                        <text x={0} y={40} textAnchor="middle" className="fill-slate-500 text-[10px]">
                          {node.secondary_label.length > 22
                            ? `${node.secondary_label.slice(0, 22)}…`
                            : node.secondary_label}
                        </text>
                      ) : null}
                    </g>
                  );
                })}
              </svg>
            </div>

            <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-rose-300" />
                <p className="text-sm font-semibold text-white">Ring dossier</p>
              </div>
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <div>
                  <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">Primary wallets</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {selectedCluster.wallet_labels.map((wallet) => (
                      <span
                        key={wallet}
                        className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200"
                      >
                        {wallet}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">Top fraud signals</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {selectedCluster.top_rule_codes.map((ruleCode) => (
                      <span
                        key={ruleCode}
                        className="rounded-full border border-helix-gold/20 bg-helix-gold/10 px-3 py-1 text-xs text-amber-100"
                      >
                        {titleCase(ruleCode)}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="rounded-[1.5rem] border border-dashed border-white/10 bg-white/[0.02] px-6 py-16 text-center text-slate-400">
            No connected fraud rings were found in the current window.
          </div>
        )}
      </div>
    </Panel>
  );
}
