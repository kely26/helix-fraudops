"use client";

import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, FileSearch } from "lucide-react";

import type { Page, Transaction } from "@/types";

import { useTransactionsFeed } from "@/hooks/use-monitoring-data";
import { formatCurrency, formatDate, titleCase } from "@/lib/format";
import { DataTable } from "@/components/shared/data-table";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { StatusPill } from "@/components/shared/status-pill";
import { TransactionDetailPanel } from "@/components/transactions/transaction-detail-panel";
import { TransactionsFilterBar } from "@/components/transactions/transactions-filter-bar";

export function TransactionsWorkspace({ initialTransactions }: { initialTransactions: Page<Transaction> }) {
  const [search, setSearch] = useState("");
  const [minAmount, setMinAmount] = useState("");
  const [riskLevel, setRiskLevel] = useState("all");
  const [provider, setProvider] = useState("all");
  const [channel, setChannel] = useState("all");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);
  const [selectedTransactionId, setSelectedTransactionId] = useState<string | null>(
    initialTransactions.items[0]?.id ?? null
  );

  const transactionsQuery = useMemo(
    () => ({
      page,
      page_size: 25,
      sort_by: "occurred_at",
      sort_order: "desc",
      search: search || undefined,
      min_amount: minAmount || undefined,
      risk_level: riskLevel === "all" ? undefined : riskLevel,
      provider: provider === "all" ? undefined : provider,
      channel: channel === "all" ? undefined : channel,
      date_from: dateFrom ? `${dateFrom}T00:00:00Z` : undefined,
      date_to: dateTo ? `${dateTo}T23:59:59Z` : undefined
    }),
    [page, search, minAmount, riskLevel, provider, channel, dateFrom, dateTo]
  );

  const { data, isLoading, refresh, error } = useTransactionsFeed(transactionsQuery, initialTransactions);
  const transactions = data ?? initialTransactions;

  const providerOptions = useMemo(
    () =>
      Array.from(
        new Set(
          transactions.items
            .map((transaction) => transaction.telecom_provider)
            .filter((value): value is string => Boolean(value))
        )
      ).sort(),
    [transactions.items]
  );

  const channelOptions = useMemo(
    () => Array.from(new Set(transactions.items.map((transaction) => transaction.channel))).sort(),
    [transactions.items]
  );

  const visibleTransactions = transactions.items;
  const selectedTransaction =
    visibleTransactions.find((transaction) => transaction.id === selectedTransactionId) ??
    visibleTransactions[0];

  useEffect(() => {
    setPage(1);
  }, [search, minAmount, riskLevel, provider, channel, dateFrom, dateTo]);

  useEffect(() => {
    if (!selectedTransaction || selectedTransaction.id !== selectedTransactionId) {
      setSelectedTransactionId(selectedTransaction?.id ?? null);
    }
  }, [selectedTransaction, selectedTransactionId]);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Transaction Explorer"
        title="Transactions"
        description="Explore monitored wallet activity with analyst-friendly search, operational filters, suspicious indicators, and a detailed metadata panel for each transaction."
        actions={<RefreshButton onClick={() => void refresh()} loading={isLoading} />}
      />

      <div className="grid gap-6 xl:grid-cols-[1.35fr_0.65fr]">
        <Panel
          title="Transaction feed"
          subtitle="Searchable operations view with provider, channel, risk, amount, and date-range filtering."
          action={
            <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-xs uppercase tracking-[0.2em] text-slate-300">
              {transactions.total_items} matching
            </div>
          }
        >
          <div className="space-y-5">
            <TransactionsFilterBar
              search={search}
              minAmount={minAmount}
              riskLevel={riskLevel}
              provider={provider}
              channel={channel}
              dateFrom={dateFrom}
              dateTo={dateTo}
              providerOptions={providerOptions}
              channelOptions={channelOptions}
              onSearchChange={setSearch}
              onMinAmountChange={setMinAmount}
              onRiskLevelChange={setRiskLevel}
              onProviderChange={setProvider}
              onChannelChange={setChannel}
              onDateFromChange={setDateFrom}
              onDateToChange={setDateTo}
            />

            {error ? (
              <EmptyState title="Unable to load transactions" description={error} />
            ) : (
              <DataTable
                rows={visibleTransactions}
                rowKey={(row) => row.id}
                selectedRowKey={selectedTransactionId}
                onRowClick={(row) => setSelectedTransactionId(row.id)}
                emptyMessage="No transactions matched the current filters."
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
                    key: "participants",
                    header: "Participants",
                    className: "min-w-[220px]",
                    render: (row) => (
                      <div>
                        <p className="text-slate-100">{row.initiated_by_customer_name ?? "Unknown sender"}</p>
                        <p className="text-xs text-slate-400">
                          to {row.beneficiary_customer_name ?? "Unknown beneficiary"}
                        </p>
                      </div>
                    )
                  },
                  {
                    key: "amount",
                    header: "Amount",
                    render: (row) => formatCurrency(row.amount, row.currency)
                  },
                  {
                    key: "provider",
                    header: "Provider",
                    render: (row) => row.telecom_provider ?? "Unknown"
                  },
                  {
                    key: "channel",
                    header: "Channel",
                    render: (row) => titleCase(row.channel)
                  },
                  {
                    key: "risk",
                    header: "Risk",
                    render: (row) => <StatusPill value={row.risk_level} />
                  },
                  {
                    key: "occurred",
                    header: "Occurred",
                    render: (row) => formatDate(row.occurred_at)
                  }
                ]}
              />
            )}

            <div className="flex flex-col gap-3 border-t border-white/10 pt-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <FileSearch className="h-4 w-4 text-helix-teal" />
                <span>
                  Page {transactions.page} of {transactions.total_pages}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setPage((current) => Math.max(1, current - 1))}
                  disabled={transactions.page <= 1}
                  className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 text-sm text-white transition hover:bg-white/[0.08] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <span className="flex items-center gap-2">
                    <ChevronLeft className="h-4 w-4" />
                    Previous
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => setPage((current) => Math.min(transactions.total_pages || 1, current + 1))}
                  disabled={transactions.page >= transactions.total_pages}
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

        <TransactionDetailPanel transaction={selectedTransaction} />
      </div>
    </div>
  );
}
