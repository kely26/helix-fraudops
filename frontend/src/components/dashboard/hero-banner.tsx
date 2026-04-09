import { Shield, Workflow } from "lucide-react";

import type { DashboardAnalytics } from "@/types";

import { formatCurrency, formatMinutes, formatPercentage } from "@/lib/format";

export function HeroBanner({ analytics }: { analytics: DashboardAnalytics }) {
  const providerLabel = analytics.filters.provider ?? "All Providers";

  return (
    <section className="overflow-hidden rounded-[2rem] border border-white/10 bg-[radial-gradient(circle_at_top_right,_rgba(52,215,195,0.18),_transparent_30%),linear-gradient(135deg,_rgba(255,255,255,0.06),_rgba(255,255,255,0.02))] p-6 shadow-panel sm:p-8">
      <div className="grid gap-8 xl:grid-cols-[1.3fr_0.7fr]">
        <div>
          <p className="text-[11px] uppercase tracking-[0.3em] text-helix-teal">Enterprise Watchtower</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight text-white sm:text-5xl">
            One workspace for ingestion, triage, investigations, and operational risk posture.
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-8 text-slate-300">
            Helix FraudOps brings high-risk transaction signals, alert queue load, response-time
            pressure, and fraud loss estimates into a single command surface for mobile money teams.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Current Slice</p>
              <p className="mt-1 text-sm font-medium text-white">{providerLabel}</p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Window End</p>
              <p className="mt-1 text-sm font-medium text-white">{analytics.filters.date_to.slice(0, 10)}</p>
            </div>
          </div>
        </div>

        <div className="grid gap-4">
          <div className="rounded-[1.5rem] border border-white/10 bg-slate-950/45 p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Response Time</p>
                <p className="mt-3 text-3xl font-semibold text-white">
                  {formatMinutes(analytics.average_analyst_response_time.average_minutes)}
                </p>
              </div>
              <div className="rounded-2xl bg-helix-teal/15 p-3 text-helix-teal">
                <Workflow className="h-5 w-5" />
              </div>
            </div>
            <p className="mt-3 text-sm text-slate-300">
              Based on {analytics.average_analyst_response_time.measured_alerts} measured analyst
              interventions.
            </p>
          </div>

          <div className="rounded-[1.5rem] border border-white/10 bg-slate-950/45 p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Loss Prevented</p>
                <p className="mt-3 text-3xl font-semibold text-white">
                  {formatCurrency(
                    analytics.fraud_loss_prevented_estimate.estimated_amount,
                    analytics.fraud_loss_prevented_estimate.currency
                  )}
                </p>
              </div>
              <div className="rounded-2xl bg-helix-gold/15 p-3 text-helix-gold">
                <Shield className="h-5 w-5" />
              </div>
            </div>
            <p className="mt-3 text-sm text-slate-300">
              Placeholder methodology with a {formatPercentage(analytics.case_resolution_statistics.resolution_rate)}
              {" "}case resolution rate.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
