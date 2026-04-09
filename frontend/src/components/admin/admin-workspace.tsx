"use client";

import { useMemo, useState, type FormEvent } from "react";
import { BellRing, HeartPulse, Radar, ShieldAlert, Users2 } from "lucide-react";

import type {
  AdminUser,
  AuditLog,
  FraudRuleAdmin,
  HealthSummary,
  Page,
  SystemSetting
} from "@/types";

import {
  submitFraudRuleUpdate,
  submitSystemSettingUpdate,
  useAdminSettings,
  useAuditLogs,
  useFraudRules,
  useHealthSummary,
  useUserDirectory
} from "@/hooks/use-monitoring-data";
import { buildQueryString, formatDate, formatRelativeTime, titleCase } from "@/lib/format";
import { AdminModal } from "@/components/admin/admin-modal";
import { DataTable } from "@/components/shared/data-table";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { StatusPill } from "@/components/shared/status-pill";
import { SummaryCard } from "@/components/shared/summary-card";

const ROLE_DESCRIPTIONS: Record<string, string> = {
  admin: "Full system governance, thresholds, fraud rule control, and audit oversight.",
  fraud_analyst: "Alert triage, transaction review, and first-line fraud operations.",
  investigator: "Case ownership, evidence review, escalation, and fraud confirmation workflows.",
  viewer: "Read-only access to dashboards, alerts, transactions, and cases."
};

function deriveNotificationCards(settings: SystemSetting[]) {
  const notificationSettings = settings.filter((setting) => setting.key.includes("notification"));

  if (notificationSettings.length > 0) {
    return notificationSettings.map((setting) => ({
      title: setting.key,
      value: JSON.stringify(setting.value),
      helper: setting.description ?? "Notification configuration"
    }));
  }

  return [
    {
      title: "Email Provider",
      value: "Mock Email Adapter",
      helper: "Local and development delivery is routed through the mock email provider."
    },
    {
      title: "SMS Provider",
      value: "Mock SMS Adapter",
      helper: "Local and development delivery is routed through the mock SMS provider."
    },
    {
      title: "Dispatch Mode",
      value: "Celery + Redis",
      helper: "Notification dispatch is coordinated asynchronously through the worker layer."
    }
  ];
}

