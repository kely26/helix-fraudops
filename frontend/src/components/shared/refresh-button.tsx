"use client";

export function RefreshButton({
  onClick,
  label = "Refresh",
  loading = false
}: {
  onClick: () => void;
  label?: string;
  loading?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={loading}
      className="rounded-2xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm font-medium text-slate-100 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-60"
    >
      {loading ? `${label}...` : label}
    </button>
  );
}

