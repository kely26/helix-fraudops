"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import {
  ArrowLeft,
  BadgeAlert,
  ClipboardList,
  FilePenLine,
  FileSearch,
  Link2,
  ShieldCheck,
  TimerReset,
  Workflow
} from "lucide-react";

import type { CaseDetail } from "@/types";

import { submitCaseNote, submitCaseStatusUpdate, useCaseDetail } from "@/hooks/use-monitoring-data";
import {
  formatCompactNumber,
  formatCurrency,
  formatDate,
  formatRelativeTime,
  titleCase
} from "@/lib/format";
import { DataTable } from "@/components/shared/data-table";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { StatusPill } from "@/components/shared/status-pill";
import { SummaryCard } from "@/components/shared/summary-card";

type InvestigationTimelineEntry = {
  id: string;
  kind: "event" | "note";
  title: string;
  subtitle: string;
  description: string | null;
  occurredAt: string;
  status: string | null;
  metadata: string[];
  tone: "teal" | "gold" | "rose" | "sky";
};

function calculateRiskSummary(caseDetail: CaseDetail) {
  const highestAlertScore = Math.max(0, ...caseDetail.alerts.map((alert) => alert.score));
  const highestTransactionRisk = Math.max(
    0,
    ...caseDetail.related_transactions.map((transaction) => transaction.risk_score)
  );
  const suspiciousExposure = caseDetail.related_transactions.reduce(
    (total, transaction) => total + transaction.amount,
    0
  );
  const criticalAlerts = caseDetail.alerts.filter((alert) => alert.severity === "critical").length;

  return {
    highestAlertScore,
    highestTransactionRisk,
    suspiciousExposure,
    criticalAlerts
  };
}

function buildTimelineMetadata(eventMetadata: Record<string, unknown>) {
  const chips: string[] = [];

  const alertIds = Array.isArray(eventMetadata.alert_ids) ? eventMetadata.alert_ids.length : 0;
  const transactionIds = Array.isArray(eventMetadata.transaction_ids)
    ? eventMetadata.transaction_ids.length
    : 0;

  if (alertIds > 0) {
    chips.push(`${alertIds} linked alerts`);
  }
  if (transactionIds > 0) {
    chips.push(`${transactionIds} linked transactions`);
  }
  if (typeof eventMetadata.assigned_to_user_id === "string") {
    chips.push("assignee updated");
  }
  if (typeof eventMetadata.transition === "string") {
    chips.push(String(eventMetadata.transition).replaceAll("_", " "));
  }

  return chips.slice(0, 3);
}

function buildTimelineEntryVisual(entry: InvestigationTimelineEntry) {
  if (entry.kind === "note") {
    return {
      icon: FilePenLine,
      iconClass: "border-cyan-400/25 bg-cyan-500/12 text-cyan-100",
      lineClass: "from-cyan-400/30 via-cyan-400/10 to-transparent"
    };
  }
  if (entry.status === "confirmed_fraud") {
    return {
      icon: ShieldCheck,
      iconClass: "border-rose-400/25 bg-rose-500/14 text-rose-100",
      lineClass: "from-rose-400/30 via-rose-400/10 to-transparent"
    };
  }
  if (entry.title.toLowerCase().includes("transaction")) {
    return {
      icon: Link2,
      iconClass: "border-amber-400/25 bg-amber-500/12 text-amber-100",
      lineClass: "from-amber-400/30 via-amber-400/10 to-transparent"
    };
  }
  return {
    icon: Workflow,
    iconClass: "border-sky-400/25 bg-sky-500/12 text-sky-100",
    lineClass: "from-sky-400/30 via-sky-400/10 to-transparent"
  };
}

