"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { ChevronLeft, ChevronRight, FolderSearch } from "lucide-react";

import type { FraudCaseSummary, Page } from "@/types";

import { useCasesFeed } from "@/hooks/use-monitoring-data";
import { formatDate, formatRelativeTime } from "@/lib/format";
import { CasesFilterBar } from "@/components/cases/cases-filter-bar";
import { DataTable } from "@/components/shared/data-table";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { StatusPill } from "@/components/shared/status-pill";

export function CasesWorkspace({ initialCases }: { initialCases: Page<FraudCaseSummary> }) {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [page, setPage] = useState(initialCases.page);

  const casesQuery = useMemo(
    () => ({
      page,
      page_size: 20,
      sort_by: "created_at",
      sort_order: "desc",
      status: status === "all" ? undefined : status,
      q: search.trim() || undefined
    }),
    [page, search, status]
  );

  const { data, isLoading, refresh, error } = useCasesFeed(casesQuery, initialCases);
  const cases = data ?? initialCases;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Investigations"
        title="Cases"
        description="Move between the investigation desk and deep case review with enough context to triage, confirm fraud, and close cases cleanly."
        actions={<RefreshButton onClick={() => void refresh()} loading={isLoading} />}
      />

      <Panel
        title="Case desk"
        subtitle="Searchable investigation inventory with ownership, evidence volume, and latest activity context."
        action={
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-xs uppercase tracking-[0.2em] text-slate-300">
            {cases.total_items} total cases
          </div>
        }
      >
        <div className="space-y-5">
          <CasesFilterBar
            search={search}
            status={status}
            onSearchChange={(value) => {
              setSearch(value);
              setPage(1);
            }}
            onStatusChange={(value) => {
              setStatus(value);
              setPage(1);
            }}
          />

          {error ? (
            <EmptyState title="Unable to load cases" description={error} />
          ) : (
            <DataTable
              rows={cases.items}
              rowKey={(row) => row.id}
              onRowClick={(row) => router.push(`/cases/${row.id}`)}
              emptyMessage="No investigation cases are currently open."
              columns={[
                {
                  key: "case",
                  header: "Case",
                  className: "min-w-[220px]",
                  render: (row) => (
                    <div>
                      <p className="font-medium text-white">{row.case_number}</p>
                      <p className="text-xs text-slate-400">{row.title}</p>
                    </div>
                  )
                },
                {
                  key: "summary",
                  header: "Summary",
                  className: "min-w-[300px]",
                  render: (row) => (
                    <div>
                      <p className="line-clamp-2 text-slate-200">{row.summary}</p>
                      {row.latest_note_preview ? (
                        <p className="mt-1 text-xs text-slate-400">{row.latest_note_preview}</p>
                      ) : null}
                    </div>
                  )
                },
                {
                  key: "evidence",
                  header: "Evidence",
                  render: (row) => (
                    <div className="space-y-1 text-xs text-slate-300">
                      <p>{row.alert_count} linked alerts</p>
                      <p>{row.related_transaction_count} linked transactions</p>
                      <p>{row.note_count} notes</p>
                    </div>
                  )
                },
                {
                  key: "priority",
                  header: "Priority",
                  render: (row) => <StatusPill value={row.priority} />
                },
                {
                  key: "status",
                  header: "Status",
                  render: (row) => <StatusPill value={row.status} />
                },
                {
                  key: "activity",
                  header: "Latest Activity",
                  render: (row) =>
                    row.latest_event_at ? formatRelativeTime(row.latest_event_at) : formatDate(row.created_at)
                }
              ]}
            />
          )}

          <div className="flex flex-col gap-3 border-t border-white/10 pt-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-2 text-sm text-slate-400">
              <FolderSearch className="h-4 w-4 text-helix-teal" />
              <span>
                Page {cases.page} of {cases.total_pages}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setPage((current) => Math.max(1, current - 1))}
                disabled={cases.page <= 1}
                className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-sm text-white transition hover:bg-white/[0.08] disabled:cursor-not-allowed disabled:opacity-50"
              >
                <span className="flex items-center gap-2">
                  <ChevronLeft className="h-4 w-4" />
                  Previous
                </span>
              </button>
              <button
                type="button"
                onClick={() => setPage((current) => Math.min(cases.total_pages || 1, current + 1))}
                disabled={cases.page >= cases.total_pages}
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
    </div>
  );
}