export function AdminWorkspace({
  initialSettings,
  initialUsers,
  initialRules,
  initialAuditLogs,
  initialHealth
}: {
  initialSettings: SystemSetting[];
  initialUsers: AdminUser[];
  initialRules: FraudRuleAdmin[];
  initialAuditLogs: Page<AuditLog>;
  initialHealth: HealthSummary;
}) {
  const settings = useAdminSettings(initialSettings);
  const users = useUserDirectory(initialUsers);
  const rules = useFraudRules(initialRules);
  const health = useHealthSummary(initialHealth);

  const [auditActionFilter, setAuditActionFilter] = useState("");
  const [auditEntityFilter, setAuditEntityFilter] = useState("");
  const [auditSensitiveFilter, setAuditSensitiveFilter] = useState("all");
  const [ruleEditing, setRuleEditing] = useState<FraudRuleAdmin | null>(null);
  const [settingEditing, setSettingEditing] = useState<SystemSetting | null>(null);
  const [userInspecting, setUserInspecting] = useState<AdminUser | null>(null);
  const [auditInspecting, setAuditInspecting] = useState<AuditLog | null>(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [banner, setBanner] = useState<{ tone: "success" | "error"; message: string } | null>(null);

  const auditQuery = useMemo(
    () =>
      buildQueryString({
        page: 1,
        page_size: 10,
        sort_by: "occurred_at",
        sort_order: "desc",
        action: auditActionFilter || undefined,
        entity_type: auditEntityFilter || undefined,
        is_sensitive:
          auditSensitiveFilter === "all"
            ? undefined
            : auditSensitiveFilter === "sensitive"
              ? "true"
              : "false"
      }),
    [auditActionFilter, auditEntityFilter, auditSensitiveFilter]
  );

  const auditLogs = useAuditLogs(auditQuery, initialAuditLogs);

  const settingsData = settings.data ?? initialSettings;
  const usersData = users.data ?? initialUsers;
  const rulesData = rules.data ?? initialRules;
  const auditData = auditLogs.data ?? initialAuditLogs;
  const healthData = health.data ?? initialHealth;

  const thresholdSettings = settingsData.filter((setting) => setting.key.startsWith("fraud."));
  const notificationCards = deriveNotificationCards(settingsData);
  const roleCounts = usersData.reduce<Record<string, number>>((accumulator, user) => {
    accumulator[user.role] = (accumulator[user.role] ?? 0) + 1;
    return accumulator;
  }, {});

  const isRefreshing =
    settings.isLoading || users.isLoading || rules.isLoading || auditLogs.isLoading || health.isLoading;

  async function refreshAll() {
    await Promise.all([
      settings.refresh(),
      users.refresh(),
      rules.refresh(),
      auditLogs.refresh(),
      health.refresh()
    ]);
  }

  async function saveRuleUpdate(formData: FormData) {
    if (!ruleEditing) {
      return;
    }
    setActionLoading(true);
    setBanner(null);
    try {
      const thresholdValue = formData.get("threshold_value");
      const weight = formData.get("weight");
      const configPayload = formData.get("config_payload");

      await submitFraudRuleUpdate(ruleEditing.id, {
        status: String(formData.get("status") ?? ruleEditing.status),
        default_severity: String(formData.get("default_severity") ?? ruleEditing.default_severity),
        threshold_value: thresholdValue ? Number(thresholdValue) : null,
        weight: weight ? Number(weight) : null,
        config_payload: configPayload ? JSON.parse(String(configPayload)) : ruleEditing.config_payload
      });

      setBanner({ tone: "success", message: "Fraud rule updated successfully." });
      setRuleEditing(null);
      await Promise.all([rules.refresh(), auditLogs.refresh()]);
    } catch (caughtError) {
      setBanner({
        tone: "error",
        message: caughtError instanceof Error ? caughtError.message : "Fraud rule update failed."
      });
    } finally {
      setActionLoading(false);
    }
  }

  async function saveSettingUpdate(formData: FormData) {
    if (!settingEditing) {
      return;
    }
    setActionLoading(true);
    setBanner(null);
    try {
      const rawValue = String(formData.get("value") ?? "{}");
      const description = String(formData.get("description") ?? settingEditing.description ?? "");
      await submitSystemSettingUpdate(settingEditing.key, {
        value: JSON.parse(rawValue),
        description
      });
      setBanner({ tone: "success", message: "System setting updated successfully." });
      setSettingEditing(null);
      await Promise.all([settings.refresh(), auditLogs.refresh()]);
    } catch (caughtError) {
      setBanner({
        tone: "error",
        message: caughtError instanceof Error ? caughtError.message : "System setting update failed."
      });
    } finally {
      setActionLoading(false);
    }
  }

  function handleRuleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void saveRuleUpdate(new FormData(event.currentTarget));
  }

  function handleSettingSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void saveSettingUpdate(new FormData(event.currentTarget));
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Governance"
        title="Admin settings"
        description="Manage fraud controls, review audit activity, inspect user access posture, and monitor platform health from a clean enterprise administration surface."
        actions={<RefreshButton onClick={() => void refreshAll()} loading={isRefreshing} />}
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

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          label="System Health"
          value={titleCase(healthData.status)}
          helper={`${healthData.service} • ${healthData.environment} • v${healthData.version}`}
          accent="teal"
          icon={<HeartPulse className="h-4 w-4 text-helix-teal" />}
        />
        <SummaryCard
          label="User Directory"
          value={String(usersData.length)}
          helper="Read-only internal user directory for governance review."
          accent="sky"
          icon={<Users2 className="h-4 w-4 text-sky-300" />}
        />
        <SummaryCard
          label="Fraud Rules"
          value={String(rulesData.length)}
          helper={`${rulesData.filter((rule) => rule.status === "active").length} active decisioning rules.`}
          accent="rose"
          icon={<ShieldAlert className="h-4 w-4 text-helix-rose" />}
        />
        <SummaryCard
          label="Recent Audit Events"
          value={String(auditData.total_items)}
          helper="Latest governance and operator actions captured in the current slice."
          accent="gold"
          icon={<Radar className="h-4 w-4 text-helix-gold" />}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <Panel title="System health summary" subtitle="Operational status for the backend control plane and governance surfaces.">
          <div className="grid gap-3 md:grid-cols-2">
            {[
              ["Service", healthData.service],
              ["Environment", healthData.environment],
              ["Version", healthData.version],
              ["Health Status", titleCase(healthData.status)],
              ["Worker Mode", "Celery + Redis"],
              ["Notification Mode", "Mock adapters enabled"]
            ].map(([label, value]) => (
              <div
                key={label}
                className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
              >
                <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{label}</p>
                <p className="mt-2 text-sm font-medium text-white">{value}</p>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Role posture" subtitle="Read-only view of role distribution and access posture across the internal user base.">
          <div className="grid gap-3 md:grid-cols-2">
            {(["admin", "fraud_analyst", "investigator", "viewer"] as const).map((role) => (
              <div
                key={role}
                className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-medium text-white">{titleCase(role)}</p>
                    <p className="mt-2 text-sm leading-6 text-slate-300">{ROLE_DESCRIPTIONS[role]}</p>
                  </div>
                  <StatusPill value={role} />
                </div>
                <p className="mt-4 text-xs uppercase tracking-[0.18em] text-slate-500">
                  {roleCounts[role] ?? 0} assigned users
                </p>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.05fr_0.95fr]">
        <Panel title="Fraud rules management" subtitle="Deterministic fraud controls with rule status, severity, threshold, and weighting governance.">
          <DataTable
            rows={rulesData}
            rowKey={(row) => row.id}
            emptyMessage="No fraud rules available."
            compact
            columns={[
              {
                key: "rule",
                header: "Rule",
                className: "min-w-[240px]",
                render: (row) => (
                  <div>
                    <p className="font-medium text-white">{row.name}</p>
                    <p className="text-xs text-slate-400">{row.code}</p>
                  </div>
                )
              },
              {
                key: "category",
                header: "Category",
                render: (row) => row.category
              },
              {
                key: "severity",
                header: "Severity",
                render: (row) => <StatusPill value={row.default_severity} />
              },
              {
                key: "status",
                header: "Status",
                render: (row) => <StatusPill value={row.status} />
              },
              {
                key: "threshold",
                header: "Threshold",
                render: (row) => String(row.threshold_value ?? "n/a")
              },
              {
                key: "action",
                header: "Action",
                render: (row) => (
                  <button
                    type="button"
                    onClick={() => setRuleEditing(row)}
                    className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs font-semibold uppercase tracking-[0.16em] text-white transition hover:bg-white/[0.08]"
                  >
                    Edit
                  </button>
                )
              }
            ]}
          />
        </Panel>

        <Panel title="Threshold tuning" subtitle="Runtime fraud threshold configuration exposed through structured system settings.">
          <div className="space-y-3">
            {thresholdSettings.length === 0 ? (
              <EmptyState
                title="No threshold settings found"
                description="Fraud threshold settings will appear here once persisted into the admin settings store."
              />
            ) : (
              thresholdSettings.map((setting) => (
                <div
                  key={setting.id}
                  className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <p className="font-medium text-white">{setting.key}</p>
                      <p className="mt-2 text-sm leading-6 text-slate-300">
                        {setting.description ?? "Fraud threshold configuration"}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setSettingEditing(setting)}
                      className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs font-semibold uppercase tracking-[0.16em] text-white transition hover:bg-white/[0.08]"
                    >
                      Tune
                    </button>
                  </div>
                  <code className="mt-4 block overflow-hidden rounded-2xl border border-white/10 bg-slate-950/50 px-3 py-3 text-xs text-slate-300">
                    {JSON.stringify(setting.value, null, 2)}
                  </code>
                </div>
              ))
            )}
          </div>
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
        <Panel title="User management" subtitle="Directory of current internal users with role, status, and inspection access.">
          <DataTable
            rows={usersData}
            rowKey={(row) => row.id}
            emptyMessage="No users available."
            columns={[
              {
                key: "user",
                header: "User",
                className: "min-w-[220px]",
                render: (row) => (
                  <div>
                    <p className="font-medium text-white">{row.full_name}</p>
                    <p className="text-xs text-slate-400">{row.email}</p>
                  </div>
                )
              },
              {
                key: "role",
                header: "Role",
                render: (row) => <StatusPill value={row.role} />
              },
              {
                key: "status",
                header: "Status",
                render: (row) => <StatusPill value={row.status} />
              },
              {
                key: "action",
                header: "Action",
                render: (row) => (
                  <button
                    type="button"
                    onClick={() => setUserInspecting(row)}
                    className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs font-semibold uppercase tracking-[0.16em] text-white transition hover:bg-white/[0.08]"
                  >
                    Inspect
                  </button>
                )
              }
            ]}
          />
        </Panel>

        <Panel title="Notification settings" subtitle="Notification delivery posture for local and enterprise deployment modes.">
          <div className="space-y-3">
            {notificationCards.map((card) => (
              <div
                key={card.title}
                className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
              >
                <div className="flex items-center gap-2">
                  <BellRing className="h-4 w-4 text-helix-gold" />
                  <p className="font-medium text-white">{card.title}</p>
                </div>
                <p className="mt-3 text-sm font-semibold text-slate-100">{card.value}</p>
                <p className="mt-2 text-sm leading-6 text-slate-300">{card.helper}</p>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <Panel title="Audit log viewer" subtitle="Compliance-oriented activity feed for authentication, admin changes, rule tuning, and operational actions.">
        <div className="space-y-5">
          <div className="grid gap-3 lg:grid-cols-[0.8fr_0.7fr_0.35fr]">
            <label className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Action</p>
              <input
                value={auditActionFilter}
                onChange={(event) => setAuditActionFilter(event.target.value)}
                placeholder="admin.setting_updated"
                className="mt-1 w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
              />
            </label>
            <label className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Entity Type</p>
              <input
                value={auditEntityFilter}
                onChange={(event) => setAuditEntityFilter(event.target.value)}
                placeholder="fraud_rule"
                className="mt-1 w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
              />
            </label>
            <label className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Sensitivity</p>
              <select
                value={auditSensitiveFilter}
                onChange={(event) => setAuditSensitiveFilter(event.target.value)}
                className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
              >
                <option value="all" className="bg-slate-950 text-white">
                  All
                </option>
                <option value="sensitive" className="bg-slate-950 text-white">
                  Sensitive
                </option>
                <option value="standard" className="bg-slate-950 text-white">
                  Standard
                </option>
              </select>
            </label>
          </div>

          <DataTable
            rows={auditData.items}
            rowKey={(row) => row.id}
            emptyMessage="No audit events matched the current filters."
            compact
            columns={[
              {
                key: "action",
                header: "Action",
                className: "min-w-[220px]",
                render: (row) => (
                  <div>
                    <p className="font-medium text-white">{row.action}</p>
                    <p className="text-xs text-slate-400">{row.entity_type}</p>
                  </div>
                )
              },
              {
                key: "actor",
                header: "Actor",
                render: (row) => row.actor_email ?? row.actor_user_id ?? "System"
              },
              {
                key: "outcome",
                header: "Outcome",
                render: (row) => <StatusPill value={row.outcome === "success" ? "resolved" : "critical"} />
              },
              {
                key: "sensitive",
                header: "Sensitive",
                render: (row) => <StatusPill value={row.is_sensitive ? "high" : "low"} />
              },
              {
                key: "time",
                header: "Occurred",
                render: (row) => formatRelativeTime(row.occurred_at)
              },
              {
                key: "view",
                header: "Action",
                render: (row) => (
                  <button
                    type="button"
                    onClick={() => setAuditInspecting(row)}
                    className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs font-semibold uppercase tracking-[0.16em] text-white transition hover:bg-white/[0.08]"
                  >
                    Inspect
                  </button>
                )
              }
            ]}
          />
        </div>
      </Panel>

      <AdminModal
        open={Boolean(ruleEditing)}
        title="Edit fraud rule"
        description="Adjust rule status, severity, threshold, and weighting while preserving audit visibility."
        onClose={() => setRuleEditing(null)}
      >
        {ruleEditing ? (
          <form onSubmit={handleRuleSubmit} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-200">Status</span>
                <select
                  name="status"
                  defaultValue={ruleEditing.status}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                >
                  <option value="active" className="bg-slate-950 text-white">
                    Active
                  </option>
                  <option value="draft" className="bg-slate-950 text-white">
                    Draft
                  </option>
                  <option value="disabled" className="bg-slate-950 text-white">
                    Disabled
                  </option>
                  <option value="retired" className="bg-slate-950 text-white">
                    Retired
                  </option>
                </select>
              </label>
              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-200">Severity</span>
                <select
                  name="default_severity"
                  defaultValue={ruleEditing.default_severity}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                >
                  <option value="low" className="bg-slate-950 text-white">
                    Low
                  </option>
                  <option value="medium" className="bg-slate-950 text-white">
                    Medium
                  </option>
                  <option value="high" className="bg-slate-950 text-white">
                    High
                  </option>
                  <option value="critical" className="bg-slate-950 text-white">
                    Critical
                  </option>
                </select>
              </label>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-200">Threshold</span>
                <input
                  name="threshold_value"
                  type="number"
                  step="0.01"
                  defaultValue={String(ruleEditing.threshold_value ?? "")}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                />
              </label>
              <label className="block">
                <span className="mb-2 block text-sm font-medium text-slate-200">Weight</span>
                <input
                  name="weight"
                  type="number"
                  step="0.01"
                  defaultValue={String(ruleEditing.weight ?? "")}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
                />
              </label>
            </div>
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-slate-200">Config Payload</span>
              <textarea
                name="config_payload"
                rows={8}
                defaultValue={JSON.stringify(ruleEditing.config_payload, null, 2)}
                className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 font-mono text-sm text-white outline-none"
              />
            </label>
            <div className="flex justify-end">
              <button
                type="submit"
                disabled={actionLoading}
                className="rounded-2xl bg-fuchsia-500 px-5 py-3 font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {actionLoading ? "Saving..." : "Save Rule"}
              </button>
            </div>
          </form>
        ) : null}
      </AdminModal>

      <AdminModal
        open={Boolean(settingEditing)}
        title="Edit system setting"
        description="Update runtime thresholds or administrative configuration using the persisted setting store."
        onClose={() => setSettingEditing(null)}
      >
        {settingEditing ? (
          <form onSubmit={handleSettingSubmit} className="space-y-4">
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-slate-200">Description</span>
              <input
                name="description"
                defaultValue={settingEditing.description ?? ""}
                className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-white outline-none"
              />
            </label>
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-slate-200">Setting Value</span>
              <textarea
                name="value"
                rows={10}
                defaultValue={JSON.stringify(settingEditing.value, null, 2)}
                className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 font-mono text-sm text-white outline-none"
              />
            </label>
            <div className="flex justify-end">
              <button
                type="submit"
                disabled={actionLoading}
                className="rounded-2xl bg-helix-teal px-5 py-3 font-semibold text-slate-950 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {actionLoading ? "Saving..." : "Save Setting"}
              </button>
            </div>
          </form>
        ) : null}
      </AdminModal>

      <AdminModal
        open={Boolean(userInspecting)}
        title="User profile"
        description="Current user access posture. User editing is read-only in the current backend."
        onClose={() => setUserInspecting(null)}
      >
        {userInspecting ? (
          <div className="space-y-3">
            {[
              ["Full Name", userInspecting.full_name],
              ["Email", userInspecting.email],
              ["Role", titleCase(userInspecting.role)],
              ["Status", titleCase(userInspecting.status)]
            ].map(([label, value]) => (
              <div
                key={label}
                className="flex items-start justify-between gap-4 rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-3"
              >
                <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{label}</p>
                <p className="text-sm text-white">{value}</p>
              </div>
            ))}
            <div className="rounded-[1.35rem] border border-amber-400/20 bg-amber-500/10 px-4 py-4 text-sm text-amber-50">
              User and role mutation flows are intentionally read-only in this stage. Governance review and backend mutation APIs should be added before exposing write actions here.
            </div>
          </div>
        ) : null}
      </AdminModal>

      <AdminModal
        open={Boolean(auditInspecting)}
        title="Audit log event"
        description="Detailed compliance record including metadata, snapshots, and request integrity fields."
        onClose={() => setAuditInspecting(null)}
      >
        {auditInspecting ? (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              {[
                ["Action", auditInspecting.action],
                ["Entity", auditInspecting.entity_type],
                ["Actor", auditInspecting.actor_email ?? auditInspecting.actor_user_id ?? "System"],
                ["Occurred", formatDate(auditInspecting.occurred_at)]
              ].map(([label, value]) => (
                <div
                  key={label}
                  className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-3"
                >
                  <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{label}</p>
                  <p className="mt-2 text-sm text-white">{value}</p>
                </div>
              ))}
            </div>

            <div className="grid gap-4">
              <div>
                <p className="mb-2 text-sm font-medium text-slate-200">Event Metadata</p>
                <pre className="overflow-x-auto rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4 text-xs text-slate-300">
                  {JSON.stringify(auditInspecting.event_metadata, null, 2)}
                </pre>
              </div>
              <div>
                <p className="mb-2 text-sm font-medium text-slate-200">Before Snapshot</p>
                <pre className="overflow-x-auto rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4 text-xs text-slate-300">
                  {JSON.stringify(auditInspecting.before_snapshot, null, 2)}
                </pre>
              </div>
              <div>
                <p className="mb-2 text-sm font-medium text-slate-200">After Snapshot</p>
                <pre className="overflow-x-auto rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4 text-xs text-slate-300">
                  {JSON.stringify(auditInspecting.after_snapshot, null, 2)}
                </pre>
              </div>
            </div>
          </div>
        ) : null}
      </AdminModal>
    </div>
  );
}