export function CaseDetailWorkspace({
  caseId,
  initialCase
}: {
  caseId: string;
  initialCase: CaseDetail;
}) {
  const { data, isLoading, refresh, error } = useCaseDetail(caseId, initialCase);
  const caseDetail = data ?? initialCase;
  const riskSummary = useMemo(() => calculateRiskSummary(caseDetail), [caseDetail]);

  const [status, setStatus] = useState(caseDetail.status);
  const [statusNote, setStatusNote] = useState("");
  const [resolutionNotes, setResolutionNotes] = useState(caseDetail.resolution_notes ?? "");
  const [noteText, setNoteText] = useState("");
  const [actionLoading, setActionLoading] = useState(false);
  const [banner, setBanner] = useState<{ tone: "success" | "error"; message: string } | null>(null);

  const timeline = useMemo(
    () => {
      const noteEntries: InvestigationTimelineEntry[] = caseDetail.notes.map((note) => ({
        id: `note-${note.id}`,
        kind: "note",
        title: "Investigator note captured",
        subtitle: note.author_user_id,
        description: note.note_text,
        occurredAt: note.created_at,
        status: null,
        metadata: [note.is_internal ? "internal note" : "external note"],
        tone: "teal"
      }));

      const eventEntries: InvestigationTimelineEntry[] = caseDetail.timeline.map((event) => ({
        id: `event-${event.id}`,
        kind: "event",
        title: titleCase(event.action),
        subtitle: event.actor_user_id ?? "System",
        description: event.note,
        occurredAt: event.occurred_at,
        status: event.new_status,
        metadata: buildTimelineMetadata(event.event_metadata),
        tone:
          event.new_status === "confirmed_fraud"
            ? "rose"
            : event.new_status === "pending_external_info"
              ? "gold"
              : "sky"
      }));

      return [...eventEntries, ...noteEntries].sort(
        (left, right) => new Date(right.occurredAt).getTime() - new Date(left.occurredAt).getTime()
      );
    },
    [caseDetail.timeline, caseDetail.notes]
  );

  async function handleStatusUpdate() {
    setActionLoading(true);
    setBanner(null);
    try {
      await submitCaseStatusUpdate(caseId, {
        status: status as "new" | "active" | "pending_external_info" | "confirmed_fraud" | "closed",
        note: statusNote || undefined,
        resolution_notes: resolutionNotes || undefined
      });
      setBanner({ tone: "success", message: "Case status updated successfully." });
      setStatusNote("");
      await refresh();
    } catch (caughtError) {
      setBanner({
        tone: "error",
        message: caughtError instanceof Error ? caughtError.message : "Unable to update case status."
      });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleAddNote() {
    if (!noteText.trim()) {
      return;
    }
    setActionLoading(true);
    setBanner(null);
    try {
      await submitCaseNote(caseId, {
        note_text: noteText,
        is_internal: true
      });
      setBanner({ tone: "success", message: "Investigator note added." });
      setNoteText("");
      await refresh();
    } catch (caughtError) {
      setBanner({
        tone: "error",
        message: caughtError instanceof Error ? caughtError.message : "Unable to add case note."
      });
    } finally {
      setActionLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Investigation Detail"
        title={caseDetail.case_number}
        description="Review linked alerts and transactions, maintain investigator notes, update the case workflow, and inspect the evidence timeline from one practical workspace."
        actions={
          <div className="flex flex-wrap items-center gap-3">
            <Link
              href="/cases"
              className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2.5 text-sm font-medium text-slate-100 transition hover:bg-white/[0.08]"
            >
              <span className="flex items-center gap-2">
                <ArrowLeft className="h-4 w-4" />
                Back to cases
              </span>
            </Link>
            <RefreshButton onClick={() => void refresh()} loading={isLoading} />
          </div>
        }
      />

      {banner ? (
        <div
          className={`rounded-[1.5rem] border px-4 py-3 text-sm ${
            banner.tone === "success"
              ? "border-emerald-400/20 bg-emerald-500/10 text-emerald-50"
              : "border-rose-400/20 bg-rose-500/10 text-rose-50"
          }`}
        >
          {banner.message}
        </div>
      ) : null}

      {error ? <EmptyState title="Unable to load case" description={error} /> : null}

      <Panel
        title={caseDetail.title}
        subtitle={caseDetail.summary}
        action={
          <div className="flex flex-wrap gap-2">
            <StatusPill value={caseDetail.priority} />
            <StatusPill value={caseDetail.status} />
          </div>
        }
      >
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <SummaryCard
            label="Linked Alerts"
            value={formatCompactNumber(caseDetail.alerts.length)}
            helper="Signals grouped into this investigation."
            accent="rose"
            icon={<BadgeAlert className="h-4 w-4 text-helix-rose" />}
          />
          <SummaryCard
            label="Linked Transactions"
            value={formatCompactNumber(caseDetail.related_transactions.length)}
            helper="Transactions attached as case evidence."
            accent="sky"
            icon={<ClipboardList className="h-4 w-4 text-sky-300" />}
          />
          <SummaryCard
            label="Highest Alert Score"
            value={riskSummary.highestAlertScore.toFixed(0)}
            helper={`${riskSummary.criticalAlerts} critical alerts linked to this case.`}
            accent="gold"
            icon={<ShieldCheck className="h-4 w-4 text-helix-gold" />}
          />
          <SummaryCard
            label="Suspicious Exposure"
            value={formatCurrency(riskSummary.suspiciousExposure, caseDetail.related_transactions[0]?.currency ?? "UGX")}
            helper={`Max transaction risk ${riskSummary.highestTransactionRisk.toFixed(0)}.`}
            accent="teal"
            icon={<FileSearch className="h-4 w-4 text-helix-teal" />}
          />
        </div>
      </Panel>

      <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
        <div className="space-y-6">
          <Panel title="Linked alerts" subtitle="Fraud signals that contributed to the investigation scope.">
            <DataTable
              rows={caseDetail.alerts}
              rowKey={(row) => row.id}
              emptyMessage="No alerts are linked to this case."
              compact
              columns={[
                {
                  key: "alert",
                  header: "Alert",
                  className: "min-w-[240px]",
                  render: (row) => (
                    <div>
                      <p className="font-medium text-white">{row.title}</p>
                      <p className="text-xs text-slate-400">{row.rule_code}</p>
                    </div>
                  )
                },
                {
                  key: "severity",
                  header: "Severity",
                  render: (row) => <StatusPill value={row.severity} />
                },
                {
                  key: "status",
                  header: "Status",
                  render: (row) => <StatusPill value={row.status} />
                },
                {
                  key: "score",
                  header: "Score",
                  render: (row) => row.score.toFixed(0)
                },
                {
                  key: "detected",
                  header: "Detected",
                  render: (row) => formatDate(row.detected_at)
                }
              ]}
            />
          </Panel>

          <Panel title="Linked transactions" subtitle="Case evidence with transaction metadata and risk context.">
            <DataTable
              rows={caseDetail.related_transactions}
              rowKey={(row) => row.id}
              emptyMessage="No transactions have been attached to this case."
              compact
              columns={[
                {
                  key: "reference",
                  header: "Reference",
                  className: "min-w-[220px]",
                  render: (row) => (
                    <div>
                      <p className="font-medium text-white">{row.external_transaction_id}</p>
                      <p className="text-xs text-slate-400">{titleCase(row.transaction_type)}</p>
                    </div>
                  )
                },
                {
                  key: "amount",
                  header: "Amount",
                  render: (row) => formatCurrency(row.amount, row.currency)
                },
                {
                  key: "risk",
                  header: "Risk",
                  render: (row) => <StatusPill value={row.risk_level} />
                },
                {
                  key: "status",
                  header: "Txn Status",
                  render: (row) => <StatusPill value={row.status} />
                },
                {
                  key: "occurred",
                  header: "Occurred",
                  render: (row) => formatDate(row.occurred_at)
                }
              ]}
            />
          </Panel>

          <Panel title="Investigator notes" subtitle="Private case notes and ongoing reasoning captured during the investigation.">
            <div className="space-y-4">
              <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-4">
                <label className="block">
                  <span className="mb-2 block text-sm font-medium text-slate-200">New Note</span>
                  <textarea
                    value={noteText}
                    onChange={(event) => setNoteText(event.target.value)}
                    rows={5}
                    className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                    placeholder="Document new evidence, working theory, or handoff context."
                  />
                </label>
                <div className="mt-4 flex justify-end">
                  <button
                    type="button"
                    onClick={() => void handleAddNote()}
                    disabled={actionLoading || !noteText.trim()}
                    className="rounded-2xl bg-helix-teal px-5 py-3 font-semibold text-slate-950 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {actionLoading ? "Saving..." : "Add Note"}
                  </button>
                </div>
              </div>

              {caseDetail.notes.length === 0 ? (
                <EmptyState
                  title="No investigator notes yet"
                  description="Notes added during review will appear here in reverse chronological order."
                />
              ) : (
                <div className="space-y-3">
                  {[...caseDetail.notes]
                    .sort(
                      (left, right) =>
                        new Date(right.created_at).getTime() - new Date(left.created_at).getTime()
                    )
                    .map((note) => (
                      <div
                        key={note.id}
                        className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
                      >
                        <div className="flex items-start justify-between gap-4">
                          <div>
                            <p className="font-medium text-white">{note.author_user_id}</p>
                            <p className="mt-1 text-xs text-slate-400">{formatDate(note.created_at)}</p>
                          </div>
                          <StatusPill value={note.is_internal ? "internal" : "external"} />
                        </div>
                        <p className="mt-3 text-sm leading-7 text-slate-300">{note.note_text}</p>
                      </div>
                    ))}
                </div>
              )}
            </div>
          </Panel>
        </div>

        <div className="space-y-6">
          <Panel title="Workflow actions" subtitle="Move the case through its investigation lifecycle with a clean audit trail.">
            <div className="space-y-4">
              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-200">Case Status</span>
                <select
                  value={status}
                  onChange={(event) => setStatus(event.target.value)}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                >
                  <option value="new" className="bg-slate-950 text-white">
                    New
                  </option>
                  <option value="active" className="bg-slate-950 text-white">
                    Active
                  </option>
                  <option value="pending_external_info" className="bg-slate-950 text-white">
                    Pending External Info
                  </option>
                  <option value="confirmed_fraud" className="bg-slate-950 text-white">
                    Confirmed Fraud
                  </option>
                  <option value="closed" className="bg-slate-950 text-white">
                    Closed
                  </option>
                </select>
              </label>

              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-200">Workflow Note</span>
                <textarea
                  value={statusNote}
                  onChange={(event) => setStatusNote(event.target.value)}
                  rows={4}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                  placeholder="Explain why the case is moving to this stage."
                />
              </label>

              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-200">Resolution Notes</span>
                <textarea
                  value={resolutionNotes}
                  onChange={(event) => setResolutionNotes(event.target.value)}
                  rows={4}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                  placeholder="Capture decision logic, external dependencies, or closure notes."
                />
              </label>

              <button
                type="button"
                onClick={() => void handleStatusUpdate()}
                disabled={actionLoading}
                className="w-full rounded-2xl bg-fuchsia-500 px-5 py-3 font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {actionLoading ? "Updating..." : "Apply Workflow Update"}
              </button>
            </div>
          </Panel>

          <Panel title="Risk summary" subtitle="Condensed view of alert severity and transactional exposure inside this case.">
            <div className="space-y-3">
              {[
                ["Assigned Investigator", caseDetail.assigned_to_user_id ?? "Unassigned"],
                ["Opened By", caseDetail.opened_by_user_id],
                ["Created", formatDate(caseDetail.created_at)],
                ["Last Updated", formatRelativeTime(caseDetail.updated_at)],
                ["Max Transaction Risk", riskSummary.highestTransactionRisk.toFixed(0)],
                ["Critical Alerts", String(riskSummary.criticalAlerts)]
              ].map(([label, value]) => (
                <div
                  key={label}
                  className="flex items-start justify-between gap-4 rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-3"
                >
                  <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{label}</p>
                  <p className="max-w-[60%] text-right text-sm text-white">{value}</p>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="Evidence timeline" subtitle="Immutable record of investigation activity, linking, notes, and workflow changes.">
            <div className="space-y-3">
              {timeline.length === 0 ? (
                <EmptyState
                  title="No timeline events yet"
                  description="Case creation, note additions, evidence linking, and status changes will appear here."
                />
              ) : (
                <div className="space-y-0">
                  {timeline.map((entry, index) => {
                    const visual = buildTimelineEntryVisual(entry);
                    const Icon = visual.icon;

                    return (
                      <div key={entry.id} className="relative pl-12">
                        {index < timeline.length - 1 ? (
                          <div
                            aria-hidden="true"
                            className={`absolute left-[1.05rem] top-10 bottom-0 w-px bg-gradient-to-b ${visual.lineClass}`}
                          />
                        ) : null}
                        <div
                          className={`absolute left-0 top-1 flex h-8 w-8 items-center justify-center rounded-2xl border ${visual.iconClass}`}
                        >
                          <Icon className="h-4 w-4" />
                        </div>
                        <div className="mb-4 rounded-[1.4rem] border border-white/10 bg-white/[0.03] px-4 py-4">
                          <div className="flex items-start justify-between gap-4">
                            <div>
                              <p className="font-medium text-white">{entry.title}</p>
                              <p className="mt-1 text-xs text-slate-400">
                                {entry.subtitle} • {formatDate(entry.occurredAt)}
                              </p>
                            </div>
                            {entry.status ? <StatusPill value={entry.status} /> : null}
                          </div>
                          {entry.description ? (
                            <p className="mt-3 text-sm leading-6 text-slate-300">{entry.description}</p>
                          ) : null}
                          {entry.metadata.length > 0 ? (
                            <div className="mt-3 flex flex-wrap gap-2">
                              {entry.metadata.map((chip) => (
                                <span
                                  key={chip}
                                  className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[11px] uppercase tracking-[0.16em] text-slate-300"
                                >
                                  {chip}
                                </span>
                              ))}
                            </div>
                          ) : null}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </Panel>

          {caseDetail.closed_at ? (
            <Panel title="Closure snapshot" subtitle="Case closure context retained for audit and review.">
              <div className="rounded-[1.5rem] border border-emerald-400/15 bg-emerald-500/10 p-4">
                <div className="flex items-center gap-2 text-emerald-100">
                  <TimerReset className="h-4 w-4" />
                  <p className="font-medium">Closed {formatDate(caseDetail.closed_at)}</p>
                </div>
                <p className="mt-3 text-sm leading-7 text-emerald-50">
                  {caseDetail.resolution_notes ?? "No explicit closure notes recorded."}
                </p>
              </div>
            </Panel>
          ) : null}
        </div>
      </div>
    </div>
  );
}
