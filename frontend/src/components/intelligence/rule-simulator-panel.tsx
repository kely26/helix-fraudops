"use client";

import { FormEvent, useMemo, useState } from "react";
import { Cpu, Radar, ShieldCheck } from "lucide-react";

import type { FraudSimulationResponse, WalletAccountSummary } from "@/types";

import { submitFraudSimulation } from "@/hooks/use-monitoring-data";
import { formatCurrency, titleCase } from "@/lib/format";
import { Panel } from "@/components/shared/panel";
import { StatusPill } from "@/components/shared/status-pill";

const transactionTypes = [
  "p2p_transfer",
  "cash_in",
  "cash_out",
  "bill_payment",
  "merchant_payment"
];
const channels = ["mobile_app", "ussd", "agent", "api"];

function buildAccountLabel(account: WalletAccountSummary) {
  return `${account.account_number_masked} • ${account.provider} • ${account.msisdn}`;
}

export function RuleSimulatorPanel({ accounts }: { accounts: WalletAccountSummary[] }) {
  const defaultSourceAccountId = accounts[0]?.id ?? "";
  const defaultDestinationAccountId = accounts.find((account) => account.id !== defaultSourceAccountId)?.id ?? "";

  const [sourceAccountId, setSourceAccountId] = useState(defaultSourceAccountId);
  const [destinationAccountId, setDestinationAccountId] = useState(defaultDestinationAccountId);
  const [amount, setAmount] = useState("1500000");
  const [channel, setChannel] = useState("mobile_app");
  const [transactionType, setTransactionType] = useState("p2p_transfer");
  const [deviceId, setDeviceId] = useState("device-sim-001");
  const [countryCode, setCountryCode] = useState("UG");
  const [city, setCity] = useState("Kampala");
  const [simSwapFlag, setSimSwapFlag] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<FraudSimulationResponse | null>(null);

  const sourceAccount = useMemo(
    () => accounts.find((account) => account.id === sourceAccountId) ?? null,
    [accounts, sourceAccountId]
  );
  const destinationAccount = useMemo(
    () => accounts.find((account) => account.id === destinationAccountId) ?? null,
    [accounts, destinationAccountId]
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setError(null);
    try {
      const response = await submitFraudSimulation({
        source_account_id: sourceAccountId,
        destination_account_id: destinationAccountId,
        amount: Number(amount),
        currency: "UGX",
        channel,
        transaction_type: transactionType,
        status: "completed",
        device_id: deviceId || null,
        telecom_provider: sourceAccount?.provider ?? null,
        geolocation: {
          country_code: countryCode || null,
          city: city || null
        },
        sim_swap_flag: simSwapFlag,
        occurred_at: new Date().toISOString()
      });
      setResult(response);
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Simulation failed.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Panel
      title="Analyst rule simulator"
      subtitle="Run a hypothetical transfer through the real scoring engine and inspect the explanation trail."
      action={
        <div className="flex items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs uppercase tracking-[0.2em] text-slate-300">
          <Cpu className="h-3.5 w-3.5 text-helix-teal" />
          Explainable mode
        </div>
      }
    >
      <div className="grid gap-6 xl:grid-cols-[0.52fr_0.48fr]">
        <form className="space-y-4" onSubmit={handleSubmit}>
          <div className="grid gap-4 md:grid-cols-2">
            <label className="space-y-2 text-sm text-slate-300">
              <span>Source wallet</span>
              <select
                value={sourceAccountId}
                onChange={(event) => setSourceAccountId(event.target.value)}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              >
                {accounts.map((account) => (
                  <option key={account.id} value={account.id}>
                    {buildAccountLabel(account)}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-2 text-sm text-slate-300">
              <span>Beneficiary wallet</span>
              <select
                value={destinationAccountId}
                onChange={(event) => setDestinationAccountId(event.target.value)}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              >
                {accounts.map((account) => (
                  <option key={account.id} value={account.id}>
                    {buildAccountLabel(account)}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <label className="space-y-2 text-sm text-slate-300">
              <span>Amount</span>
              <input
                value={amount}
                onChange={(event) => setAmount(event.target.value)}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              />
            </label>
            <label className="space-y-2 text-sm text-slate-300">
              <span>Channel</span>
              <select
                value={channel}
                onChange={(event) => setChannel(event.target.value)}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              >
                {channels.map((option) => (
                  <option key={option} value={option}>
                    {titleCase(option)}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-2 text-sm text-slate-300">
              <span>Transaction type</span>
              <select
                value={transactionType}
                onChange={(event) => setTransactionType(event.target.value)}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              >
                {transactionTypes.map((option) => (
                  <option key={option} value={option}>
                    {titleCase(option)}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <label className="space-y-2 text-sm text-slate-300">
              <span>Device fingerprint</span>
              <input
                value={deviceId}
                onChange={(event) => setDeviceId(event.target.value)}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              />
            </label>
            <label className="space-y-2 text-sm text-slate-300">
              <span>Country</span>
              <input
                value={countryCode}
                onChange={(event) => setCountryCode(event.target.value.toUpperCase())}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              />
            </label>
            <label className="space-y-2 text-sm text-slate-300">
              <span>City</span>
              <input
                value={city}
                onChange={(event) => setCity(event.target.value)}
                className="w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-helix-teal/40"
              />
            </label>
          </div>

          <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-3 text-sm text-slate-200">
            <input
              type="checkbox"
              checked={simSwapFlag}
              onChange={(event) => setSimSwapFlag(event.target.checked)}
              className="h-4 w-4 rounded border-white/20 bg-transparent text-helix-teal"
            />
            Simulate recent SIM swap signal
          </label>

          {sourceAccount && destinationAccount ? (
            <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4 text-sm text-slate-300">
              <p className="text-[11px] uppercase tracking-[0.22em] text-slate-500">Scenario briefing</p>
              <p className="mt-3 leading-7">
                Sending <span className="font-semibold text-white">{formatCurrency(Number(amount))}</span> from{" "}
                <span className="font-semibold text-white">{sourceAccount.account_number_masked}</span> to{" "}
                <span className="font-semibold text-white">{destinationAccount.account_number_masked}</span> via{" "}
                <span className="font-semibold text-white">{titleCase(channel)}</span>.
              </p>
            </div>
          ) : null}

          {error ? (
            <div className="rounded-[1.35rem] border border-rose-400/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-100">
              {error}
            </div>
          ) : null}

          <button
            type="submit"
            disabled={isSubmitting || !sourceAccountId || !destinationAccountId}
            className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-helix-teal to-sky-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Radar className="h-4 w-4" />
            {isSubmitting ? "Running simulation..." : "Run simulation"}
          </button>
        </form>

        <div className="space-y-4">
          {result ? (
            <>
              <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.22em] text-slate-500">Scenario score</p>
                    <p className="mt-3 text-4xl font-semibold text-white">
                      {result.assessment.total_score.toFixed(0)}
                    </p>
                  </div>
                  <StatusPill value={result.assessment.risk_level} />
                </div>
                <p className="mt-4 text-sm leading-7 text-slate-300">{result.scenario_summary}</p>
                <div className="mt-4 flex flex-wrap gap-2">
                  <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
                    confidence {result.assessment.confidence_score.toFixed(0)}
                  </span>
                  <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
                    {result.assessment.alert_recommended ? "alert recommended" : "monitor only"}
                  </span>
                </div>
              </div>

              <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-5">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-helix-teal" />
                  <p className="text-sm font-semibold text-white">Explainable AI panel</p>
                </div>
                <div className="mt-4 space-y-3">
                  {result.assessment.score_breakdown.map((signal) => (
                    <div key={signal.signal_code} className="rounded-[1.25rem] border border-white/10 bg-slate-950/60 p-4">
                      <div className="flex items-start justify-between gap-4">
                        <div>
                          <p className="text-sm font-medium text-white">{signal.signal_name}</p>
                          <p className="mt-1 text-xs uppercase tracking-[0.18em] text-slate-500">
                            {titleCase(signal.signal_type)}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="text-lg font-semibold text-white">
                            {signal.weighted_score.toFixed(1)}
                          </p>
                          <p className="text-xs text-slate-500">weighted contribution</p>
                        </div>
                      </div>
                      <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-helix-teal via-sky-400 to-helix-gold"
                          style={{ width: `${Math.min(100, signal.weighted_score)}%` }}
                        />
                      </div>
                      <p className="mt-3 text-sm leading-6 text-slate-300">{signal.explanation}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-5">
                <p className="text-sm font-semibold text-white">Device fingerprint posture</p>
                <p className="mt-3 text-sm leading-7 text-slate-300">{result.device_risk_profile.explanation}</p>
                <div className="mt-4 flex flex-wrap gap-2">
                  <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
                    {result.device_risk_profile.is_known_device ? "known device" : "new device"}
                  </span>
                  {result.device_risk_profile.trust_level ? (
                    <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-slate-200">
                      {titleCase(result.device_risk_profile.trust_level)}
                    </span>
                  ) : null}
                </div>
              </div>

              <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-5">
                <p className="text-sm font-semibold text-white">Triggered rules</p>
                <div className="mt-4 space-y-3">
                  {result.assessment.triggered_rules.length ? (
                    result.assessment.triggered_rules.map((rule) => (
                      <div key={rule.code} className="rounded-[1.25rem] border border-white/10 bg-slate-950/60 p-4">
                        <div className="flex items-start justify-between gap-4">
                          <div>
                            <p className="text-sm font-medium text-white">{rule.title}</p>
                            <p className="mt-2 text-sm leading-6 text-slate-300">{rule.explanation}</p>
                          </div>
                          <StatusPill value={rule.severity} />
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-slate-400">No deterministic rules fired. Only anomaly weighting contributed.</p>
                  )}
                </div>
              </div>
            </>
          ) : (
            <div className="rounded-[1.5rem] border border-dashed border-white/10 bg-white/[0.02] px-6 py-16 text-center text-sm text-slate-400">
              Run a scenario to inspect rule hits, weighted signal contributions, and device posture.
            </div>
          )}
        </div>
      </div>
    </Panel>
  );
}
