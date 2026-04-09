"use client";

import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, ChevronLeft, ChevronRight, ShieldCheck } from "lucide-react";

import type { Page } from "@/types";

import {
  assignBrowserAlert,
  closeBrowserAlert,
  escalateBrowserAlert
} from "@/services/browser/monitoring-service";
import {
  useAlertDetail,
  useAlertsFeed,
  useCurrentUserProfile,
  useOptionalUserDirectory
} from "@/hooks/use-monitoring-data";
import { formatDate, titleCase } from "@/lib/format";
import { AlertDetailDrawer } from "@/components/alerts/alert-detail-drawer";
import { AlertModal } from "@/components/alerts/alert-modal";
import { AlertsFilterBar } from "@/components/alerts/alerts-filter-bar";
import { DataTable } from "@/components/shared/data-table";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { StatusPill } from "@/components/shared/status-pill";

type WorkspaceBanner = {
  tone: "success" | "error";
  message: string;
};

export function AlertsWorkspace({ initialAlerts }: { initialAlerts: Page<import("@/types").Alert> }) {
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("all");
  const [status, setStatus] = useState("all");
  const [page, setPage] = useState(initialAlerts.page);
  const [selectedAlertId, setSelectedAlertId] = useState<string | null>(initialAlerts.items[0]?.id ?? null);
  const [modal, setModal] = useState<"assign" | "escalate" | "close" | null>(null);
  const [assignToUserId, setAssignToUserId] = useState("");
  const [assignNote, setAssignNote] = useState("");
  const [escalationReason, setEscalationReason] = useState("");
  const [escalationAssigneeId, setEscalationAssigneeId] = useState("");
  const [closeStatus, setCloseStatus] = useState<"false_positive" | "confirmed_fraud" | "resolved">("resolved");
  const [closeReason, setCloseReason] = useState("");
  const [actionLoading, setActionLoading] = useState(false);
  const [banner, setBanner] = useState<WorkspaceBanner | null>(null);

  const alertsQuery = useMemo(
    () => ({
      page,
      page_size: 25,
      sort_by: "detected_at",
      sort_order: "desc",
      severity: severity === "all" ? undefined : severity,
      status: status === "all" ? undefined : status
    }),
    [page, severity, status]
  );

  const { data, isLoading, refresh, error } = useAlertsFeed(alertsQuery, initialAlerts);
  const { data: profile } = useCurrentUserProfile();
  const userDirectory = useOptionalUserDirectory(profile?.role === "admin");
  const detail = useAlertDetail(selectedAlertId);
  const alerts = data ?? initialAlerts;

  const visibleAlerts = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) {
      return alerts.items;
    }

    return alerts.items.filter((alert) =>
      [
        alert.title,
        alert.description,
        alert.rule_code,
        alert.transaction_id,
        alert.customer_id,
        alert.account_id,
        alert.assigned_to_user_id ?? ""
      ]
        .join(" ")
        .toLowerCase()
        .includes(term)
    );
  }, [alerts.items, search]);

  const assigneeOptions = useMemo(() => {
    const options = [];
    if (profile) {
      options.push({
        id: profile.user_id,
        full_name: `${profile.full_name} (You)`,
        role: profile.role,
        status: profile.status
      });
    }
    for (const user of userDirectory.data ?? []) {
      if (!options.find((option) => option.id === user.id)) {
        options.push(user);
      }
    }
    return options;
  }, [profile, userDirectory.data]);

  useEffect(() => {
    if (alerts.items.length === 0) {
      setSelectedAlertId(null);
      return;
    }
    if (!selectedAlertId || !alerts.items.some((alert) => alert.id === selectedAlertId)) {
      setSelectedAlertId(alerts.items[0]?.id ?? null);
    }
  }, [alerts.items, selectedAlertId]);

  useEffect(() => {
    setPage(1);
  }, [severity, status]);

  useEffect(() => {
    if (modal && profile && !assignToUserId) {
      setAssignToUserId(profile.user_id);
      setEscalationAssigneeId(profile.user_id);
    }
  }, [modal, profile, assignToUserId]);

  async function refreshWorkspace() {
    await Promise.all([refresh(), detail.refresh()]);
  }

  async function handleAssign() {
    if (!selectedAlertId || !assignToUserId) {
      return;
    }
    setActionLoading(true);
    setBanner(null);
    try {
      await assignBrowserAlert(selectedAlertId, {
        assigned_to_user_id: assignToUserId,
        note: assignNote || undefined
      });
      setBanner({ tone: "success", message: "Alert assigned successfully." });
      setModal(null);
      setAssignNote("");
      await refreshWorkspace();
    } catch (caughtError) {
      setBanner({
        tone: "error",
        message: caughtError instanceof Error ? caughtError.message : "Assignment failed."
      });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleEscalate() {
    if (!selectedAlertId || !escalationReason.trim()) {
      return;
    }
    setActionLoading(true);
    setBanner(null);
    try {
      await escalateBrowserAlert(selectedAlertId, {
        reason: escalationReason,
        assigned_to_user_id: escalationAssigneeId || undefined
      });
      setBanner({ tone: "success", message: "Alert escalated successfully." });
      setModal(null);
      setEscalationReason("");
      await refreshWorkspace();
    } catch (caughtError) {
      setBanner({
        tone: "error",
        message: caughtError instanceof Error ? caughtError.message : "Escalation failed."
      });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleCloseAlert() {
    if (!selectedAlertId || !closeReason.trim()) {
      return;
    }
    setActionLoading(true);
    setBanner(null);
    try {
      await closeBrowserAlert(selectedAlertId, {
        resolution_status: closeStatus,
        resolution_reason: closeReason
      });
      setBanner({ tone: "success", message: "Alert closed successfully." });
      setModal(null);
      setCloseReason("");
      await refreshWorkspace();
    } catch (caughtError) {
      setBanner({
        tone: "error",
        message: caughtError instanceof Error ? caughtError.message : "Closing the alert failed."
      });
    } finally {
      setActionLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Triage Queue"
        title="Alert workbench"
        description="Search suspicious events, inspect alert context in a dedicated analyst drawer, and drive assignment, escalation, and closure workflows from one enterprise triage surface."
        actions={<RefreshButton onClick={() => void refreshWorkspace()} loading={isLoading || detail.isLoading} />}
      />

      {banner ? (
        <div
          className={`rounded-[1.5rem] border px-4 py-3 text-sm ${
            banner.tone === "success"
              ? "border-emerald-400/20 bg-[linear-gradient(90deg,rgba(16,185,129,0.16)_0%,rgba(15,23,42,0.28)_100%)] text-emerald-50"
              : "border-rose-400/20 bg-[linear-gradient(90deg,rgba(244,63,94,0.16)_0%,rgba(15,23,42,0.28)_100%)] text-rose-50"
          }`}
        >
          {banner.message}
        </div>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[1.3fr_0.7fr]">
        <Panel
          title="Analyst alerts"
          subtitle="High-signal queue with severity, lifecycle state, and fraud score context."
          action={
            <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-slate-300">
              {alerts.total_items} total alerts
            </div>
          }
        >
          <div className="space-y-5">
            <AlertsFilterBar
              search={search}
              severity={severity}
              status={status}
              onSearchChange={setSearch}
              onSeverityChange={setSeverity}
              onStatusChange={setStatus}
            />

            {error ? (
              <EmptyState title="Unable to load alerts" description={error} />
            ) : (
              <DataTable
                rows={visibleAlerts}
                rowKey={(row) => row.id}
                selectedRowKey={selectedAlertId}
                onRowClick={(row) => setSelectedAlertId(row.id)}
                emptyMessage="No alerts matched the current queue filters."
                columns={[
                  {
                    key: "title",
                    header: "Alert",
                    className: "min-w-[280px]",
                    render: (row) => (
                      <div>
                        <p className="font-medium text-white">{row.title}</p>
                        <p className="mt-1 line-clamp-2 text-xs leading-5 text-slate-400">{row.description}</p>
                      </div>
                    )
                  },
                  {
                    key: "references",
                    header: "References",
                    render: (row) => (
                      <div className="space-y-1.5 text-xs text-slate-300">
                        <p>
                          <span className="text-slate-500">Acct</span>{" "}
                          <span className="font-mono text-slate-200">
                            {row.account_id.slice(0, 8)}...
                          </span>
                        </p>
                        <p>
                          <span className="text-slate-500">Cust</span>{" "}
                          <span className="font-mono text-slate-200">
                            {row.customer_id.slice(0, 8)}...
                          </span>
                        </p>
                        <p>
                          <span className="text-slate-500">Txn</span>{" "}
                          <span className="font-mono text-slate-200">
                            {row.transaction_id.slice(0, 8)}...
                          </span>
                        </p>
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
                    render: (row) => (
                      <div>
                        <p className="font-semibold text-white">{row.score.toFixed(0)}</p>
                        <p className="text-xs text-slate-500">{titleCase(row.rule_code)}</p>
                      </div>
                    )
                  },
                  {
                    key: "raised",
                    header: "Raised",
                    render: (row) => formatDate(row.detected_at)
                  }
                ]}
              />
            )}

            <div className="flex flex-col gap-3 border-t border-white/10 pt-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <ShieldCheck className="h-4 w-4 text-helix-teal" />
                <span>
                  Page {alerts.page} of {alerts.total_pages}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setPage((current) => Math.max(1, current - 1))}
                  disabled={alerts.page <= 1}
                  className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-sm text-white transition hover:bg-white/[0.08] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <span className="flex items-center gap-2">
                    <ChevronLeft className="h-4 w-4" />
                    Previous
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => setPage((current) => Math.min(alerts.total_pages || 1, current + 1))}
                  disabled={alerts.page >= alerts.total_pages}
                  className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-sm text-white transition hover:bg-white/[0.08] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <span className="flex items-center gap-2">
                    Next
                    <ChevronRight className="h-4 w-4" />
                  </span>
                </button>
              </div>
            </div>
          </div>
        </Panel>

        <AlertDetailDrawer
          detail={detail.data}
          loading={detail.isLoading}
          onAssign={() => setModal("assign")}
          onEscalate={() => setModal("escalate")}
          onClose={() => setModal("close")}
        />
      </div>

      <AlertModal
        open={modal === "assign"}
        title="Assign alert"
        description="Route this alert to an analyst or investigator and optionally add handoff context."
        onClose={() => setModal(null)}
      >
        <div className="space-y-4">
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-200">Assignee</span>
            <select
              value={assignToUserId}
              onChange={(event) => setAssignToUserId(event.target.value)}
              className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
            >
              {assigneeOptions.map((option) => (
                <option key={option.id} value={option.id} className="bg-slate-950 text-white">
                  {option.full_name} • {titleCase(option.role)}
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-200">Assignment Note</span>
            <textarea
              value={assignNote}
              onChange={(event) => setAssignNote(event.target.value)}
              rows={4}
              className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
              placeholder="Add analyst context for the handoff."
            />
          </label>
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => void handleAssign()}
              disabled={actionLoading || !assignToUserId}
              className="rounded-2xl bg-helix-teal px-5 py-3 font-semibold text-slate-950 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {actionLoading ? "Assigning..." : "Assign Alert"}
            </button>
          </div>
        </div>
      </AlertModal>

      <AlertModal
        open={modal === "escalate"}
        title="Escalate alert"
        description="Escalate this alert for higher-priority review and optionally redirect ownership."
        onClose={() => setModal(null)}
      >
        <div className="space-y-4">
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-200">Escalation Reason</span>
            <textarea
              value={escalationReason}
              onChange={(event) => setEscalationReason(event.target.value)}
              rows={4}
              className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
              placeholder="Summarize why this alert needs elevated investigation."
            />
          </label>
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-200">Assign To</span>
            <select
              value={escalationAssigneeId}
              onChange={(event) => setEscalationAssigneeId(event.target.value)}
              className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
            >
              {assigneeOptions.map((option) => (
                <option key={option.id} value={option.id} className="bg-slate-950 text-white">
                  {option.full_name} • {titleCase(option.role)}
                </option>
              ))}
            </select>
          </label>
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => void handleEscalate()}
              disabled={actionLoading || !escalationReason.trim()}
              className="rounded-2xl bg-fuchsia-500 px-5 py-3 font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {actionLoading ? "Escalating..." : "Escalate Alert"}
            </button>
          </div>
        </div>
      </AlertModal>

      <AlertModal
        open={modal === "close"}
        title="Close alert"
        description="Finalize this alert with a disposition and a compliance-friendly resolution reason."
        onClose={() => setModal(null)}
      >
        <div className="space-y-4">
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-200">Disposition</span>
            <select
              value={closeStatus}
              onChange={(event) => setCloseStatus(event.target.value as typeof closeStatus)}
              className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
            >
              <option value="resolved" className="bg-slate-950 text-white">
                Resolved
              </option>
              <option value="false_positive" className="bg-slate-950 text-white">
                False Positive
              </option>
              <option value="confirmed_fraud" className="bg-slate-950 text-white">
                Confirmed Fraud
              </option>
            </select>
          </label>
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-200">Resolution Reason</span>
            <textarea
              value={closeReason}
              onChange={(event) => setCloseReason(event.target.value)}
              rows={4}
              className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
              placeholder="Document the reason for closure."
            />
          </label>
          <div className="flex items-start gap-3 rounded-2xl border border-amber-400/20 bg-amber-500/10 px-4 py-3 text-sm text-amber-50">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <p>
              Closing an alert moves it into a terminal state and records the disposition in the audit trail.
            </p>
          </div>
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => void handleCloseAlert()}
              disabled={actionLoading || !closeReason.trim()}
              className="rounded-2xl bg-rose-500 px-5 py-3 font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {actionLoading ? "Closing..." : "Close Alert"}
            </button>
          </div>
        </div>
      </AlertModal>
    </div>
  );
}
