"use client";

import { useState } from "react";
import { Download, FileClock, FileJson } from "lucide-react";

import type { GeneratedReport, Page } from "@/types";

import { submitDailyReportGeneration, useGeneratedReports } from "@/hooks/use-monitoring-data";
import { formatDate, titleCase } from "@/lib/format";
import { DataTable } from "@/components/shared/data-table";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { StatusPill } from "@/components/shared/status-pill";

export function ReportsWorkspace({ initialReports }: { initialReports: Page<GeneratedReport> }) {
  const [isGenerating, setIsGenerating] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const { data, isLoading, error, refresh } = useGeneratedReports(
    {
      page: 1,
      page_size: 10,
      sort_by: "created_at",
      sort_order: "desc"
    },
    initialReports
  );

  const reports = data ?? initialReports;

  async function handleGenerateDailyReport() {
    setIsGenerating(true);
    setBanner(null);
    try {
      await submitDailyReportGeneration({});
      setBanner("Daily report job queued successfully.");
      await refresh();
    } catch (caughtError) {
      setBanner(caughtError instanceof Error ? caughtError.message : "Unable to queue report generation.");
    } finally {
      setIsGenerating(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Reporting"
        title="Generated Reports"
        description="Track scheduled analytics outputs, queue daily report generation, and download completed JSON artifacts for demos or downstream export."
        actions={<RefreshButton onClick={() => void refresh()} loading={isLoading || isGenerating} />}
      />

      {banner ? (
        <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.04] px-4 py-3 text-sm text-slate-100">
          {banner}
        </div>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[0.38fr_0.62fr]">
        <Panel title="Report actions" subtitle="Minimal but real reporting controls backed by the report job API.">
          <div className="space-y-4">
            <button
              type="button"
              onClick={() => void handleGenerateDailyReport()}
              disabled={isGenerating}
              className="flex w-full items-center justify-center gap-2 rounded-2xl border border-helix-teal/30 bg-helix-teal/10 px-4 py-3 text-sm font-medium text-white transition hover:bg-helix-teal/20 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <FileClock className="h-4 w-4 text-helix-teal" />
              {isGenerating ? "Queueing report..." : "Generate daily report"}
            </button>

            <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4 text-sm leading-6 text-slate-300">
              Completed reports expose a real JSON artifact payload and a download action. This keeps the reporting surface honest until richer PDF and distribution workflows land.
            </div>
          </div>
        </Panel>

        <Panel title="Generated reports" subtitle="Recent report jobs, statuses, and artifact readiness.">
          {error ? (
            <EmptyState title="Unable to load reports" description={error} />
          ) : (
            <DataTable
              rows={reports.items}
              rowKey={(row) => row.id}
              emptyMessage="No report jobs have been created yet."
              columns={[
                {
                  key: "report_type",
                  header: "Report",
                  className: "min-w-[220px]",
                  render: (row) => (
                    <div>
                      <p className="font-medium text-white">{titleCase(row.report_type.replaceAll("_", " "))}</p>
                      <p className="text-xs text-slate-400">
                        {row.generated_for_date ? `For ${row.generated_for_date}` : "Ad hoc request"}
                      </p>
                    </div>
                  )
                },
                {
                  key: "status",
                  header: "Status",
                  render: (row) => <StatusPill value={row.status} />
                },
                {
                  key: "filters",
                  header: "Scope",
                  render: (row) => (
                    <div className="text-xs text-slate-300">
                      <p>Provider: {row.provider ?? "All"}</p>
                      <p>Channel: {row.channel ?? "All"}</p>
                    </div>
                  )
                },
                {
                  key: "created_at",
                  header: "Requested",
                  render: (row) => formatDate(row.created_at)
                },
                {
                  key: "artifact",
                  header: "Artifact",
                  render: (row) =>
                    row.artifact_payload ? (
                      <a
                        href={`/api/monitoring/reports/generated/${row.id}/download`}
                        className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs text-white transition hover:bg-white/[0.08]"
                      >
                        <Download className="h-3.5 w-3.5 text-helix-teal" />
                        JSON
                      </a>
                    ) : (
                      <span className="inline-flex items-center gap-2 text-xs text-slate-500">
                        <FileJson className="h-3.5 w-3.5" />
                        Pending
                      </span>
                    )
                }
              ]}
            />
          )}
        </Panel>
      </div>
    </div>
  );
}
