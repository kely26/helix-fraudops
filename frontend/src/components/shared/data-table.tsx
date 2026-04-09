import { ReactNode } from "react";

import clsx from "clsx";

export type TableColumn<T> = {
  key: string;
  header: string;
  render: (row: T) => ReactNode;
  className?: string;
};

export function DataTable<T>({
  columns,
  rows,
  emptyMessage,
  rowKey,
  compact = false,
  onRowClick,
  selectedRowKey
}: {
  columns: TableColumn<T>[];
  rows: T[];
  emptyMessage: string;
  rowKey?: (row: T, index: number) => string;
  compact?: boolean;
  onRowClick?: (row: T) => void;
  selectedRowKey?: string | null;
}) {
  return (
    <div className="panel-sheen overflow-hidden rounded-[1.6rem] border border-white/10 bg-[linear-gradient(180deg,rgba(15,23,42,0.54)_0%,rgba(2,6,23,0.58)_100%)] shadow-[0_10px_35px_rgba(2,8,20,0.22)]">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-white/10 text-left">
          <thead className="bg-white/[0.045] backdrop-blur-sm">
            <tr>
              {columns.map((column) => (
                <th
                  key={column.key}
                  className={clsx(
                    "whitespace-nowrap px-5 py-4 text-[11px] font-semibold uppercase tracking-[0.24em] text-slate-400",
                    column.className
                  )}
                >
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {rows.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="px-6 py-16 text-center">
                  <div className="mx-auto max-w-md">
                    <p className="text-[11px] font-semibold uppercase tracking-[0.26em] text-slate-500">
                      No matching results
                    </p>
                    <p className="mt-3 text-sm leading-7 text-slate-400">{emptyMessage}</p>
                  </div>
                </td>
              </tr>
            ) : (
              rows.map((row, index) => {
                const resolvedKey = rowKey ? rowKey(row, index) : String(index);
                const isSelected = selectedRowKey === resolvedKey;
                const rowTone = index % 2 === 0 ? "bg-white/[0.018]" : "bg-transparent";
                return (
                  <tr
                    key={resolvedKey}
                    onClick={() => onRowClick?.(row)}
                    className={clsx(
                      "group transition",
                      rowTone,
                      onRowClick && "cursor-pointer",
                      isSelected
                        ? "bg-helix-teal/[0.12] shadow-[inset_0_1px_0_rgba(52,215,195,0.18)] hover:bg-helix-teal/[0.15]"
                        : "hover:bg-white/[0.045]"
                    )}
                  >
                    {columns.map((column) => (
                      <td
                        key={column.key}
                        className={clsx(
                          compact ? "px-5 py-[0.875rem]" : "px-5 py-[1.125rem]",
                          "align-top text-sm text-slate-100 transition group-hover:text-white",
                          column.className
                        )}
                      >
                        {column.render(row)}
                      </td>
                    ))}
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
