"use client";

import { Activity, BrainCircuit, ShieldAlert, Sparkles } from "lucide-react";

import type { TransactionRiskExplanation } from "@/types";

import { EmptyState } from "@/components/shared/empty-state";
import { StatusPill } from "@/components/shared/status-pill";
import { formatDate, titleCase } from "@/lib/format";

function barWidth(value: number, maxValue: number) {
  if (maxValue <= 0) {
    return "12%";
  }
  return `${Math.max(12, (value / maxValue) * 100)}%`;
}

export function RiskExplanationPanel({
  explanation,
  loading = false,
  compact = false
}: {
  explanation?: TransactionRiskExplanation;
  loading?: boolean;
  compact?: boolean;
}) {
  if (loading && !explanation) {
    return (
      <div className="animate-pulse space-y-4">
        <div className="h-20 rounded-[1.5rem] border border-white/10 bg-white/[0.03]" />
        <div className="h-32 rounded-[1.5rem] border border-white/10 bg-white/[0.03]" />
        <div className="h-36 rounded-[1.5rem] border border-white/10 bg-white/[0.03]" />
      </div>
    );
  }

  if (!explanation) {
    return (
      <EmptyState
        eyebrow="Explainability"
        title="No risk explanation available"
        description="A scored assessment will appear here once this transaction has gone through the fraud engine."
        icon={<BrainCircuit className="h-6 w-6" />}
      />
    );
  }

  const topSignals = [...explanation.score_breakdown]
    .sort((left, right) => right.weighted_score - left.weighted_score)
    .slice(0, compact ? 3 : 4);
  const maxContribution = Math.max(...topSignals.map((signal) => signal.weighted_score), 1);
  const historyMax = Math.max(...explanation.historical_scores.map((point) => point.total_score), 1);

  return (
    <div className="space-y-4">
      <div className="rounded-[1.5rem] border border-white/10 bg-[linear-gradient(180deg,rgba(52,215,195,0.08)_0%,rgba(255,255,255,0.03)_100%)] p-4">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-helix-teal">
              Explainable Risk Scoring
            </p>
            <p className="mt-3 text-3xl font-semibold tracking-[-0.04em] text-white">
              {explanation.total_score.toFixed(0)}
            </p>
            <p className="mt-2 text-sm leading-6 text-slate-300">
              Latest assessment for {explanation.external_transaction_id} evaluated {formatDate(explanation.evaluated_at)}.
            </p>
          </div>
          <StatusPill value={explanation.risk_level} />
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
            confidence {explanation.confidence_score.toFixed(0)}
          </span>
          <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
            rules {explanation.rules_score.toFixed(0)}
          </span>
          <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
            anomaly {explanation.anomaly_score.toFixed(0)}
          </span>
          {explanation.primary_rule_code ? (
            <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
              lead signal {titleCase(explanation.primary_rule_code)}
            </span>
          ) : null}
        </div>
      </div>

      <div className={`grid gap-4 ${compact ? "grid-cols-1" : "lg:grid-cols-[1.1fr_0.9fr]"}`}>
        <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-4">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-sky-300" />
            <p className="text-sm font-semibold text-white">Signal contribution map</p>
          </div>
          <div className="mt-4 space-y-3">
            {topSignals.map((signal) => (
              <div key={signal.signal_code} className="rounded-[1.2rem] border border-white/10 bg-slate-950/60 p-3.5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-sm font-medium text-white">{signal.signal_name}</p>
                    <p className="mt-1 text-[11px] uppercase tracking-[0.18em] text-slate-500">
                      {titleCase(signal.signal_type)}
                    </p>
                  </div>
                  <p className="text-lg font-semibold text-white">{signal.weighted_score.toFixed(1)}</p>
                </div>
                <div className="mt-3 h-2.5 rounded-full bg-white/8">
                  <div
                    className="h-2.5 rounded-full bg-gradient-to-r from-helix-teal via-sky-400 to-helix-gold"
                    style={{ width: barWidth(signal.weighted_score, maxContribution) }}
                  />
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-300">{signal.explanation}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-4">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-helix-gold" />
              <p className="text-sm font-semibold text-white">Triggered rules</p>
            </div>
            <div className="mt-4 space-y-3">
              {explanation.triggered_rules.length === 0 ? (
                <EmptyState
                  eyebrow="Rule Engine"
                  title="No explicit rules fired"
                  description="This assessment is currently dominated by anomaly scoring and baseline drift."
                  icon={<ShieldAlert className="h-6 w-6" />}
                />
              ) : (
                explanation.triggered_rules.slice(0, compact ? 2 : 3).map((rule) => (
                  <div key={rule.code} className="rounded-[1.2rem] border border-white/10 bg-slate-950/60 p-3.5">
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <p className="text-sm font-medium text-white">{rule.title}</p>
                        <p className="mt-1 text-[11px] uppercase tracking-[0.18em] text-slate-500">
                          {titleCase(rule.category)}
                        </p>
                      </div>
                      <StatusPill value={rule.severity} />
                    </div>
                    <p className="mt-3 text-sm leading-6 text-slate-300">{rule.explanation}</p>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-4">
            <p className="text-sm font-semibold text-white">Risk score history</p>
            <div className="mt-4 space-y-3">
              {explanation.historical_scores.map((point) => (
                <div key={point.risk_score_id} className="rounded-[1.15rem] border border-white/10 bg-slate-950/55 p-3">
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      {formatDate(point.evaluated_at)}
                    </p>
                    <StatusPill value={point.severity_band} />
                  </div>
                  <div className="mt-3 h-2.5 rounded-full bg-white/8">
                    <div
                      className="h-2.5 rounded-full bg-gradient-to-r from-sky-400 to-helix-teal"
                      style={{ width: barWidth(point.total_score, historyMax) }}
                    />
                  </div>
                  <div className="mt-3 flex items-center justify-between text-sm text-slate-300">
                    <span>score {point.total_score.toFixed(0)}</span>
                    <span>confidence {point.confidence_score.toFixed(0)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
