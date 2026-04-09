"use client";

import { useMemo, useState } from "react";
import { Cpu, Network, RadioTower, SmartphoneCharging } from "lucide-react";

import type { DashboardAnalytics, FraudRingAnalysis, Page, WalletAccountSummary } from "@/types";

import { useAccountsFeed, useFraudRingAnalysis } from "@/hooks/use-monitoring-data";
import { buildQueryString, formatCompactNumber, formatCurrency } from "@/lib/format";
import { FraudRingClusterCanvas } from "@/components/intelligence/fraud-ring-cluster-canvas";
import { LiveAlertStreamPanel } from "@/components/intelligence/live-alert-stream-panel";
import { RuleSimulatorPanel } from "@/components/intelligence/rule-simulator-panel";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { SummaryCard } from "@/components/shared/summary-card";

function buildDateRange(days: number) {
  const now = new Date();
  const start = new Date(now);
  start.setDate(now.getDate() - days);
  return {
    date_from: start.toISOString(),
    date_to: now.toISOString()
  };
}

export function IntelligenceWorkspace({
  initialGraph,
  initialAccounts,
  initialAnalytics
}: {
  initialGraph: FraudRingAnalysis;
  initialAccounts: Page<WalletAccountSummary>;
  initialAnalytics: DashboardAnalytics;
}) {
  const [lookbackDays, setLookbackDays] = useState(14);
  const [minRiskScore, setMinRiskScore] = useState(60);
  const [graphLimit, setGraphLimit] = useState(30);

  const ringQuery = useMemo(() => {
    const range = buildDateRange(lookbackDays);
    return buildQueryString({
      date_from: range.date_from,
      date_to: range.date_to,
      min_risk_score: minRiskScore,
      limit: graphLimit
    });
  }, [graphLimit, lookbackDays, minRiskScore]);

  const ringAnalysis = useFraudRingAnalysis(ringQuery, initialGraph);
  const accounts = useAccountsFeed("page=1&page_size=40", initialAccounts);
  const graph = ringAnalysis.data ?? initialGraph;
  const walletPage = accounts.data ?? initialAccounts;
  const riskyDeviceCount = initialAnalytics.top_risky_devices.filter(
    (device) => (device.trust_score ?? 0) >= 45 || (device.trust_level ?? "") !== "trusted"
  ).length;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Advanced Operations"
        title="Intelligence Lab"
        description="A premium analyst workspace for live alert operations, ring analysis, and scenario simulation against the real fraud engine."
        actions={
          <RefreshButton
            onClick={() => {
              void Promise.all([ringAnalysis.refresh(), accounts.refresh()]);
            }}
            loading={ringAnalysis.isRefreshing || accounts.isRefreshing}
          />
        }
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          label="Connected rings"
          value={String(graph.summary.connected_component_count)}
          helper="Suspicious connected components in the current graph window."
          icon={<Network className="h-4 w-4 text-helix-teal" />}
        />
        <SummaryCard
          label="Exposed value"
          value={formatCurrency(graph.summary.total_exposure)}
          helper="Total transaction volume represented in the active ring analysis."
          accent="gold"
          icon={<RadioTower className="h-4 w-4 text-helix-gold" />}
        />
        <SummaryCard
          label="Risky device watchlist"
          value={formatCompactNumber(riskyDeviceCount)}
          helper="Devices with low trust or elevated trust score signals."
          accent="sky"
          icon={<SmartphoneCharging className="h-4 w-4 text-sky-300" />}
        />
        <SummaryCard
          label="Simulated scenarios ready"
          value={formatCompactNumber(walletPage.items.length)}
          helper="Wallets loaded into the analyst simulation workspace."
          accent="rose"
          icon={<Cpu className="h-4 w-4 text-rose-300" />}
        />
      </div>

      <Panel
        title="Ring analysis controls"
        subtitle="Tune the graph window to pivot from broad signal discovery into targeted cluster review."
      >
        <div className="grid gap-4 md:grid-cols-3">
          <label className="space-y-2 text-sm text-slate-300">
            <span>Lookback window</span>
            <select
              value={lookbackDays}
              onChange={(event) => setLookbackDays(Number(event.target.value))}
              className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
            >
              <option value={7}>Last 7 days</option>
              <option value={14}>Last 14 days</option>
              <option value={30}>Last 30 days</option>
            </select>
          </label>
          <label className="space-y-2 text-sm text-slate-300">
            <span>Minimum risk score</span>
            <input
              type="range"
              min={40}
              max={95}
              step={5}
              value={minRiskScore}
              onChange={(event) => setMinRiskScore(Number(event.target.value))}
              className="w-full accent-helix-teal"
            />
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{minRiskScore}+</p>
          </label>
          <label className="space-y-2 text-sm text-slate-300">
            <span>Graph transaction cap</span>
            <select
              value={graphLimit}
              onChange={(event) => setGraphLimit(Number(event.target.value))}
              className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
            >
              <option value={20}>20 suspicious transactions</option>
              <option value={30}>30 suspicious transactions</option>
              <option value={45}>45 suspicious transactions</option>
              <option value={60}>60 suspicious transactions</option>
            </select>
          </label>
        </div>
      </Panel>

      <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
        <FraudRingClusterCanvas analysis={graph} />
        <LiveAlertStreamPanel />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
        <RuleSimulatorPanel accounts={walletPage.items} />
        <Panel
          title="Device fingerprint risk engine"
          subtitle="Top devices ranked by trust posture, behavioral exposure, and country drift hints."
        >
          <div className="space-y-3">
            {initialAnalytics.top_risky_devices.map((device) => (
              <div
                key={device.device_id}
                className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
              >
                <div className="flex items-center justify-between gap-4">
                  <div>
                    <p className="font-medium text-white">{device.device_id}</p>
                    <p className="text-sm text-slate-400">
                      {device.trust_level ? device.trust_level.replaceAll("_", " ") : "Unknown posture"}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-semibold text-white">
                      {(device.trust_score ?? device.max_transaction_risk_score).toFixed(0)}
                    </p>
                    <p className="text-xs text-slate-500">trust/risk index</p>
                  </div>
                </div>
                <div className="mt-4 h-2 overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-sky-500 via-helix-teal to-helix-gold"
                    style={{ width: `${Math.min(100, device.max_transaction_risk_score)}%` }}
                  />
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-300">
                  {device.suspicious_transaction_count} suspicious transactions across{" "}
                  {device.total_transactions} observations. Recent country hint:{" "}
                  <span className="font-medium text-white">{device.recent_country_hint ?? "Unmapped"}</span>.
                </p>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}
